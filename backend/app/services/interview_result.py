from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.interview_session import InterviewSession
from app.models.interview_question import InterviewQuestion
from app.models.interview_answer import InterviewAnswer
from app.models.interview_evaluation import InterviewEvaluation

from app.schemas.interview_result import (
    InterviewHistoryResponse,
    InterviewQuestionResult,
    InterviewResultResponse,
)
from app.schemas.interview_questions import InterviewQuestionResponse
from app.schemas.interview_answer import InterviewAnswerResponse
from app.schemas.interview_evaluation import InterviewEvaluationResponse
from app.schemas.interview_session import InterviewSessionResponse


def get_interview_result(
    db: Session,
    session_id: UUID,
    user_id: UUID,
) -> InterviewResultResponse:

    session = db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_id == user_id,
        )
    ).scalar_one_or_none()

    if session is None:
        raise ValueError("Interview session not found")

    questions = db.execute(
        select(InterviewQuestion)
        .where(InterviewQuestion.session_id == session_id)
        .order_by(InterviewQuestion.position)
    ).scalars().all()

    question_results = []

    for question in questions:
        answer = db.execute(
            select(InterviewAnswer).where(
                InterviewAnswer.question_id == question.id
            )
        ).scalar_one_or_none()

        evaluation = None

        if answer is not None:
            evaluation = db.execute(
                select(InterviewEvaluation).where(
                    InterviewEvaluation.answer_id == answer.id
                )
            ).scalar_one_or_none()

        question_results.append(
            InterviewQuestionResult(
                question=InterviewQuestionResponse.model_validate(question),
                answer=(
                    InterviewAnswerResponse.model_validate(answer)
                    if answer is not None
                    else None
                ),
                evaluation=(
                    InterviewEvaluationResponse.model_validate(evaluation)
                    if evaluation is not None
                    else None
                ),
            )
        )

    return InterviewResultResponse(
        session=InterviewSessionResponse.model_validate(session),
        questions=question_results,
    )

def get_interview_history(
    db: Session,
    user_id: UUID,
) -> InterviewHistoryResponse:

    sessions = db.execute(
        select(InterviewSession)
        .where(InterviewSession.user_id == user_id)
        .order_by(InterviewSession.started_at.desc())
    ).scalars().all()

    return InterviewHistoryResponse(
        sessions=[
            InterviewSessionResponse.model_validate(session)
            for session in sessions
        ]
    )