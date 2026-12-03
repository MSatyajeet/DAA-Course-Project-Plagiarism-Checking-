"""
AI Services Integration, Output Validation & Context-Aware Rewriting Engine.

Provides:
1. Structured External LLM Integration (OpenAI & Google Gemini) using configurable
   models and timeouts from settings, handling rate limits, invalid keys, network
   errors, timeouts, and malformed responses without exposing secrets.
2. Strict 7-Point Output Validation Layer (non-empty, non-identical, meaningful
   rewriting ratio, meaning/fact preservation, grammar verification, relevance,
   and style compliance) with automatic 1-time retry on weak LLM responses.
3. Context-Aware Paraphraser (5 modes: Standard, Fluency, Formal, Simple, Creative)
   with syntactic restructuring, voice/clause inversion, adverbial fronting,
   collocation-safe vocabulary enrichment, and genuine Regenerate variation.
4. Context-Aware AI Humanizer (4 styles: Natural, Conversational, Clear, Professional)
   with anchor protection, robotic-filler elimination, sentence rhythm shaping,
   and Regenerate variation.
5. Independent 14-Feature AI Writing Detector (never rewards or shortcuts TextWise outputs).
"""

from __future__ import annotations

import logging
import math
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

import requests
from nltk.corpus import wordnet

from ..algorithms.diff_reconstruction import reconstruct_word_diff
from ..algorithms.lcs import compute_lcs_tokens
from ..config import settings
from .file_service import count_words
from .grammar_service import (
    _compute_readability,
    _run_contextual_nlp_rules,
    _starts_with_vowel_sound,
)
from .plagiarism_service import _compute_tfidf_cosine, _sentence_semantic_similarity

logger = logging.getLogger(__name__)

VALID_PARAPHRASE_MODES = ("Standard", "Fluency", "Formal", "Simple", "Creative")
VALID_HUMANIZER_STYLES = ("Natural", "Conversational", "Clear", "Professional")


# ===================== STRUCTURED AI PROVIDER INTERFACE =====================

@dataclass
class ProviderResult:
    ok: bool
    text: Optional[str] = None
    provider: str = "None"
    model: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None


def is_ai_service_configured() -> Tuple[bool, str]:
    """Checks whether an external AI service API key is configured."""
    if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.strip():
        return True, "OpenAI API"
    if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip():
        return True, "Google Gemini API"
    return False, "None (Unconfigured)"


def _clean_llm_output(raw: str) -> str:
    """Strips accidental markdown fences, surrounding quotes, or meta preambles."""
    text = (raw or "").strip()
    if not text:
        return ""
    # Strip markdown code block wrappers if returned
    text = re.sub(r"^```[a-zA-Z]*\s*\n?", "", text)
    text = re.sub(r"\n?```$", "", text).strip()
    # Strip common LLM intro prefixes
    text = re.sub(
        r"^(?:Here is|Here's|Below is)\s+(?:the\s+)?(?:rewritten|paraphrased|humanized)\s+(?:text|version|output)\s*:\s*",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()
    if len(text) >= 2 and ((text[0] == '"' and text[-1] == '"') or (text[0] == "'" and text[-1] == "'")):
        text = text[1:-1].strip()
    return text


def _call_openai_structured(
    prompt: str,
    system_message: str,
    temperature: float = 0.75,
    timeout: Optional[int] = None,
) -> ProviderResult:
    """Calls OpenAI Chat Completions API with structured error classification."""
    api_key = (settings.OPENAI_API_KEY or "").strip()
    model = (settings.OPENAI_MODEL or "gpt-4o-mini").strip()
    req_timeout = timeout or settings.AI_REQUEST_TIMEOUT or 25

    if not api_key:
        return ProviderResult(ok=False, provider="OpenAI API", model=model, error_code="missing_api_key", error_message="OpenAI API key is not configured.")

    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": prompt},
                ],
                "temperature": temperature,
                "max_tokens": 1800,
            },
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=req_timeout,
        )
        if resp.status_code in (401, 403):
            logger.warning("OpenAI authentication failed (status %s).", resp.status_code)
            return ProviderResult(ok=False, provider="OpenAI API", model=model, error_code="invalid_api_key", error_message="External AI provider rejected the configured OpenAI API key.")
        if resp.status_code == 429:
            logger.warning("OpenAI rate limit exceeded (429).")
            return ProviderResult(ok=False, provider="OpenAI API", model=model, error_code="rate_limit", error_message="OpenAI API rate limit exceeded. Please wait and retry.")
        if resp.status_code != 200:
            logger.warning("OpenAI returned HTTP %s.", resp.status_code)
            return ProviderResult(ok=False, provider="OpenAI API", model=model, error_code="provider_error", error_message=f"OpenAI API returned unexpected status {resp.status_code}.")

        try:
            payload = resp.json()
            content = payload["choices"][0]["message"]["content"]
            cleaned = _clean_llm_output(content)
            if not cleaned:
                return ProviderResult(ok=False, provider="OpenAI API", model=model, error_code="empty_response", error_message="OpenAI API returned an empty response.")
            return ProviderResult(ok=True, text=cleaned, provider="OpenAI API", model=model)
        except (ValueError, KeyError, IndexError, TypeError):
            logger.warning("Malformed JSON payload received from OpenAI API.")
            return ProviderResult(ok=False, provider="OpenAI API", model=model, error_code="malformed_response", error_message="Received a malformed response from OpenAI API.")

    except requests.Timeout:
        logger.warning("OpenAI API request timed out after %ss.", req_timeout)
        return ProviderResult(ok=False, provider="OpenAI API", model=model, error_code="timeout", error_message=f"OpenAI API request timed out after {req_timeout}s.")
    except requests.RequestException as exc:
        logger.warning("OpenAI network error: %s", type(exc).__name__)
        return ProviderResult(ok=False, provider="OpenAI API", model=model, error_code="network_error", error_message="Network failure communicating with OpenAI API.")


def _call_gemini_structured(
    prompt: str,
    system_instruction: str,
    temperature: float = 0.75,
    timeout: Optional[int] = None,
) -> ProviderResult:
    """Calls Google Gemini REST API with structured error classification and zero key leakage."""
    api_key = (settings.GEMINI_API_KEY or "").strip()
    model = (settings.GEMINI_MODEL or "gemini-2.5-flash").strip()
    req_timeout = timeout or settings.AI_REQUEST_TIMEOUT or 25

    if not api_key:
        return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="missing_api_key", error_message="Google Gemini API key is not configured.")

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        resp = requests.post(
            url,
            params={"key": api_key},
            json={
                "system_instruction": {"parts": [{"text": system_instruction}]} if system_instruction else None,
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": 1800,
                },
            },
            headers={"Content-Type": "application/json"},
            timeout=req_timeout,
        )
        if resp.status_code in (400, 401, 403):
            # Check if Gemini reports API_KEY_INVALID
            body_low = resp.text.lower()
            if "api_key" in body_low or "api key" in body_low or resp.status_code in (401, 403):
                logger.warning("Gemini authentication failed (status %s).", resp.status_code)
                return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="invalid_api_key", error_message="External AI provider rejected the configured Gemini API key.")
            return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="provider_error", error_message=f"Gemini API returned HTTP {resp.status_code}.")
        if resp.status_code == 429:
            logger.warning("Gemini rate limit exceeded (429).")
            return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="rate_limit", error_message="Gemini API rate limit exceeded. Please wait and retry.")
        if resp.status_code != 200:
            logger.warning("Gemini returned HTTP %s.", resp.status_code)
            return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="provider_error", error_message=f"Gemini API returned unexpected status {resp.status_code}.")

        try:
            payload = resp.json()
            candidates = payload.get("candidates")
            if not candidates or not isinstance(candidates, list):
                return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="malformed_response", error_message="Received a malformed response from Gemini API.")
            parts = candidates[0]["content"]["parts"]
            raw_text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
            cleaned = _clean_llm_output(raw_text)
            if not cleaned:
                return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="empty_response", error_message="Gemini API returned an empty response.")
            return ProviderResult(ok=True, text=cleaned, provider="Google Gemini API", model=model)
        except (ValueError, KeyError, IndexError, TypeError):
            logger.warning("Malformed JSON payload received from Gemini API.")
            return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="malformed_response", error_message="Received a malformed response from Gemini API.")

    except requests.Timeout:
        logger.warning("Gemini API request timed out after %ss.", req_timeout)
        return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="timeout", error_message=f"Gemini API request timed out after {req_timeout}s.")
    except requests.RequestException as exc:
        logger.warning("Gemini network error: %s", type(exc).__name__)
        return ProviderResult(ok=False, provider="Google Gemini API", model=model, error_code="network_error", error_message="Network failure communicating with Gemini API.")


def generate_with_provider(
    prompt: str,
    system_message: str,
    temperature: float = 0.75,
    timeout: Optional[int] = None,
) -> ProviderResult:
    """Unified internal generation interface routing to configured OpenAI or Gemini provider."""
    configured, provider = is_ai_service_configured()
    if not configured:
        return ProviderResult(ok=False, provider="None", error_code="missing_api_key", error_message="No external AI provider configured.")
    if "OpenAI" in provider:
        return _call_openai_structured(prompt, system_message, temperature=temperature, timeout=timeout)
    return _call_gemini_structured(prompt, system_message, temperature=temperature, timeout=timeout)


def call_openai_completion(
    prompt: str,
    system_message: str = "You are an expert writing assistant.",
    temperature: float = 0.7,
    timeout: int = 25,
) -> Optional[str]:
    """Backward-compatible wrapper returning text on success or None on failure."""
    res = _call_openai_structured(prompt, system_message, temperature=temperature, timeout=timeout)
    return res.text if res.ok else None


def call_gemini_completion(
    prompt: str,
    system_instruction: str = "",
    temperature: float = 0.7,
    timeout: int = 25,
) -> Optional[str]:
    """Backward-compatible wrapper returning text on success or None on failure."""
    res = _call_gemini_structured(prompt, system_instruction, temperature=temperature, timeout=timeout)
    return res.text if res.ok else None


# ===================== OUTPUT VALIDATION LAYER (7-POINT CHECK) =====================

_REFUSAL_PATTERN = re.compile(
    r"^(?:I'?m sorry|I cannot|I can't|As an AI|Sorry, I cannot|Unable to fulfill)",
    re.IGNORECASE,
)


def _extract_factual_anchors(text: str) -> Dict[str, Set[str]]:
    """Extracts numbers, percentages, formulas, URLs, and key capitalized proper/tech terms."""
    numbers = set(re.findall(r"\b\d+(?:\.\d+)?%?\b", text))
    formulas = set(re.findall(r"\bO\([^)]+\)", text))
    urls = set(re.findall(r"https?://\S+", text))
    # Mid-sentence capitalized words or acronyms (excluding sentence-start tokens)
    acronyms = set(re.findall(r"\b[A-Z]{2,}(?:-\d+)?\b", text))
    # Proper nouns not at index 0 and not immediately following sentence-ending punctuation
    proper_nouns: Set[str] = set()
    for m in re.finditer(r"(?<![.!?]\s)(?<!^)\b([A-Z][a-z]{2,})\b", text):
        w = m.group(1)
        if w not in ("The", "This", "That", "These", "Those", "Students", "Furthermore", "Moreover", "Additionally", "Consequently"):
            proper_nouns.add(w)
    return {
        "numbers": numbers,
        "formulas": formulas,
        "urls": urls,
        "acronyms": acronyms,
        "proper_nouns": proper_nouns,
    }


