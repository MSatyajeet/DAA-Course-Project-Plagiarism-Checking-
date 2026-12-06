"""
Document Similarity Checker API Router (Core DAA Module).
Computes Character LCS, Levenshtein Edit Distance, Word LCS, Jaccard Similarity,
and generates DP tables and live algorithm benchmarks.
"""

import json
import time
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ComparisonRecord, User
from ..schemas import SimilarityRequest, SimilarityResponse
from ..auth.dependencies import get_optional_user
from ..services.file_service import validate_word_limit
from ..algorithms.similarity import compute_comprehensive_similarity
from ..algorithms.lcs import compute_lcs_char
from ..algorithms.levenshtein import compute_levenshtein

router = APIRouter(prefix="/tools", tags=["Similarity Analysis"])


@router.post("/similarity-check", response_model=SimilarityResponse)
def run_similarity_check(
    req: SimilarityRequest,
    db: Session = Depends(get_db),
    optional_user: Optional[User] = Depends(get_optional_user)
):
    """
    Computes complete DAA similarity analysis between doc1 and doc2.
    Enforces maximum 1,000 words limit on both documents.
    """
    if not req.doc1 or not req.doc1.strip() or not req.doc2 or not req.doc2.strip():
        raise HTTPException(
            status_code=400,
            detail="Both Document A and Document B must contain non-whitespace text."
        )

    # Validate 1,000 words maximum on each document separately
    validate_word_limit(req.doc1, max_words=1000)
    validate_word_limit(req.doc2, max_words=1000)

    # Compute comprehensive similarity
    result = compute_comprehensive_similarity(
        doc1=req.doc1,
        doc2=req.doc2,
        case_sensitive=req.case_sensitive,
        normalize_whitespace=req.normalize_whitespace,
        ignore_punctuation=req.ignore_punctuation,
        include_dp_table=req.include_dp_table,
        dp_table_limit=req.dp_table_limit
    )

    if result.get("status") == "invalid_input":
        raise HTTPException(status_code=400, detail=result.get("error"))

    record_id = None
    # If user is authenticated and opted to save to history
    if optional_user and req.save_to_history:
        record = ComparisonRecord(
            user_id=optional_user.id,
            tool_type="similarity-check",
            title=f"{req.doc1_title} vs {req.doc2_title}",
            doc1_excerpt=req.doc1[:250].strip() + ("..." if len(req.doc1) > 250 else ""),
            doc2_excerpt=req.doc2[:250].strip() + ("..." if len(req.doc2) > 250 else ""),
            similarity_score=result["scores"]["composite_similarity"],
            algorithm_metrics_json=json.dumps(result["scores"]),
            save_content=False  # Do not retain full sensitive text by default
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        record_id = record.id

    result["record_id"] = record_id
    return result


@router.get("/algorithm-benchmark")
def run_algorithm_benchmark(sizes: str = "20,50,100,200,400"):
    """
    Runs live empirical benchmarks on synthetic string pairs of varying lengths
    to demonstrate O(mn) time complexity curve.
    """
    try:
        length_list = [int(x.strip()) for x in sizes.split(",") if x.strip().isdigit()]
    except Exception:
        length_list = [20, 50, 100, 200, 400]

    benchmarks: List[Dict[str, Any]] = []

    # Sample base text
    base_text_a = "The quick brown fox jumps over the lazy dog in the forest while birds sing in the trees and flowers bloom along the river bank. " * 20
    base_text_b = "A quick brown dog leaps over the sleeping hound in the forest while creatures chirped in trees and blossoms flourished by the river bank. " * 20

    for n in length_list:
        sub_a = base_text_a[:n]
        sub_b = base_text_b[:n]

        # LCS
        t0 = time.perf_counter()
        compute_lcs_char(sub_a, sub_b)
        lcs_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        # Levenshtein
        t0 = time.perf_counter()
        compute_levenshtein(sub_a, sub_b)
        lev_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        benchmarks.append({
            "length": n,
            "matrix_cells": (n + 1) * (n + 1),
            "lcs_time_ms": lcs_ms,
            "levenshtein_time_ms": lev_ms,
            "theoretical_ops": (n * n)
        })

    return {
        "status": "success",
        "complexity": "O(m * n)",
        "benchmarks": benchmarks
    }
