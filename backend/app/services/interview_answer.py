from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.interview_answer import InterviewAnswer
from app.models.interview_question import InterviewQuestion
from app.models.interview_session import InterviewSession
from app.schemas.interview_answer import InterviewAnswerCreate


def submit_interview_answer(
    db:Session,
    user_id:UUID,
    question_id:UUID,
    request:InterviewAnswerCreate
)->InterviewAnswer:
    question = db.execute(
        select(InterviewQuestion).join(
            InterviewSession,
            InterviewQuestion.session_id == InterviewSession.id
        ).where(InterviewQuestion.id == question_id,
        InterviewSession.user_id == user_id
        )
    ).scalar_one_or_none()

    if question is None:
        raise ValueError("Question not found or access denied")
    if question.status != "pending":
        raise ValueError("This question has already been answered")

    session = db.get(InterviewSession,question.session_id)

    if session is None or session.status != "active":
        raise ValueError("Interview session is not active")

    cleaned_content = request.content.strip()
    if not cleaned_content:
        raise ValueError("Answer content cannot be empty")

    answer = InterviewAnswer(
        question_id = question.id,
        content = cleaned_content
    )

    try:
        db.add(answer)
        question.status = "answered"

        db.commit()
        db.refresh(answer)

        return answer
    except Exception:
        db.rollback()
        raise
