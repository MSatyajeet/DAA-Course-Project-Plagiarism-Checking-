"""
Unified Document Similarity Engine (DAA Core).
Orchestrates Character LCS, Levenshtein Edit Distance, Word-Token LCS,
and Jaccard Similarity with nanosecond-resolution time.perf_counter() benchmarking.
"""

import time
import re
from typing import Dict, Any, List

from .lcs import compute_lcs_char, compute_lcs_tokens, extract_dp_visualization
from .levenshtein import compute_levenshtein, extract_levenshtein_visualization
from .jaccard import compute_jaccard_tokens, compute_ngram_jaccard
from .diff_reconstruction import reconstruct_word_diff, tokenize_words


def normalize_text(
    text: str,
    case_sensitive: bool = False,
    normalize_whitespace: bool = True,
    ignore_punctuation: bool = False
) -> str:
    """Applies user-selected normalization rules to text."""
    res = text
    if not case_sensitive:
        res = res.lower()
    if ignore_punctuation:
        res = re.sub(r"[^\w\s]", "", res)
    if normalize_whitespace:
        res = " ".join(res.split())
    return res


def compute_comprehensive_similarity(
    doc1: str,
    doc2: str,
    case_sensitive: bool = False,
    normalize_whitespace: bool = True,
    ignore_punctuation: bool = False,
    include_dp_table: bool = True,
    dp_table_limit: int = 25
) -> Dict[str, Any]:
    """
    Computes all DAA metrics, execution runtimes, formulas, and visual alignments.
    
    Formulas:
        LCS Similarity = 2 * LCS_Length / (Length_A + Length_B) * 100
        Edit Similarity = (1 - Edit_Distance / max(Length_A, Length_B)) * 100
        Jaccard Similarity = |A ∩ B| / |A ∪ B| * 100
    """
    start_total_time = time.perf_counter()
    
    # Validation
    trimmed1 = doc1.strip()
    trimmed2 = doc2.strip()
    
    if not trimmed1 or not trimmed2:
        return {
            "error": "Both documents must contain non-whitespace text.",
            "status": "invalid_input"
        }
        
    # Normalized versions for algorithm comparison
    norm1 = normalize_text(doc1, case_sensitive, normalize_whitespace, ignore_punctuation)
    norm2 = normalize_text(doc2, case_sensitive, normalize_whitespace, ignore_punctuation)
    
    len1, len2 = len(norm1), len(norm2)
    max_len = max(len1, len2)
    
    # 1. Character-level LCS
    t0 = time.perf_counter()
    lcs_char_len, lcs_char_str, lcs_matches, _ = compute_lcs_char(norm1, norm2)
    t_lcs_char = (time.perf_counter() - t0) * 1000.0  # in ms
    
    lcs_sim = (2.0 * lcs_char_len / (len1 + len2) * 100.0) if (len1 + len2) > 0 else 100.0
    lcs_sim = round(max(0.0, min(100.0, lcs_sim)), 2)
    
    # 2. Levenshtein Edit Distance
    t0 = time.perf_counter()
    lev_dist, lev_ops, _ = compute_levenshtein(norm1, norm2)
    t_lev = (time.perf_counter() - t0) * 1000.0  # in ms
    
    edit_sim = ((1.0 - (lev_dist / max_len)) * 100.0) if max_len > 0 else 100.0
    edit_sim = round(max(0.0, min(100.0, edit_sim)), 2)
    
    # Operation counts
    op_counts = {
        "matches": sum(1 for op in lev_ops if op["type"] == "match"),
        "substitutions": sum(1 for op in lev_ops if op["type"] == "substitute"),
        "deletions": sum(1 for op in lev_ops if op["type"] == "delete"),
        "insertions": sum(1 for op in lev_ops if op["type"] == "insert")
    }
    
    # 3. Token-level LCS
    tokens1 = norm1.split()
    tokens2 = norm2.split()
    n_tokens1, n_tokens2 = len(tokens1), len(tokens2)
    
    t0 = time.perf_counter()
    lcs_tok_len, lcs_tok_list, _, _ = compute_lcs_tokens(tokens1, tokens2)
    t_tok_lcs = (time.perf_counter() - t0) * 1000.0
    
    tok_lcs_sim = (2.0 * lcs_tok_len / (n_tokens1 + n_tokens2) * 100.0) if (n_tokens1 + n_tokens2) > 0 else 100.0
    tok_lcs_sim = round(max(0.0, min(100.0, tok_lcs_sim)), 2)
    
    # 4. Jaccard Similarity
    t0 = time.perf_counter()
    jaccard_sim, j_inter, j_union, common_words, _ = compute_jaccard_tokens(tokens1, tokens2)
    ngram_sim, _, _ = compute_ngram_jaccard(norm1, norm2, n=3)
    t_jaccard = (time.perf_counter() - t0) * 1000.0
    
    # 5. Diff & Matching Segments Reconstruction
    diff_data = reconstruct_word_diff(doc1, doc2)
    
    # Total execution time
    total_time_ms = round((time.perf_counter() - start_total_time) * 1000.0, 3)
    
    # DP Visualizations if requested and lengths manageable
    dp_lcs_viz = None
    dp_lev_viz = None
    if include_dp_table:
        dp_lcs_viz = extract_dp_visualization(norm1, norm2, max_cells=dp_table_limit)
        dp_lev_viz = extract_levenshtein_visualization(norm1, norm2, max_cells=dp_table_limit)
        
    # Weighted composite score for high-level summary
    composite_similarity = round(
        (0.35 * lcs_sim) + (0.35 * edit_sim) + (0.15 * tok_lcs_sim) + (0.15 * jaccard_sim),
        2
    )
    
    return {
        "status": "success",
        "scores": {
            "composite_similarity": composite_similarity,
            "lcs_similarity": lcs_sim,
            "edit_similarity": edit_sim,
            "token_lcs_similarity": tok_lcs_sim,
            "jaccard_similarity": jaccard_sim,
            "ngram_jaccard_similarity": ngram_sim
        },
        "raw_metrics": {
            "lcs_char_length": lcs_char_len,
            "levenshtein_distance": lev_dist,
            "token_lcs_length": lcs_tok_len,
            "jaccard_intersection_count": j_inter,
            "jaccard_union_count": j_union,
            "doc1_char_length": len1,
            "doc2_char_length": len2,
            "doc1_word_count": n_tokens1,
            "doc2_word_count": n_tokens2,
            "operations_breakdown": op_counts
        },
        "benchmarks": {
            "total_execution_ms": total_time_ms,
            "lcs_char_ms": round(t_lcs_char, 3),
            "levenshtein_ms": round(t_lev, 3),
            "token_lcs_ms": round(t_tok_lcs, 3),
            "jaccard_ms": round(t_jaccard, 3),
            "matrix_cells_computed": (len1 + 1) * (len2 + 1)
        },
        "complexity": {
            "time_complexity": "O(m * n)",
            "space_complexity": "O(m * n)",
            "explanation": f"Computed a full Dynamic Programming matrix of ({len1 + 1} × {len2 + 1}) = {(len1 + 1) * (len2 + 1):,} cells."
        },
        "reconstructed_lcs_excerpt": lcs_char_str[:200] + ("..." if len(lcs_char_str) > 200 else ""),
        "common_words_sample": common_words[:25],
        "diff_visualization": diff_data,
        "dp_lcs_visualization": dp_lcs_viz,
        "dp_lev_visualization": dp_lev_viz,
        "normalization_applied": {
            "case_sensitive": case_sensitive,
            "normalize_whitespace": normalize_whitespace,
            "ignore_punctuation": ignore_punctuation
        }
    }
