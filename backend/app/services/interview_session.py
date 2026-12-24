from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.interview_answer import InterviewAnswer
from app.models.interview_evaluation import InterviewEvaluation
from app.models.interview_question import InterviewQuestion
from app.models.repository import Repository
from app.models.interview_session import InterviewSession
from app.schemas.interview_session import InterviewSessionCreate

def create_interview_session(
    db:Session,
    user_id:UUID,
    request : InterviewSessionCreate,
) -> InterviewSession:

    repository = db.query(Repository).filter(Repository.id ==request.repository_id , Repository.user_id == user_id).first()

    if not repository:
        raise ValueError("Repository not found or access denied")

    session = InterviewSession(
        user_id = user_id,
        repository_id = request.repository_id,
        difficulty = request.difficulty,
        question_count = request.question_count
    )

    try:
        db.add(session)
        db.commit()
        db.refresh(session)

        return session
    except Exception:
        db.rollback()
        raise
def complete_interview_session(
    db: Session,
    session_id: UUID,
    user_id: UUID,
) -> InterviewSession:

    session = db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_id == user_id,
        )
    ).scalar_one_or_none()

    if session is None:
        raise ValueError("Interview session not found")

    if session.status != "active":
        raise ValueError("Interview session is not active")

    questions = db.execute(
        select(InterviewQuestion).where(
            InterviewQuestion.session_id == session_id
        )
    ).scalars().all()

    if not questions:
        raise ValueError("Interview session has no questions")

    scores = []

    for question in questions:
        if question.status != "evaluated":
            raise ValueError("All questions must be evaluated before completion")

        answer = db.execute(
            select(InterviewAnswer).where(
                InterviewAnswer.question_id == question.id
            )
        ).scalar_one_or_none()

        if answer is None:
            raise ValueError("Question answer not found")

        evaluation = db.execute(
            select(InterviewEvaluation).where(
                InterviewEvaluation.answer_id == answer.id,
                InterviewEvaluation.status == "completed",
            )
        ).scalar_one_or_none()

        if evaluation is None or evaluation.score is None:
            raise ValueError("Completed evaluation score not found")

        scores.append(evaluation.score)

    session.overall_score = round(sum(scores) / len(scores))
    session.status = "completed"
    session.completed_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(session)
        return session
    except Exception:
        db.rollback()
        raise