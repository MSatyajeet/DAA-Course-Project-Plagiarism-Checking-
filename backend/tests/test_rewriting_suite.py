"""
Comprehensive Test Suite (Tests A through E) for Re-Engineered Paraphraser,
AI Humanizer, External Provider Integration, 7-Point Output Validation,
Regeneration, Failure Handling, History, and Independent AI Detection.
"""

from unittest.mock import MagicMock
import requests
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.config import settings
from backend.app.services import ai_service
from backend.app.services.ai_service import (
    VALID_PARAPHRASE_MODES,
    VALID_HUMANIZER_STYLES,
    paraphrase_text,
    humanize_text,
    validate_rewritten_output,
)

client = TestClient(app)


# ===================== TEST A: PARAPHRASER (ALL 5 MODES) =====================

def test_a_paraphraser_all_five_modes():
    src = (
        "Technology has significantly transformed the modern education system. "
        "Students can now access learning materials from anywhere."
    )
    outputs = {}
    for mode in VALID_PARAPHRASE_MODES:
        res = client.post("/api/tools/paraphraser", json={"text": src, "mode": mode})
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "success"
        assert data["validation_passed"] is True
        assert data["meaning_preserved"] is True
        out = data["paraphrased_text"]
        assert out.strip() != ""
        assert out.strip().lower() != src.strip().lower()
        assert data["validation_details"]["token_change_pct"] >= 14.0
        assert data["validation_details"]["checks"]["grammar_ok"] is True
        outputs[mode] = out

    # Different modes must produce distinct valid rewrites
    assert len(set(outputs.values())) >= 4

    # Facts, numbers, and technical terms preserved
    tech_src = "Python 3.13 achieves 95% accuracy on O(mn) Dynamic Programming in 2026."
    tech_res = paraphrase_text(tech_src, mode="Formal")
    assert tech_res["status"] == "success"
    assert "3.13" in tech_res["paraphrased_text"]
    assert "95%" in tech_res["paraphrased_text"]
    assert "O(mn)" in tech_res["paraphrased_text"]
    assert "2026" in tech_res["paraphrased_text"]


# ===================== TEST B: AI HUMANIZER (ALL 4 STYLES) =====================

def test_b_ai_humanizer_all_four_styles():
    src = (
        "Furthermore, it is important to note that the computational framework facilitates superior results. "
        "In conclusion, algorithmic complexity demonstrates optimal efficiency under typical processing constraints."
    )
    outputs = {}
    for style in VALID_HUMANIZER_STYLES:
        res = client.post("/api/tools/ai-humanizer", json={"text": src, "style": style})
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "success"
        assert data["validation_passed"] is True
        assert data["meaning_preserved"] is True
        out = data["humanized_text"]
        assert out.strip() != ""
        assert out.strip().lower() != src.strip().lower()
        # Verify robotic boilerplate was actually addressed
        assert "it is important to note that" not in out.lower()
        assert "in conclusion," not in out.lower()
        assert data["validation_details"]["checks"]["grammar_ok"] is True
        outputs[style] = out

    # All 4 styles produce distinct outputs
    assert len(set(outputs.values())) == 4


# ===================== TEST C: REPEATED INPUT & REGENERATION =====================

def test_c_regeneration_produces_fresh_validated_alternatives():
    para_src = (
        "Technology has significantly transformed the modern education system. "
        "Students can now access learning materials from anywhere."
    )
    p0 = client.post("/api/tools/paraphraser", json={"text": para_src, "mode": "Standard", "regenerate": False, "variation_seed": 0}).json()
    p1 = client.post("/api/tools/paraphraser", json={"text": para_src, "mode": "Standard", "regenerate": True, "variation_seed": 1}).json()
    p2 = client.post("/api/tools/paraphraser", json={"text": para_src, "mode": "Standard", "regenerate": True, "variation_seed": 2}).json()

    assert p0["paraphrased_text"] != p1["paraphrased_text"]
    assert len({p0["paraphrased_text"], p1["paraphrased_text"], p2["paraphrased_text"]}) >= 2
    assert p1["validation_passed"] is True
    assert p2["validation_passed"] is True

    hum_src = (
        "Furthermore, it is important to note that the computational framework facilitates superior results. "
        "In conclusion, algorithmic complexity demonstrates optimal efficiency under typical processing constraints."
    )
    h0 = client.post("/api/tools/ai-humanizer", json={"text": hum_src, "style": "Conversational", "regenerate": False, "variation_seed": 0}).json()
    h1 = client.post("/api/tools/ai-humanizer", json={"text": hum_src, "style": "Conversational", "regenerate": True, "variation_seed": 1}).json()
    assert h0["humanized_text"] != h1["humanized_text"]
    assert h1["validation_passed"] is True


# ===================== TEST D: FAILURE CASES =====================

