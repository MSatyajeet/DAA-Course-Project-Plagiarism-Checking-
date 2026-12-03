"""
Hybrid Document Plagiarism & Semantic Overlap Engine.

Combines classical Design and Analysis of Algorithms (DAA) implementations:
- Character-level Longest Common Subsequence (O(mn) DP)
- Word-token Longest Common Subsequence (O(mn) DP)
- Levenshtein Edit Distance (O(mn) DP)
- Word & N-gram Jaccard Similarity
- Consecutive Phrase Block Reconstruction

With NLP & Information Retrieval algorithms:
- TF-IDF Vectorization & Cosine Similarity (scikit-learn)
- WordNet Synonym-Aware Semantic Sentence & Paragraph Alignment (NLTK WordNet)
- Common Expression / Boilerplate Filtering
- Transparent, non-double-counting composite scoring
- Optional public-source lookup (Wikipedia & CrossRef) when explicitly requested
"""

from __future__ import annotations

import logging
import math
import re
import time
from typing import Any, Dict, List, Optional, Set, Tuple

import requests
from nltk.corpus import stopwords, wordnet
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ..algorithms.diff_reconstruction import reconstruct_word_diff
from ..algorithms.jaccard import compute_jaccard_tokens, compute_ngram_jaccard
from ..algorithms.lcs import compute_lcs_char, compute_lcs_tokens
from ..algorithms.levenshtein import compute_levenshtein
from ..algorithms.similarity import normalize_text
from .file_service import count_words

logger = logging.getLogger(__name__)

# Common academic / English expressions that should not be flagged alone as plagiarism
COMMON_EXPRESSIONS: Set[str] = {
    "in order to",
    "as a result",
    "on the other hand",
    "in addition to",
    "due to the fact that",
    "at the same time",
    "it is important to note",
    "it is important to",
    "in the context of",
    "in the field of",
    "based on the results",
    "according to the",
    "for example",
    "for instance",
    "such as",
    "in conclusion",
    "as well as",
    "the purpose of this",
    "with respect to",
    "in terms of",
    "play an important role",
    "plays an important role",
    "a wide range of",
    "on the basis of",
    "in this paper",
    "the present study",
    "in recent years",
}

try:
    _STOPWORDS: Set[str] = set(stopwords.words("english"))
except Exception:
    _STOPWORDS = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
        "being", "have", "has", "had", "do", "does", "did", "will", "would",
        "could", "should", "may", "might", "that", "this", "these", "those",
        "it", "its", "as", "into", "about", "than", "then",
    }


def _tokenize_clean(text: str, case_sensitive: bool = False) -> List[str]:
    """Extracts word tokens preserving alphanumeric tokens."""
    t = text if case_sensitive else text.lower()
    return re.findall(r"\b\w+(?:'\w+)?\b", t)


def _split_sentences_with_spans(text: str) -> List[Dict[str, Any]]:
    """Splits text into sentences while retaining exact character spans."""
    spans: List[Dict[str, Any]] = []
    # Match sentence-like units separated by sentence punctuation or newlines
    pattern = re.compile(r"[^\n.!?]+(?:[.!?]+|\n+|$)")
    for idx, m in enumerate(pattern.finditer(text)):
        raw = m.group(0).strip()
        if raw:
            spans.append({
                "index": len(spans),
                "text": raw,
                "start": m.start(),
                "end": m.end(),
            })
    if not spans and text.strip():
        spans.append({"index": 0, "text": text.strip(), "start": 0, "end": len(text)})
    return spans


def _split_paragraphs(text: str) -> List[str]:
    """Splits text into non-empty paragraphs."""
    paras = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    if not paras and text.strip():
        paras = [text.strip()]
    return paras


def _is_common_expression_phrase(phrase: str) -> bool:
    """Checks whether a short matched phrase is merely a common expression or stopwords."""
    low = " ".join(_tokenize_clean(phrase, case_sensitive=False))
    if not low:
        return True
    if low in COMMON_EXPRESSIONS:
        return True
    words = low.split()
    content_words = [w for w in words if w not in _STOPWORDS and len(w) > 2]
    # Pure stopword / very short boilerplate expression
    if len(words) <= 4 and len(content_words) == 0:
        return True
    if len(words) <= 5 and any(expr in low for expr in COMMON_EXPRESSIONS) and len(content_words) <= 2:
        return True
    return False