def validate_rewritten_output(
    original: str,
    candidate: Optional[str],
    target_mode: str,
) -> Dict[str, Any]:
    """
    Validates a rewritten candidate across 7 strict criteria:
    A. non_empty
    B. not_identical (whitespace/case-normalized comparison)
    C. meaningfully_changed (token LCS difference & edited word count)
    D. meaning_preserved (factual anchors + WordNet/TF-IDF semantic alignment + length bounds)
    E. grammar_ok (no newly introduced high-severity grammar/article errors)
    F. relevant (non-refusal & semantic relevance to original topic)
    G. style_compliant (adheres to mode/style register constraints)
    """
    failure_reasons: List[str] = []
    warnings: List[str] = []

    if not candidate or not candidate.strip():
        return {
            "passed": False,
            "meaning_preserved": False,
            "checks": {
                "non_empty": False,
                "not_identical": False,
                "meaningfully_changed": False,
                "meaning_preserved": False,
                "grammar_ok": False,
                "relevant": False,
                "style_compliant": False,
            },
            "token_change_pct": 0.0,
            "semantic_preservation_pct": 0.0,
            "failure_reasons": ["Generated output was empty."],
            "warnings": [],
        }

    norm_orig = " ".join(original.split()).strip()
    norm_cand = " ".join(candidate.split()).strip()

    # A & B: Non-empty & Non-identical
    non_empty = len(norm_cand) > 0
    not_identical = norm_orig.lower() != norm_cand.lower()
    if not not_identical:
        failure_reasons.append("Output is identical to the original input.")

    # C: Near-identical check using DAA token LCS
    toks_orig = re.findall(r"\b\w+(?:'\w+)?\b", norm_orig.lower())
    toks_cand = re.findall(r"\b\w+(?:'\w+)?\b", norm_cand.lower())
    lcs_len, _, _, _ = compute_lcs_tokens(toks_orig, toks_cand)
    total_toks = len(toks_orig) + len(toks_cand)
    lcs_overlap = (2.0 * lcs_len / total_toks) if total_toks > 0 else 1.0
    token_change_pct = round(max(0.0, (1.0 - lcs_overlap) * 100.0), 1)

    orig_wc = len(toks_orig)
    cand_wc = len(toks_cand)
    anchors = _extract_factual_anchors(original)

    # Require substantive difference when input has >= 5 words
    # Account for protected factual anchors (numbers/formulas/URLs/proper nouns) that MUST remain intact
    anchor_tok_count = sum(len(re.findall(r"\b\w+\b", v)) for grp in anchors.values() for v in grp)
    rewritable_orig_wc = max(3, orig_wc - anchor_tok_count)
    min_change_pct = 14.0 if rewritable_orig_wc >= 8 else (10.0 if rewritable_orig_wc >= 4 else 5.0)
    # Also compute token change ratio on non-anchor tokens when anchors are present
    meaningfully_changed = not_identical and (
        token_change_pct >= min_change_pct
        or (anchor_tok_count >= 2 and (orig_wc - lcs_len) >= 2)
    )
    if not_identical and not meaningfully_changed:
        failure_reasons.append(
            f"Output is nearly identical to the original ({token_change_pct}% token variation; expected >= {min_change_pct}%)."
        )

    # D & F: Meaning preservation & Relevance (anchors + WordNet/TF-IDF + length bounds + non-refusal)
    missing_anchors: List[str] = []
    for num in anchors["numbers"]:
        if num not in candidate:
            missing_anchors.append(num)
    for f in anchors["formulas"]:
        if f not in candidate:
            missing_anchors.append(f)
    for u in anchors["urls"]:
        if u not in candidate:
            missing_anchors.append(u)
    for ac in anchors["acronyms"]:
        if ac not in candidate:
            missing_anchors.append(ac)
    for pn in anchors["proper_nouns"]:
        if pn.lower() not in candidate.lower():
            missing_anchors.append(pn)

    _, lex_j, sem_pct = _sentence_semantic_similarity(original, candidate)
    tfidf_pct = _compute_tfidf_cosine(original, candidate)
    semantic_preservation_pct = round(max(sem_pct, tfidf_pct), 1)

    is_refusal = bool(_REFUSAL_PATTERN.match(norm_cand))
    len_ratio = (cand_wc / max(1, orig_wc))
    length_ok = (0.40 <= len_ratio <= 2.1) if orig_wc >= 5 else True

    relevant = (not is_refusal) and (semantic_preservation_pct >= 22.0 or lex_j >= 15.0 or orig_wc <= 3)
    meaning_preserved = relevant and length_ok and (len(missing_anchors) == 0)

    if is_refusal:
        failure_reasons.append("AI provider returned a refusal message instead of a rewrite.")
    elif not relevant:
        failure_reasons.append("Generated output diverged too far from the original topic.")
    if missing_anchors:
        failure_reasons.append(f"Important factual terms/numbers were altered or dropped: {', '.join(sorted(missing_anchors))}.")
    if not length_ok:
        warnings.append("Output length changed noticeably compared to the input.")

    # E: Grammar sanity check (ensure rewrite did not introduce clear grammatical errors)
    orig_nlp_errors = len([f for f in _run_contextual_nlp_rules(original) if f["severity"] == "high"])
    cand_nlp_errors = [f for f in _run_contextual_nlp_rules(candidate) if f["severity"] == "high"]
    grammar_ok = len(cand_nlp_errors) <= orig_nlp_errors
    if not grammar_ok:
        failure_reasons.append(f"Rewrite introduced grammatical issue: {cand_nlp_errors[0]['message']}")

    # G: Style compliance check
    style_compliant = True
    if target_mode in ("Formal", "Professional"):
        if re.search(r"\b(?:can't|don't|doesn't|didn't|won't|it's|they're|we're|you're|I'm|lots of|a bunch of)\b", candidate, re.IGNORECASE):
            style_compliant = False
            failure_reasons.append(f"'{target_mode}' style should avoid casual contractions or slang.")
    elif target_mode in ("Natural", "Conversational", "Clear"):
        if re.match(r"^(?:Furthermore,\s*it is important to note|In conclusion,\s*it is worth noting)", candidate, re.IGNORECASE):
            style_compliant = False
            warnings.append("Output retained robotic transitional phrasing.")

    passed = (
        non_empty
        and not_identical
        and meaningfully_changed
        and meaning_preserved
        and grammar_ok
        and relevant
        and style_compliant
    )

    return {
        "passed": passed,
        "meaning_preserved": meaning_preserved,
        "checks": {
            "non_empty": non_empty,
            "not_identical": not_identical,
            "meaningfully_changed": meaningfully_changed,
            "meaning_preserved": meaning_preserved,
            "grammar_ok": grammar_ok,
            "relevant": relevant,
            "style_compliant": style_compliant,
        },
        "token_change_pct": token_change_pct,
        "semantic_preservation_pct": semantic_preservation_pct,
        "failure_reasons": failure_reasons,
        "warnings": warnings,
    }


# ===================== SHARED ENTITY & POST-POLISH HELPERS =====================

_ENTITY_PATTERN = re.compile(
    r"https?://\S+"
    r"|\"[^\"]{2,80}\""
    r"|\bO\([^)]+\)"
    r"|\b\d+(?:\.\d+)?%?"
    r"|\b[A-Z]{2,}(?:-\d+)?\b"
)


def _protect_anchors(text: str) -> Tuple[str, Dict[str, str]]:
    """Replaces numbers, formulas, acronyms, and URLs with safe tokens before rewriting."""
    anchors: Dict[str, str] = {}
    counter = 0

    def _sub(m: re.Match) -> str:
        nonlocal counter
        token = f"__ANCHOR{counter}__"
        anchors[token] = m.group(0)
        counter += 1
        return token

    return _ENTITY_PATTERN.sub(_sub, text), anchors


def _restore_anchors(text: str, anchors: Dict[str, str]) -> str:
    res = text
    for token, original in anchors.items():
        res = res.replace(token, original)
    return res


def _split_sentences_preserve(text: str) -> List[str]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    return sents or ([text.strip()] if text.strip() else [])


def _pick_variant(options: List[str], seed: int, idx: int = 0) -> str:
    if not options:
        return ""
    return options[(seed + idx) % len(options)]


def _post_polish_text(text: str) -> str:
    """Fixes a/an agreement, spacing around punctuation, and sentence capitalization."""
    def _fix_article(m: re.Match) -> str:
        art = m.group(1)
        nxt = m.group(2)
        if nxt.startswith("__ANCHOR"):
            return m.group(0)
        wants_an = _starts_with_vowel_sound(nxt)
        if art.lower() == "a" and wants_an:
            return ("An " if art[0].isupper() else "an ") + nxt
        if art.lower() == "an" and not wants_an:
            return ("A " if art[0].isupper() else "a ") + nxt
        return m.group(0)

    polished = re.sub(r"\b(a|an)\s+([A-Za-z][A-Za-z\-]*)\b", _fix_article, text, flags=re.IGNORECASE)
    # Remove accidental determiner collisions (e.g. "the today's", "the the", "the contemporary schooling")
    polished = re.sub(r"\b(the|a|an)\s+(today's|nowadays|contemporary\s+schooling|modern\s+schooling)\b", r"\2", polished, flags=re.IGNORECASE)
    polished = re.sub(r"\b(the)\s+\1\b", r"\1", polished, flags=re.IGNORECASE)
    polished = re.sub(r"\s+([,.;:!?])", r"\1", polished)
    polished = re.sub(r" {2,}", " ", polished).strip()
    polished = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), polished)
    return polished


# ===================== CONTEXT-AWARE LOCAL PARAPHRASER ENGINE =====================

# General syntactic restructuring patterns (clause inversion, voice shift, adverbial fronting)
_PASSIVE_VERBS_IRREGULAR = {
    "transformed": "reshaped",
    "changed": "altered",
    "improved": "enhanced",
    "developed": "created",
    "built": "constructed",
    "designed": "crafted",
    "created": "produced",
    "reduced": "lowered",
    "increased": "boosted",
    "affected": "influenced",
    "shaped": "molded",
    "revolutionized": "reinvented",
    "modernized": "updated",
    "accelerated": "sped up",
    "simplified": "streamlined",
    "resolved": "addressed",
}


