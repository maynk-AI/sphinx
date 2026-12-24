from fastapi import FastAPI
from app.api.routes.users import router as users_router
from app.api.routes.repositories import router as repositories_router
from app.api.routes.interviews import router as interviews_router

app = FastAPI(
    title="SPHINX API",
    description="Backend for Sphinx",
)

app.include_router(users_router)
app.include_router(repositories_router)
app.include_router(interviews_router)

@app.get("/health")
def health_check():
    return { "status":"healthy","message":"Sphinx backend is running"}