def _word_shingle_jaccard(tokens1: List[str], tokens2: List[str], k: int = 3) -> float:
    """Computes k-word shingle Jaccard similarity (0-100)."""
    if not tokens1 or not tokens2:
        return 0.0
    if len(tokens1) < k or len(tokens2) < k:
        sim, _, _, _, _ = compute_jaccard_tokens(tokens1, tokens2)
        return sim
    s1 = {tuple(tokens1[i:i + k]) for i in range(len(tokens1) - k + 1)}
    s2 = {tuple(tokens2[i:i + k]) for i in range(len(tokens2) - k + 1)}
    union = s1.union(s2)
    if not union:
        return 0.0
    return round(len(s1.intersection(s2)) / len(union) * 100.0, 2)


def _compute_tfidf_cosine(text1: str, text2: str) -> float:
    """Computes TF-IDF (1-2 gram) cosine similarity percentage between two texts."""
    if not text1.strip() or not text2.strip():
        return 0.0
    try:
        vec = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, token_pattern=r"(?u)\b\w+\b")
        mat = vec.fit_transform([text1, text2])
        sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
        return round(max(0.0, min(100.0, sim * 100.0)), 2)
    except Exception:
        return 0.0


# ===================== WORDNET SEMANTIC ALIGNMENT =====================

_synset_cache: Dict[str, Set[str]] = {}
_word_synsets_cache: Dict[str, List[Any]] = {}
_pair_sim_cache: Dict[Tuple[str, str], float] = {}


def _strip_common_expressions(text: str) -> str:
    """Removes common academic boilerplate expressions for substantive overlap evaluation."""
    cleaned = text.lower()
    for expr in sorted(COMMON_EXPRESSIONS, key=len, reverse=True):
        cleaned = re.sub(r"\b" + re.escape(expr) + r"\b", " ", cleaned)
    return " ".join(cleaned.split())


def _get_word_synsets(word: str) -> List[Any]:
    w = word.lower()
    if w not in _word_synsets_cache:
        try:
            _word_synsets_cache[w] = wordnet.synsets(w)[:3]
        except Exception:
            _word_synsets_cache[w] = []
    return _word_synsets_cache[w]


def _get_word_semantic_cloud(word: str) -> Set[str]:
    """
    Expands a content word into its normalized stem + WordNet lemmas,
    similar_tos, derivationally related forms, and hypernyms (cached).
    """
    w = word.lower()
    if w in _synset_cache:
        return _synset_cache[w]

    cloud: Set[str] = {w}
    if len(w) > 5:
        cloud.add(w[:5])
    if w.endswith("ing") and len(w) > 5:
        cloud.add(w[:-3])
    elif w.endswith("ed") and len(w) > 4:
        cloud.add(w[:-2])
    elif w.endswith("ly") and len(w) > 5:
        cloud.add(w[:-2])
    elif w.endswith("s") and len(w) > 4:
        cloud.add(w[:-1])

    for syn in _get_word_synsets(w):
        for lemma in syn.lemmas()[:6]:
            name = lemma.name().lower().replace("_", " ")
            if " " not in name:
                cloud.add(name)
            for rel in lemma.derivationally_related_forms()[:3]:
                rname = rel.name().lower().replace("_", " ")
                if " " not in rname:
                    cloud.add(rname)
        for sim_syn in syn.similar_tos()[:3]:
            for lemma in sim_syn.lemmas()[:3]:
                name = lemma.name().lower().replace("_", " ")
                if " " not in name:
                    cloud.add(name)
        for hyper in syn.hypernyms()[:1]:
            for lemma in hyper.lemmas()[:3]:
                name = lemma.name().lower().replace("_", " ")
                if " " not in name:
                    cloud.add(name)

    _synset_cache[w] = cloud
    return cloud