def _apply_syntactic_restructuring(sentence: str, mode: str, seed: int, idx: int) -> Tuple[str, bool]:
    """
    Applies genuine grammatical sentence restructuring:
    1. Present-perfect transitive active -> passive inversion:
       "<Subj> has/have (<adv>) <V-ed> <Obj>." -> "<Obj> has/have been <adv_alt> <V_alt> by <Subj>."
    2. Trailing prepositional/adverbial phrase fronting:
       "<Clause> (from anywhere|in modern...|across...|over time|today|currently)." -> "<Fronted phrase>, <clause>."
    3. Modal restructuring:
       "<Subj> can (now) <V> <rest>" -> "<Subj> (now) have/has the ability to / are able to <V> <rest>"
    """
    s = sentence.strip()
    end_punct = s[-1] if s and s[-1] in ".!?" else "."
    core = s[:-1].strip() if s and s[-1] in ".!?" else s

    # Pattern 1: "<NP1> has/have (<adv>) <Verb-ed> <NP2>."
    # Active <-> Passive voice shift on odd/mode-selected variants
    m_perf = re.match(
        r"^([A-Za-z][A-Za-z\s\-]{1,40}?)\s+(has|have)\s+([a-z]+ly\s+)?([a-z]+ed)\s+(the\s+[A-Za-z0-9\s\-]{3,60}|[a-z][A-Za-z0-9\s\-]{3,60})$",
        core,
    )
    if m_perf and ((mode in ("Standard", "Formal") and (seed + idx) % 2 == 0) or (mode == "Creative" and (seed + idx) % 2 == 1)):
        subj, aux, adv, verb_ed, obj = m_perf.group(1).strip(), m_perf.group(2).lower(), (m_perf.group(3) or "").strip(), m_perf.group(4).lower(), m_perf.group(5).strip()
        # Avoid inverting if subject is pronoun like "It" or "They" or "We"
        if subj.lower() not in ("it", "this", "that", "they", "we", "you", "i", "he", "she"):
            alt_verb = _PASSIVE_VERBS_IRREGULAR.get(verb_ed, verb_ed)
            adv_map = {"significantly": "substantially", "greatly": "markedly", "rapidly": "swiftly", "profoundly": "deeply", "dramatically": "sharply"}
            alt_adv = adv_map.get(adv.lower(), adv)
            # Determine singular/plural auxiliary for new subject (obj)
            last_obj_word = obj.split()[-1].lower()
            new_aux = "have" if (last_obj_word.endswith("s") and not last_obj_word.endswith(("ss", "us", "is"))) else "has"
            obj_cap = obj[0].upper() + obj[1:]
            subj_low = subj[0].lower() + subj[1:] if not subj.isupper() else subj
            adv_part = f"{alt_adv} " if alt_adv else ""
            restructured = f"{obj_cap} {new_aux} been {adv_part}{alt_verb} by {subj_low}{end_punct}"
            return restructured, True

    # Pattern 2: Trailing prepositional/adverbial phrase fronting ("... from anywhere", "... over time", "... in modern society")
    # Skip fronting if the sentence already begins with an introductory comma phrase (e.g. "Taken together, ...")
    has_leading_intro = bool(re.match(r"^[A-Za-z][A-Za-z\s']{1,30},\s+", core))
    m_trail = None if has_leading_intro else re.match(
        r"^(.{12,}?)\s+(from\s+(?:anywhere|any\s+location|everywhere|home)|across\s+(?:the\s+globe|the\s+world|various\s+[a-z]+)|over\s+(?:time|recent\s+years|the\s+past\s+decade)|in\s+(?:modern|contemporary|today's)\s+[a-z\s]{3,25}|in\s+__ANCHOR\d+__|on\s+__ANCHOR\d+__|under\s+[a-z\s]{4,35})$",
        core,
        re.IGNORECASE,
    )
    if m_trail and (mode in ("Creative", "Fluency") or (seed + idx) % 2 == 1):
        main_clause = m_trail.group(1).strip()
        trail = m_trail.group(2).strip()
        # Rephrase trailing "from anywhere" cleanly by mode
        if trail.lower() == "from anywhere":
            trail_opts = {
                "Standard": ["From any location", "Regardless of location"],
                "Fluency": ["From virtually anywhere", "No matter where they are"],
                "Formal": ["From any geographic location", "Regardless of physical location"],
                "Simple": ["From any place", "No matter where they are"],
                "Creative": ["From any corner of the world", "Wherever they happen to be"],
            }
            trail = _pick_variant(trail_opts.get(mode, trail_opts["Standard"]), seed, idx)
        else:
            trail = trail[0].upper() + trail[1:]
        main_low = main_clause[0].lower() + main_clause[1:] if not re.match(r"^(?:I\b|[A-Z]{2,})", main_clause) else main_clause
        return f"{trail}, {main_low}{end_punct}", True

    # Pattern 3: Modal "can (now) <verb>" restructuring
    m_modal = re.match(
        r"^([A-Za-z][A-Za-z\s\-]{1,30}?)\s+can\s+(now\s+)?([a-z]+)\s+(.+)$",
        core,
    )
    if m_modal:
        subj, now_tok, verb, rest = m_modal.group(1).strip(), bool(m_modal.group(2)), m_modal.group(3), m_modal.group(4).strip()
        is_plural = subj.lower() in ("they", "we", "you") or (subj.split()[-1].lower().endswith("s") and subj.lower() not in ("this", "it"))
        be_verb = "are" if is_plural else "is"
        prefix_now = _pick_variant(["Today, ", "Nowadays, ", "At present, "] if mode != "Simple" else ["Now, ", "Today, "], seed, idx) if now_tok else ""
        subj_body = subj[0].lower() + subj[1:] if (prefix_now and not subj.isupper() and subj != "I") else subj
        if mode == "Formal":
            return f"{prefix_now}{subj_body} {be_verb} able to {verb} {rest}{end_punct}", True
        if mode == "Fluency":
            adv = _pick_variant(["readily", "seamlessly", "easily"], seed, idx)
            return f"{prefix_now}{subj_body} can {adv} {verb} {rest}{end_punct}", True
        if mode == "Creative":
            return f"{prefix_now}{subj_body} have the flexibility to {verb} {rest}{end_punct}", True

    return sentence, False


# Register-tailored collocation & lexical rewrite dictionary (safe, non-random, grammatically typed)
PARAPHRASE_LEXICON: Dict[str, List[Tuple[str, List[str]]]] = {
    "Standard": [
        (r"\bthe modern education system\b", ["today's education system", "contemporary schooling", "the current educational framework"]),
        (r"\bmodern education system\b", ["today's education system", "contemporary education", "the current educational framework"]),
        (r"\blearning materials\b", ["study resources", "educational materials", "course content"]),
        (r"\bsignificantly transformed\b", ["substantially reshaped", "meaningfully changed", "deeply modernized"]),
        (r"\btransformed\b", ["reshaped", "changed", "modernized"]),
        (r"\bsignificantly\b", ["substantially", "meaningfully", "notably"]),
        (r"\baccess\b", ["reach", "obtain", "retrieve"]),
        (r"\bfrom anywhere\b", ["from any location", "regardless of where they are"]),
        (r"\bstudents\b", ["learners", "students"]),
        (r"\butilize\b", ["use", "apply"]),
        (r"\butilizes\b", ["uses", "applies"]),
        (r"\bcommence\b", ["begin", "start"]),
        (r"\bsubsequently\b", ["afterward", "later"]),
        (r"\bdemonstrates\b", ["shows", "illustrates"]),
        (r"\bsubstantial\b", ["significant", "major"]),
        (r"\bnumerous\b", ["several", "many"]),
        (r"\bendeavor\b", ["initiative", "effort"]),
        (r"\bfacilitate\b", ["support", "enable"]),
        (r"\bin order to\b", ["to"]),
        (r"\bdue to the fact that\b", ["because"]),
    ],
    "Fluency": [
        (r"\bthe modern education system\b", ["today's educational landscape", "the modern learning environment"]),
        (r"\bmodern education system\b", ["today's educational landscape", "modern learning environment"]),
        (r"\blearning materials\b", ["educational resources", "study materials"]),
        (r"\bsignificantly transformed\b", ["profoundly reshaped", "fundamentally modernized"]),
        (r"\btransformed\b", ["reshaped", "revitalized"]),
        (r"\bsignificantly\b", ["markedly", "profoundly"]),
        (r"\baccess\b", ["reach", "tap into", "connect with"]),
        (r"\bfrom anywhere\b", ["from virtually any location", "from wherever they are"]),
        (r"\bstudents\b", ["learners", "students"]),
        (r"\butilize\b", ["apply", "work with"]),
        (r"\butilizes\b", ["applies", "draws on"]),
        (r"\bcommence\b", ["kick off", "start"]),
        (r"\bsubsequently\b", ["later on", "soon after"]),
        (r"\bdemonstrates\b", ["highlights", "reveals"]),
        (r"\bsubstantial\b", ["meaningful", "considerable"]),
        (r"\bnumerous\b", ["a variety of", "many"]),
        (r"\bendeavor\b", ["effort", "project"]),
        (r"\bfacilitate\b", ["enable", "streamline"]),
        (r"\bin order to\b", ["to", "so as to"]),
        (r"\bdue to the fact that\b", ["since", "because"]),
    ],
    "Formal": [
        (r"\bthe modern education system\b", ["the contemporary educational framework", "the modern academic system"]),
        (r"\bmodern education system\b", ["contemporary educational framework", "modern academic system"]),
        (r"\blearning materials\b", ["instructional resources", "academic materials"]),
        (r"\bsignificantly transformed\b", ["substantially transformed", "markedly restructured"]),
        (r"\btransformed\b", ["restructured", "reconfigured"]),
        (r"\bsignificantly\b", ["substantially", "considerably"]),
        (r"\baccess\b", ["obtain", "retrieve", "acquire"]),
        (r"\bfrom anywhere\b", ["from any geographic location", "irrespective of location"]),
        (r"\btechnology\b", ["technological innovation", "digital technology"]),
        (r"\bstart\b", ["initiate", "commence"]),
        (r"\buse\b", ["employ", "utilize"]),
        (r"\buses\b", ["employs", "utilizes"]),
        (r"\bshow\b", ["demonstrate", "illustrate"]),
        (r"\bshows\b", ["demonstrates", "illustrates"]),
        (r"\bhelp\b", ["assist", "facilitate"]),
        (r"\bmany\b", ["numerous", "extensive"]),
        (r"\bsubsequently\b", ["thereafter", "subsequently"]),
        (r"\bnow\b", ["presently", "currently"]),
        (r"\btry\b", ["endeavor", "attempt"]),
    ],
    "Simple": [
        (r"\bthe modern education system\b", ["today's schools and colleges", "modern schools"]),
        (r"\bmodern education system\b", ["schools and colleges today", "today's schools"]),
        (r"\blearning materials\b", ["study guides and lessons", "class materials"]),
        (r"\bsignificantly transformed\b", ["greatly changed", "completely updated"]),
        (r"\btransformed\b", ["changed", "updated"]),
        (r"\bsignificantly\b", ["greatly", "a lot"]),
        (r"\baccess\b", ["get", "open", "use"]),
        (r"\bfrom anywhere\b", ["from any place", "wherever they are"]),
        (r"\butilize\b", ["use"]),
        (r"\butilizes\b", ["uses"]),
        (r"\bcommence\b", ["start", "begin"]),
        (r"\bsubsequently\b", ["later", "then"]),
        (r"\bdemonstrates\b", ["shows"]),
        (r"\bsubstantial\b", ["big", "large"]),
        (r"\bnumerous\b", ["many"]),
        (r"\bendeavor\b", ["work", "task"]),
        (r"\bfacilitate\b", ["help"]),
        (r"\bin order to\b", ["to"]),
        (r"\bdue to the fact that\b", ["because"]),
    ],
    "Creative": [
        (r"\bthe modern education system\b", ["the landscape of modern learning", "the modern classroom experience"]),
        (r"\bmodern education system\b", ["landscape of modern learning", "modern classroom experience"]),
        (r"\blearning materials\b", ["knowledge resources", "educational content"]),
        (r"\bsignificantly transformed\b", ["vividly reshaped", "reimagined"]),
        (r"\btransformed\b", ["reimagined", "reshaped"]),
        (r"\bsignificantly\b", ["dramatically", "deeply"]),
        (r"\baccess\b", ["tap into", "unlock", "explore"]),
        (r"\bfrom anywhere\b", ["from any corner of the world", "wherever curiosity strikes"]),
        (r"\bstudents\b", ["learners", "students"]),
        (r"\butilizes\b", ["harnesses", "draws upon"]),
        (r"\bcommence\b", ["launch", "kick off"]),
        (r"\bsubsequently\b", ["in turn", "shortly after"]),
        (r"\bdemonstrates\b", ["brings to light", "showcases"]),
        (r"\bsubstantial\b", ["remarkable", "striking"]),
        (r"\bnumerous\b", ["countless", "a wealth of"]),
        (r"\bfacilitate\b", ["unlock", "spark"]),
    ],
}

# General high-frequency academic/everyday verb & modifier expansions (for unseen domains)
_GENERAL_SYNONYMS_BY_MODE: Dict[str, List[Tuple[str, List[str]]]] = {
    "Standard": [
        (r"\bimportant\b", ["essential", "vital", "key"]),
        (r"\bimprove\b", ["enhance", "strengthen"]),
        (r"\bimproves\b", ["enhances", "strengthens"]),
        (r"\bimproved\b", ["enhanced", "strengthened"]),
        (r"\bprovide\b", ["offer", "deliver"]),
        (r"\bprovides\b", ["offers", "delivers"]),
        (r"\bcreate\b", ["build", "develop"]),
        (r"\bcreated\b", ["built", "developed"]),
        (r"\bincrease\b", ["raise", "expand"]),
        (r"\breduce\b", ["lower", "decrease"]),
        (r"\bquickly\b", ["rapidly", "swiftly"]),
        (r"\beffectively\b", ["successfully", "efficiently"]),
        (r"\bvarious\b", ["diverse", "multiple"]),
        (r"\bprimary\b", ["main", "central"]),
    ],
    "Fluency": [
        (r"\bimportant\b", ["crucial", "vital", "meaningful"]),
        (r"\bimprove\b", ["elevate", "refine"]),
        (r"\bimproves\b", ["elevates", "refines"]),
        (r"\bimproved\b", ["refined", "elevated"]),
        (r"\bprovide\b", ["supply", "deliver"]),
        (r"\bprovides\b", ["supplies", "delivers"]),
        (r"\bcreate\b", ["craft", "generate"]),
        (r"\bcreated\b", ["crafted", "generated"]),
        (r"\bquickly\b", ["smoothly", "promptly"]),
        (r"\bvarious\b", ["a range of", "varied"]),
    ],
    "Formal": [
        (r"(?<!Equally\s)\bimportant\b", ["paramount", "critical", "significant"]),
        (r"\bimprove\b", ["augment", "optimize"]),
        (r"\bimproves\b", ["augments", "optimizes"]),
        (r"\bimproved\b", ["augmented", "optimized"]),
        (r"\bprovide\b", ["furnish", "deliver"]),
        (r"\bprovides\b", ["furnishes", "delivers"]),
        (r"\bcreate\b", ["formulate", "establish"]),
        (r"\bcreated\b", ["formulated", "established"]),
        (r"\bbig\b", ["substantial", "considerable"]),
        (r"\bfast\b", ["expeditious", "rapid"]),
        (r"\bvarious\b", ["diverse", "numerous"]),
        (r"\bachieves\b", ["attains", "reaches", "delivers"]),
        (r"\bachieve\b", ["attain", "reach"]),
        (r"\baccuracy\b", ["precision", "accuracy"]),
    ],
    "Simple": [
        (r"\bimportant\b", ["key", "main"]),
        (r"\benhance\b", ["improve", "boost"]),
        (r"\bfacilitates\b", ["helps", "makes easy"]),
        (r"\bdemonstrates\b", ["shows"]),
        (r"\bprovides\b", ["gives", "offers"]),
        (r"\brequire\b", ["need"]),
        (r"\brequires\b", ["needs"]),
        (r"\bvarious\b", ["different", "many"]),
        (r"\befficiently\b", ["well", "smoothly"]),
        (r"\bobtain\b", ["get"]),
        (r"\bachieves\b", ["gets", "reaches"]),
        (r"\bachieve\b", ["get", "reach"]),
    ],
    "Creative": [
        (r"\bimportant\b", ["pivotal", "defining"]),
        (r"\bimprove\b", ["enrich", "elevate"]),
        (r"\bimproves\b", ["enriches", "elevates"]),
        (r"\bimproved\b", ["enriched", "elevated"]),
        (r"\bprovide\b", ["deliver", "spark"]),
        (r"\bprovides\b", ["delivers", "sparks"]),
        (r"\bcreate\b", ["forge", "shape"]),
        (r"\bcreated\b", ["forged", "shaped"]),
        (r"\bvarious\b", ["diverse", "wide-ranging"]),
    ],
}


