from contextlib import asynccontextmanager
from fastapi import FastAPI
from sqlalchemy import update
from app.api.routes.users import router as users_router
from app.api.routes.repositories import router as repositories_router
from app.api.routes.interviews import router as interviews_router
from app.db.session import SessionLocal
from app.models.repository import Repository
from app.models.interview_session import InterviewSession


@asynccontextmanager
async def lifespan(app: FastAPI):
    with SessionLocal() as db:
        db.execute(
            update(Repository)
            .where(Repository.sync_status.in_(("pending", "processing")))
            .values(sync_status="failed", sync_error="Interrupted by a server restart")
        )
        db.execute(
            update(InterviewSession)
            .where(InterviewSession.status == "generating")
            .values(status="generation_failed")
        )
        db.commit()
    yield

app = FastAPI(
    title="SPHINX API",
    description="Backend for Sphinx",
    lifespan=lifespan,
)

app.include_router(users_router)
app.include_router(repositories_router)
app.include_router(interviews_router)

@app.get("/health")
def health_check():
    return { "status":"healthy","message":"Sphinx backend is running"}
