"""AI Writing Detector API Router."""

from fastapi import APIRouter, HTTPException
from ..schemas import AIDetectorRequest, AIDetectorResponse
from ..services.file_service import validate_word_limit
from ..services.ai_service import analyze_ai_patterns

router = APIRouter(prefix="/tools", tags=["AI Detection"])


@router.post("/ai-detector", response_model=AIDetectorResponse)
def detect_ai(req: AIDetectorRequest):
    """
    Analyzes text structure, burstiness, and predictability patterns.
    Enforces 1,000 words limit.
    """
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    validate_word_limit(req.text, max_words=1000)

    result = analyze_ai_patterns(req.text)
    return result