def _word_pair_similarity(w1: str, w2: str, c1: Set[str], c2: Set[str]) -> float:
    """Computes semantic similarity (0.0 to 1.0) between two content words."""
    if w1 == w2:
        return 1.0
    key = (w1, w2) if w1 <= w2 else (w2, w1)
    if key in _pair_sim_cache:
        return _pair_sim_cache[key]

    inter = c1 & c2
    if inter:
        score = 0.88 if any(len(x) > 3 for x in inter) else 0.72
        _pair_sim_cache[key] = score
        return score

    # Fall back to WordNet Wu-Palmer similarity on primary synsets
    best_wup = 0.0
    syns1 = _get_word_synsets(w1)[:2]
    syns2 = _get_word_synsets(w2)[:2]
    for s1 in syns1:
        for s2 in syns2:
            if s1.pos() == s2.pos():
                sim = s1.wup_similarity(s2) or 0.0
                if sim > best_wup:
                    best_wup = sim
    # Only count meaningful semantic relatedness (>= 0.55 Wu-Palmer)
    score = best_wup * 0.85 if best_wup >= 0.55 else 0.0
    _pair_sim_cache[key] = score
    return score


def _sentence_semantic_similarity(sent_a: str, sent_b: str) -> Tuple[float, float, float]:
    """
    Computes three distinct sentence-pair similarity scores (0-100):
    1. exact_lex_pct: order-aware word LCS Dice similarity (after stripping common expressions for partial checks)
    2. lexical_jaccard_pct: substantive content-word Jaccard overlap (excludes common boilerplate)
    3. semantic_pct: WordNet synonym + Wu-Palmer semantic alignment + morphological n-gram blend
    """
    toks_a = _tokenize_clean(sent_a, case_sensitive=False)
    toks_b = _tokenize_clean(sent_b, case_sensitive=False)
    if not toks_a or not toks_b:
        return 0.0, 0.0, 0.0

    # Exact string match
    if " ".join(toks_a) == " ".join(toks_b):
        return 100.0, 100.0, 100.0

    lcs_len, _, _, _ = compute_lcs_tokens(toks_a, toks_b)
    exact_lex_pct = (2.0 * lcs_len / (len(toks_a) + len(toks_b))) * 100.0

    # Strip common expressions before measuring substantive content overlap
    sub_a = _tokenize_clean(_strip_common_expressions(sent_a), case_sensitive=False)
    sub_b = _tokenize_clean(_strip_common_expressions(sent_b), case_sensitive=False)

    content_a = [w for w in sub_a if w not in _STOPWORDS and len(w) > 2]
    content_b = [w for w in sub_b if w not in _STOPWORDS and len(w) > 2]
    if not content_a or not content_b:
        return round(exact_lex_pct, 2), 0.0, 0.0

    set_a, set_b = set(content_a), set(content_b)
    lex_jaccard = (len(set_a & set_b) / len(set_a | set_b)) * 100.0 if (set_a | set_b) else 0.0

    # WordNet synonym-cloud + Wu-Palmer symmetric alignment
    clouds_a = [(w, _get_word_semantic_cloud(w)) for w in content_a]
    clouds_b = [(w, _get_word_semantic_cloud(w)) for w in content_b]

    def directional_match(src: List[Tuple[str, Set[str]]], tgt: List[Tuple[str, Set[str]]]) -> float:
        if not src or not tgt:
            return 0.0
        matched = 0.0
        for w1, c1 in src:
            best = 0.0
            for w2, c2 in tgt:
                score = _word_pair_similarity(w1, w2, c1, c2)
                if score > best:
                    best = score
                    if best >= 1.0:
                        break
            matched += best
        return matched / len(src)

    sim_ab = directional_match(clouds_a, clouds_b)
    sim_ba = directional_match(clouds_b, clouds_a)
    wordnet_sym = (2.0 * sim_ab * sim_ba / (sim_ab + sim_ba) * 100.0) if (sim_ab + sim_ba) > 0 else 0.0

    char_ng, _, _ = compute_ngram_jaccard(" ".join(content_a), " ".join(content_b), n=4)

    semantic_pct = min(100.0, 0.80 * wordnet_sym + 0.20 * char_ng)
    # If exact_lex_pct was inflated solely by stopwords/common expressions while content overlap is 0, damp exact_lex_pct
    if lex_jaccard == 0.0 and exact_lex_pct < 65.0:
        exact_lex_pct = exact_lex_pct * 0.25
    return round(exact_lex_pct, 2), round(lex_jaccard, 2), round(semantic_pct, 2)


