
import logging
import re
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.interview_answer import InterviewAnswer
from app.models.interview_evaluation import InterviewEvaluation
from app.models.interview_question import InterviewQuestion
from app.models.interview_session import InterviewSession
from app.schemas.interview_evaluation import (
    CriterionResult,
    InterviewEvaluationGenerated,
)
from app.services.ai_client import generate_validated_completion
from app.services.prompt_builder import build_evaluation_prompt

logger = logging.getLogger(__name__)

FEEDBACK_KEYS = ("strengths", "weaknesses", "improvements")


def calculate_evaluation_score(
    criteria_results: list[CriterionResult],
) -> int:
    total_weight = sum(item.weight for item in criteria_results)

    if total_weight <= 0:
        raise ValueError("Total rubric weight must be greater than zero")

    levels = {
        "met": 1.0,
        "partial": 0.5,
        "missed": 0.0,
    }

    weighted_score = sum(
        item.weight * levels[item.level]
        for item in criteria_results
    )

    return round((weighted_score / total_weight) * 100)


def _find_evidence(evidence: str, answer: str) -> str | None:
    """Return the exact span of the answer that the evidence quotes.

    Tolerates whitespace differences, quote-style differences, and
    wrapping quotation marks. Matches cannot start or end partway
    through a word.
    """
    text = evidence.strip()
    candidates = [text]

    if (
        len(text) > 2
        and text[0] in "\"'“‘"
        and text[-1] in "\"'”’"
    ):
        candidates.append(text[1:-1].strip())

    for candidate in candidates:
        if not candidate:
            continue

        parts = []

        for char in " ".join(candidate.split()):
            if char == " ":
                parts.append(r"\s+")
            elif char in "'‘’":
                parts.append("['‘’]")
            elif char in '"“”':
                parts.append('["“”]')
            else:
                parts.append(re.escape(char))

        pattern = "".join(parts)

        # An apostrophe inside a word ("isn't") does not end the word.
        if re.match(r"\w", candidate[0]):
            pattern = r"(?<!\w)(?<!\w['’])" + pattern

        if re.match(r"\w", candidate[-1]):
            pattern += r"(?!\w)(?!['’]\w)"

        match = re.search(pattern, answer)

        if match:
            return match.group(0)

    return None


def _validate_feedback(feedback: dict) -> None:
    """Validate the required evaluation feedback structure."""
    if not isinstance(feedback, dict):
        raise ValueError("AI feedback must be an object")

    for key in FEEDBACK_KEYS:
        if not isinstance(feedback.get(key), str):
            raise ValueError(
                f"AI feedback field '{key}' is missing or not a string"
            )


