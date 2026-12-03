"""Paraphraser API Router."""

import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth.dependencies import get_optional_user
from ..database import get_db
from ..models import ComparisonRecord, User
from ..schemas import ParaphraseRequest, ParaphraseResponse
from ..services.ai_service import VALID_PARAPHRASE_MODES, paraphrase_text
from ..services.file_service import validate_word_limit

router = APIRouter(prefix="/tools", tags=["Paraphrasing"])


@router.post("/paraphraser", response_model=ParaphraseResponse)
def paraphrase(
    req: ParaphraseRequest,
    db: Session = Depends(get_db),
    optional_user: Optional[User] = Depends(get_optional_user),
):
    """
    Rewrites text according to chosen mode (Standard, Fluency, Formal, Simple, Creative).
    Enforces 1,000 words limit, validates mode, and validates output quality.
    """
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    if req.mode not in VALID_PARAPHRASE_MODES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported paraphrasing mode '{req.mode}'. Valid modes: {', '.join(VALID_PARAPHRASE_MODES)}.",
        )

    validate_word_limit(req.text, max_words=1000)

    result = paraphrase_text(
        req.text,
        mode=req.mode,
        regenerate=req.regenerate,
        variation_seed=req.variation_seed,
    )

    record_id = None
    if optional_user and req.save_to_history and result.get("status") == "success":
        record = ComparisonRecord(
            user_id=optional_user.id,
            tool_type="paraphraser",
            title=f"Paraphraser ({req.mode})",
            doc1_excerpt=req.text[:250].strip() + ("..." if len(req.text) > 250 else ""),
            doc2_excerpt=result["paraphrased_text"][:250].strip() + ("..." if len(result["paraphrased_text"]) > 250 else ""),
            similarity_score=result.get("validation_details", {}).get("semantic_preservation_pct"),
            algorithm_metrics_json=json.dumps({
                "mode": req.mode,
                "provider_used": result.get("provider_used"),
                "token_change_pct": result.get("validation_details", {}).get("token_change_pct"),
                "semantic_preservation_pct": result.get("validation_details", {}).get("semantic_preservation_pct"),
            }),
            save_content=False,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        record_id = record.id

    result["record_id"] = record_id
    return result