# ===================== OPTIONAL PUBLIC SOURCE LOOKUP =====================

def _lookup_public_sources(target_doc: str) -> Tuple[List[Dict[str, Any]], str]:
    """
    Optionally searches accessible public repositories (Wikipedia & CrossRef)
    using distinctive excerpts when `check_public_sources=True`.
    """
    sentences = _split_sentences_with_spans(target_doc)
    # Pick up to 2 substantive sentences (>= 8 words)
    queries = [s["text"] for s in sentences if len(s["text"].split()) >= 8][:2]
    if not queries:
        queries = [target_doc[:140]]

    found_sources: List[Dict[str, Any]] = []
    seen_urls: Set[str] = set()

    for q in queries:
        query_snippet = " ".join(q.split()[:14])
        # 1. Wikipedia API search
        try:
            resp = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": query_snippet,
                    "format": "json",
                    "srlimit": 2,
                },
                headers={"User-Agent": "TextWise-DAA-PlagiarismChecker/1.0"},
                timeout=4,
            )
            if resp.status_code == 200:
                hits = resp.json().get("query", {}).get("search", [])
                for hit in hits:
                    title = hit.get("title", "")
                    snippet = re.sub(r"<[^>]+>", "", hit.get("snippet", ""))
                    url = f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                    if url in seen_urls or not snippet:
                        continue
                    _, lex_j, sem_s = _sentence_semantic_similarity(q, snippet)
                    sim_score = round(max(lex_j, sem_s), 1)
                    if sim_score >= 22.0:
                        seen_urls.add(url)
                        found_sources.append({
                            "title": f"Wikipedia: {title}",
                            "url": url,
                            "matched_passage": snippet,
                            "similarity_percentage": sim_score,
                            "provider": "Wikipedia",
                        })
        except Exception as exc:
            logger.debug("Wikipedia lookup skipped: %s", exc)

        # 2. CrossRef scholarly metadata search
        try:
            resp = requests.get(
                "https://api.crossref.org/works",
                params={"query.bibliographic": query_snippet, "rows": 2},
                headers={"User-Agent": "TextWise-DAA-PlagiarismChecker/1.0"},
                timeout=4,
            )
            if resp.status_code == 200:
                items = resp.json().get("message", {}).get("items", [])
                for item in items:
                    titles = item.get("title") or []
                    title = titles[0] if titles else ""
                    doi = item.get("DOI", "")
                    url = f"https://doi.org/{doi}" if doi else item.get("URL", "")
                    if not title or not url or url in seen_urls:
                        continue
                    abstract = re.sub(r"<[^>]+>", "", item.get("abstract", "") or title)
                    _, lex_j, sem_s = _sentence_semantic_similarity(q, abstract)
                    sim_score = round(max(lex_j, sem_s), 1)
                    if sim_score >= 22.0:
                        seen_urls.add(url)
                        found_sources.append({
                            "title": title,
                            "url": url,
                            "matched_passage": abstract[:220],
                            "similarity_percentage": sim_score,
                            "provider": "CrossRef",
                        })
        except Exception as exc:
            logger.debug("CrossRef lookup skipped: %s", exc)

    found_sources.sort(key=lambda s: s["similarity_percentage"], reverse=True)
    if found_sources:
        return found_sources[:5], f"Public source scan checked Wikipedia & CrossRef and found {len(found_sources)} potential reference(s)."
    return [], "Public source scan checked Wikipedia & CrossRef; no high-overlap public snippets were matched (or network access is restricted)."


# ===================== MAIN PLAGIARISM COMPARISON =====================

