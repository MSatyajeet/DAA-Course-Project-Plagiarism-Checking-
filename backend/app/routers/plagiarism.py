"""
Document-to-Document Plagiarism Comparison Router.
Delegates to the Hybrid DAA + TF-IDF + Semantic Plagiarism Engine.
"""

import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ComparisonRecord, User
from ..schemas import PlagiarismRequest, PlagiarismResponse
from ..auth.dependencies import get_optional_user
from ..services.file_service import validate_word_limit
from ..services.plagiarism_service import analyze_plagiarism

router = APIRouter(prefix="/tools", tags=["Plagiarism Comparison"])


@router.post("/plagiarism-check", response_model=PlagiarismResponse)
def run_plagiarism_comparison(
    req: PlagiarismRequest,
    db: Session = Depends(get_db),
    optional_user: Optional[User] = Depends(get_optional_user)
):
    """
    Compares two documents for exact, partial, paraphrased/semantic, and structural overlap.
    Clearly designated as Document-to-Document comparison (with optional public lookup).
    """
    if not req.source_doc or not req.source_doc.strip() or not req.target_doc or not req.target_doc.strip():
        raise HTTPException(
            status_code=400,
            detail="Both Source Document and Target Document must contain readable non-whitespace text."
        )

    validate_word_limit(req.source_doc, max_words=1000)
    validate_word_limit(req.target_doc, max_words=1000)

    result = analyze_plagiarism(
        source_doc=req.source_doc,
        target_doc=req.target_doc,
        case_sensitive=req.case_sensitive,
        normalize_whitespace=req.normalize_whitespace,
        check_public_sources=req.check_public_sources,
    )

    record_id = None
    if optional_user and req.save_to_history:
        record = ComparisonRecord(
            user_id=optional_user.id,
            tool_type="plagiarism-check",
            title=f"{req.source_title} vs {req.target_title}",
            doc1_excerpt=req.source_doc[:250].strip() + ("..." if len(req.source_doc) > 250 else ""),
            doc2_excerpt=req.target_doc[:250].strip() + ("..." if len(req.target_doc) > 250 else ""),
            similarity_score=result["similarity_percentage"],
            algorithm_metrics_json=json.dumps({
                "exact_matching_percentage": result["exact_matching_percentage"],
                "partial_matching_percentage": result["partial_matching_percentage"],
                "semantic_similarity_percentage": result["semantic_similarity_percentage"],
                "lcs_percentage": result["lcs_percentage"],
                "edit_similarity_percentage": result["edit_similarity_percentage"],
                "tfidf_cosine_percentage": result["tfidf_cosine_percentage"],
                "matched_words": result["matched_word_count"],
            }),
            save_content=False
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        record_id = record.id

    return PlagiarismResponse(
        record_id=record_id,
        **result,
    )
