from fastapi import FastAPI
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    description="Agentic AI-powered Fitness Management Platform",
    version="1.0.0",
    debug=settings.DEBUG
)


@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}!",
        "environment": settings.APP_ENV,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME
    }