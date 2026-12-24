import logging
from fastapi import BackgroundTasks
from sqlalchemy import func
from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_identity, get_current_user
from app.db.session import get_db
from app.models.interview_question import InterviewQuestion
from app.models.interview_session import InterviewSession
from app.models.repository import Repository
from app.models.user import User
from app.schemas.interview import GenerateQuestionsRequest, InterviewQuestions
from app.schemas.interview_answer import InterviewAnswerCreate, InterviewAnswerResponse
from app.schemas.interview_evaluation import InterviewEvaluationResponse
from app.schemas.interview_questions import InterviewQuestionResponse
from app.schemas.interview_result import InterviewHistoryResponse, InterviewResultResponse
from app.schemas.interview_session import InterviewSessionCreate, InterviewSessionResponse
from app.services.interview_answer import submit_interview_answer
from app.services.interview_evaluation import evaluate_and_save_answer
from app.services.interview_question import generate_and_save_followup_question, generate_session_questions
from app.db.session import SessionLocal
from app.services.interview_result import get_interview_history, get_interview_result
from app.services.interview_session import complete_interview_session, create_interview_session
from app.services.interviewer import generate_interview_question

router = APIRouter(
    prefix = "/interviews",
    tags = ["Interviews"]
)
logger = logging.getLogger(__name__)


def run_session_question_generation(session_id: UUID) -> None:
    import asyncio

    async def generate() -> None:
        db = SessionLocal()
        try:
            session = db.execute(
                select(InterviewSession).where(InterviewSession.id == session_id)
            ).scalar_one_or_none()
            if session is None or session.status != "generating":
                return
            await generate_session_questions(db=db, session=session)
            session = db.execute(
                select(InterviewSession).where(InterviewSession.id == session_id)
            ).scalar_one()
            session.status = "active"
            db.commit()
        except (KeyboardInterrupt, SystemExit):
            raise
        except BaseException:
            db.rollback()
            logger.exception("Question generation failed for session %s", session_id)
            session = db.execute(
                select(InterviewSession).where(InterviewSession.id == session_id)
            ).scalar_one_or_none()
            if session is not None:
                session.status = "generation_failed"
                db.commit()
        finally:
            db.close()

    asyncio.run(generate())

@router.post("/generate-question",response_model = InterviewQuestions)
async def generate_questions(
        request : GenerateQuestionsRequest,
        user_id : Annotated[str,Depends(get_current_identity)],
        db : Annotated[Session,Depends(get_db) ],
    ):
        user = db.execute(select(User).where(User.auth_subject == user_id)).scalar_one_or_none()

        if user is None:
            raise HTTPException(
                status_code = 401,
                detail = "User not found"
            )

        repository = db.execute(select(Repository).where(
            Repository.id == request.repository_id,
            Repository.user_id == user.id
        )).scalar_one_or_none()

        if repository is None:
            raise HTTPException(
                status_code = 404,
                detail = "Repository not found"
            )

        try:

            question = await generate_interview_question(
                difficulty=request.difficulty,
                category = request.category,
                db = db,
                repository_id = repository.id
            )
        except Exception as error:
            logger.exception("Interview question generation failed")
            raise HTTPException(
                status_code = 502,
                detail = "Failed to generate interview question"
            ) from error

        return question

@router.post("/sessions",response_model = InterviewSessionResponse,status_code = 201)
def create_session(
    request:InterviewSessionCreate,
    db:Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ):
    try:
        return create_interview_session(
            db = db,
            user_id = current_user.id,
            request = request
        )
    except ValueError as exc:
        message = str(exc)
        status_code = 409 if "index" in message.lower() or "no indexed code" in message.lower() else 404
        raise HTTPException(status_code=status_code, detail=message)

@router.post("/sessions/{session_id}/questions", status_code=202)
async def create_session_questions(
    session_id:UUID,
    background_tasks: BackgroundTasks,
    db:Annotated[Session,Depends(get_db)],
    current_user: User = Depends(get_current_user)
 ):
    session = db.execute(select(InterviewSession).where(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id
    ).with_for_update()).scalar_one_or_none()

    if session is None:
        raise HTTPException(
            status_code = 404,
            detail = "Interview Session not found"
        )

    if session.status == "generating":
        return {"status": "generating"}

    if session.status == "completed":
        raise HTTPException(status_code=409, detail="Interview session is already complete")

    question_total = db.execute(
        select(func.count()).select_from(InterviewQuestion).where(
            InterviewQuestion.session_id == session_id,
            InterviewQuestion.parent_question_id.is_(None),
        )
    ).scalar_one()
    if session.status == "active" and question_total >= session.question_count:
        return {"status": "ready"}

    session.status = "generating"
    db.commit()
    background_tasks.add_task(run_session_question_generation, session_id)
    return {"status": "generating"}