def _wordnet_safe_adverb_adj_enrich(sentence: str, seed: int) -> Tuple[str, bool]:
    """
    Secondary guarded WordNet enrichment ONLY for standalone adverbs/adjectives
    when syntactic + lexicon rules changed very little of the sentence.
    """
    words = sentence.split()
    changed = False
    out: List[str] = []
    for idx, w in enumerate(words):
        m = re.match(r"^([A-Za-z]+)(.*)$", w)
        if not m:
            out.append(w)
            continue
        stem, tail = m.group(1), m.group(2)
        low = stem.lower()
        # Only enrich long descriptive -ly adverbs or adjectives (>= 7 chars) that aren't capitalized
        if not changed and not stem[0].isupper() and len(low) >= 7 and low.endswith("ly"):
            syns = wordnet.synsets(low, pos=wordnet.ADV)
            cands = []
            for syn in syns[:2]:
                for lem in syn.lemmas():
                    name = lem.name().replace("_", " ")
                    if " " not in name and name.lower() != low and name.isalpha() and len(name) >= 5:
                        cands.append(name.lower())
            cands = list(dict.fromkeys(cands))
            if cands:
                rep = cands[seed % len(cands)]
                out.append(rep + tail)
                changed = True
                continue
        out.append(w)
    return " ".join(out), changed


def _local_paraphrase_pipeline(text: str, mode: str, variation_seed: int = 0) -> Tuple[str, List[str]]:
    """
    Context-aware local paraphrasing pipeline combining:
    1. Anchor protection (numbers, formulas, URLs, acronyms)
    2. Grammatical clause & voice restructuring
    3. Mode-tailored collocation-safe phrasing & conjugation
    4. Multi-sentence flow synthesis (in Fluency/Creative)
    5. Grammar & article post-polishing
    """
    changes_made: List[str] = []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    if not paragraphs:
        paragraphs = [text.strip()]

    lexicon = PARAPHRASE_LEXICON.get(mode, PARAPHRASE_LEXICON["Standard"])
    general_lex = _GENERAL_SYNONYMS_BY_MODE.get(mode, _GENERAL_SYNONYMS_BY_MODE["Standard"])
    combined_rules = lexicon + general_lex

    rewritten_paragraphs: List[str] = []
    global_idx = 0

    for para in paragraphs:
        protected_para, anchors = _protect_anchors(para)
        sentences = _split_sentences_preserve(protected_para)
        out_sentences: List[str] = []

        for s in sentences:
            curr = s
            # Step 1: Syntactic restructuring (voice shift / adverbial fronting / modal frame)
            restructured, did_restructure = _apply_syntactic_restructuring(curr, mode=mode, seed=variation_seed, idx=global_idx)
            if did_restructure:
                curr = restructured
                changes_made.append(f"Restructured sentence clause order ({mode} mode)")

            # Step 2: Collocation-safe multi-word & lexical phrasing
            lex_hits = 0
            for pat, options in combined_rules:
                if re.search(pat, curr, flags=re.IGNORECASE):
                    choice = _pick_variant(options, variation_seed + lex_hits, global_idx)
                    def _case_rep(m: re.Match, rep: str = choice) -> str:
                        orig = m.group(0)
                        if orig[0].isupper() and rep:
                            return rep[0].upper() + rep[1:]
                        return rep
                    new_curr = re.sub(pat, _case_rep, curr, flags=re.IGNORECASE)
                    if new_curr != curr:
                        curr = new_curr
                        lex_hits += 1
            if lex_hits > 0:
                changes_made.append(f"Substituted {lex_hits} context-appropriate phrase(s) for {mode} tone")

            # Step 3: If sentence still unchanged, apply guarded WordNet adverb/adjective enrichment
            if curr.strip().lower() == s.strip().lower():
                wn_curr, did_wn = _wordnet_safe_adverb_adj_enrich(curr, seed=variation_seed + global_idx)
                if did_wn:
                    curr = wn_curr
                    changes_made.append("Applied WordNet context-checked vocabulary variation")

            curr = _restore_anchors(curr, anchors)
            curr = _post_polish_text(curr)
            out_sentences.append(curr)
            global_idx += 1

        # Step 4: Fluency / Formal inter-sentence transition smoothing when 2+ sentences exist
        if len(out_sentences) >= 2 and mode in ("Fluency", "Formal", "Creative"):
            second = out_sentences[1]
            connectors = {
                "Fluency": ["As a result, ", "Consequently, ", "In turn, "],
                "Formal": ["Consequently, ", "Accordingly, ", "As a result, "],
                "Creative": ["Because of this shift, ", "As a result, ", "Consequently, "],
            }
            if not re.match(r"^(?:As a result|Consequently|Accordingly|Today|Nowadays|At present|From |Wherever|No matter|Because )", second):
                conn = _pick_variant(connectors[mode], variation_seed, 1)
                low_second = second[0].lower() + second[1:] if not re.match(r"^(?:I\b|[A-Z]{2,})", second) else second
                out_sentences[1] = conn + low_second
                changes_made.append(f"Added smooth inter-sentence transition ({mode} mode)")

        rewritten_paragraphs.append(" ".join(out_sentences))

    final_text = "\n\n".join(rewritten_paragraphs)
    unique_changes = list(dict.fromkeys(changes_made)) or [f"Adjusted phrasing for {mode} mode"]
    return final_text, unique_changes


PARAPHRASE_MODE_PROMPTS = {
    "Standard": "Rewrite in a balanced, clear way using different sentence structures and varied vocabulary while keeping the exact meaning.",
    "Fluency": "Rewrite to maximize natural reading flow, grammatical smoothness, and seamless transitions between clauses.",
    "Formal": "Rewrite in a polished academic/professional register. Avoid casual contractions and slang while maintaining precision.",
    "Simple": "Rewrite in clear, straightforward everyday English using concise sentences and accessible vocabulary without losing any facts.",
    "Creative": "Rewrite with expressive sentence structures and fresh phrasing while strictly preserving all facts, names, dates, and numbers.",
}


def paraphrase_text(
    text: str,
    mode: str = "Standard",
    regenerate: bool = False,
    variation_seed: int = 0,
) -> Dict[str, Any]:
    """
    Context-aware Paraphraser across 5 modes (Standard, Fluency, Formal, Simple, Creative).
    Supports external OpenAI/Gemini with 7-point output validation + 1 retry, and a genuine
    context-aware local NLP restructuring pipeline when unconfigured.
    """
    t0 = time.perf_counter()
    if mode not in VALID_PARAPHRASE_MODES:
        raise ValueError(f"Unsupported paraphrasing mode '{mode}'. Valid modes: {', '.join(VALID_PARAPHRASE_MODES)}.")

    configured, provider = is_ai_service_configured()
    seed = int(variation_seed or 0) + (1 if regenerate and variation_seed == 0 else 0)
    mode_instruction = PARAPHRASE_MODE_PROMPTS[mode]

    # Case 1: External AI Provider Configured
    if configured:
        temp = min(0.95, 0.72 + (seed % 4) * 0.06)
        regen_clause = (
            f" Generate a fresh alternative variation (#{seed + 1}) with noticeably different sentence phrasing."
            if (regenerate or seed > 0)
            else ""
        )
        system_prompt = (
            f"You are TextWise Paraphraser operating in '{mode}' mode. {mode_instruction}{regen_clause} "
            f"Strictly preserve all numbers, percentages, dates, names, and technical terms. "
            f"Return ONLY the rewritten text with no introductory commentary or quotes."
        )
        res = generate_with_provider(text, system_prompt, temperature=temp)
        if not res.ok:
            # Provider failed (invalid key, timeout, rate limit, network, malformed) — never hide failure!
            exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "original_text": text,
                "paraphrased_text": "",
                "mode": mode,
                "original_word_count": count_words(text),
                "paraphrased_word_count": 0,
                "diff_segments": [],
                "engine_configured": True,
                "status": "failed",
                "provider_used": res.provider,
                "model_used": res.model,
                "validation_passed": False,
                "meaning_preserved": False,
                "validation_details": {"error_code": res.error_code},
                "changes_made": [],
                "warnings": [res.error_message or "External AI provider failed."],
                "can_retry": True,
                "variation_seed": seed,
                "execution_time_ms": exec_ms,
                "status_note": f"{res.provider} request failed ({res.error_code}): {res.error_message} Please retry or check your API configuration.",
            }

        val = validate_rewritten_output(text, res.text, target_mode=mode)
        if not val["passed"]:
            # Retry once with stronger restructuring instructions
            retry_prompt = (
                f"{system_prompt} IMPORTANT: Your previous attempt failed quality validation ({'; '.join(val['failure_reasons'])}). "
                f"You MUST restructure sentence syntax and vocabulary rather than keeping the original phrasing, while preserving all facts and numbers."
            )
            res_retry = generate_with_provider(text, retry_prompt, temperature=min(0.98, temp + 0.12))
            if res_retry.ok:
                val_retry = validate_rewritten_output(text, res_retry.text, target_mode=mode)
                if val_retry["passed"]:
                    res = res_retry
                    val = val_retry
                else:
                    # Second attempt also failed validation -> do not return original text as success
                    exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    return {
                        "original_text": text,
                        "paraphrased_text": "",
                        "mode": mode,
                        "original_word_count": count_words(text),
                        "paraphrased_word_count": 0,
                        "diff_segments": [],
                        "engine_configured": True,
                        "status": "failed",
                        "provider_used": res_retry.provider,
                        "model_used": res_retry.model,
                        "validation_passed": False,
                        "meaning_preserved": val_retry["meaning_preserved"],
                        "validation_details": val_retry,
                        "changes_made": [],
                        "warnings": val_retry["failure_reasons"] + val_retry["warnings"],
                        "can_retry": True,
                        "variation_seed": seed,
                        "execution_time_ms": exec_ms,
                        "status_note": f"A satisfactory {mode} rewrite could not be validated after retry ({'; '.join(val_retry['failure_reasons'])}). Please retry.",
                    }
            else:
                exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                return {
                    "original_text": text,
                    "paraphrased_text": "",
                    "mode": mode,
                    "original_word_count": count_words(text),
                    "paraphrased_word_count": 0,
                    "diff_segments": [],
                    "engine_configured": True,
                    "status": "failed",
                    "provider_used": res_retry.provider,
                    "model_used": res_retry.model,
                    "validation_passed": False,
                    "meaning_preserved": False,
                    "validation_details": val,
                    "changes_made": [],
                    "warnings": val["failure_reasons"] + [res_retry.error_message or "Retry request failed."],
                    "can_retry": True,
                    "variation_seed": seed,
                    "execution_time_ms": exec_ms,
                    "status_note": f"Initial output failed validation and retry failed ({res_retry.error_code}). Please retry.",
                }

        diff = reconstruct_word_diff(text, res.text)
        exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "original_text": text,
            "paraphrased_text": res.text,
            "mode": mode,
            "original_word_count": count_words(text),
            "paraphrased_word_count": count_words(res.text),
            "diff_segments": diff["segments_b"],
            "engine_configured": True,
            "status": "success",
            "provider_used": res.provider,
            "model_used": res.model,
            "validation_passed": True,
            "meaning_preserved": val["meaning_preserved"],
            "validation_details": val,
            "changes_made": [f"Context-aware {mode} rewrite generated via {res.provider} ({res.model})"],
            "warnings": val["warnings"],
            "can_retry": True,
            "variation_seed": seed,
            "execution_time_ms": exec_ms,
            "status_note": f"Rewritten using {res.provider} ({res.model}) in {mode} mode and verified by 7-point output validation.",
        }

    # Case 2: No external AI key configured -> Local Context-Aware NLP Restructuring Engine
    local_rewritten, changes_made = _local_paraphrase_pipeline(text, mode=mode, variation_seed=seed)
    val = validate_rewritten_output(text, local_rewritten, target_mode=mode)

    # If first seed produced insufficient variation, automatically try an alternate seed once
    if not val["passed"]:
        alt_rewritten, alt_changes = _local_paraphrase_pipeline(text, mode=mode, variation_seed=seed + 1)
        alt_val = validate_rewritten_output(text, alt_rewritten, target_mode=mode)
        if alt_val["passed"] or alt_val["token_change_pct"] > val["token_change_pct"]:
            local_rewritten, changes_made, val = alt_rewritten, alt_changes, alt_val

    exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if not val["passed"]:
        # Never present unchanged or invalid text as a successful rewrite
        return {
            "original_text": text,
            "paraphrased_text": "",
            "mode": mode,
            "original_word_count": count_words(text),
            "paraphrased_word_count": 0,
            "diff_segments": [],
            "engine_configured": False,
            "status": "failed",
            "provider_used": "Local Context-Aware NLP Engine",
            "model_used": "local-syntactic-wordnet-v2",
            "validation_passed": False,
            "meaning_preserved": val["meaning_preserved"],
            "validation_details": val,
            "changes_made": changes_made,
            "warnings": val["failure_reasons"] + [
                "Advanced AI rewriting is unavailable without an external API key. Configure OPENAI_API_KEY or GEMINI_API_KEY for arbitrary-domain rewriting."
            ],
            "can_retry": True,
            "variation_seed": seed,
            "execution_time_ms": exec_ms,
            "status_note": (
                "Local NLP engine could not generate a sufficiently distinct valid paraphrase for this short/specialized input. "
                "Configure OPENAI_API_KEY or GEMINI_API_KEY in backend/.env for full generative rewriting."
            ),
        }

    diff = reconstruct_word_diff(text, local_rewritten)
    return {
        "original_text": text,
        "paraphrased_text": local_rewritten,
        "mode": mode,
        "original_word_count": count_words(text),
        "paraphrased_word_count": count_words(local_rewritten),
        "diff_segments": diff["segments_b"],
        "engine_configured": False,
        "status": "success",
        "provider_used": "Local Context-Aware NLP Engine",
        "model_used": "local-syntactic-wordnet-v2",
        "validation_passed": True,
        "meaning_preserved": val["meaning_preserved"],
        "validation_details": val,
        "changes_made": changes_made,
        "warnings": val["warnings"],
        "can_retry": True,
        "variation_seed": seed,
        "execution_time_ms": exec_ms,
        "status_note": (
            f"External AI provider unconfigured; rewritten using Local Syntactic & WordNet Engine ({mode} mode, variation #{seed + 1}). "
            "Limitation: rule/collocation coverage is narrower than LLM models. Set OPENAI_API_KEY or GEMINI_API_KEY for full AI rewriting."
        ),
    }