def test_d_validation_empty_short_long_and_unsupported_modes():
    # Empty input
    assert client.post("/api/tools/paraphraser", json={"text": "   ", "mode": "Standard"}).status_code == 400
    assert client.post("/api/tools/ai-humanizer", json={"text": "", "style": "Natural"}).status_code == 400

    # Unsupported mode / style
    r_bad_mode = client.post("/api/tools/paraphraser", json={"text": "Valid sentence here.", "mode": "Pirate"})
    assert r_bad_mode.status_code == 400
    assert "Unsupported" in r_bad_mode.json()["detail"]

    r_bad_style = client.post("/api/tools/ai-humanizer", json={"text": "Valid sentence here.", "style": "Robotic"})
    assert r_bad_style.status_code == 400
    assert "Unsupported" in r_bad_style.json()["detail"]

    # Oversized input (>1000 words)
    assert client.post("/api/tools/paraphraser", json={"text": "word " * 1001, "mode": "Standard"}).status_code == 400
    assert client.post("/api/tools/ai-humanizer", json={"text": "word " * 1001, "style": "Natural"}).status_code == 400

    # Very short unrewritable input -> must NOT report unchanged text as success
    r_short = paraphrase_text("Hello.", mode="Standard")
    assert r_short["status"] == "failed"
    assert r_short["validation_passed"] is False
    assert r_short["paraphrased_text"] == ""

    # Long valid input (~250 words) succeeds
    long_valid = ("Technology has significantly transformed the modern education system. Students can now access learning materials from anywhere. " * 12).strip()
    r_long = client.post("/api/tools/paraphraser", json={"text": long_valid, "mode": "Fluency"})
    assert r_long.status_code == 200
    assert r_long.json()["status"] == "success"


def test_d_provider_failures_invalid_key_timeout_malformed_and_identical_retry(monkeypatch):
    src = "Technology has significantly transformed the modern education system."

    # 1. Invalid API key (401)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-invalid-test-key-secret")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    mock_401 = MagicMock(status_code=401, text="Unauthorized")
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **kw: mock_401)

    res_401 = paraphrase_text(src, mode="Standard")
    assert res_401["status"] == "failed"
    assert res_401["validation_passed"] is False
    assert res_401["paraphrased_text"] == ""
    assert "sk-invalid-test-key-secret" not in res_401["status_note"]  # Never leak API key
    assert res_401["can_retry"] is True

    # 2. API timeout
    def _raise_timeout(*a, **kw):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(ai_service.requests, "post", _raise_timeout)
    res_to = humanize_text(src, style="Natural")
    assert res_to["status"] == "failed"
    assert res_to["validation_details"]["error_code"] == "timeout"

    # 3. Malformed AI JSON response
    mock_bad_json = MagicMock(status_code=200)
    mock_bad_json.json.return_value = {"unexpected": "shape"}
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **kw: mock_bad_json)
    res_mal = paraphrase_text(src, mode="Standard")
    assert res_mal["status"] == "failed"
    assert res_mal["validation_details"]["error_code"] == "malformed_response"

    # 4. Identical output returned twice -> retry runs once, then fails honestly (never shows original as rewrite)
    call_counter = {"n": 0}

    def _identical_twice(*a, **kw):
        call_counter["n"] += 1
        m = MagicMock(status_code=200)
        m.json.return_value = {"choices": [{"message": {"content": src}}]}
        return m

    monkeypatch.setattr(ai_service.requests, "post", _identical_twice)
    res_ident = paraphrase_text(src, mode="Standard")
    assert call_counter["n"] == 2  # Initial + 1 retry
    assert res_ident["status"] == "failed"
    assert res_ident["validation_passed"] is False
    assert res_ident["paraphrased_text"] == ""

    # 5. Identical first attempt followed by valid restructured second attempt -> succeeds on retry!
    retry_counter = {"n": 0}

    def _succeed_on_retry(*a, **kw):
        retry_counter["n"] += 1
        m = MagicMock(status_code=200)
        content = src if retry_counter["n"] == 1 else "Today's educational landscape has been substantially reshaped by modern technology."
        m.json.return_value = {"choices": [{"message": {"content": content}}]}
        return m

    monkeypatch.setattr(ai_service.requests, "post", _succeed_on_retry)
    res_ok = paraphrase_text(src, mode="Standard")
    assert retry_counter["n"] == 2
    assert res_ok["status"] == "success"
    assert res_ok["validation_passed"] is True
    assert res_ok["paraphrased_text"] != src


# ===================== TEST E: INTEGRATION & INDEPENDENT AI DETECTOR =====================

def test_e_humanizer_and_ai_detector_remain_independent():
    src = (
        "Furthermore, it is important to note that the computational framework facilitates superior results. "
        "In conclusion, algorithmic complexity demonstrates optimal efficiency under typical processing constraints."
    )
    hum = client.post("/api/tools/ai-humanizer", json={"text": src, "style": "Conversational"}).json()
    assert hum["status"] == "success"
    rewritten = hum["humanized_text"]

    # Feed rewritten text into AI Detector independently
    det = client.post("/api/tools/ai-detector", json={"text": rewritten}).json()
    assert "overall_ai_probability" in det
    # Detector never forces 0% or uses hidden TextWise bypass flags
    assert det["overall_ai_probability"] > 0.0
    assert "cannot prove authorship" in det["disclaimer"].lower() or "probabilistic" in det["disclaimer"].lower()


def test_e_paraphraser_and_humanizer_history_integration():
    email = "rewrite_hist_tester@example.com"
    pw = "StrongPassword123!"
    reg = client.post("/api/auth/register", json={"full_name": "Rewrite Tester", "email": email, "password": pw})
    if reg.status_code == 201:
        token = reg.json()["access_token"]
    else:
        token = client.post("/api/auth/login", json={"email": email, "password": pw}).json()["access_token"]
    hdrs = {"Authorization": f"Bearer {token}"}

    p_res = client.post(
        "/api/tools/paraphraser",
        json={
            "text": "Technology has significantly transformed the modern education system. Students can now access learning materials from anywhere.",
            "mode": "Formal",
            "save_to_history": True,
        },
        headers=hdrs,
    )
    assert p_res.status_code == 200
    rec_id = p_res.json().get("record_id")
    assert rec_id is not None

    hist = client.get("/api/history?tool_type=paraphraser", headers=hdrs).json()
    assert any(r["id"] == rec_id for r in hist)
    client.delete(f"/api/history/{rec_id}", headers=hdrs)
