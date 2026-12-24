import random
from uuid import UUID

from sqlalchemy import select , func
from sqlalchemy.orm import Session
from typing import cast

from app.models.interview_answer import InterviewAnswer
from app.models.interview_evaluation import InterviewEvaluation
from app.models.interview_question import InterviewQuestion
from app.models.interview_session import InterviewSession
from app.schemas.interview import Difficulty, QuestionCategory
from app.services.interviewer import generate_followup_question, generate_interview_question
from sqlalchemy.dialects.postgresql import insert as pg_insert

def select_question_categories(count:int)->list[QuestionCategory]:
    categories: list[QuestionCategory] = [
        "project_specific",
        "technical_fundamentals",
        "code_reasoning",
        "debugging",
        "internship_readiness",
    ]

    selected:list[QuestionCategory] = []

    while len(selected) < count:
        available = categories.copy()
        random.shuffle(available)

        selected.extend(available)
    return selected[:count]

async def generate_and_save_question(
    db: Session,
    session_id: UUID,
    repository_id: UUID,
    difficulty: Difficulty,
    category: QuestionCategory,
    position: int,
) -> InterviewQuestion:

    generated_question = await generate_interview_question(
        db=db,
        difficulty=difficulty,
        category=category,
        repository_id=repository_id,
    )

    try:
        statement = (
            pg_insert(InterviewQuestion)
            .values(
                session_id=session_id,
                question=generated_question.question,
                difficulty=generated_question.difficulty,
                category=generated_question.category,
                related_files=generated_question.related_files,
                position=position,
                rubric=[
                    item.model_dump()
                    for item in generated_question.rubric
                ],
                code_evidence=generated_question.code_evidence,
            )
            .on_conflict_do_nothing(
                constraint="uq_session_question_position"
            )
            .returning(InterviewQuestion.id)
        )

        _ = db.execute(statement)

        db.commit()

        question = db.execute(
            select(InterviewQuestion).where(
                InterviewQuestion.session_id == session_id,
                InterviewQuestion.position == position,
            )
        ).scalar_one()

        return question

    except Exception:
        db.rollback()
        raise


async def generate_session_questions(
    db: Session,
    session: InterviewSession,
) -> list[InterviewQuestion]:

    existing_questions = db.execute(
        select(InterviewQuestion)
        .where(InterviewQuestion.session_id == session.id)
        .order_by(InterviewQuestion.position)
    ).scalars().all()


    existing_positions = {
        question.position for question in existing_questions
    }

    missing_positions = [
        position
        for position in range(1, session.question_count + 1)
        if position not in existing_positions
    ]

    if not missing_positions:
        return list(existing_questions)

    selected_categories = select_question_categories(session.question_count)

    generated_questions = list(existing_questions)

    for position in missing_positions:
        category = selected_categories[position - 1]

        question = await generate_and_save_question(
            db=db,
            session_id=session.id,
            repository_id=session.repository_id,
            difficulty=cast(Difficulty, session.difficulty),
            category=category,
            position=position,
        )

        generated_questions.append(question)

    return sorted(
        generated_questions,
        key=lambda question: question.position,
    )

async def generate_and_save_followup_question(
    db: Session,
    parent_question_id: UUID,
) -> InterviewQuestion:

    parent_question = db.get(InterviewQuestion, parent_question_id)

    if parent_question is None:
        raise ValueError("Original question not found")

    if parent_question.parent_question_id is not None:
        raise ValueError("Follow-ups cannot have another follow-up")

    existing_followup = db.execute(
        select(InterviewQuestion.id).where(
            InterviewQuestion.parent_question_id == parent_question_id
        )
    ).scalar_one_or_none()

    if existing_followup is not None:
        raise ValueError("Follow-up already exists")

    answer = db.execute(
        select(InterviewAnswer).where(
            InterviewAnswer.question_id == parent_question_id
        )
    ).scalar_one_or_none()

    if answer is None:
        raise ValueError("Candidate answer not found")

    evaluation = db.execute(
        select(InterviewEvaluation).where(
            InterviewEvaluation.answer_id == answer.id,
            InterviewEvaluation.status == "completed",
        )
    ).scalar_one_or_none()

    if evaluation is None:
        raise ValueError("Completed evaluation not found")

    if evaluation.feedback is None:
        raise ValueError("Evaluation feedback is missing")

    session = db.get(InterviewSession, parent_question.session_id)

    if session is None or session.status != "active":
        raise ValueError("Interview session is not active")

    generated_question = await generate_followup_question(
        original_question=parent_question.question,
        candidate_answer=answer.content,
        evaluation_feedback=evaluation.feedback,
        difficulty=cast(Difficulty, parent_question.difficulty),
        category=cast(QuestionCategory, parent_question.category),
        db=db,
        repository_id=session.repository_id,
    )

    next_position = db.execute(
        select(func.coalesce(func.max(InterviewQuestion.position), 0))
        .where(InterviewQuestion.session_id == parent_question.session_id)
        ).scalar_one() + 1

    db_question = InterviewQuestion(
        session_id=parent_question.session_id,
        parent_question_id=parent_question.id,
        question=generated_question.question,
        difficulty=generated_question.difficulty,
        category=generated_question.category,
        related_files=generated_question.related_files,
        position=next_position,
        rubric=[item.model_dump() for item in generated_question.rubric],
        code_evidence=generated_question.code_evidence,
    )

    try:
        db.add(db_question)
        db.commit()
        db.refresh(db_question)
        return db_question
    except Exception:
        db.rollback()
        raise