# ===================== AI HUMANIZER (CONTEXT-AWARE ENGINE) =====================

DISCOURSE_TRANSFORMS: Dict[str, List[Tuple[str, List[str]]]] = {
    "Natural": [
        (r"^Furthermore,\s*it is important to note that\s+", ["Beyond that, ", "It's also worth noting that ", "Another key point is that "]),
        (r"^It is important to note that\s+", ["Worth keeping in mind is that ", "Notably, ", "One key detail is that "]),
        (r"^Furthermore,\s*", ["Also, ", "On top of that, ", "Beyond this, "]),
        (r"^Moreover,\s*", ["Even more importantly, ", "Plus, ", "In the same vein, "]),
        (r"^Additionally,\s*", ["On top of that, ", "Alongside this, ", "Another point is that "]),
        (r"^Consequently,\s*", ["As a result, ", "Because of this, ", "That means "]),
        (r"^In conclusion,\s*", ["All told, ", "Taken together, ", "Looking at the full picture, "]),
        (r"^In summary,\s*", ["Putting it together, ", "To wrap up, ", "Overall, "]),
        (r"^Therefore,\s*", ["So, ", "For that reason, ", "Because of this, "]),
    ],
    "Conversational": [
        (r"^Furthermore,\s*it is important to note that\s+", ["Here's the thing: ", "On top of that, ", "Another thing to keep in mind is that "]),
        (r"^It is important to note that\s+", ["Here's what matters: ", "Keep in mind that ", "The key takeaway is that "]),
        (r"^Furthermore,\s*", ["Plus, ", "And here's another thing — ", "On top of that, "]),
        (r"^Moreover,\s*", ["What's more, ", "Even better, ", "And honestly, "]),
        (r"^Additionally,\s*", ["Also, ", "Plus, ", "Along with that, "]),
        (r"^Consequently,\s*", ["So naturally, ", "That's why ", "Because of that, "]),
        (r"^In conclusion,\s*", ["At the end of the day, ", "To put it simply, ", "Wrapping things up, "]),
        (r"^In summary,\s*", ["Bottom line: ", "Long story short, ", "To sum it up, "]),
        (r"^Therefore,\s*", ["So ", "That means ", "Because of this, "]),
    ],
    "Clear": [
        (r"^Furthermore,\s*it is important to note that\s+", ["", "Notably, ", "Directly put: "]),
        (r"^It is important to note that\s+", ["", "Notably, ", "Key point: "]),
        (r"^Furthermore,\s*", ["", "Also, ", "Next, "]),
        (r"^Moreover,\s*", ["", "In addition, ", "Second, "]),
        (r"^Additionally,\s*", ["Also, ", "", "Next, "]),
        (r"^Consequently,\s*", ["As a result, ", "So, ", "This means "]),
        (r"^In conclusion,\s*", ["In short, ", "To sum up, ", "Overall, "]),
        (r"^In summary,\s*", ["In short, ", "Overall, ", "To summarize, "]),
        (r"^Therefore,\s*", ["So, ", "As a result, ", "Hence, "]),
    ],
    "Professional": [
        (r"^Furthermore,\s*it is important to note that\s+", ["A critical consideration is that ", "Equally important, ", "Notably, "]),
        (r"^It is important to note that\s+", ["Notably, ", "A key consideration is that ", "Importantly, "]),
        (r"^Furthermore,\s*", ["In addition, ", "Equally relevant, ", "Building on this, "]),
        (r"^Moreover,\s*", ["Further reinforcing this, ", "Beyond that, ", "In parallel, "]),
        (r"^Additionally,\s*", ["Complementing this, ", "Alongside this factor, ", "In addition, "]),
        (r"^Consequently,\s*", ["Accordingly, ", "As a direct result, ", "In turn, "]),
        (r"^In conclusion,\s*", ["Taken together, ", "Ultimately, ", "In summary, "]),
        (r"^In summary,\s*", ["Collectively, ", "Overall, ", "To summarize, "]),
        (r"^Therefore,\s*", ["Accordingly, ", "For this reason, ", "As a result, "]),
    ],
}

STYLE_PHRASE_REWRITES: Dict[str, List[Tuple[str, List[str]]]] = {
    "Natural": [
        (r"\bin order to\b", ["to", "so it can"]),
        (r"\bdue to the fact that\b", ["because", "since"]),
        (r"\ba wide range of\b", ["many different", "a variety of"]),
        (r"\bplays a crucial role in\b", ["heavily shapes", "is central to", "drives"]),
        (r"\bfacilitates superior results\b", ["delivers stronger results", "leads to better outcomes", "produces higher-quality results"]),
        (r"\bfacilitates\b", ["supports", "helps drive", "enables"]),
        (r"\bdemonstrates optimal efficiency\b", ["runs with high efficiency", "achieves strong efficiency", "performs efficiently"]),
        (r"\bdemonstrates\b", ["shows", "reveals", "highlights"]),
        (r"\butilizes\b", ["uses", "relies on", "draws on"]),
        (r"\butilize\b", ["use", "rely on", "apply"]),
        (r"\bunder typical processing constraints\b", ["within everyday workload limits", "under normal system limits", "in standard operating conditions"]),
        (r"\bprocess data\b", ["handle data", "work through data", "analyze information"]),
        (r"\bcomputational framework\b", ["computing framework", "software framework", "processing system"]),
        (r"\balgorithmic complexity\b", ["algorithmic scaling", "an algorithm's runtime", "computational cost"]),
        (r"\bnumerous\b", ["many", "several", "a handful of"]),
        (r"\bsubstantial\b", ["meaningful", "significant", "clear"]),
        (r"\bcommence\b", ["start", "kick off", "begin"]),
        (r"\bsubsequently\b", ["later on", "after that", "then"]),
    ],
    "Conversational": [
        (r"\bin order to\b", ["just to", "to"]),
        (r"\bdue to the fact that\b", ["because", "since"]),
        (r"\ba wide range of\b", ["all sorts of", "plenty of"]),
        (r"\bplays a crucial role in\b", ["makes a huge difference in", "is at the heart of"]),
        (r"\bfacilitates superior results\b", ["gives you much better results", "brings out way stronger outcomes", "delivers noticeably better results"]),
        (r"\bfacilitates\b", ["helps make possible", "powers", "opens up"]),
        (r"\bdemonstrates optimal efficiency\b", ["stays remarkably fast and efficient", "works smoothly without wasting effort", "hits peak efficiency"]),
        (r"\bdemonstrates\b", ["shows", "makes clear", "proves"]),
        (r"\butilizes\b", ["uses", "taps into", "leans on"]),
        (r"\butilize\b", ["use", "tap into", "rely on"]),
        (r"\bunder typical processing constraints\b", ["even under everyday system limits", "when hardware and time are limited", "during normal day-to-day runs"]),
        (r"\bprocess data\b", ["crunch numbers and text", "handle information", "work through data"]),
        (r"\bcomputational framework\b", ["computing setup", "software setup", "system"]),
        (r"\balgorithmic complexity\b", ["algorithm scaling", "the algorithm's workload", "computational complexity"]),
        (r"\bnumerous\b", ["plenty of", "lots of", "a bunch of"]),
        (r"\bsubstantial\b", ["big", "real", "solid"]),
        (r"\bcommence\b", ["kick off", "start", "get going on"]),
        (r"\bsubsequently\b", ["after that", "next up", "later"]),
    ],
    "Clear": [
        (r"\bin order to\b", ["to"]),
        (r"\bdue to the fact that\b", ["because"]),
        (r"\bat this point in time\b|\bat the present moment\b", ["now"]),
        (r"\bhas the ability to\b|\bis able to\b", ["can"]),
        (r"\ba wide range of\b", ["diverse", "many"]),
        (r"\bplays a crucial role in\b", ["directly drives", "is vital to"]),
        (r"\bfacilitates superior results\b", ["produces better results", "delivers stronger outcomes"]),
        (r"\bfacilitates\b", ["enables", "produces"]),
        (r"\bdemonstrates optimal efficiency\b", ["runs at peak efficiency", "performs efficiently"]),
        (r"\bdemonstrates\b", ["shows", "proves"]),
        (r"\butilizes\b", ["uses"]),
        (r"\butilize\b", ["use"]),
        (r"\bunder typical processing constraints\b", ["within normal system limits", "under standard limits"]),
        (r"\bprocess data\b", ["handle data", "analyze data"]),
        (r"\bcomputational framework\b", ["framework", "computing system"]),
        (r"\bmake a decision\b", ["decide"]),
        (r"\bconduct an analysis of\b", ["analyze"]),
        (r"\bnumerous\b", ["many", "several"]),
        (r"\bsubstantial\b", ["major", "large"]),
        (r"\bcommence\b", ["begin", "start"]),
        (r"\bsubsequently\b", ["then", "later"]),
    ],
    "Professional": [
        (r"\bin order to\b", ["to", "so as to"]),
        (r"\bdue to the fact that\b", ["because", "given that"]),
        (r"\ba lot of\b|\blots of\b", ["substantial", "considerable"]),
        (r"\bfacilitates superior results\b", ["delivers stronger outcomes", "drives superior performance", "yields higher-value results"]),
        (r"\bfacilitates\b", ["enables", "supports", "advances"]),
        (r"\bdemonstrates optimal efficiency\b", ["achieves peak operational efficiency", "maintains strong efficiency", "operates with high efficiency"]),
        (r"\bdemonstrates\b", ["illustrates", "establishes", "confirms"]),
        (r"\butilizes\b", ["employs", "applies", "leverages"]),
        (r"\butilize\b", ["employ", "apply", "leverage"]),
        (r"\bunder typical processing constraints\b", ["within standard operational constraints", "under normal resource limits"]),
        (r"\bprocess data\b", ["evaluate data", "analyze structured inputs"]),
        (r"\bcomputational framework\b", ["computational architecture", "core processing framework"]),
        (r"\bget\b", ["achieve", "obtain"]),
        (r"\bcommence\b", ["initiate", "launch"]),
        (r"\bsubsequently\b", ["thereafter", "subsequently"]),
    ],
}

