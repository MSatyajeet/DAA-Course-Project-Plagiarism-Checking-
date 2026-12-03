"""
TextWise FastAPI Application Entry Point.
Initializes database tables, CORS middleware, global routes, and seed data.
"""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from .config import settings
from .database import engine, Base, SessionLocal
from .models import User
from .auth.security import get_password_hash
from .routers import (
    auth_router,
    similarity_router,
    plagiarism_router,
    grammar_router,
    paraphraser_router,
    ai_detector_router,
    ai_humanizer_router,
    file_upload_router,
    history_router,
)

# Initialize database schema
Base.metadata.create_all(bind=engine)

# Seed demo user for testing if database is fresh
def seed_demo_user():
    db = SessionLocal()
    try:
        demo = db.query(User).filter(User.email == "demo@textwise.ai").first()
        if not demo:
            demo_user = User(
                email="demo@textwise.ai",
                full_name="Alex Morgan",
                hashed_password=get_password_hash("Password123!"),
                is_active=True
            )
            db.add(demo_user)
            db.commit()
    finally:
        db.close()

seed_demo_user()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="All-in-One AI Writing, Plagiarism & Document Similarity Platform (DAA Project)",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(similarity_router, prefix=settings.API_V1_STR)
app.include_router(plagiarism_router, prefix=settings.API_V1_STR)
app.include_router(grammar_router, prefix=settings.API_V1_STR)
app.include_router(paraphraser_router, prefix=settings.API_V1_STR)
app.include_router(ai_detector_router, prefix=settings.API_V1_STR)
app.include_router(ai_humanizer_router, prefix=settings.API_V1_STR)
app.include_router(file_upload_router, prefix=settings.API_V1_STR)
app.include_router(history_router, prefix=settings.API_V1_STR)


@app.get("/api/health")
def health_check():
    """Health check endpoint to verify backend operational status."""
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "database": "connected",
        "algorithms": "active"
    }


if __name__ == "__main__":
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=True)
