"""AI Humanizer API Router."""

import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth.dependencies import get_optional_user
from ..database import get_db
from ..models import ComparisonRecord, User
from ..schemas import AIHumanizerRequest, AIHumanizerResponse
from ..services.ai_service import VALID_HUMANIZER_INTENSITIES, VALID_HUMANIZER_STYLES, humanize_text
from ..services.file_service import validate_word_limit

router = APIRouter(prefix="/tools", tags=["AI Humanizer"])


@router.post("/ai-humanizer", response_model=AIHumanizerResponse)
def humanize(
    req: AIHumanizerRequest,
    db: Session = Depends(get_db),
    optional_user: Optional[User] = Depends(get_optional_user),
):
    """
    Polishes and humanizes robotic or formulaic prose across 4 styles.
    Enforces 1,000 words limit, validates style, and validates output quality.
    """
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    if req.style not in VALID_HUMANIZER_STYLES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported humanizer style '{req.style}'. Valid styles: {', '.join(VALID_HUMANIZER_STYLES)}.",
        )

    if req.intensity not in VALID_HUMANIZER_INTENSITIES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported intensity '{req.intensity}'. Valid levels: {', '.join(VALID_HUMANIZER_INTENSITIES)}.",
        )

    validate_word_limit(req.text, max_words=1000)

    result = humanize_text(
        req.text,
        style=req.style,
        intensity=req.intensity,
        regenerate=req.regenerate,
        variation_seed=req.variation_seed,
    )

    record_id = None
    if optional_user and req.save_to_history and result.get("status") == "success":
        record = ComparisonRecord(
            user_id=optional_user.id,
            tool_type="ai-humanizer",
            title=f"AI Humanizer ({req.style})",
            doc1_excerpt=req.text[:250].strip() + ("..." if len(req.text) > 250 else ""),
            doc2_excerpt=result["humanized_text"][:250].strip() + ("..." if len(result["humanized_text"]) > 250 else ""),
            similarity_score=result.get("quality_metrics", {}).get("semantic_preservation_pct"),
            algorithm_metrics_json=json.dumps({
                "style": req.style,
                "intensity": req.intensity,
                "provider_used": result.get("provider_used"),
                "token_change_pct": result.get("validation_details", {}).get("token_change_pct"),
                "semantic_preservation_pct": result.get("quality_metrics", {}).get("semantic_preservation_pct"),
            }),
            save_content=False,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        record_id = record.id

    result["record_id"] = record_id
    return result
