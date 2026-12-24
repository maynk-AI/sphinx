import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.interview_answer import InterviewAnswer
from app.models.interview_evaluation import InterviewEvaluation
from app.models.interview_question import InterviewQuestion
from app.models.interview_session import InterviewSession
from app.schemas.interview_evaluation import CriterionResult, InterviewEvaluationGenerated
from app.services.ai_client import generate_completion
from app.services.prompt_builder import build_evaluation_prompt
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def calculate_evaluation_score(criteria_results: list[CriterionResult]) -> int:
    total_weight = sum(item.weight for item in criteria_results)

    if total_weight <= 0 :
        raise ValueError("Total rubric weight must be greater than zero")

    levels = {
        "met":1.0,
        "partial":0.5,
        "missed":0.0
    }

    weighted_score = sum(
        item.weight * levels[item.level]
        for item in criteria_results
    )

    return round((weighted_score/total_weight) * 100)

async def evaluate_answer(
    question:str,
    answer:str,
    rubric:list[dict],
    code_evidence: dict[str,str],
) -> InterviewEvaluationGenerated:

    messages = build_evaluation_prompt(
        question = question,
        answer = answer,
        rubric = rubric,
        code_evidence = code_evidence
    )

    ai_response = await generate_completion(messages)

    evaluation = InterviewEvaluationGenerated.model_validate_json(ai_response)

    if len(evaluation.criteria_results) != len(rubric):
        raise ValueError("AI returned an incorrect number of evaluation criteria")

    expected = {item["criterion"]:item["weight"] for item in rubric}
    actual = {item.criterion:item.weight for item in evaluation.criteria_results}

    if len(actual) != len(evaluation.criteria_results):
        raise ValueError("AI returned duplicate evaluation criteria")

    if expected != actual:
        raise ValueError("AI returned mismatched evaluation criteria or weights")

    for item in evaluation.criteria_results:
        if item.level != "missed" and (
            not item.evidence.strip() or item.evidence not in answer
        ):
            raise ValueError("AI returned evidence not found in the candidate's answer")

    return evaluation

async def evaluate_and_save_answer(
    db:Session,
    answer_id:UUID,
    user_id:UUID,
) -> InterviewEvaluation:

    answer = db.execute(
        select(InterviewAnswer)
        .join(InterviewQuestion,InterviewAnswer.question_id == InterviewQuestion.id)
        .join(InterviewSession,InterviewQuestion.session_id == InterviewSession.id)
        .where(
            InterviewAnswer.id == answer_id,
            InterviewSession.user_id == user_id
        )
    ).scalar_one_or_none()

    if answer is None:
        raise ValueError("Answer not found or access denied")

    question = db.get(InterviewQuestion,answer.question_id)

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
                answer_id = answer.id,
                status = "pending"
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
        logger.exception("Evaluation failed for answer %s", answer_id)

        evaluation = db.execute(
            select(InterviewEvaluation).where(
                InterviewEvaluation.answer_id == answer.id
            )
        ).scalar_one()

        evaluation.status = "failed"
        evaluation.error_message = "Evaluation couldn’t be completed. Please try again."

        db.commit()
        raise