CONTRACTION_EXPAND = [
    (r"\bdon't\b", "do not"), (r"\bdoesn't\b", "does not"), (r"\bdidn't\b", "did not"),
    (r"\bcan't\b", "cannot"), (r"\bwon't\b", "will not"), (r"\bisn't\b", "is not"),
    (r"\baren't\b", "are not"), (r"\bit's\b", "it is"), (r"\bthat's\b", "that is"),
    (r"\bwe're\b", "we are"), (r"\bthey're\b", "they are"),
]

CONTRACTION_COLLAPSE = [
    (r"\bdo not\b", "don't"), (r"\bdoes not\b", "doesn't"), (r"\bdid not\b", "didn't"),
    (r"\bcannot\b", "can't"), (r"\bwill not\b", "won't"), (r"\bit is\b", "it's"),
    (r"\bthat is\b", "that's"), (r"\bwe are\b", "we're"), (r"\bthey are\b", "they're"),
]


def _local_humanize_pipeline(
    text: str,
    style: str,
    variation_seed: int = 0,
) -> Tuple[str, List[str]]:
    """
    Context-aware deterministic humanizing pipeline producing distinct stylistic
    outputs across Natural, Conversational, Clear, and Professional styles.
    """
    changes_made: List[str] = []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    if not paragraphs:
        paragraphs = [text.strip()]

    disc_rules = DISCOURSE_TRANSFORMS.get(style, DISCOURSE_TRANSFORMS["Natural"])
    phrase_rules = STYLE_PHRASE_REWRITES.get(style, STYLE_PHRASE_REWRITES["Natural"])
    general_rules = _GENERAL_SYNONYMS_BY_MODE.get(
        {"Natural": "Fluency", "Conversational": "Simple", "Clear": "Simple", "Professional": "Formal"}.get(style, "Standard"),
        [],
    )

    rewritten_paragraphs: List[str] = []
    sent_global_idx = 0

    for para in paragraphs:
        protected_para, anchors = _protect_anchors(para)
        sentences = _split_sentences_preserve(protected_para)
        new_sentences: List[str] = []

        for s in sentences:
            curr = s
            before = curr

            # 1. Discourse / robotic starter replacement
            for pat, options in disc_rules:
                if re.search(pat, curr, flags=re.IGNORECASE):
                    choice = _pick_variant(options, variation_seed, sent_global_idx)
                    curr = re.sub(pat, choice, curr, count=1, flags=re.IGNORECASE)
                    if curr:
                        curr = curr[0].upper() + curr[1:]
                    changes_made.append(f"Replaced formulaic sentence transition ({style} voice)")
                    break

            # 2. Syntactic restructuring when sentence matches active/modal/adverbial patterns
            restructured, did_restructure = _apply_syntactic_restructuring(
                curr,
                mode={"Natural": "Fluency", "Conversational": "Simple", "Clear": "Standard", "Professional": "Formal"}.get(style, "Standard"),
                seed=variation_seed,
                idx=sent_global_idx,
            )
            if did_restructure:
                curr = restructured
                changes_made.append(f"Varied sentence structure for {style} flow")

            # 3. Style-specific contextual phrase rewrites + general vocabulary tuning
            phrase_hits = 0
            for pat, options in (phrase_rules + general_rules):
                if re.search(pat, curr, flags=re.IGNORECASE):
                    choice = _pick_variant(options, variation_seed + phrase_hits, sent_global_idx)
                    def _apply_case(m: re.Match, rep: str = choice) -> str:
                        orig = m.group(0)
                        if orig[0].isupper() and rep:
                            return rep[0].upper() + rep[1:]
                        return rep
                    new_curr = re.sub(pat, _apply_case, curr, flags=re.IGNORECASE)
                    if new_curr != curr:
                        curr = new_curr
                        phrase_hits += 1
            if phrase_hits > 0:
                changes_made.append(f"Refined {phrase_hits} stiff/verbose phrase(s) for {style} tone")

            # 4. Voice contraction & sentence cadence shaping
            if style == "Conversational":
                for pat, rep in CONTRACTION_COLLAPSE:
                    if re.search(pat, curr, flags=re.IGNORECASE):
                        curr = re.sub(
                            pat,
                            lambda m, r=rep: (r[0].upper() + r[1:]) if m.group(0)[0].isupper() else r,
                            curr,
                            flags=re.IGNORECASE,
                        )
                        changes_made.append("Applied natural conversational contractions")
            elif style == "Professional":
                for pat, rep in CONTRACTION_EXPAND:
                    if re.search(pat, curr, flags=re.IGNORECASE):
                        curr = re.sub(
                            pat,
                            lambda m, r=rep: (r[0].upper() + r[1:]) if m.group(0)[0].isupper() else r,
                            curr,
                            flags=re.IGNORECASE,
                        )
                        changes_made.append("Expanded contractions for formal executive register")

            # 5. Split overly dense multi-clause sentences (>24 words) in Clear/Conversational
            if style in ("Clear", "Conversational") and len(curr.split()) > 24:
                split_m = re.search(r",\s+(which|while|whereas|and\s+(?:this|it|they))\s+", curr)
                if split_m:
                    idx = split_m.start()
                    first_half = curr[:idx].strip() + "."
                    rest_raw = curr[split_m.end():].strip()
                    second_half = ("This " + rest_raw) if split_m.group(1).lower() == "which" else (rest_raw[0].upper() + rest_raw[1:] if rest_raw else "")
                    if second_half:
                        curr = f"{first_half} {second_half}"
                        changes_made.append("Split dense multi-clause sentence for readability")

            # 6. Fallback guarded adverb/adjective enrichment if sentence still untouched
            if curr == before:
                wn_curr, did_wn = _wordnet_safe_adverb_adj_enrich(curr, seed=variation_seed + sent_global_idx)
                if did_wn:
                    curr = wn_curr
                    changes_made.append("Applied context-checked vocabulary variation")

            curr = _restore_anchors(curr, anchors)
            curr = _post_polish_text(curr)
            new_sentences.append(curr)
            sent_global_idx += 1

        if style == "Conversational" and len(new_sentences) >= 2 and variation_seed % 2 == 1:
            if not re.match(r"^(Honestly|Simply put|In practice|Put simply|Here's|On top|Plus|And |Keep in mind|The key|At the end|To put|Wrapping|Bottom line|Long story)", new_sentences[0]):
                first = new_sentences[0]
                if not first.startswith(("I ", "We ", "You ")):
                    new_sentences[0] = "Put simply, " + first[0].lower() + first[1:]
                    changes_made.append("Added natural conversational framing")

        rewritten_paragraphs.append(" ".join(new_sentences))

    final_text = "\n\n".join(rewritten_paragraphs)
    unique_changes = list(dict.fromkeys(changes_made)) or ["Adjusted phrasing for natural readability"]
    return final_text, unique_changes


def _evaluate_humanization_quality(original: str, rewritten: str) -> Dict[str, Any]:
    """Computes semantic preservation, readability delta, and lexical variation metrics."""
    if not rewritten.strip():
        return {
            "semantic_preservation_pct": 0.0,
            "readability_before": _compute_readability(original) or 50.0,
            "readability_after": 0.0,
            "readability_delta": 0.0,
            "repetition_before_pct": 0.0,
            "repetition_after_pct": 0.0,
            "lexical_variation_pct": 0.0,
            "identical_to_original": False,
        }
    _, lex_j, sem_pct = _sentence_semantic_similarity(original, rewritten)
    tfidf_sim = _compute_tfidf_cosine(original, rewritten)
    semantic_preservation = round(max(sem_pct, tfidf_sim), 1)
    read_before = _compute_readability(original) or 50.0
    read_after = _compute_readability(rewritten) or 50.0

    def _rep_rate(t: str) -> float:
        toks = re.findall(r"\b[a-z]+\b", t.lower())
        if len(toks) < 4:
            return 0.0
        bigrams = [tuple(toks[i:i + 2]) for i in range(len(toks) - 1)]
        return round((1.0 - len(set(bigrams)) / len(bigrams)) * 100.0, 1) if bigrams else 0.0

    rep_before = _rep_rate(original)
    rep_after = _rep_rate(rewritten)
    changed_ratio = round(100.0 - lex_j, 1) if original.strip() != rewritten.strip() else 0.0

    return {
        "semantic_preservation_pct": semantic_preservation,
        "readability_before": read_before,
        "readability_after": read_after,
        "readability_delta": round(read_after - read_before, 1),
        "repetition_before_pct": rep_before,
        "repetition_after_pct": rep_after,
        "lexical_variation_pct": changed_ratio,
        "identical_to_original": original.strip() == rewritten.strip(),
    }


HUMANIZER_STYLE_PROMPTS = {
    "Natural": "Use natural human rhythm, varied sentence lengths, smooth transitions, and clear balanced phrasing.",
    "Conversational": "Use a warm, approachable, everyday voice with natural contractions and simple direct sentences.",
    "Clear": "Eliminate jargon, filler, and redundant clauses; split dense sentences into crisp, direct statements.",
    "Professional": "Use polished, authoritative, concise business/academic prose without robotic transitions or casual slang.",
}