@router.get("/sessions/{session_id}/questions")
def get_session_questions_status(
    session_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: User = Depends(get_current_user),
):
    session = db.execute(
        select(InterviewSession).where(
            InterviewSession.id == session_id,
            InterviewSession.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Interview session not found")

    question_total = db.execute(
        select(func.count()).select_from(InterviewQuestion).where(
            InterviewQuestion.session_id == session_id,
            InterviewQuestion.parent_question_id.is_(None),
        )
    ).scalar_one()
    if session.status == "completed" or (
        session.status == "active" and question_total >= session.question_count
    ):
        state = "ready"
    elif session.status == "generating":
        state = "generating"
    else:
        state = "failed"
    return {
        "status": state,
        "question_count": question_total,
    }

@router.post("/questions/{question_id}/answers",response_model = InterviewAnswerResponse,status_code = 201)

def submit_answer(
    question_id:UUID,
    request:InterviewAnswerCreate,
    db:Annotated[Session,Depends(get_db)],
    current_user:User = Depends(get_current_user)
    ):
    try:
        return submit_interview_answer(
            db = db,
            user_id = current_user.id,
            question_id = question_id,
            request = request
        )
    except ValueError as exc:
        message = str(exc)
        status_code = 404 if "not found" in message.lower() else 400
        raise HTTPException(status_code = status_code , detail = message)

@router.post(
    "/answers/{answer_id}/evaluate",
    response_model = InterviewEvaluationResponse,
)

async def evaluate_interview_answer(
    answer_id:UUID,
    db:Annotated[Session,Depends(get_db)],
    current_user: User = Depends(get_current_user)
    ):
    try:
        return await evaluate_and_save_answer(
            db = db,
            answer_id = answer_id,
            user_id = current_user.id
        )
    except ValueError as exc:
        message = str(exc)
        if "not found or access denied" in message.lower() or message == "Interview question not found":
            raise HTTPException(status_code = 404,detail = message)
        raise HTTPException(
            status_code = 502,
            detail = "Failed to evaluate interview answer"
        ) from exc
    except Exception as exc:
        logger.exception("Answer evaluation failed for %s", answer_id)
        raise HTTPException(
            status_code = 502,
            detail = "Failed to evaluate interview answer"
        ) from exc

@router.post(
    "/questions/{question_id}/follow-up",
    response_model=InterviewQuestionResponse,
    status_code=201,
)
async def create_followup_question(
    question_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: User = Depends(get_current_user),
    ):
    parent_question = db.execute(
        select(InterviewQuestion)
        .join(InterviewSession, InterviewQuestion.session_id == InterviewSession.id)
        .where(
            InterviewQuestion.id == question_id,
            InterviewSession.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if parent_question is None:
        raise HTTPException(status_code=404, detail="Question not found")

    try:
        return await generate_and_save_followup_question(
            db=db,
            parent_question_id=question_id,
        )
    except ValueError as exc:
        message = str(exc)
        if message in {
            "Original question not found",
            "Follow-ups cannot have another follow-up",
            "Follow-up already exists",
            "Candidate answer not found",
            "Completed evaluation not found",
            "Evaluation feedback is missing",
            "Interview session is not active",
        }:
            raise HTTPException(status_code=409, detail=message)
        raise HTTPException(
            status_code=502,
            detail="Failed to generate follow-up question",
        ) from exc
    except Exception as exc:
        logger.exception("Follow-up question generation failed for %s", question_id)
        raise HTTPException(
            status_code=502,
            detail="Failed to generate follow-up question",
        ) from exc

@router.post(
    "/sessions/{session_id}/complete",
    response_model=InterviewSessionResponse,
)
def complete_session(
    session_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: User = Depends(get_current_user),
    ):
    try:
        return complete_interview_session(
            db=db,
            session_id=session_id,
            user_id=current_user.id,
        )
    except ValueError as exc:
        message = str(exc)
        status_code = 404 if "not found" in message.lower() else 409
        raise HTTPException(status_code=status_code, detail=message)

@router.get(
    "/sessions/{session_id}/results",
    response_model=InterviewResultResponse,
)
def get_session_results(
    session_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: User = Depends(get_current_user),
    ):
    try:
        return get_interview_result(
            db=db,
            session_id=session_id,
            user_id=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

@router.get(
    "/history",
    response_model=InterviewHistoryResponse,
)
def get_user_interview_history(
    db: Annotated[Session, Depends(get_db)],
    current_user: User = Depends(get_current_user),
):
    return get_interview_history(
        db=db,
        user_id=current_user.id,
    )
