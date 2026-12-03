"""Routers package."""
from .auth import router as auth_router
from .similarity import router as similarity_router
from .plagiarism import router as plagiarism_router
from .grammar import router as grammar_router
from .paraphraser import router as paraphraser_router
from .ai_detector import router as ai_detector_router
from .ai_humanizer import router as ai_humanizer_router
from .file_upload import router as file_upload_router
from .history import router as history_router

__all__ = [
    "auth_router",
    "similarity_router",
    "plagiarism_router",
    "grammar_router",
    "paraphraser_router",
    "ai_detector_router",
    "ai_humanizer_router",
    "file_upload_router",
    "history_router",
]