def humanize_text(
    text: str,
    style: str = "Natural",
    regenerate: bool = False,
    variation_seed: int = 0,
) -> Dict[str, Any]:
    """
    Context-aware AI Humanizer across Natural, Conversational, Clear, and Professional styles.
    Validates every generated output, retries once on weak LLM rewrites, and never returns
    unchanged input as a successful humanization.
    """
    t0 = time.perf_counter()
    if style not in VALID_HUMANIZER_STYLES:
        raise ValueError(f"Unsupported humanizer style '{style}'. Valid styles: {', '.join(VALID_HUMANIZER_STYLES)}.")

    configured, provider = is_ai_service_configured()
    seed = int(variation_seed or 0) + (1 if regenerate and variation_seed == 0 else 0)
    style_desc = HUMANIZER_STYLE_PROMPTS[style]

    humanizer_disclaimer = (
        "TextWise refines clarity, sentence rhythm, and vocabulary while preserving factual accuracy. "
        "No humanizer can or should guarantee bypassing AI detectors or concealing authorship."
    )

    if configured:
        temp = min(0.95, 0.74 + (seed % 4) * 0.06)
        regen_hint = (
            f" Produce a fresh alternative phrasing (variation #{seed + 1}) distinct from standard phrasing."
            if (regenerate or seed > 0)
            else ""
        )
        system_prompt = (
            f"You are TextWise AI Humanizer operating in '{style}' style. {style_desc}{regen_hint} "
            f"Restructure robotic sentences naturally while strictly preserving all facts, numbers, dates, names, and technical terms. "
            f"Return ONLY the rewritten text with no introductory commentary."
        )
        res = generate_with_provider(text, system_prompt, temperature=temp)
        if not res.ok:
            exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                "original_text": text,
                "humanized_text": "",
                "style": style,
                "original_word_count": count_words(text),
                "humanized_word_count": 0,
                "diff_segments": [],
                "engine_configured": True,
                "engine_used": f"{res.provider} ({res.model})",
                "status": "failed",
                "provider_used": res.provider,
                "model_used": res.model,
                "validation_passed": False,
                "meaning_preserved": False,
                "validation_details": {"error_code": res.error_code},
                "changes_made": [],
                "warnings": [res.error_message or "External AI provider failed."],
                "can_retry": True,
                "quality_metrics": _evaluate_humanization_quality(text, ""),
                "variation_seed": seed,
                "execution_time_ms": exec_ms,
                "status_note": f"{res.provider} request failed ({res.error_code}): {res.error_message} Please retry or check your API configuration.",
                "disclaimer": humanizer_disclaimer,
            }

        val = validate_rewritten_output(text, res.text, target_mode=style)
        if not val["passed"]:
            retry_prompt = (
                f"{system_prompt} CRITICAL: Your previous output failed validation ({'; '.join(val['failure_reasons'])}). "
                f"Restructure sentence syntax and transitions meaningfully while preserving every number, date, and technical term."
            )
            res_retry = generate_with_provider(text, retry_prompt, temperature=min(0.98, temp + 0.12))
            if res_retry.ok:
                val_retry = validate_rewritten_output(text, res_retry.text, target_mode=style)
                if val_retry["passed"]:
                    res = res_retry
                    val = val_retry
                else:
                    exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    return {
                        "original_text": text,
                        "humanized_text": "",
                        "style": style,
                        "original_word_count": count_words(text),
                        "humanized_word_count": 0,
                        "diff_segments": [],
                        "engine_configured": True,
                        "engine_used": f"{res_retry.provider} ({res_retry.model})",
                        "status": "failed",
                        "provider_used": res_retry.provider,
                        "model_used": res_retry.model,
                        "validation_passed": False,
                        "meaning_preserved": val_retry["meaning_preserved"],
                        "validation_details": val_retry,
                        "changes_made": [],
                        "warnings": val_retry["failure_reasons"] + val_retry["warnings"],
                        "can_retry": True,
                        "quality_metrics": _evaluate_humanization_quality(text, ""),
                        "variation_seed": seed,
                        "execution_time_ms": exec_ms,
                        "status_note": f"A satisfactory {style} rewrite could not be validated after retry ({'; '.join(val_retry['failure_reasons'])}). Please retry.",
                        "disclaimer": humanizer_disclaimer,
                    }
            else:
                exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                return {
                    "original_text": text,
                    "humanized_text": "",
                    "style": style,
                    "original_word_count": count_words(text),
                    "humanized_word_count": 0,
                    "diff_segments": [],
                    "engine_configured": True,
                    "engine_used": f"{res_retry.provider} ({res_retry.model})",
                    "status": "failed",
                    "provider_used": res_retry.provider,
                    "model_used": res_retry.model,
                    "validation_passed": False,
                    "meaning_preserved": False,
                    "validation_details": val,
                    "changes_made": [],
                    "warnings": val["failure_reasons"] + [res_retry.error_message or "Retry failed."],
                    "can_retry": True,
                    "quality_metrics": _evaluate_humanization_quality(text, ""),
                    "variation_seed": seed,
                    "execution_time_ms": exec_ms,
                    "status_note": f"Initial output failed validation and retry failed ({res_retry.error_code}). Please retry.",
                    "disclaimer": humanizer_disclaimer,
                }

        diff = reconstruct_word_diff(text, res.text)
        quality = _evaluate_humanization_quality(text, res.text)
        exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "original_text": text,
            "humanized_text": res.text,
            "style": style,
            "original_word_count": count_words(text),
            "humanized_word_count": count_words(res.text),
            "diff_segments": diff["segments_b"],
            "engine_configured": True,
            "engine_used": f"{res.provider} ({res.model})",
            "status": "success",
            "provider_used": res.provider,
            "model_used": res.model,
            "validation_passed": True,
            "meaning_preserved": val["meaning_preserved"],
            "validation_details": val,
            "changes_made": [f"Context-aware {style} rewriting via {res.provider} ({res.model})"],
            "warnings": val["warnings"],
            "can_retry": True,
            "quality_metrics": quality,
            "variation_seed": seed,
            "execution_time_ms": exec_ms,
            "status_note": f"Generated {style} rewrite using {res.provider} ({res.model}) and passed 7-point output validation.",
            "disclaimer": humanizer_disclaimer,
        }

    # Unconfigured external AI -> Local Context-Aware NLP Humanizer Pipeline
    humanized_local, changes_made = _local_humanize_pipeline(text, style=style, variation_seed=seed)
    val = validate_rewritten_output(text, humanized_local, target_mode=style)

    if not val["passed"]:
        alt_local, alt_changes = _local_humanize_pipeline(text, style=style, variation_seed=seed + 1)
        alt_val = validate_rewritten_output(text, alt_local, target_mode=style)
        if alt_val["passed"] or alt_val["token_change_pct"] > val["token_change_pct"]:
            humanized_local, changes_made, val = alt_local, alt_changes, alt_val

    exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if not val["passed"]:
        return {
            "original_text": text,
            "humanized_text": "",
            "style": style,
            "original_word_count": count_words(text),
            "humanized_word_count": 0,
            "diff_segments": [],
            "engine_configured": False,
            "engine_used": "TextWise Local Context-Aware NLP Humanizer",
            "status": "failed",
            "provider_used": "Local Context-Aware NLP Engine",
            "model_used": "local-syntactic-wordnet-v2",
            "validation_passed": False,
            "meaning_preserved": val["meaning_preserved"],
            "validation_details": val,
            "changes_made": changes_made,
            "warnings": val["failure_reasons"] + [
                "Advanced AI rewriting is unavailable without an external API key. Configure OPENAI_API_KEY or GEMINI_API_KEY in backend/.env."
            ],
            "can_retry": True,
            "quality_metrics": _evaluate_humanization_quality(text, ""),
            "variation_seed": seed,
            "execution_time_ms": exec_ms,
            "status_note": (
                "Local NLP engine could not produce a sufficiently distinct valid rewrite for this input. "
                "Configure OPENAI_API_KEY or GEMINI_API_KEY to enable generative AI humanization."
            ),
            "disclaimer": humanizer_disclaimer,
        }

    diff = reconstruct_word_diff(text, humanized_local)
    quality = _evaluate_humanization_quality(text, humanized_local)
    return {
        "original_text": text,
        "humanized_text": humanized_local,
        "style": style,
        "original_word_count": count_words(text),
        "humanized_word_count": count_words(humanized_local),
        "diff_segments": diff["segments_b"],
        "engine_configured": False,
        "engine_used": "TextWise Local Context-Aware NLP Humanizer",
        "status": "success",
        "provider_used": "Local Context-Aware NLP Engine",
        "model_used": "local-syntactic-wordnet-v2",
        "validation_passed": True,
        "meaning_preserved": val["meaning_preserved"],
        "validation_details": val,
        "changes_made": changes_made,
        "warnings": val["warnings"],
        "can_retry": True,
        "quality_metrics": quality,
        "variation_seed": seed,
        "execution_time_ms": exec_ms,
        "status_note": (
            f"External AI provider unconfigured; rewritten using Local Context-Aware NLP Humanizer ({style} style, variation #{seed + 1}). "
            "Limitation: rule/collocation coverage is narrower than LLM models. Set OPENAI_API_KEY or GEMINI_API_KEY for full AI rewriting."
        ),
        "disclaimer": humanizer_disclaimer,
    }


# ===================== AI DETECTOR (INDEPENDENT 14-FEATURE ENGINE) =====================

AI_DISCOURSE_MARKERS = [
    "furthermore", "moreover", "additionally", "consequently", "nevertheless",
    "nonetheless", "in conclusion", "in summary", "it is important to note",
    "it is worth noting", "plays a crucial role", "plays a pivotal role",
    "a wide range of", "in today's", "in modern", "exhibits high",
    "underscores the", "multifaceted", "delve into", "tapestry", "landscape",
    "comprehensive", "notably", "subsequently", "thereby", "facilitates",
    "optimal efficiency", "structural consistency", "predictable syntactic",
    "across large", "in addition,",
]

HUMAN_VOICE_MARKERS = re.compile(
    r"\b(?:I'm|I've|I'll|I'd|don't|doesn't|didn't|can't|won't|isn't|aren't|wasn't|weren't|it's|that's|there's|you're|we're|they're|honestly|actually|frankly|weird|pretty|kinda|sorta|stuff|thing|yeah|oops|wow)\b",
    re.IGNORECASE,
)


def _sentence_opener_signature(sentence: str) -> str:
    low = sentence.strip().lower()
    first = re.sub(r"[^\w]", "", low.split()[0]) if low.split() else ""
    if first in ("furthermore", "moreover", "additionally", "consequently", "however", "therefore", "nevertheless", "subsequently", "notably", "overall"):
        return f"TRANSITION:{first}"
    if low.startswith(("in conclusion", "in addition", "in summary", "it is important", "it is worth", "as a result", "on the other hand")):
        return "TRANSITION_PHRASE"
    if first in ("the", "a", "an", "this", "these", "that", "those"):
        return "DET_NP"
    if first in ("i", "we", "you", "they", "he", "she"):
        return "PRONOUN"
    if first in ("although", "though", "because", "since", "while", "when", "if"):
        return "SUBORDINATE"
    return f"OTHER:{first[:4]}"


