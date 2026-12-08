"""
Comprehensive Test Suite (Tests A through E) for Re-Engineered AI Humanizer
(4 styles x 3 intensity levels + multi-draft alternatives + POS/WordNet rewriting),
Removed Paraphraser 404 Verification, External Provider Integration,
7-Point Output Validation, Regeneration, Failure Handling, History, and
Independent AI Detection.
"""

from unittest.mock import MagicMock
import requests
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.config import settings
from backend.app.services import ai_service
from backend.app.services.ai_service import (
    VALID_HUMANIZER_INTENSITIES,
    VALID_HUMANIZER_STYLES,
    humanize_text,
)

client = TestClient(app)


# ===================== TEST A: ARBITRARY PROSE ACROSS STYLES & INTENSITIES =====================

def test_a_paraphraser_removed_and_humanizer_works_on_arbitrary_prose():
    # Paraphraser route must no longer exist
    removed_res = client.post("/api/tools/paraphraser", json={"text": "Hello world.", "mode": "Standard"})
    assert removed_res.status_code == 404

    # Arbitrary real-world multi-sentence prose (zero hardcoded boilerplate phrases)
    arbitrary_src = (
        "Artificial intelligence has become an essential part of modern business operations. "
        "Organizations adopt automated systems to streamline workflows and reduce operational costs. "
        "Consequently, teams must develop new skills to collaborate effectively with intelligent software."
    )
    outputs = {}
    for style in VALID_HUMANIZER_STYLES:
        res = client.post(
            "/api/tools/ai-humanizer",
            json={"text": arbitrary_src, "style": style, "intensity": "Balanced"},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "success"
        assert data["validation_passed"] is True
        assert data["meaning_preserved"] is True
        out = data["humanized_text"]
        assert out.strip() != ""
        assert out.strip().lower() != arbitrary_src.strip().lower()
        assert data["validation_details"]["checks"]["grammar_ok"] is True
        assert len(data["alternatives"]) >= 2
        outputs[style] = out

    # Different styles must produce distinct rewrites
    assert len(set(outputs.values())) >= 3

    # Verify all 3 intensity levels work cleanly
    for intensity in VALID_HUMANIZER_INTENSITIES:
        r_lvl = humanize_text(arbitrary_src, style="Natural", intensity=intensity)
        assert r_lvl["status"] == "success"
        assert r_lvl["intensity"] == intensity
        assert r_lvl["humanized_text"].strip().lower() != arbitrary_src.strip().lower()

    # Facts, numbers, and technical terms preserved
    tech_src = (
        "Python 3.13 achieves 95% accuracy on O(mn) Dynamic Programming in 2026 while reducing manual latency."
    )
    tech_res = humanize_text(tech_src, style="Professional", intensity="Balanced")
    assert tech_res["status"] == "success"
    assert "3.13" in tech_res["humanized_text"]
    assert "95%" in tech_res["humanized_text"]
    assert "O(mn)" in tech_res["humanized_text"]
    assert "2026" in tech_res["humanized_text"]


# ===================== TEST B: AI HUMANIZER BOILERPLATE REMOVAL (ALL 4 STYLES) =====================

def test_b_ai_humanizer_all_four_styles():
    src = (
        "Furthermore, it is important to note that the computational framework facilitates superior results. "
        "In conclusion, algorithmic complexity demonstrates optimal efficiency under typical processing constraints."
    )
    outputs = {}
    for style in VALID_HUMANIZER_STYLES:
        res = client.post("/api/tools/ai-humanizer", json={"text": src, "style": style, "intensity": "Balanced"})
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "success"
        assert data["validation_passed"] is True
        assert data["meaning_preserved"] is True
        out = data["humanized_text"]
        assert out.strip() != ""
        assert out.strip().lower() != src.strip().lower()
        assert "it is important to note that" not in out.lower()
        assert "in conclusion," not in out.lower()
        assert data["validation_details"]["checks"]["grammar_ok"] is True
        outputs[style] = out

    # All 4 styles produce distinct outputs
    assert len(set(outputs.values())) == 4


# ===================== TEST C: REGENERATION & MULTI-DRAFT ALTERNATIVES =====================

def test_c_regeneration_produces_fresh_validated_alternatives():
    hum_src = (
        "Furthermore, it is important to note that the computational framework facilitates superior results. "
        "In conclusion, algorithmic complexity demonstrates optimal efficiency under typical processing constraints."
    )
    h0 = client.post("/api/tools/ai-humanizer", json={"text": hum_src, "style": "Conversational", "intensity": "Balanced", "regenerate": False, "variation_seed": 0}).json()
    h1 = client.post("/api/tools/ai-humanizer", json={"text": hum_src, "style": "Conversational", "intensity": "Balanced", "regenerate": True, "variation_seed": 1}).json()
    h2 = client.post("/api/tools/ai-humanizer", json={"text": hum_src, "style": "Conversational", "intensity": "Deep", "regenerate": True, "variation_seed": 2}).json()

    assert h0["humanized_text"] != h1["humanized_text"]
    assert len({h0["humanized_text"], h1["humanized_text"], h2["humanized_text"]}) >= 2
    assert h1["validation_passed"] is True
    assert h2["validation_passed"] is True
    assert len(h0["alternatives"]) >= 2


# ===================== TEST D: FAILURE CASES =====================

def test_d_validation_empty_short_long_and_unsupported_modes():
    assert client.post("/api/tools/ai-humanizer", json={"text": "", "style": "Natural"}).status_code == 400

    r_bad_style = client.post("/api/tools/ai-humanizer", json={"text": "Valid sentence here.", "style": "Robotic"})
    assert r_bad_style.status_code == 400
    assert "Unsupported" in r_bad_style.json()["detail"]

    r_bad_lvl = client.post("/api/tools/ai-humanizer", json={"text": "Valid sentence here.", "style": "Natural", "intensity": "Extreme"})
    assert r_bad_lvl.status_code == 400
    assert "Unsupported" in r_bad_lvl.json()["detail"]

    # Oversized input (>1000 words)
    assert client.post("/api/tools/ai-humanizer", json={"text": "word " * 1001, "style": "Natural"}).status_code == 400

    # Very short unrewritable input -> must NOT report unchanged text as success
    r_short = humanize_text("Hello.", style="Natural")
    assert r_short["status"] == "failed"
    assert r_short["validation_passed"] is False
    assert r_short["humanized_text"] == ""

    # Long valid input (~250 words) succeeds
    long_valid = (
        "Artificial intelligence has become an essential part of modern business operations. "
        "Organizations adopt automated systems to streamline workflows and reduce operational costs. " * 11
    ).strip()
    r_long = client.post("/api/tools/ai-humanizer", json={"text": long_valid, "style": "Clear", "intensity": "Balanced"})
    assert r_long.status_code == 200
    assert r_long.json()["status"] == "success"


def test_d_provider_failures_invalid_key_timeout_malformed_and_identical_retry(monkeypatch):
    src = "Technology has significantly transformed the modern education system."

    # 1. Invalid API key (401)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-invalid-test-key-secret")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    mock_401 = MagicMock(status_code=401, text="Unauthorized")
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **kw: mock_401)

    res_401 = humanize_text(src, style="Natural")
    assert res_401["status"] == "failed"
    assert res_401["validation_passed"] is False
    assert res_401["humanized_text"] == ""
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
    res_mal = humanize_text(src, style="Natural")
    assert res_mal["status"] == "failed"
    assert res_mal["validation_details"]["error_code"] == "malformed_response"

    # 4. Identical output returned twice -> retry runs once, then fails honestly
    call_counter = {"n": 0}

    def _identical_twice(*a, **kw):
        call_counter["n"] += 1
        m = MagicMock(status_code=200)
        m.json.return_value = {"choices": [{"message": {"content": src}}]}
        return m

    monkeypatch.setattr(ai_service.requests, "post", _identical_twice)
    res_ident = humanize_text(src, style="Natural")
    assert call_counter["n"] == 2
    assert res_ident["status"] == "failed"
    assert res_ident["validation_passed"] is False
    assert res_ident["humanized_text"] == ""

    # 5. Identical first attempt followed by valid restructured second attempt -> succeeds on retry
    retry_counter = {"n": 0}

    def _succeed_on_retry(*a, **kw):
        retry_counter["n"] += 1
        m = MagicMock(status_code=200)
        content = src if retry_counter["n"] == 1 else "Today's educational landscape has been substantially reshaped by modern technology."
        m.json.return_value = {"choices": [{"message": {"content": content}}]}
        return m

    monkeypatch.setattr(ai_service.requests, "post", _succeed_on_retry)
    res_ok = humanize_text(src, style="Natural")
    assert retry_counter["n"] == 2
    assert res_ok["status"] == "success"
    assert res_ok["validation_passed"] is True
    assert res_ok["humanized_text"] != src


