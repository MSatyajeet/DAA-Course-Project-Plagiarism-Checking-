"""Integration tests for all 6 Writing and Similarity tools and word limits."""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_similarity_check_endpoint():
    res = client.post("/api/tools/similarity-check", json={
        "doc1": "The dynamic programming paradigm solves subproblems.",
        "doc2": "Dynamic programming paradigms solve subproblems recursively.",
        "case_sensitive": False,
        "include_dp_table": True
    })
    assert res.status_code == 200
    data = res.json()
    assert "scores" in data
    assert data["scores"]["lcs_similarity"] > 50.0
    assert "benchmarks" in data
    assert data["benchmarks"]["total_execution_ms"] >= 0.0
    assert data["dp_lcs_visualization"] is not None


def test_word_limit_rejection():
    # 1001 words
    oversized_text = "word " * 1001
    res = client.post("/api/tools/similarity-check", json={
        "doc1": oversized_text,
        "doc2": "valid text"
    })
    assert res.status_code == 400
    assert "Word limit exceeded" in res.json()["detail"]


def test_plagiarism_check_endpoint():
    res = client.post("/api/tools/plagiarism-check", json={
        "source_doc": "Artificial intelligence algorithms are rapidly transforming academic writing.",
        "target_doc": "Artificial intelligence algorithms are rapidly transforming modern writing."
    })
    assert res.status_code == 200
    data = res.json()
    assert data["similarity_percentage"] > 70.0
    assert data["matched_word_count"] > 0
    assert "Notice" in data["disclaimer"]
    assert "exact_matching_percentage" in data
    assert "semantic_similarity_percentage" in data
    assert "tfidf_cosine_percentage" in data
    assert len(data["algorithms_used"]) >= 4


def test_grammar_check_endpoint():
    # Test text containing known grammar and spelling errors
    sample_text = "He are going to recieve a apple in order to win ."
    res = client.post("/api/tools/grammar-check", json={"text": sample_text})
    assert res.status_code == 200
    data = res.json()
    assert data["total_issues"] >= 3
    # Check that issues contain categories
    categories = [iss["category"] for iss in data["issues"]]
    assert "spelling" in categories or "grammar" in categories
    assert data["corrected_text"] != sample_text
    assert "execution_time_ms" in data


def test_grammar_empty_and_oversized():
    res_empty = client.post("/api/tools/grammar-check", json={"text": "   "})
    assert res_empty.status_code == 400
    res_over = client.post("/api/tools/grammar-check", json={"text": "word " * 1001})
    assert res_over.status_code == 400


def test_paraphraser_removed_endpoint():
    res = client.post("/api/tools/paraphraser", json={
        "text": "The team will commence the project subsequently.",
        "mode": "Fluency"
    })
    assert res.status_code == 404


def test_ai_detector_endpoint():
    sample = (
        "Furthermore, artificial intelligence exhibits high structural consistency. "
        "In addition, algorithmic outputs maintain uniform predictability. "
        "Consequently, synthetic sentences maintain identical syntactic distributions."
    )
    res = client.post("/api/tools/ai-detector", json={"text": sample})
    assert res.status_code == 200
    data = res.json()
    assert "overall_ai_probability" in data
    assert "burstiness_score" in data
    assert "lexical_diversity_score" in data
    assert "predictability_indicators" in data
    assert "Notice" in data["disclaimer"]
    assert len(data["sentences"]) >= 2


def test_ai_humanizer_endpoint():
    sample = (
        "Artificial intelligence has become an essential part of modern business operations. "
        "Organizations adopt automated systems to streamline workflows and reduce operational costs."
    )
    res = client.post("/api/tools/ai-humanizer", json={"text": sample, "style": "Natural", "intensity": "Balanced"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert "humanized_text" in data and len(data["humanized_text"]) > 10
    assert data["humanized_text"].strip().lower() != sample.strip().lower()
    assert "alternatives" in data and len(data["alternatives"]) >= 2
    assert "disclaimer" in data
    assert "quality_metrics" in data
    assert len(data["changes_made"]) >= 1

    # Regenerate variation check
    res2 = client.post("/api/tools/ai-humanizer", json={
        "text": sample, "style": "Natural", "intensity": "Deep", "regenerate": True, "variation_seed": 1
    })
    assert res2.status_code == 200
    assert res2.json()["humanized_text"] != data["humanized_text"]


def test_ai_humanizer_empty_rejected():
    res = client.post("/api/tools/ai-humanizer", json={"text": "", "style": "Clear"})
    assert res.status_code == 400


def test_algorithm_benchmark_endpoint():
    res = client.get("/api/tools/algorithm-benchmark?sizes=10,25,50")
    assert res.status_code == 200
    data = res.json()
    assert data["complexity"] == "O(m * n)"
    assert len(data["benchmarks"]) == 3