def analyze_ai_patterns(text: str) -> Dict[str, Any]:
    """
    Independent 14-feature quantitative linguistic analyzer.
    Evaluates the submitted text purely on its own statistical & structural properties;
    never checks origin, never rewards TextWise outputs, and never forces 0%.
    """
    configured, _ = is_ai_service_configured()

    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    if not raw_sentences:
        raw_sentences = [text.strip()]

    words = re.findall(r"\b\w+(?:'\w+)?\b", text.lower())
    word_count = len(words)
    n_sents = len(raw_sentences)

    sent_lengths = [max(1, len(re.findall(r"\b\w+(?:'\w+)?\b", s))) for s in raw_sentences]
    avg_len = sum(sent_lengths) / n_sents
    variance = sum((l - avg_len) ** 2 for l in sent_lengths) / n_sents
    std_dev = math.sqrt(variance)
    burstiness = round(std_dev / (avg_len + 1e-5), 2)

    sorted_lens = sorted(sent_lengths)
    q1 = sorted_lens[max(0, len(sorted_lens) // 4)]
    q3 = sorted_lens[min(len(sorted_lens) - 1, (3 * len(sorted_lens)) // 4)]
    sent_iqr = q3 - q1

    if word_count > 0:
        freq: Dict[str, int] = {}
        for w in words:
            freq[w] = freq.get(w, 0) + 1
        unique_count = len(freq)
        root_ttr = unique_count / math.sqrt(word_count)
        hapax = sum(1 for c in freq.values() if c == 1) / unique_count
        lexical_diversity = round(min(100.0, (root_ttr / 8.0) * 65.0 + hapax * 35.0), 1)
        entropy = -sum((c / word_count) * math.log2(c / word_count) for c in freq.values())
        perplexity_score = round(min(100.0, entropy * 12.0), 1)
    else:
        lexical_diversity = 50.0
        perplexity_score = 50.0
        hapax = 0.5

    if word_count >= 6:
        bigrams = [tuple(words[i:i + 2]) for i in range(word_count - 1)]
        trigrams = [tuple(words[i:i + 3]) for i in range(word_count - 2)]
        bigram_rep = 1.0 - (len(set(bigrams)) / len(bigrams))
        trigram_rep = (1.0 - (len(set(trigrams)) / len(trigrams))) if trigrams else 0.0
        repetition_score = round(min(100.0, (bigram_rep * 140.0 + trigram_rep * 180.0)), 1)
    else:
        bigram_rep = 0.0
        trigram_rep = 0.0
        repetition_score = 0.0

    openers = [_sentence_opener_signature(s) for s in raw_sentences]
    opener_diversity = len(set(openers)) / n_sents if n_sents > 0 else 1.0
    trans_openers = sum(1 for op in openers if op.startswith("TRANSITION"))
    punct_variety = len(set(re.findall(r"[!?;:—\-()]", text)))
    structure_variation = round(min(100.0, opener_diversity * 60.0 + min(4, punct_variety) * 8.0 + min(15, sent_iqr) * 1.2), 1)

    low_text = text.lower()
    marker_hits = sum(len(re.findall(r"\b" + re.escape(m.rstrip(",")), low_text)) for m in AI_DISCOURSE_MARKERS)
    transition_density = round((marker_hits / max(1, word_count)) * 100.0, 2)

    human_voice_hits = len(HUMAN_VOICE_MARKERS.findall(text))
    expressive_punct_hits = len(re.findall(r"[!?—()]", text))
    human_voice_density = (human_voice_hits + expressive_punct_hits) / max(1, n_sents)

    readability = _compute_readability(text) or 55.0
    complexity_score = round(max(0.0, min(100.0, 100.0 - readability)), 1)

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", text.strip()) if p.strip()]
    if len(paragraphs) >= 2:
        p_lens = [max(1, count_words(p)) for p in paragraphs]
        p_mean = sum(p_lens) / len(p_lens)
        p_std = math.sqrt(sum((x - p_mean) ** 2 for x in p_lens) / len(p_lens))
        p_cv = p_std / (p_mean + 1e-5)
        paragraph_consistency = round(max(0.0, min(100.0, (1.0 - min(1.0, p_cv)) * 100.0)), 1)
    else:
        paragraph_consistency = 50.0

    insufficient_data = word_count < 35 or n_sents < 3
    insufficient_warning = (
        f"Short input ({word_count} words, {n_sents} sentence(s)): statistical rhythm, burstiness, and repetition metrics require >= 40 words and >= 3 sentences for reliable pattern separation."
        if insufficient_data
        else None
    )

    score = 42.0
    if n_sents >= 3:
        if burstiness < 0.22:
            score += 22.0
        elif burstiness < 0.35:
            score += 12.0
        elif burstiness > 0.55:
            score -= 18.0
        elif burstiness > 0.42:
            score -= 8.0

    if transition_density >= 6.0:
        score += 24.0
    elif transition_density >= 3.0:
        score += 14.0
    elif transition_density >= 1.5:
        score += 6.0
    elif transition_density == 0.0:
        score -= 6.0

    if n_sents >= 3 and trans_openers >= 2 and (trans_openers / n_sents) >= 0.5:
        score += 14.0
    elif structure_variation >= 72.0:
        score -= 10.0

    if repetition_score >= 22.0:
        score += 10.0
    elif lexical_diversity >= 75.0 and repetition_score < 8.0:
        score -= 10.0

    if human_voice_density >= 0.8:
        score -= 22.0
    elif human_voice_density >= 0.35:
        score -= 12.0

    if insufficient_data:
        score = 50.0 + (score - 50.0) * 0.45
        ai_prob = round(max(22.0, min(72.0, score)), 1)
    else:
        ai_prob = round(max(6.0, min(92.0, score)), 1)

    human_likelihood = round(100.0 - ai_prob, 1)

    sentence_analyses: List[Dict[str, Any]] = []
    seen_bigrams: set = set()
    for idx, s in enumerate(raw_sentences):
        s_words = re.findall(r"\b\w+(?:'\w+)?\b", s.lower())
        s_wc = len(s_words)
        s_score = 38.0
        reasons: List[str] = []

        s_low = s.lower()
        matched_markers = [m for m in AI_DISCOURSE_MARKERS if re.search(r"\b" + re.escape(m.rstrip(",")), s_low)]
        if matched_markers:
            s_score += min(28.0, 14.0 * len(matched_markers))
            reasons.append(f"Formulaic transition/template phrasing ({matched_markers[0]})")

        if n_sents >= 3 and abs(s_wc - avg_len) <= 2.5 and burstiness < 0.35:
            s_score += 14.0
            reasons.append(f"Uniform length ({s_wc} words) near uniform document mean ({avg_len:.1f})")

        op = openers[idx]
        if idx > 0 and (op == openers[idx - 1] or (op.startswith("TRANSITION") and openers[idx - 1].startswith("TRANSITION"))):
            s_score += 12.0
            reasons.append("Repetitive sentence-opening template across consecutive sentences")

        s_bigrams = {tuple(s_words[i:i + 2]) for i in range(max(0, s_wc - 1))}
        overlap_bg = s_bigrams & seen_bigrams
        if len(overlap_bg) >= 2:
            s_score += 10.0
            reasons.append("Reuses multi-word phrase patterns from earlier sentences")
        seen_bigrams |= s_bigrams

        if HUMAN_VOICE_MARKERS.search(s) or re.search(r"[!?—]", s):
            s_score -= 22.0
            reasons.append("Natural conversational voice, contraction, or expressive punctuation")
        if re.search(r"\b\d+(?:\.\d+)?%?\b", s):
            s_score -= 6.0
            reasons.append("Contains concrete numerical/factual detail")
        if not reasons:
            reasons.append("Balanced syntactic structure without strong synthetic markers")

        if s_words:
            sf: Dict[str, int] = {}
            for w in s_words:
                sf[w] = sf.get(w, 0) + 1
            s_ent = -sum((c / s_wc) * math.log2(c / s_wc) for c in sf.values())
            s_perp = round(min(100.0, s_ent * 13.0), 1)
        else:
            s_perp = perplexity_score

        s_prob = round(max(8.0, min(92.0, 0.65 * s_score + 0.35 * ai_prob)), 1)
        if insufficient_data:
            s_prob = round(max(20.0, min(72.0, s_prob)), 1)

        sentence_analyses.append({
            "sentence": s,
            "ai_probability": s_prob,
            "is_flagged": s_prob >= 60.0 and not insufficient_data,
            "label": "AI-like" if s_prob >= 62.0 else ("Human-like" if s_prob <= 42.0 else "Mixed"),
            "perplexity": s_perp,
            "burstiness": burstiness,
            "word_count": s_wc,
            "reasons": reasons,
            "structural_pattern": op,
        })

    paragraph_analyses: List[Dict[str, Any]] = []
    for p_idx, p in enumerate(paragraphs):
        p_sents = _split_sentences_preserve(p)
        p_wc = count_words(p)
        p_lens = [max(1, count_words(ps)) for ps in p_sents]
        p_mean = sum(p_lens) / len(p_lens) if p_lens else 0.0
        p_std = math.sqrt(sum((x - p_mean) ** 2 for x in p_lens) / len(p_lens)) if p_lens else 0.0
        p_burst = round(p_std / (p_mean + 1e-5), 2)
        p_markers = sum(len(re.findall(r"\b" + re.escape(m.rstrip(",")), p.lower())) for m in AI_DISCOURSE_MARKERS)
        paragraph_analyses.append({
            "paragraph_index": p_idx + 1,
            "excerpt": p[:140] + ("..." if len(p) > 140 else ""),
            "word_count": p_wc,
            "sentence_count": len(p_sents),
            "burstiness": p_burst,
            "transition_marker_count": p_markers,
            "pattern": "Synthetic indicators" if (p_markers >= 2 or (len(p_sents) >= 3 and p_burst < 0.25)) else "Balanced / Human-like",
        })

    if insufficient_data:
        classification = "Insufficient Data / Inconclusive"
        confidence = "Low (Short Text)"
        uncertainty_margin = 25.0
    elif ai_prob >= 70.0:
        classification = "Likely AI-Patterned Prose"
        confidence = "Moderate (Multi-Feature Heuristic)"
        uncertainty_margin = 14.0
    elif ai_prob >= 48.0:
        classification = "Mixed / Borderline Pattern"
        confidence = "Low (Borderline)"
        uncertainty_margin = 18.0
    else:
        classification = "Likely Human-Authored Pattern"
        confidence = "Moderate (Multi-Feature Heuristic)"
        uncertainty_margin = 14.0

    predictability_indicators = [
        {"name": "Burstiness (Sentence Length Variance)", "value": burstiness, "signal": "Synthetic-leaning (uniform)" if burstiness < 0.32 else ("Human-leaning (varied)" if burstiness > 0.45 else "Neutral")},
        {"name": "Formulaic Transition Density", "value": f"{transition_density}/100w", "signal": "Elevated template markers" if transition_density >= 2.5 else "Low / Natural"},
        {"name": "Lexical Diversity (Guiraud + Hapax)", "value": f"{lexical_diversity}/100", "signal": "Rich vocabulary" if lexical_diversity >= 65 else "Narrow / Repetitive"},
        {"name": "N-gram Repetition Score", "value": f"{repetition_score}%", "signal": "Elevated phrase repetition" if repetition_score >= 15 else "Low repetition"},
        {"name": "Syntactic Structure Variation", "value": f"{structure_variation}/100", "signal": "Varied sentence patterns" if structure_variation >= 60 else "Uniform templates"},
    ]

    human_indicators: List[str] = []
    if burstiness > 0.45:
        human_indicators.append(f"Natural sentence rhythm variation (burstiness {burstiness}, IQR {sent_iqr} words).")
    if human_voice_hits > 0:
        human_indicators.append(f"Contains {human_voice_hits} conversational/personal voice token(s) or contractions.")
    if expressive_punct_hits > 0:
        human_indicators.append(f"Uses varied expressive punctuation ({expressive_punct_hits} instance(s) of !, ?, —, or parentheses).")
    if lexical_diversity >= 68.0:
        human_indicators.append(f"Strong lexical diversity ({lexical_diversity}/100) with minimal phrase repetition ({repetition_score}%).")
    if not human_indicators:
        human_indicators.append("Limited informal voice or rhythm variance detected; formal prose can share this trait.")

    summary_parts = [
        f"Evaluated {word_count} words across {n_sents} sentence(s) and {len(paragraphs)} paragraph(s).",
        f"Burstiness is {burstiness} (avg {avg_len:.1f} words/sentence), lexical diversity is {lexical_diversity}/100, and formulaic transition density is {transition_density} per 100 words.",
    ]
    if insufficient_data:
        summary_parts.append("Because the input is brief, confidence is deliberately capped as inconclusive.")
    elif ai_prob >= 65:
        summary_parts.append("Elevated transition-template density and uniform sentence cadence contribute most to the synthetic-pattern estimate.")
    elif ai_prob <= 40:
        summary_parts.append("Varied sentence cadence, natural voice cues, and organic structure align with human-authored writing.")
    else:
        summary_parts.append("Mixed signals: formal structure overlaps with traits seen in both edited human prose and AI drafts.")

    return {
        "overall_ai_probability": ai_prob,
        "human_likelihood": human_likelihood,
        "uncertainty_margin": uncertainty_margin,
        "classification": classification,
        "confidence_level": confidence,
        "insufficient_data": insufficient_data,
        "insufficient_data_warning": insufficient_warning,
        "sentences": sentence_analyses,
        "word_count": word_count,
        "perplexity_score": perplexity_score,
        "burstiness_score": burstiness,
        "lexical_diversity_score": lexical_diversity,
        "repetition_score": repetition_score,
        "transition_density": transition_density,
        "structure_variation_score": structure_variation,
        "complexity_score": complexity_score,
        "paragraph_consistency_score": paragraph_consistency,
        "predictability_indicators": predictability_indicators,
        "human_indicators": human_indicators,
        "paragraph_analyses": paragraph_analyses,
        "analysis_summary": " ".join(summary_parts),
        "feature_breakdown": {
            "avg_sentence_length": round(avg_len, 1),
            "sentence_length_std": round(std_dev, 2),
            "sentence_length_iqr": sent_iqr,
            "opener_diversity_pct": round(opener_diversity * 100.0, 1),
            "bigram_repetition_pct": round(bigram_rep * 100.0, 2),
            "trigram_repetition_pct": round(trigram_rep * 100.0, 2),
            "human_voice_tokens": human_voice_hits,
            "transition_marker_hits": marker_hits,
            "hapax_ratio": round(hapax, 3),
        },
        "detector_service": "TextWise Multi-Feature Linguistic & Statistical Analyzer (14 Features)",
        "service_configured": configured,
        "disclaimer": (
            "Notice: No statistical or machine-learning detector can prove authorship from text alone. "
            "Estimates carry probabilistic uncertainty (±" + str(int(uncertainty_margin)) + "%) and false positives "
            "can occur in formal, academic, ESL, or heavily edited human prose."
        ),
    }