# ===================== TEST E: INTEGRATION, GRAMMAR & INDEPENDENT AI DETECTOR =====================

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
    assert det["overall_ai_probability"] > 0.0
    assert "cannot prove authorship" in det["disclaimer"].lower() or "probabilistic" in det["disclaimer"].lower()


def test_e_grammar_new_rules_and_humanizer_history_integration():
    # Verify newly added high-precision grammar rules
    gram_res = client.post(
        "/api/tools/grammar-check",
        json={"text": "One of the student made less mistakes, and a lot of books is missing."},
    )
    assert gram_res.status_code == 200
    msgs = " ".join(i["message"].lower() for i in gram_res.json()["issues"])
    assert "plural" in msgs or "fewer" in msgs

    email = "rewrite_hist_tester@example.com"
    pw = "StrongPassword123!"
    reg = client.post("/api/auth/register", json={"full_name": "Rewrite Tester", "email": email, "password": pw})
    if reg.status_code == 201:
        token = reg.json()["access_token"]
    else:
        token = client.post("/api/auth/login", json={"email": email, "password": pw}).json()["access_token"]
    hdrs = {"Authorization": f"Bearer {token}"}

    h_res = client.post(
        "/api/tools/ai-humanizer",
        json={
            "text": "Artificial intelligence has become an essential part of modern business operations. Organizations adopt automated systems to streamline workflows.",
            "style": "Professional",
            "intensity": "Balanced",
            "save_to_history": True,
        },
        headers=hdrs,
    )
    assert h_res.status_code == 200
    assert h_res.json()["status"] == "success"
    rec_id = h_res.json().get("record_id")
    assert rec_id is not None

    hist = client.get("/api/history?tool_type=ai-humanizer", headers=hdrs).json()
    assert any(r["id"] == rec_id for r in hist)
    client.delete(f"/api/history/{rec_id}", headers=hdrs)
