from fastapi import FastAPI

app = FastAPI(
    title="VivaMate API",
    description="Backend for VivaMate",
)

@app.get("/health")
def health_check():
    return { "status":"healthy","message":"VivaMate backend is running"}