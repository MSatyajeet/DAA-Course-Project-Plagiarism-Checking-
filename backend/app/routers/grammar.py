"""Grammar Checker API Router."""

from fastapi import APIRouter, HTTPException
from ..schemas import GrammarCheckRequest, GrammarCheckResponse
from ..services.file_service import validate_word_limit
from ..services.grammar_service import analyze_grammar

router = APIRouter(prefix="/tools", tags=["Grammar Check"])


@router.post("/grammar-check", response_model=GrammarCheckResponse)
def check_grammar(req: GrammarCheckRequest):
    """
    Analyzes submitted text for grammatical, orthographic, punctuation, and style issues.
    Enforces 1,000 words limit.
    """
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    validate_word_limit(req.text, max_words=1000)

    result = analyze_grammar(
        req.text,
        tone=req.tone or "general",
        use_ai_enhancement=req.use_ai_enhancement,
    )
    return result