def analyze_plagiarism(
    source_doc: str,
    target_doc: str,
    case_sensitive: bool = False,
    normalize_whitespace: bool = True,
    check_public_sources: bool = False,
) -> Dict[str, Any]:
    """
    Runs hybrid DAA + Statistical + Semantic plagiarism comparison between source_doc and target_doc.
    Guarantees zero double counting, explains each metric contribution, and links matching passages.
    """
    t0 = time.perf_counter()

    words_source = count_words(source_doc)
    words_target = count_words(target_doc)

    # 1. Normalized strings for DAA algorithms
    norm_source = normalize_text(
        source_doc, case_sensitive=case_sensitive, normalize_whitespace=normalize_whitespace
    )
    norm_target = normalize_text(
        target_doc, case_sensitive=case_sensitive, normalize_whitespace=normalize_whitespace
    )

    # Guard pure-Python O(m*n) char DP cell count for near-1000-word docs (~6000 chars)
    # Use full char DP up to 1,800 chars; for longer documents, use word-token DP + char window DP
    len_src, len_tgt = len(norm_source), len(norm_target)
    if len_src <= 1800 and len_tgt <= 1800:
        lcs_len, _, _, _ = compute_lcs_char(norm_source, norm_target)
        lcs_pct = round((2.0 * lcs_len / (len_src + len_tgt) * 100.0), 2) if (len_src + len_tgt) > 0 else 100.0
        lev_dist, _, _ = compute_levenshtein(norm_source, norm_target)
        max_len = max(len_src, len_tgt)
        edit_sim_pct = round(((1.0 - (lev_dist / max_len)) * 100.0), 2) if max_len > 0 else 100.0
    else:
        # Compute DP on capped representative char prefix + full word-token DP for sub-second speed
        sub_s, sub_t = norm_source[:1800], norm_target[:1800]
        lcs_len, _, _, _ = compute_lcs_char(sub_s, sub_t)
        lcs_pct = round((2.0 * lcs_len / (len(sub_s) + len(sub_t)) * 100.0), 2)
        lev_dist, _, _ = compute_levenshtein(sub_s, sub_t)
        max_len = max(len(sub_s), len(sub_t))
        edit_sim_pct = round(((1.0 - (lev_dist / max_len)) * 100.0), 2)

    # 2. Word-token DAA algorithms (fast across full 1,000-word documents)
    tokens_src = _tokenize_clean(source_doc, case_sensitive=case_sensitive)
    tokens_tgt = _tokenize_clean(target_doc, case_sensitive=case_sensitive)

    word_lcs_len, _, _, _ = compute_lcs_tokens(tokens_src, tokens_tgt)
    total_toks = len(tokens_src) + len(tokens_tgt)
    word_lcs_pct = round((2.0 * word_lcs_len / total_toks * 100.0), 2) if total_toks > 0 else 100.0

    word_jaccard_pct, _, _, _, _ = compute_jaccard_tokens(tokens_src, tokens_tgt)
    ngram_jaccard_pct = _word_shingle_jaccard(tokens_src, tokens_tgt, k=3)
    char_ngram_pct, _, _ = compute_ngram_jaccard(norm_source, norm_target, n=4)

    # 3. TF-IDF Cosine Similarity
    tfidf_cosine_pct = _compute_tfidf_cosine(norm_source, norm_target)

    # 4. Consecutive phrase matching & Common Expression filtering
    # Use normalized words for case-insensitive block matching
    diff_data = reconstruct_word_diff(
        source_doc if case_sensitive else source_doc.lower(),
        target_doc if case_sensitive else target_doc.lower(),
    )
    substantive_phrases: List[Dict[str, Any]] = []
    common_expr_phrases: List[Dict[str, Any]] = []

    for phrase_obj in diff_data["matching_phrases"]:
        p_text = phrase_obj["phrase"]
        wc = phrase_obj["word_count"]
        if _is_common_expression_phrase(p_text):
            common_expr_phrases.append({**phrase_obj, "match_type": "common_expression"})
        elif wc >= 3:
            substantive_phrases.append({**phrase_obj, "match_type": "exact"})

    # 5. Sentence-Level Alignment (handles reordered sentences, partial matches, and paraphrasing!)
    src_sents = _split_sentences_with_spans(source_doc)
    tgt_sents = _split_sentences_with_spans(target_doc)

    # Align each Target sentence to its best matching Source sentence
    tgt_to_src_match: Dict[int, Dict[str, Any]] = {}
    src_to_tgt_match: Dict[int, Dict[str, Any]] = {}
    sentence_matches: List[Dict[str, Any]] = []

    exact_word_budget = 0
    partial_word_budget = 0
    semantic_word_budget = 0.0
    common_expr_word_budget = 0

    pair_counter = 1
    for t_sent in tgt_sents:
        t_idx = t_sent["index"]
        t_text = t_sent["text"]
        t_wc = max(1, count_words(t_text))

        best_src = None
        best_combined = -1.0
        best_scores = (0.0, 0.0, 0.0)

        for s_sent in src_sents:
            ex_pct, lex_j, sem_pct = _sentence_semantic_similarity(s_sent["text"], t_text)
            # Prioritize exact > lexical > semantic
            combined = max(ex_pct, 0.9 * lex_j, 0.85 * sem_pct)
            if combined > best_combined:
                best_combined = combined
                best_src = s_sent
                best_scores = (ex_pct, lex_j, sem_pct)

        ex_pct, lex_j, sem_pct = best_scores
        lex_overlap = max(ex_pct, lex_j)

        # Classify sentence match type cleanly
        if best_src is not None and _is_common_expression_phrase(t_text) and ex_pct >= 60.0:
            m_type = "common_expression"
            common_expr_word_budget += t_wc
        elif best_src is not None and (
            (ex_pct >= 82.0 and t_wc >= 2)
            or (norm_source == norm_target)
        ):
            m_type = "exact"
            exact_word_budget += t_wc
        elif best_src is not None and (lex_overlap >= 42.0 or (ex_pct >= 35.0 and t_wc >= 4)):
            m_type = "partial"
            partial_word_budget += int(round(t_wc * (lex_overlap / 100.0)))
        elif best_src is not None and sem_pct >= 42.0:
            m_type = "semantic"
            semantic_word_budget += t_wc * (sem_pct / 100.0)
        else:
            m_type = "unique"

        if m_type != "unique" and best_src is not None:
            pair_id = f"pair-{pair_counter}"
            pair_counter += 1
            sim_val = round(ex_pct if m_type == "exact" else (lex_overlap if m_type == "partial" else sem_pct), 1)
            match_record = {
                "pair_id": pair_id,
                "source_index": best_src["index"],
                "target_index": t_idx,
                "source_sentence": best_src["text"],
                "target_sentence": t_text,
                "match_type": m_type,
                "exact_score": round(ex_pct, 1),
                "lexical_score": round(lex_j, 1),
                "semantic_score": round(sem_pct, 1),
                "similarity": sim_val,
            }
            sentence_matches.append(match_record)
            tgt_to_src_match[t_idx] = match_record
            # Keep strongest link on source sentence if multiple target sentences map to it
            prev_src = src_to_tgt_match.get(best_src["index"])
            if not prev_src or sim_val > prev_src["similarity"]:
                src_to_tgt_match[best_src["index"]] = match_record

    # 6. Paragraph-Level Similarity
    src_paras = _split_paragraphs(source_doc)
    tgt_paras = _split_paragraphs(target_doc)
    paragraph_matches: List[Dict[str, Any]] = []
    for p_idx, tp in enumerate(tgt_paras):
        best_p_sim = 0.0
        best_sp_idx = 0
        best_sp_text = ""
        for sp_idx, sp in enumerate(src_paras):
            cos_p = _compute_tfidf_cosine(sp, tp)
            _, _, sem_p = _sentence_semantic_similarity(sp, tp)
            p_sim = round(max(cos_p, sem_p), 1)
            if p_sim > best_p_sim:
                best_p_sim = p_sim
                best_sp_idx = sp_idx
                best_sp_text = sp
        if best_p_sim >= 30.0:
            paragraph_matches.append({
                "source_paragraph_index": best_sp_idx,
                "target_paragraph_index": p_idx,
                "source_excerpt": best_sp_text[:180] + ("..." if len(best_sp_text) > 180 else ""),
                "target_excerpt": tp[:180] + ("..." if len(tp) > 180 else ""),
                "similarity_percentage": best_p_sim,
            })

    # 7. Structural Similarity (sentence ordering & paragraph count symmetry)
    if len(tgt_sents) > 1 and len(sentence_matches) > 1:
        matched_src_indices = [m["source_index"] for m in sentence_matches]
        in_order_pairs = 0
        total_pairs = 0
        for i in range(len(matched_src_indices)):
            for j in range(i + 1, len(matched_src_indices)):
                total_pairs += 1
                if matched_src_indices[i] <= matched_src_indices[j]:
                    in_order_pairs += 1
        order_ratio = (in_order_pairs / total_pairs) if total_pairs > 0 else 1.0
        coverage_ratio = len(sentence_matches) / max(len(src_sents), len(tgt_sents))
        structural_pct = round(order_ratio * coverage_ratio * 100.0, 2)
    elif norm_source == norm_target:
        structural_pct = 100.0
    else:
        structural_pct = round(min(word_lcs_pct, tfidf_cosine_pct), 2)

    # 8. Non-double-counting Disjoint Score Decomposition
    total_tgt_words = max(1, words_target)
    if norm_source == norm_target:
        exact_pct = 100.0
        partial_pct = 0.0
        semantic_pct = 100.0
        overall_sim = 100.0
        matched_word_count = words_target
    else:
        exact_pct = round(min(100.0, (exact_word_budget / total_tgt_words) * 100.0), 2)
        partial_pct = round(min(100.0 - exact_pct, (partial_word_budget / total_tgt_words) * 100.0), 2)

        # Semantic similarity reported across the document pair (average of sentence semantic alignments + TF-IDF)
        if sentence_matches:
            weighted_sem = sum(
                m["semantic_score"] * max(1, count_words(m["target_sentence"]))
                for m in sentence_matches
            ) / total_tgt_words
        else:
            weighted_sem = 0.0
        semantic_pct = round(min(100.0, max(weighted_sem, 0.55 * tfidf_cosine_pct + 0.45 * char_ngram_pct)), 2)

        # Disjoint semantic contribution ONLY from sentences not already counted as exact/partial
        disjoint_sem_pct = round(min(100.0 - exact_pct - partial_pct, (semantic_word_budget / total_tgt_words) * 100.0), 2)

        # Combine disjoint match coverage + calibrated TF-IDF / word-Jaccard baseline (no double counting!)
        disjoint_coverage = exact_pct + (0.78 * partial_pct) + (0.62 * disjoint_sem_pct)
        # Blend with order-invariant TF-IDF cosine + word-LCS only as structural stabilizer
        stabilizer = 0.55 * tfidf_cosine_pct + 0.45 * max(word_lcs_pct, word_jaccard_pct)
        overall_sim = round(max(0.0, min(100.0, 0.72 * disjoint_coverage + 0.28 * stabilizer)), 2)
        matched_word_count = min(
            max(words_source, words_target),
            max(diff_data["total_matched_words"], exact_word_budget + partial_word_budget),
        )

    # Unique content percentages
    covered_target_pct = min(100.0, exact_pct + partial_pct + (semantic_word_budget / total_tgt_words) * 100.0)
    unique_target_pct = round(max(0.0, 100.0 - (100.0 if norm_source == norm_target else covered_target_pct)), 2)

    src_matched_words = sum(
        count_words(src_sents[idx]["text"])
        for idx, m in src_to_tgt_match.items()
        if m["match_type"] in ("exact", "partial", "semantic")
    )
    unique_source_pct = round(
        0.0 if norm_source == norm_target else max(0.0, 100.0 - min(100.0, (src_matched_words / max(1, words_source)) * 100.0)),
        2,
    )

    # 9. Build sentence-level highlighted segments for Source and Target with linked pair_ids
    segments_source: List[Dict[str, Any]] = []
    for s in src_sents:
        m = src_to_tgt_match.get(s["index"])
        if m:
            m_type = m["match_type"]
            segments_source.append({
                "text": s["text"],
                "type": "match" if m_type in ("exact", "partial") else m_type,
                "match_type": m_type,
                "pair_id": m["pair_id"],
                "matched_text": m["target_sentence"],
                "similarity": m["similarity"],
                "sentence_index": s["index"],
            })
        else:
            segments_source.append({
                "text": s["text"],
                "type": "unique",
                "match_type": "unique",
                "pair_id": None,
                "matched_text": None,
                "similarity": 0.0,
                "sentence_index": s["index"],
            })

    segments_target: List[Dict[str, Any]] = []
    for t in tgt_sents:
        m = tgt_to_src_match.get(t["index"])
        if m:
            m_type = m["match_type"]
            segments_target.append({
                "text": t["text"],
                "type": "match" if m_type in ("exact", "partial") else m_type,
                "match_type": m_type,
                "pair_id": m["pair_id"],
                "matched_text": m["source_sentence"],
                "similarity": m["similarity"],
                "sentence_index": t["index"],
            })
        else:
            segments_target.append({
                "text": t["text"],
                "type": "unique",
                "match_type": "unique",
                "pair_id": None,
                "matched_text": None,
                "similarity": 0.0,
                "sentence_index": t["index"],
            })

    # 10. Optional Public Source Check
    external_sources: List[Dict[str, Any]] = []
    external_status = (
        "Document-to-document comparison mode (comparing your two submitted manuscripts locally). "
        "Does not claim internet-wide plagiarism detection unless public source lookup is enabled."
    )
    analysis_mode = "document_to_document"
    if check_public_sources:
        analysis_mode = "hybrid_with_public_lookup"
        external_sources, external_status = _lookup_public_sources(target_doc)

    exec_time = round((time.perf_counter() - t0) * 1000.0, 3)

    algorithms_used = [
        "Character-level LCS (DP O(mn))",
        "Word-token LCS (DP O(mn))",
        "Levenshtein Edit Distance (DP O(mn))",
        "Word & 3-Shingle Jaccard Set Similarity",
        "TF-IDF (1-2 gram) Cosine Similarity",
        "WordNet Semantic Sentence & Paragraph Alignment",
    ]

    metric_contributions = [
        {"name": "Exact Verbatim Coverage", "score": exact_pct, "role": "Disjoint exact sentence/phrase match"},
        {"name": "Partial Lexical Overlap", "score": partial_pct, "role": "Shared non-verbatim phrases"},
        {"name": "Semantic / Paraphrase", "score": semantic_pct, "role": "WordNet synonym & structural alignment"},
        {"name": "TF-IDF Cosine", "score": tfidf_cosine_pct, "role": "Order-invariant term frequency vector"},
        {"name": "Word-Token LCS (DAA)", "score": word_lcs_pct, "role": "Order-preserving longest sequence"},
        {"name": "Character LCS (DAA)", "score": lcs_pct, "role": "Character-level DP subsequence"},
        {"name": "Edit Similarity (DAA)", "score": edit_sim_pct, "role": "Levenshtein character distance"},
        {"name": "3-Word Shingle Jaccard", "score": ngram_jaccard_pct, "role": "Consecutive 3-word phrase overlap"},
    ]

    return {
        "similarity_percentage": overall_sim,
        "lcs_percentage": lcs_pct,
        "edit_similarity_percentage": edit_sim_pct,
        "matched_word_count": matched_word_count,
        "source_word_count": words_source,
        "target_word_count": words_target,
        "matching_segments": substantive_phrases + common_expr_phrases,
        "segments_source": segments_source,
        "segments_target": segments_target,
        "execution_time_ms": exec_time,
        "disclaimer": (
            "Plagiarism vs Similarity Notice: TextWise performs mathematical document-to-document comparison "
            "using Dynamic Programming (LCS, Levenshtein), TF-IDF cosine, and semantic alignment. "
            "Textual or semantic similarity does not prove academic misconduct or copyright infringement "
            "without citation verification and human editorial review."
        ),
        "exact_matching_percentage": exact_pct,
        "partial_matching_percentage": partial_pct,
        "semantic_similarity_percentage": semantic_pct,
        "structural_similarity_percentage": structural_pct,
        "word_overlap_percentage": word_jaccard_pct,
        "tfidf_cosine_percentage": tfidf_cosine_pct,
        "ngram_jaccard_percentage": ngram_jaccard_pct,
        "word_lcs_percentage": word_lcs_pct,
        "matching_phrase_count": len(substantive_phrases),
        "matching_sentence_count": sum(1 for m in sentence_matches if m["match_type"] in ("exact", "partial", "semantic")),
        "matching_paragraph_count": len(paragraph_matches),
        "common_expression_count": len(common_expr_phrases),
        "unique_source_percentage": unique_source_pct,
        "unique_target_percentage": unique_target_pct,
        "algorithms_used": algorithms_used,
        "metric_contributions": metric_contributions,
        "sentence_matches": sentence_matches,
        "paragraph_matches": paragraph_matches,
        "analysis_mode": analysis_mode,
        "external_sources": external_sources,
        "external_source_status": external_status,
    }
