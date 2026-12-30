from fastapi import FastAPI
from app.core.config import settings
from app.api.v1.ai_coach import router as ai_coach_router
from app.api.v1.auth import router as auth_router
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(
    title=settings.APP_NAME,
    description="Agentic AI-powered Fitness Management Platform",
    version="1.0.0",
    debug=settings.DEBUG
)
app.include_router(
    auth_router,
    prefix=settings.API_V1_PREFIX
)
app.include_router(
    ai_coach_router,
    prefix=settings.API_V1_PREFIX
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



app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)