async def evaluate_answer(
    question: str,
    answer: str,
    rubric: list[dict],
    code_evidence: dict[str, str],
) -> InterviewEvaluationGenerated:

    messages = build_evaluation_prompt(
        question=question,
        answer=answer,
        rubric=rubric,
        code_evidence=code_evidence,
    )

    # Criteria that passed validation; a retry cannot change them.
    verified: dict[str, CriterionResult] = {}

    for attempt in range(2):
        evaluation = await generate_validated_completion(
            messages,
            InterviewEvaluationGenerated,
        )

        if len(evaluation.criteria_results) != len(rubric):
            raise ValueError(
                "AI returned an incorrect number of evaluation criteria"
            )

        expected = {
            item["criterion"]: item["weight"]
            for item in rubric
        }

        actual = {
            item.criterion: item.weight
            for item in evaluation.criteria_results
        }

        if len(actual) != len(evaluation.criteria_results):
            raise ValueError("AI returned duplicate evaluation criteria")

        if expected != actual:
            raise ValueError(
                "AI returned mismatched evaluation criteria or weights"
            )

        ungrounded = []
        level_changed = False

        for index, item in enumerate(evaluation.criteria_results):
            if item.criterion in verified:
                if item.level != verified[item.criterion].level:
                    level_changed = True

                evaluation.criteria_results[index] = verified[item.criterion]
                continue

            if item.level == "missed":
                item.evidence = ""
            else:
                quote = _find_evidence(item.evidence, answer)

                if quote is None:
                    ungrounded.append(item.criterion)
                    continue

                # Save only the exact substring from the candidate's answer.
                item.evidence = quote

            verified[item.criterion] = item

        if not ungrounded:
            # Reject a retry whose overall feedback may describe different
            # criterion levels from the final preserved results.
            if level_changed:
                raise ValueError(
                    "AI feedback is inconsistent with verified criteria"
                )

            _validate_feedback(evaluation.feedback)
            return evaluation

        logger.warning(
            "Ungrounded evidence attempt=%s criteria_count=%s",
            attempt + 1,
            len(ungrounded),
        )

        kept_levels = {
            name: item.level
            for name, item in verified.items()
        }

        messages = [
            *messages,
            {
                "role": "assistant",
                "content": evaluation.model_dump_json(),
            },
            {
                "role": "user",
                "content": (
                    f"The evidence for these criteria is not an exact quote: "
                    f"{ungrounded}. "
                    "Reassess only these criteria and keep all others unchanged. "
                    f"These levels are final: {kept_levels}. "
                    "Write the overall feedback to agree with them. "
                    "The feedback field must be an object containing "
                    "strengths, weaknesses and improvements. "
                    "Each value must be a single string, not a list or object. "
                    "Return the full JSON again. Copy each evidence value "
                    "character for character from one continuous part of "
                    "the candidate's answer. Do not paraphrase. "
                    "If no quote supports a criterion, mark it missed."
                ),
            },
        ]

    raise ValueError(
        "AI returned evidence not found in the candidate's answer"
    )


async def evaluate_and_save_answer(
    db: Session,
    answer_id: UUID,
    user_id: UUID,
) -> InterviewEvaluation:

    answer = db.execute(
        select(InterviewAnswer)
        .join(
            InterviewQuestion,
            InterviewAnswer.question_id == InterviewQuestion.id,
        )
        .join(
            InterviewSession,
            InterviewQuestion.session_id == InterviewSession.id,
        )
        .where(
            InterviewAnswer.id == answer_id,
            InterviewSession.user_id == user_id,
        )
    ).scalar_one_or_none()

    if answer is None:
        raise ValueError("Answer not found or access denied")

    question = db.get(InterviewQuestion, answer.question_id)

    if question is None:
        raise ValueError("Interview question not found")

    evaluation = db.execute(
        select(InterviewEvaluation).where(
            InterviewEvaluation.answer_id == answer.id
        )
    ).scalar_one_or_none()

    if evaluation and evaluation.status == "completed":
        return evaluation

    try:
        if evaluation is None:
            evaluation = InterviewEvaluation(
                answer_id=answer.id,
                status="pending",
            )
            db.add(evaluation)
        else:
            evaluation.status = "pending"
            evaluation.error_message = None

        db.commit()
        db.refresh(evaluation)

    except Exception:
        db.rollback()
        raise

    try:
        ai_evaluation = await evaluate_answer(
            question=question.question,
            answer=answer.content,
            rubric=question.rubric,
            code_evidence=question.code_evidence,
        )

        score = calculate_evaluation_score(
            ai_evaluation.criteria_results
        )

        evaluation.score = score
        evaluation.criteria_results = [
            item.model_dump()
            for item in ai_evaluation.criteria_results
        ]
        evaluation.feedback = ai_evaluation.feedback
        evaluation.status = "completed"
        evaluation.evaluated_at = datetime.now(timezone.utc)

        question.status = "evaluated"

        db.commit()
        db.refresh(evaluation)

        return evaluation

    except Exception:
        db.rollback()
        logger.exception(
            "Evaluation failed for answer %s",
            answer_id,
        )

        evaluation = db.execute(
            select(InterviewEvaluation).where(
                InterviewEvaluation.answer_id == answer.id
            )
        ).scalar_one()

        evaluation.status = "failed"
        evaluation.error_message = (
            "Evaluation couldn’t be completed. Please try again."
        )

        db.commit()
        raise
