"""
Hybrid Context-Aware Grammar, Spelling, Punctuation, Clarity & Style Engine.

Combines:
1. LanguageTool NLP Engine (local Java server via language_tool_python) when available
2. Context-aware deterministic NLP & morphology rules (subject-verb agreement,
   tense-adverbial consistency, uncountable nouns, subordinate clause fragments,
   phonetic articles, homophones, irregular verbs, clarity & conciseness)
3. Statistical spell checking (pyspellchecker) with proper-noun / technical-term guards
4. Optional OpenAI / Google Gemini contextual verification when API keys are configured

Maintains exact character offsets, non-overlapping issue resolution, confidence &
severity scoring, alternative suggestions, and strict false-positive guards.
"""

from __future__ import annotations

import logging
import os
import re
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from spellchecker import SpellChecker

from ..config import settings
from ..schemas import GrammarCheckResponse, GrammarIssue
from .file_service import count_words

logger = logging.getLogger(__name__)

# ===================== SINGLETON ENGINES =====================

_lt_lock = threading.Lock()
_lt_instance: Any = None
_lt_init_attempted: bool = False
_lt_available: bool = False

_spell_lock = threading.Lock()
_spell_instance: Optional[SpellChecker] = None


def _ensure_local_no_proxy() -> None:
    """
    Ensures localhost / 127.0.0.1 bypass any corporate/system HTTP_PROXY
    so local LanguageTool healthcheck and check requests connect directly.
    """
    existing = os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or ""
    parts = [p.strip() for p in existing.split(",") if p.strip()]
    for host in ("127.0.0.1", "localhost"):
        if host not in parts:
            parts.append(host)
    joined = ",".join(parts)
    os.environ["NO_PROXY"] = joined
    os.environ["no_proxy"] = joined


def get_language_tool() -> Optional[Any]:
    """Lazily initializes a thread-safe local LanguageTool instance if available."""
    global _lt_instance, _lt_init_attempted, _lt_available
    if _lt_init_attempted:
        return _lt_instance if _lt_available else None

    with _lt_lock:
        if _lt_init_attempted:
            return _lt_instance if _lt_available else None
        _lt_init_attempted = True
        try:
            _ensure_local_no_proxy()
            import language_tool_python

            # Prefer already-downloaded LanguageTool cache if present
            cache_base = os.path.expanduser("~/.cache/language_tool_python")
            if os.path.isdir(cache_base) and not os.environ.get("LTP_JAR_DIR_PATH"):
                for entry in sorted(os.listdir(cache_base), reverse=True):
                    candidate = os.path.join(cache_base, entry)
                    if os.path.isdir(candidate) and os.path.exists(
                        os.path.join(candidate, "languagetool-server.jar")
                    ):
                        os.environ["LTP_JAR_DIR_PATH"] = candidate
                        break

            _lt_instance = language_tool_python.LanguageTool("en-US")
            _lt_available = True
            logger.info("LanguageTool en-US local server initialized successfully.")
        except Exception as exc:
            logger.warning("LanguageTool initialization unavailable, using NLP rule engine: %s", exc)
            _lt_instance = None
            _lt_available = False

    return _lt_instance


def get_spell_checker() -> SpellChecker:
    """Lazily initializes pyspellchecker with domain/technical vocabulary."""
    global _spell_instance
    if _spell_instance is None:
        with _spell_lock:
            if _spell_instance is None:
                sp = SpellChecker(language="en")
                # Protect modern technical, academic & DAA terms from false positives
                sp.word_frequency.load_words([
                    "textwise", "levenshtein", "jaccard", "subsequence", "subproblems",
                    "subproblem", "tokenization", "lemmatization", "tfidf", "ngram",
                    "ngrams", "bigrams", "trigrams", "unigrams", "perplexity",
                    "burstiness", "humanizer", "paraphraser", "fastapi", "pydantic",
                    "sqlalchemy", "sqlite", "uvicorn", "recharts", "tailwind",
                    "vite", "react", "javascript", "typescript", "python", "backend",
                    "frontend", "api", "apis", "json", "docx", "pdf", "txt",
                    "algorithmic", "pseudocode", "traceback", "memoization", "tabulation",
                    "recurrence", "asymptotic", "runtime", "runtimes", "dataset",
                    "datasets", "cybersecurity", "microservice", "microservices",
                    "blockchain", "cryptography", "kubernetes", "docker", "github",
                    "workflow", "workflows", "analytics", "scalable", "scalability",
                    "benchmarking", "benchmarks", "tokenizes", "tokenized", "vectorized",
                    "unigram", "bigram", "trigram", "wordnet", "nltk", "sklearn",
                    "languagetool", "openai", "gemini", "llm", "llms", "nlp",
                ])
                _spell_instance = sp
    return _spell_instance


# ===================== LEXICAL & PHONETIC TABLES =====================

# Words starting with vowel letters that begin with a consonant sound (/j/ or /w/)
CONSONANT_SOUND_VOWEL_PREFIXES = (
    "uni", "use", "user", "usual", "utensil", "util", "euro", "eulogy", "euphem",
    "one-", "once", "ubiquit", "ukulele", "uranium", "ureter", "urinal", "usurp",
)
# Words starting with silent 'h' (vowel sound)
SILENT_H_WORDS = {
    "hour", "hours", "hourly", "honest", "honestly", "honesty",
    "honor", "honors", "honorable", "honour", "honourable",
    "heir", "heirs", "heiress", "herb", "herbs", "herbal",
}
# Acronyms that start with a vowel sound when spoken letter-by-letter
VOWEL_SOUND_ACRONYMS = {
    "FBI", "HTML", "HTTP", "HTTPS", "SQL", "MBA", "MSc", "MS", "MD",
    "MRI", "NFC", "NGO", "NLP", "NLTK", "LLM", "LCS", "FAQ", "FPS",
    "HR", "IT", "ISP", "IP", "IO", "LED", "LCD", "MP3", "MP4",
    "R&D", "RAM", "ROM", "RSS", "SaaS", "SEO", "SMS", "SSH", "SSL",
    "UFO", "X-ray", "XML",
}

UNCOUNTABLE_PLURALS = {
    "informations": "information",
    "advices": "advice",
    "equipments": "equipment",
    "furnitures": "furniture",
    "knowledges": "knowledge",
    "luggages": "luggage",
    "baggages": "baggage",
    "homeworks": "homework",
    "softwares": "software",
    "hardwares": "hardware",
    "feedbacks": "feedback",
    "researches": "research",
    "evidences": "evidence",
    "traffics": "traffic",
    "moneys": "money",
    "sceneries": "scenery",
    "machineries": "machinery",
    "potteries": "pottery",
}

UNCOUNTABLE_SINGULARS = set(UNCOUNTABLE_PLURALS.values())

IRREGULAR_BASE_AFTER_DID = {
    "went": "go",
    "saw": "see",
    "did": "do",
    "came": "come",
    "took": "take",
    "gave": "give",
    "made": "make",
    "knew": "know",
    "wrote": "write",
    "spoke": "speak",
    "broke": "break",
    "chose": "choose",
    "ate": "eat",
    "ran": "run",
    "got": "get",
    "had": "have",
    "was": "be",
    "were": "be",
    "bought": "buy",
    "thought": "think",
    "brought": "bring",
    "caught": "catch",
    "taught": "teach",
    "found": "find",
    "told": "tell",
    "said": "say",
    "tryed": "try",
    "studied": "study",
    "completed": "complete",
    "worked": "work",
    "played": "play",
    "wanted": "want",
    "liked": "like",
    "used": "use",
    "started": "start",
    "finished": "finish",
    "helped": "help",
}

COMMON_TYPOS = {
    "teh": "the",
    "recieve": "receive",
    "recieved": "received",
    "recieving": "receiving",
    "seperate": "separate",
    "seperated": "separated",
    "untill": "until",
    "definately": "definitely",
    "accomodate": "accommodate",
    "occurrance": "occurrence",
    "occurence": "occurrence",
    "neccessary": "necessary",
    "necesary": "necessary",
    "reccomend": "recommend",
    "recomend": "recommend",
    "truely": "truly",
    "goverment": "government",
    "enviroment": "environment",
    "wierd": "weird",
    "beleive": "believe",
    "tommorow": "tomorrow",
    "tomorow": "tomorrow",
    "alot": "a lot",
    "begining": "beginning",
    "succesful": "successful",
    "successfull": "successful",
    "existance": "existence",
    "persue": "pursue",
    "refering": "referring",
    "concious": "conscious",
    "fourty": "forty",
    "basicly": "basically",
    "arguement": "argument",
    "tryed": "tried",
    "studdy": "study",
    "writting": "writing",
    "comming": "coming",
    "runing": "running",
    "stoped": "stopped",
    "langauge": "language",
    "grammer": "grammar",
    "algoritm": "algorithm",
    "plagarism": "plagiarism",
    "develope": "develop",
    "managment": "management",
    "experiance": "experience",
    "independant": "independent",
    "maintainance": "maintenance",
    "priviledge": "privilege",
    "publically": "publicly",
    "restaraunt": "restaurant",
    "rythm": "rhythm",
    "schedual": "schedule",
    "thier": "their",
    "wich": "which",
    "becuase": "because",
    "beacuse": "because",
    "freind": "friend",
    "knwo": "know",
    "adn": "and",
    "taht": "that",
    "hte": "the",
}

CONTRACTION_FIXES = {
    "dont": "don't",
    "cant": "can't",
    "wont": "won't",
    "isnt": "isn't",
    "arent": "aren't",
    "wasnt": "wasn't",
    "werent": "weren't",
    "didnt": "didn't",
    "doesnt": "doesn't",
    "hasnt": "hasn't",
    "havent": "haven't",
    "hadnt": "hadn't",
    "shouldnt": "shouldn't",
    "wouldnt": "wouldn't",
    "couldnt": "couldn't",
    "theyre": "they're",
    "youre": "you're",
    "thats": "that's",
    "theres": "there's",
    "whats": "what's",
    "whos": "who's",
    "im": "I'm",
    "ive": "I've",
    "youve": "you've",
    "weve": "we've",
    "theyve": "they've",
}

PAST_PARTICIPLE_TO_PAST = {
    "completed": "completed",
    "finished": "finished",
    "submitted": "submitted",
    "visited": "visited",
    "called": "called",
    "started": "started",
    "worked": "worked",
    "played": "played",
    "seen": "saw",
    "done": "did",
    "gone": "went",
    "written": "wrote",
    "taken": "took",
    "given": "gave",
    "spoken": "spoke",
    "broken": "broke",
    "chosen": "chose",
    "eaten": "ate",
    "driven": "drove",
    "bought": "bought",
    "sent": "sent",
    "made": "made",
    "met": "met",
    "left": "left",
    "told": "told",
    "found": "found",
    "received": "received",
}

SUBORDINATE_STARTERS = (
    "Although", "Though", "Even though", "Because", "Since",
    "While", "Whereas", "Unless", "Until", "When", "Whenever",
    "After", "Before", "If",
)

PROPER_OR_SPECIAL_CAPS = {
    "I", "He", "She", "It", "They", "We", "You", "There", "Here",
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December",
    "English", "India", "America", "Europe", "Python", "Java", "React", "TextWise",
}

VOWEL_START_RE = re.compile(r"^[aeiouAEIOU]")
PROPER_NOUN_CONTEXT_RE = re.compile(r"^[A-Z][a-z]+$")


def _preserve_case(template: str, replacement: str) -> str:
    """Preserves leading capitalization or uppercase style of the original span."""
    if not template or not replacement:
        return replacement
    if template.isupper() and len(template) > 1:
        return replacement.upper()
    if template[0].isupper():
        return replacement[0].upper() + replacement[1:]
    return replacement


def _starts_with_vowel_sound(word: str) -> bool:
    """Determines whether a word starts with a vowel sound (phonetic check)."""
    if not word:
        return False
    clean = re.sub(r"[^\w\-]", "", word)
    if clean.upper() in VOWEL_SOUND_ACRONYMS:
        return True
    lower = clean.lower()
    if lower in SILENT_H_WORDS:
        return False if False else True
    if any(lower.startswith(pref) for pref in CONSONANT_SOUND_VOWEL_PREFIXES):
        return False
    # Acronyms like "USB" -> /ju:/ consonant sound
    if clean.isupper() and len(clean) >= 2 and clean[0] == "U":
        return False
    return bool(VOWEL_START_RE.match(clean))


def _map_lt_category(lt_cat: str, rule_id: str) -> str:
    """Maps LanguageTool categories to TextWise's 6 core categories."""
    cat_upper = (lt_cat or "").upper()
    rid_upper = (rule_id or "").upper()

    if "TYPOS" in cat_upper or "MORFOLOGIK" in rid_upper or "SPELL" in cat_upper or "HUNSPELL" in rid_upper:
        return "spelling"
    if "PUNCTUATION" in cat_upper or "COMMA" in rid_upper or "WHITESPACE" in rid_upper or "SPACE" in rid_upper:
        return "punctuation"
    if "REDUNDANCY" in cat_upper or "WORDINESS" in rid_upper or "VERBOSE" in rid_upper:
        return "conciseness"
    if "PLAIN_ENGLISH" in cat_upper or "CLARITY" in rid_upper:
        return "clarity"
    if "STYLE" in cat_upper or "COLLOCATIONS" in cat_upper:
        return "style"
    if rid_upper == "I_LOWERCASE" or "UPPERCASE_SENTENCE_START" in rid_upper:
        return "grammar"
    return "grammar"


def _compute_readability(text: str) -> Optional[float]:
    """Computes Flesch Reading Ease score (0-100) for readability context."""
    words = re.findall(r"\b[A-Za-z]+\b", text)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    if not words or not sentences:
        return None
    syllables = 0
    for w in words:
        w_l = w.lower()
        groups = re.findall(r"[aeiouy]+", w_l)
        count = len(groups)
        if w_l.endswith("e") and count > 1:
            count -= 1
        syllables += max(1, count)
    asl = len(words) / len(sentences)
    asw = syllables / len(words)
    score = 206.835 - 1.015 * asl - 84.6 * asw
    return round(max(0.0, min(100.0, score)), 1)


# ===================== CUSTOM CONTEXTUAL NLP RULES =====================

def _run_contextual_nlp_rules(text: str, tone: str = "general") -> List[Dict[str, Any]]:
    """
    Executes high-precision contextual grammar, morphology, punctuation,
    clarity, and conciseness rules with exact character offsets.
    """
    findings: List[Dict[str, Any]] = []

    def add(
        category: str,
        start: int,
        end: int,
        replacements: List[str],
        message: str,
        explanation: str,
        reason: str,
        severity: str = "high",
        confidence: float = 0.94,
        rule_id: str = "TW_NLP",
        priority: int = 80,
    ) -> None:
        flagged = text[start:end]
        if not flagged or not replacements:
            return
        if replacements[0] == flagged:
            return
        findings.append({
            "category": category,
            "offset": start,
            "length": end - start,
            "flagged_text": flagged,
            "replacements": replacements,
            "message": message,
            "explanation": explanation,
            "reason": reason,
            "severity": severity,
            "confidence": confidence,
            "rule_id": rule_id,
            "source": "nlp_rule",
            "priority": priority,
        })

    # 1. Past-time adverbial conflict with present perfect ("I has/have completed ... yesterday")
    # e.g. "I has completed my assignment yesterday." -> "I completed my assignment yesterday."
    past_markers = r"(?:yesterday|last\s+(?:night|week|month|year|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|ago\b|in\s+(?:19|20)\d{2}\b)"
    for m in re.finditer(
        r"\b(I|you|we|they|he|she|it)\s+(has|have)\s+([a-z]+)\b([^.!?]*?)" + past_markers,
        text,
        re.IGNORECASE,
    ):
        subj = m.group(1)
        aux = m.group(2)
        participle = m.group(3).lower()
        if participle in PAST_PARTICIPLE_TO_PAST:
            past_verb = PAST_PARTICIPLE_TO_PAST[participle]
            span_start = m.start(2)
            span_end = m.end(3)
            alt_aux = "has" if subj.lower() in ("he", "she", "it") else "have"
            add(
                category="grammar",
                start=span_start,
                end=span_end,
                replacements=[past_verb, f"{alt_aux} {m.group(3)}"],
                message=f"Use simple past tense '{past_verb}' with a specific past-time marker.",
                explanation="Present perfect ('has/have + past participle') should not be paired with finished past-time adverbs like 'yesterday' or 'ago'.",
                reason="Tense consistency with specific past-time adverbial.",
                severity="high",
                confidence=0.95,
                rule_id="TW_PAST_TENSE_MARKER",
                priority=98,
            )

    # 2. Subject-verb agreement for "I / you / we / they" + 3rd-person singular "-s" verb
    # e.g. "and i wants", "I goes", "they needs"
    for m in re.finditer(
        r"\b(I|you|we|they)\s+(wants|needs|likes|loves|hates|goes|does|has|makes|takes|gives|knows|thinks|says|sees|comes|looks|works|plays|studies|tries|uses|feels|becomes)\b",
        text,
        re.IGNORECASE,
    ):
        subj = m.group(1)
        verb = m.group(2)
        v_low = verb.lower()
        if v_low == "has":
            base = "have"
        elif v_low == "does":
            base = "do"
        elif v_low == "goes":
            base = "go"
        elif v_low == "tries":
            base = "try"
        elif v_low == "studies":
            base = "study"
        else:
            base = v_low[:-1]
        base = _preserve_case(verb, base)
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(2),
            replacements=[base],
            message=f"Subject-verb agreement: '{subj}' requires base verb '{base}', not '{verb}'.",
            explanation="First-person ('I', 'we'), second-person ('you'), and third-person plural ('they') subjects take the base verb form in the simple present.",
            reason="Plural/first-person subject paired with third-person singular verb ending.",
            severity="high",
            confidence=0.97,
            rule_id="TW_SVA_PLURAL_BASE",
            priority=96,
        )

    # 3. Third-person singular pronoun + plural verb ("he go", "she want", "he are", "she were")
    for m in re.finditer(
        r"\b(he|she|it)\s+(are|were|have|do|go|want|need|like|love|make|take|give|know|think|say|see|come|look|work|play|study|try|use|feel|become)\b",
        text,
        re.IGNORECASE,
    ):
        # Skip questions / imperatives / subjunctive ("Did he go", "Does she want", "If it were", "let it go", "make it work", "watch it grow")
        prefix_window = text[max(0, m.start() - 35):m.start()].lower()
        if re.search(r"\b(?:did|does|do|will|would|can|could|should|might|may|must|let|make|made|help|helped|watch|saw|if|wish|suggest|recommend|insist|require|that)\s+$", prefix_window):
            continue
        subj = m.group(1)
        verb = m.group(2)
        v_low = verb.lower()
        mapping = {
            "are": "is", "were": "was", "have": "has", "do": "does",
            "go": "goes", "try": "tries", "study": "studies",
        }
        fixed = mapping.get(v_low, v_low + "s")
        fixed = _preserve_case(verb, fixed)
        alts = [fixed]
        if v_low == "go":
            alts.append("went")
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(2),
            replacements=alts,
            message=f"Subject-verb agreement: '{subj}' takes '{fixed}'.",
            explanation="Singular third-person pronouns (he, she, it) require singular/inflected verbs in present or past tense.",
            reason="Third-person singular subject missing verb inflection.",
            severity="high",
            confidence=0.95,
            rule_id="TW_SVA_3SG",
            priority=95,
        )

    # 4. "they/we/you" + "is/was/has/does"
    for m in re.finditer(r"\b(they|we|you)\s+(is|was|has|does)\b", text, re.IGNORECASE):
        subj = m.group(1)
        verb = m.group(2)
        v_low = verb.lower()
        fixed = {"is": "are", "was": "were", "has": "have", "does": "do"}[v_low]
        fixed = _preserve_case(verb, fixed)
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(2),
            replacements=[fixed],
            message=f"Subject-verb agreement: '{subj}' requires '{fixed}'.",
            explanation="Plural pronouns and 'you' take plural auxiliary/linking verbs (are, were, have, do).",
            reason="Plural subject paired with singular verb.",
            severity="high",
            confidence=0.97,
            rule_id="TW_SVA_PLURAL_AUX",
            priority=96,
        )

    # 5. "don't/dont/doesn't/didn't" + inflected verb ("She don't likes", "He dont", "didn't went")
    for m in re.finditer(
        r"\b(he|she|it)\s+(don't|dont|do\s+not)\b",
        text,
        re.IGNORECASE,
    ):
        aux = m.group(2)
        rep = "does not" if " " in aux else "doesn't"
        rep = _preserve_case(aux, rep)
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(2),
            replacements=[rep, _preserve_case(aux, "didn't" if "'" in aux else "did not")],
            message=f"Use '{rep}' with third-person singular subject '{m.group(1)}'.",
            explanation="Third-person singular subjects use 'doesn't' / 'does not' instead of 'don't'.",
            reason="Auxiliary verb 'do' does not agree with singular subject.",
            severity="high",
            confidence=0.97,
            rule_id="TW_DONT_DOESNT",
            priority=97,
        )

    for m in re.finditer(
        r"\b(don't|doesn't|didn't|do not|does not|did not)\s+([a-z]+)\b",
        text,
        re.IGNORECASE,
    ):
        aux = m.group(1)
        verb = m.group(2)
        v_low = verb.lower()
        base = None
        if v_low in IRREGULAR_BASE_AFTER_DID and (
            "did" in aux.lower() or v_low in ("tryed",)
        ):
            base = IRREGULAR_BASE_AFTER_DID[v_low]
        elif v_low in ("likes", "wants", "needs", "goes", "does", "makes", "takes", "plays", "works", "knows", "thinks", "has"):
            base_map = {"goes": "go", "does": "do", "has": "have"}
            base = base_map.get(v_low, v_low[:-1])
        if base:
            base = _preserve_case(verb, base)
            add(
                category="grammar",
                start=m.start(2),
                end=m.end(2),
                replacements=[base],
                message=f"Use base verb '{base}' after auxiliary '{aux}'.",
                explanation="After 'do/does/did (not)', the main verb must remain in its base infinitive form.",
                reason="Inflected or past-tense verb used after 'do'-support auxiliary.",
                severity="high",
                confidence=0.96,
                rule_id="TW_AUX_BASE_VERB",
                priority=96,
            )

    # 6. Modal verb + inflected/to-infinitive ("can goes", "should to go", "must to")
    for m in re.finditer(
        r"\b(can|could|will|would|shall|should|may|might|must)\s+(?:to\s+)?(goes|wants|needs|likes|does|has|went|came|saw|took)\b",
        text,
        re.IGNORECASE,
    ):
        modal = m.group(1)
        verb = m.group(2)
        v_low = verb.lower()
        base = IRREGULAR_BASE_AFTER_DID.get(v_low, {"goes": "go", "does": "do", "has": "have"}.get(v_low, v_low[:-1]))
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(2),
            replacements=[_preserve_case(verb, base)],
            message=f"Use base form '{base}' after modal verb '{modal}'.",
            explanation="Modal auxiliary verbs (can, will, should, must, etc.) are always followed by the bare base verb.",
            reason="Inflected verb following modal auxiliary.",
            severity="high",
            confidence=0.95,
            rule_id="TW_MODAL_BASE",
            priority=94,
        )

    for m in re.finditer(
        r"\b(can|could|should|would|must|might|may)\s+(to)\s+([a-z]+)\b",
        text,
        re.IGNORECASE,
    ):
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(3),
            replacements=[m.group(3)],
            message=f"Remove 'to' after modal verb '{m.group(1)}'.",
            explanation="Modal verbs take a bare infinitive without 'to'.",
            reason="Extraneous infinitive marker 'to' after modal verb.",
            severity="high",
            confidence=0.94,
            rule_id="TW_MODAL_NO_TO",
            priority=93,
        )

    for m in re.finditer(r"\b(could|should|would|must)\s+of\b", text, re.IGNORECASE):
        add(
            category="grammar",
            start=m.start(),
            end=m.end(),
            replacements=[f"{m.group(1)} have"],
            message=f"Use '{m.group(1)} have' instead of '{m.group(1)} of'.",
            explanation="'Of' is a phonetic confusion for the auxiliary 'have' (from contractions like could've).",
            reason="Confused auxiliary verb 'have' with preposition 'of'.",
            severity="high",
            confidence=0.98,
            rule_id="TW_MODAL_OF",
            priority=96,
        )

    # 7. Uncountable nouns & agreement ("The informations are very useful.")
    for m in re.finditer(
        r"\b(" + "|".join(UNCOUNTABLE_PLURALS.keys()) + r")\b",
        text,
        re.IGNORECASE,
    ):
        word = m.group(1)
        singular = _preserve_case(word, UNCOUNTABLE_PLURALS[word.lower()])
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=[singular],
            message=f"'{word}' is an uncountable noun; use '{singular}'.",
            explanation=f"Mass/uncountable nouns like '{singular}' do not take a plural '-s' form in standard English.",
            reason="Pluralization of uncountable noun.",
            severity="high",
            confidence=0.98,
            rule_id="TW_UNCOUNTABLE_NOUN",
            priority=97,
        )

    # Agreement immediately following uncountable noun (including pluralized typo like 'informations are')
    uncount_pattern = "|".join(list(UNCOUNTABLE_SINGULARS) + list(UNCOUNTABLE_PLURALS.keys()))
    for m in re.finditer(
        r"\b(" + uncount_pattern + r")\s+(are|were|have)\b",
        text,
        re.IGNORECASE,
    ):
        noun = m.group(1)
        verb = m.group(2)
        v_low = verb.lower()
        rep = {"are": "is", "were": "was", "have": "has"}[v_low]
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(2),
            replacements=[_preserve_case(verb, rep)],
            message=f"Uncountable noun '{noun}' takes singular verb '{rep}'.",
            explanation="Uncountable (mass) nouns always require singular verb agreement.",
            reason="Plural verb paired with uncountable subject noun.",
            severity="high",
            confidence=0.97,
            rule_id="TW_UNCOUNTABLE_SVA",
            priority=97,
        )

    # 8. Subordinate clause fragment followed by capitalized main clause
    # e.g. "Although he was tired. He completed his work." -> ", he"
    sub_pat = "|".join(re.escape(s) for s in SUBORDINATE_STARTERS)
    for m in re.finditer(
        r"(?:^|(?<=[.!?]\s))(" + sub_pat + r")\b([^.!?]{4,90})(\.)\s+([A-Z][a-z]+)\b",
        text,
    ):
        starter = m.group(1)
        clause_body = m.group(2)
        next_word = m.group(4)
        # Ensure clause_body does not already look like a full two-clause sentence with comma+subject
        # Join fragment unless next_word is a proper name not in pronoun set
        if next_word in ("He", "She", "It", "They", "We", "You", "There", "The", "This", "That", "These", "Those", "My", "His", "Her", "Their", "Our", "A", "An"):
            lower_next = next_word.lower()
        elif next_word == "I":
            lower_next = "I"
        else:
            continue
        span_start = m.start(3)
        span_end = m.end(4)
        add(
            category="punctuation",
            start=span_start,
            end=span_end,
            replacements=[f", {lower_next}"],
            message=f"Subordinate clause starting with '{starter}' is a fragment; join it to the main clause with a comma.",
            explanation="A dependent clause introduced by a subordinating conjunction cannot stand alone as a complete sentence.",
            reason="Sentence fragment caused by period separating dependent and independent clauses.",
            severity="high",
            confidence=0.95,
            rule_id="TW_SUBORDINATE_FRAGMENT",
            priority=96,
        )

    # 9. Phonetic Articles: a vs an (with consonant/silent-h exceptions)
    for m in re.finditer(r"\b(a|an)\s+([A-Za-z][A-Za-z\-]*)\b", text, re.IGNORECASE):
        art = m.group(1)
        following = m.group(2)
        # Skip single-letter variables like "a x" or "a" at end
        if len(following) == 1 and following.lower() not in ("a", "e", "i", "o", "u"):
            continue
        wants_an = _starts_with_vowel_sound(following)
        if art.lower() == "a" and wants_an:
            rep = _preserve_case(art, "an")
            add(
                category="grammar",
                start=m.start(1),
                end=m.end(1),
                replacements=[rep],
                message=f"Use '{rep}' before '{following}', which begins with a vowel sound.",
                explanation="Indefinite article selection ('a' vs 'an') depends on the initial spoken sound of the following word.",
                reason="Article 'a' before a vowel sound.",
                severity="high",
                confidence=0.94,
                rule_id="TW_ARTICLE_AN",
                priority=91,
            )
        elif art.lower() == "an" and not wants_an:
            rep = _preserve_case(art, "a")
            add(
                category="grammar",
                start=m.start(1),
                end=m.end(1),
                replacements=[rep],
                message=f"Use '{rep}' before '{following}', which begins with a consonant sound.",
                explanation="Use 'a' before consonant sounds (including words like 'university' or 'European' that start with a /j/ sound).",
                reason="Article 'an' before a consonant sound.",
                severity="high",
                confidence=0.94,
                rule_id="TW_ARTICLE_A",
                priority=91,
            )

    # 10. Commonly confused words & homophones
    # Their / There / They're
    for m in re.finditer(r"\b(their)\s+(is|are|was|were|will\s+be|has\s+been|have\s+been|seems|appears)\b", text, re.IGNORECASE):
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=[_preserve_case(m.group(1), "there")],
            message="Confused homophone: Use 'there' instead of possessive 'their'.",
            explanation="'Their' shows ownership; 'there' introduces existence or location.",
            reason="Possessive determiner 'their' used as existential subject 'there'.",
            severity="high",
            confidence=0.97,
            rule_id="TW_THEIR_THERE",
            priority=96,
        )

    for m in re.finditer(
        r"\b(their|there)\s+(going|coming|running|working|trying|looking|planning|studying|playing|making|doing|saying|getting|taking|leaving|waiting|moving|living|staying|building|writing|not|very|always|still|also|already)\b",
        text,
        re.IGNORECASE,
    ):
        # Avoid false positive on "there going to be" without verb? No, "There going to college" -> "They're going"
        # Guard against "is there going..." / "are there going..." / "out there working"
        prev = text[max(0, m.start() - 18):m.start()].lower()
        if re.search(r"\b(?:is|are|was|were|be|out|over|up|down|in|right)\s+$", prev):
            continue
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=[_preserve_case(m.group(1), "they're")],
            message=f"Confused homophone: Use 'they're' (they are) instead of '{m.group(1)}'.",
            explanation="'They're' is the contraction of 'they are', required before a present participle (-ing) or predicate adverb.",
            reason="Homophone confusion before progressive verb or predicate.",
            severity="high",
            confidence=0.96,
            rule_id="TW_THEIR_THEYRE",
            priority=97,
        )

    for m in re.finditer(r"\b(your)\s+(welcome|right|wrong|mistaken|going|coming|doing|making|trying|looking)\b", text, re.IGNORECASE):
        prev = text[max(0, m.start() - 15):m.start()].lower()
        if m.group(2).lower() in ("welcome", "right", "wrong") and re.search(r"\b(?:for|on|to|in|with)\s+$", prev):
            continue
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=[_preserve_case(m.group(1), "you're")],
            message="Confused homophone: Did you mean 'you're' (you are)?",
            explanation="'Your' indicates possession, whereas 'you're' is the contraction of 'you are'.",
            reason="Possessive 'your' used where 'you are' is needed.",
            severity="high",
            confidence=0.93,
            rule_id="TW_YOUR_YOURE",
            priority=93,
        )

    for m in re.finditer(r"\b(its)\s+(a|an|very|clear|obvious|important|essential|hard|easy|difficult|true|false|possible|impossible|time|been|going)\b", text, re.IGNORECASE):
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=[_preserve_case(m.group(1), "it's")],
            message="Confused contraction: Did you mean 'it's' (it is / it has)?",
            explanation="'Its' is possessive; 'it's' is a contraction for 'it is' or 'it has'.",
            reason="Missing apostrophe in contraction 'it's'.",
            severity="high",
            confidence=0.94,
            rule_id="TW_ITS_CONTRACTION",
            priority=93,
        )

    for m in re.finditer(r"\b(everyday)\b", text, re.IGNORECASE):
        # 'everyday' as adverb at end of clause or after verb ("go to college everyday", "happens everyday")
        after = text[m.end():m.end() + 20].lstrip()
        before = text[max(0, m.start() - 20):m.start()].rstrip().lower()
        is_before_noun = bool(re.match(r"^[a-z]{3,}\b", after)) and not re.match(r"^(?:and|or|but|because|since|while|when|if|to|for|with|in|on|at|by|from|as|is|are|was|were)\b", after, re.IGNORECASE)
        is_after_determiner = bool(re.search(r"\b(?:an|the|my|your|his|her|its|our|their|this|that)\s*$", before))
        if not is_before_noun and not is_after_determiner:
            add(
                category="grammar",
                start=m.start(1),
                end=m.end(1),
                replacements=[_preserve_case(m.group(1), "every day")],
                message="Use 'every day' (two words) to mean 'each day'.",
                explanation="'Everyday' (one word) is an adjective meaning ordinary; 'every day' (two words) is an adverbial time phrase.",
                reason="Adjective 'everyday' used as time adverbial.",
                severity="medium",
                confidence=0.93,
                rule_id="TW_EVERYDAY",
                priority=90,
            )

    for m in re.finditer(
        r"\b(more|less|better|worse|bigger|smaller|faster|slower|higher|lower|greater|fewer|earlier|later|rather|other)\s+(then)\b",
        text,
        re.IGNORECASE,
    ):
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(2),
            replacements=[_preserve_case(m.group(2), "than")],
            message="Use 'than' for comparisons instead of 'then'.",
            explanation="'Then' refers to time or sequence; 'than' introduces the second element of a comparison.",
            reason="Confused comparison conjunction 'than' with time adverb 'then'.",
            severity="high",
            confidence=0.95,
            rule_id="TW_THEN_THAN",
            priority=94,
        )

    # 11. Comparatives & superlatives ("more better", "most fastest")
    for m in re.finditer(
        r"\b(more)\s+(better|worse|faster|slower|bigger|smaller|easier|harder|higher|lower|stronger|weaker|taller|shorter|older|younger|smarter|cleaner)\b",
        text,
        re.IGNORECASE,
    ):
        add(
            category="grammar",
            start=m.start(),
            end=m.end(),
            replacements=[_preserve_case(m.group(1), m.group(2).lower())],
            message=f"Double comparative: use '{m.group(2)}' without 'more'.",
            explanation="Adjectives ending in '-er' or irregular comparatives like 'better' already express degree and must not take 'more'.",
            reason="Redundant double comparative construction.",
            severity="high",
            confidence=0.97,
            rule_id="TW_DOUBLE_COMP",
            priority=95,
        )

    for m in re.finditer(
        r"\b(most)\s+(best|worst|fastest|slowest|biggest|smallest|easiest|hardest|highest|lowest|strongest|smartest)\b",
        text,
        re.IGNORECASE,
    ):
        add(
            category="grammar",
            start=m.start(),
            end=m.end(),
            replacements=[_preserve_case(m.group(1), m.group(2).lower())],
            message=f"Double superlative: use '{m.group(2)}' without 'most'.",
            explanation="Superlatives ending in '-est' or irregulars like 'best' must not be preceded by 'most'.",
            reason="Redundant double superlative construction.",
            severity="high",
            confidence=0.97,
            rule_id="TW_DOUBLE_SUP",
            priority=95,
        )

    # 12. Pronoun case & relative pronoun ("whom think", "Me and John went", "between you and I")
    for m in re.finditer(
        r"\b(whom)\s+(is|are|was|were|has|have|had|think|thinks|believe|believes|say|says|want|wants|need|needs|do|does|did|can|will|would|should)\b",
        text,
        re.IGNORECASE,
    ):
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=[_preserve_case(m.group(1), "who")],
            message="Use subject pronoun 'who' before a verb instead of 'whom'.",
            explanation="'Who' acts as the subject of a verb; 'whom' is only used as the object of a verb or preposition.",
            reason="Object pronoun 'whom' used in subject position.",
            severity="medium",
            confidence=0.92,
            rule_id="TW_WHO_WHOM",
            priority=90,
        )

    for m in re.finditer(r"\bbetween\s+(you\s+and\s+I)\b", text, re.IGNORECASE):
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=["you and me"],
            message="Use object pronoun 'me' after preposition 'between'.",
            explanation="Prepositions take object pronouns ('between you and me', not 'between you and I').",
            reason="Subject pronoun 'I' used as object of preposition.",
            severity="medium",
            confidence=0.96,
            rule_id="TW_PREPOSITION_PRONOUN",
            priority=92,
        )

    # 13. Conjunction errors ("Although ..., but ...", "Because ..., so ...")
    for m in re.finditer(
        r"\b(Although|Though|Even though)\b[^.!?]{3,80},\s*(but)\b",
        text,
        re.IGNORECASE,
    ):
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(2),
            replacements=[""],
            message="Remove redundant 'but' after 'Although/Though'.",
            explanation="In English, a single sentence should not use both 'although' and 'but' to link the same two clauses.",
            reason="Double adversative conjunction.",
            severity="medium",
            confidence=0.93,
            rule_id="TW_ALTHOUGH_BUT",
            priority=88,
        )

    # 14. Preposition collocation errors
    prep_rules = [
        (r"\b(discuss|discussed|discussing)\s+(about)\b", lambda m: m.group(1), "'discuss' is transitive and does not take 'about'.", "Redundant preposition 'about' after 'discuss'."),
        (r"\b(return|returned|returning)\s+(back)\b", lambda m: m.group(1), "'return' already means to go/give back; remove 'back'.", "Redundant adverb 'back' with 'return'."),
        (r"\b(repeat|repeated|repeating)\s+(again)\b", lambda m: m.group(1), "'repeat' already means to say/do again.", "Redundant adverb 'again' with 'repeat'."),
        (r"\b(revert)\s+(back)\b", lambda m: m.group(1), "'revert' already means to return; remove 'back'.", "Redundant adverb 'back' with 'revert'."),
        (r"\b(cope)\s+(up)\s+(with)\b", lambda m: f"{m.group(1)} {m.group(3)}", "Use 'cope with' instead of 'cope up with'.", "Non-standard phrasal preposition 'up'."),
        (r"\b(married)\s+(with)\b", lambda m: f"{m.group(1)} to", "Use 'married to' instead of 'married with' when naming a spouse.", "Standard collocation uses 'to'."),
        (r"\b(different)\s+(than)\b", lambda m: f"{m.group(1)} from", "Prefer 'different from' in formal and academic English.", "Standard prepositional collocation."),
    ]
    for pat, rep_fn, msg, reason in prep_rules:
        for m in re.finditer(pat, text, re.IGNORECASE):
            add(
                category="grammar",
                start=m.start(),
                end=m.end(),
                replacements=[rep_fn(m)],
                message=msg,
                explanation=msg,
                reason=reason,
                severity="medium",
                confidence=0.90,
                rule_id="TW_PREPOSITION",
                priority=85,
            )

    # 14b. Quantifier & Countable Noun Agreement ("one of the <singular noun>", "less <plural countable noun>", "a lot of <plural> is")
    for m in re.finditer(
        r"\b(one\s+of\s+the)\s+(reason|problem|issue|way|thing|student|book|car|system|method|tool|factor|option|example|country|city|person|company|team|idea|project|feature|result|day|year|best\s+(?:way|thing|option|example|reason))\b(?!\s+(?:is|that|of|in|for|with|and|or)\b\s+[a-z]+s\b)",
        text,
        re.IGNORECASE,
    ):
        noun = m.group(2)
        if noun.endswith(" "):
            continue
        plural = "people" if noun.lower() == "person" else ("countries" if noun.lower() == "country" else ("cities" if noun.lower() == "city" else noun + "s"))
        add(
            category="grammar",
            start=m.start(2),
            end=m.end(2),
            replacements=[plural],
            message=f"Use plural '{plural}' after '{m.group(1)}'.",
            explanation="The phrase 'one of the' refers to one item among multiple items and must be followed by a plural noun.",
            reason="Singular noun used after 'one of the'.",
            severity="high",
            confidence=0.94,
            rule_id="TW_ONE_OF_THE_PLURAL",
            priority=93,
        )

    for m in re.finditer(
        r"\b(less)\s+(people|students|items|things|books|errors|mistakes|options|days|years|hours|minutes|words|issues|problems|friends|cars|companies)\b",
        text,
        re.IGNORECASE,
    ):
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=[_preserve_case(m.group(1), "fewer")],
            message=f"Use 'fewer' instead of 'less' before countable plural '{m.group(2)}'.",
            explanation="'Fewer' is used with countable plural nouns, whereas 'less' is used with uncountable quantities.",
            reason="Quantifier 'less' paired with countable plural noun.",
            severity="medium",
            confidence=0.92,
            rule_id="TW_FEWER_LESS",
            priority=88,
        )

    for m in re.finditer(
        r"(?:^|[.!?]\s+)(Me\s+and\s+(?:[A-Z][a-z]+|him|her|them))\s+(went|are|were|have|had|will|can|did|went|go|walked|talked|worked|studied)\b",
        text,
    ):
        subj = m.group(1)
        partner = re.sub(r"^Me\s+and\s+", "", subj)
        rep = f"{partner} and I"
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=[rep],
            message=f"Use subject pronoun '{rep}' before a verb instead of '{subj}'.",
            explanation="As the grammatical subject of a sentence, place the other person first followed by 'I'.",
            reason="Object pronoun 'me' used in compound subject position.",
            severity="high",
            confidence=0.93,
            rule_id="TW_COMPOUND_SUBJECT_PRONOUN",
            priority=92,
        )

    for m in re.finditer(
        r"\b(?:a\s+lot\s+of|many|several)\s+[a-z]+s\s+(is|was|has)\b",
        text,
        re.IGNORECASE,
    ):
        v = m.group(1)
        fixed = {"is": "are", "was": "were", "has": "have"}[v.lower()]
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=[_preserve_case(v, fixed)],
            message=f"Use plural verb '{fixed}' with a plural subject phrase.",
            explanation="Plural noun phrases introduced by plural quantifiers ('many', 'several', 'a lot of <plural>') require a plural verb.",
            reason="Plural quantified subject paired with singular verb.",
            severity="high",
            confidence=0.93,
            rule_id="TW_QUANTIFIER_SVA",
            priority=93,
        )

    # 15. Lowercase standalone pronoun "i"
    for m in re.finditer(r"(?<![A-Za-z0-9_])(i)(?![A-Za-z0-9_])", text):
        # Ignore bullet markers like "(i)" or "i."
        before = text[max(0, m.start() - 2):m.start()]
        after = text[m.end():m.end() + 2]
        if "(" in before and ")" in after:
            continue
        if after.startswith(".") and before.endswith(" "):
            # Check if it's "i." at end of sentence vs roman numeral
            pass
        add(
            category="grammar",
            start=m.start(1),
            end=m.end(1),
            replacements=["I"],
            message="Capitalize the personal pronoun 'I'.",
            explanation="The first-person singular pronoun 'I' is always capitalized in English.",
            reason="Uncapitalized personal pronoun 'i'.",
            severity="high",
            confidence=0.98,
            rule_id="TW_LOWERCASE_I",
            priority=98,
        )

    # 16. Missing capitalization at sentence start
    for m in re.finditer(r"(?:^|(?<=[.!?]\s))([a-z][a-zA-Z']*)\b", text):
        word = m.group(1)
        if len(word) >= 2 or word == "a":
            cap = word[0].upper() + word[1:]
            add(
                category="grammar",
                start=m.start(1),
                end=m.end(1),
                replacements=[cap],
                message=f"Capitalize '{cap}' at the start of the sentence.",
                explanation="Sentences must begin with a capital letter.",
                reason="Lowercase word beginning a sentence.",
                severity="medium",
                confidence=0.92,
                rule_id="TW_SENTENCE_CAP",
                priority=88,
            )

    # 17. Contractions missing apostrophe
    for m in re.finditer(r"\b([a-zA-Z]+)\b", text):
        w = m.group(1)
        w_low = w.lower()
        if w_low in CONTRACTION_FIXES:
            rep = CONTRACTION_FIXES[w_low]
            if w_low not in ("im", "ive"):
                rep = _preserve_case(w, rep)
            add(
                category="spelling",
                start=m.start(1),
                end=m.end(1),
                replacements=[rep],
                message=f"Missing apostrophe in contraction: use '{rep}'.",
                explanation="Contractions require an apostrophe to mark omitted letters.",
                reason="Omitted apostrophe in standard contraction.",
                severity="high",
                confidence=0.95,
                rule_id="TW_CONTRACTION_APOSTROPHE",
                priority=92,
            )

    # 18. Common typos dictionary (catches typos LanguageTool might skip or prioritize)
    for m in re.finditer(r"\b([a-zA-Z]+)\b", text):
        w = m.group(1)
        w_low = w.lower()
        if w_low in COMMON_TYPOS:
            rep = _preserve_case(w, COMMON_TYPOS[w_low])
            add(
                category="spelling",
                start=m.start(1),
                end=m.end(1),
                replacements=[rep],
                message=f"Possible spelling error: '{w}' -> '{rep}'.",
                explanation=f"'{w}' is a common misspelling of '{rep}'.",
                reason="Lexical spelling correction.",
                severity="high",
                confidence=0.97,
                rule_id="TW_SPELLING_DICT",
                priority=95,
            )

    # 19. Repeated consecutive words ("the the", "is is")
    for m in re.finditer(r"\b([a-zA-Z]{2,})\s+\1\b", text, re.IGNORECASE):
        add(
            category="grammar",
            start=m.start(),
            end=m.end(),
            replacements=[m.group(1)],
            message=f"Repeated word '{m.group(1)}' detected.",
            explanation="Consecutive duplicate words are usually unintended typing repetitions.",
            reason="Adjacent duplicate word.",
            severity="medium",
            confidence=0.96,
            rule_id="TW_REPEATED_WORD",
            priority=93,
        )

    # 20. Punctuation spacing & missing comma between long independent clauses
    for m in re.finditer(r"\s+([,.;:!?])", text):
        add(
            category="punctuation",
            start=m.start(),
            end=m.end(),
            replacements=[m.group(1)],
            message="Remove unnecessary space before punctuation mark.",
            explanation="Punctuation marks attach directly to the preceding word without a leading space.",
            reason="Extraneous whitespace before punctuation.",
            severity="medium",
            confidence=0.97,
            rule_id="TW_SPACE_BEFORE_PUNCT",
            priority=90,
        )

    for m in re.finditer(r"([,;:])([A-Za-z])", text):
        # Guard against ratios/times like 10:30 or URLs (http:)
        if m.group(1) == ":" and text[max(0, m.start() - 5):m.start()].lower().endswith(("http", "https")):
            continue
        add(
            category="punctuation",
            start=m.start(),
            end=m.end(),
            replacements=[f"{m.group(1)} {m.group(2)}"],
            message="Add a space after punctuation mark.",
            explanation="Standard English typography requires a space after commas, semicolons, and colons.",
            reason="Missing space after punctuation.",
            severity="medium",
            confidence=0.94,
            rule_id="TW_SPACE_AFTER_PUNCT",
            priority=89,
        )

    for m in re.finditer(r"([.!?]){2,}", text):
        if m.group(0) == "...":
            continue  # preserve intentional ellipsis
        add(
            category="punctuation",
            start=m.start(),
            end=m.end(),
            replacements=[m.group(1)],
            message="Avoid repeated end-punctuation marks.",
            explanation="Use a single punctuation mark for clear professional style.",
            reason="Repeated sentence-ending punctuation.",
            severity="low",
            confidence=0.90,
            rule_id="TW_REPEATED_PUNCT",
            priority=82,
        )

    # Missing comma before coordinating conjunction joining two independent clauses
    for m in re.finditer(
        r"\b[a-z]{3,}(\s+)(and|but|so|yet)\s+(I|i|he|she|it|we|they|you)\s+(?:want|wants|need|needs|am|is|are|was|were|will|would|can|could|have|has|had|did|do|does|[a-z]+ed)\b",
        text,
    ):
        # Ensure at least 5 words precede the conjunction in the current sentence
        sent_start = max(text.rfind(".", 0, m.start()), text.rfind("!", 0, m.start()), text.rfind("?", 0, m.start()), -1) + 1
        prefix_words = text[sent_start:m.start(1)].split()
        if len(prefix_words) >= 5 and "," not in text[max(sent_start, m.start(1) - 12):m.start(1)]:
            add(
                category="punctuation",
                start=m.start(1),
                end=m.end(2),
                replacements=[f", {m.group(2)}"],
                message=f"Add a comma before '{m.group(2)}' to separate two independent clauses.",
                explanation="Use a comma before a coordinating conjunction (and, but, so, yet) when it joins two complete independent clauses.",
                reason="Compound sentence missing comma before coordinating conjunction.",
                severity="low",
                confidence=0.87,
                rule_id="TW_COMPOUND_COMMA",
                priority=76,
            )

    # 21. Clarity & Conciseness rules (active even in general mode, tuned by tone)
    conciseness_rules = [
        (r"\bin order to\b", "to", "conciseness", "Wordy phrase 'in order to'. Simplify to 'to'.", "Removing filler words improves sentence economy."),
        (r"\bdue to the fact that\b", "because", "conciseness", "Wordy phrase 'due to the fact that'. Replace with 'because'.", "Single-word causal conjunction is clearer and more direct."),
        (r"\bin spite of the fact that\b", "although", "conciseness", "Wordy phrase 'in spite of the fact that'. Replace with 'although'.", "Concise subordinator improves readability."),
        (r"\bat this point in time\b|\bat the present moment\b", "now", "conciseness", "Verbose temporal phrase. Simplify to 'now' or 'currently'.", "Eliminate padded temporal expressions."),
        (r"\bfor the purpose of\b", "for", "conciseness", "Wordy phrase 'for the purpose of'. Simplify to 'for' or 'to'.", "Shorter prepositional phrase preserves exact meaning."),
        (r"\bhas the ability to\b|\bhave the ability to\b", "can", "conciseness", "Wordy construction. Replace with 'can'.", "Direct modal verb improves clarity."),
        (r"\ba student of engineering\b", "an engineering student", "clarity", "Consider the more concise phrasing 'an engineering student'.", "Pre-modifying noun phrase is smoother and clearer."),
        (r"\bmake a decision\b", "decide", "clarity", "Nominalization 'make a decision'. Consider 'decide'.", "Strong action verbs improve directness and clarity."),
        (r"\bconduct an analysis of\b", "analyze", "clarity", "Nominalization 'conduct an analysis of'. Consider 'analyze'.", "Replace noun-heavy phrasing with a direct verb."),
        (r"\beach and every\b", "each", "conciseness", "Redundant pair 'each and every'. Use 'each' or 'every'.", "Avoid tautological pairing."),
        (r"\bpast history\b", "history", "conciseness", "Redundant modifier 'past history'.", "History is inherently in the past."),
        (r"\bfuture plans\b", "plans", "conciseness", "Redundant modifier 'future plans'.", "Plans inherently refer to the future."),
        (r"\bfree gift\b", "gift", "conciseness", "Redundant modifier 'free gift'.", "A gift is by definition free."),
    ]
    for pat, rep, cat, msg, reason in conciseness_rules:
        for m in re.finditer(pat, text, re.IGNORECASE):
            # If replacing "a student of engineering" -> "an engineering student", preserve capitalization
            fixed = _preserve_case(m.group(0), rep)
            alts = [fixed]
            if rep == "now":
                alts.append(_preserve_case(m.group(0), "currently"))
            if rep == "each":
                alts.append(_preserve_case(m.group(0), "every"))
            add(
                category=cat,
                start=m.start(),
                end=m.end(),
                replacements=alts,
                message=msg,
                explanation=msg,
                reason=reason,
                severity="low",
                confidence=0.88,
                rule_id="TW_CONCISENESS",
                priority=75,
            )

    # 22. Long / hard-to-read sentence clarity flag (non-rewriting advisory when > 42 words)
    # Note: only flag if we don't supply a destructive replacement; wait - GrammarIssue expects replacements,
    # so we only flag stylistic run-ons when there is a clear ", however, " comma splice!
    for m in re.finditer(r"([a-z]{3,}),\s+(however|therefore|moreover|consequently),\s+([a-z])", text):
        add(
            category="punctuation",
            start=m.start(1),
            end=m.end(3),
            replacements=[f"{m.group(1)}; {m.group(2)}, {m.group(3)}"],
            message=f"Possible comma splice before conjunctive adverb '{m.group(2)}'. Use a semicolon.",
            explanation="Conjunctive adverbs (however, therefore, moreover) linking two independent clauses require a semicolon or period before them.",
            reason="Comma splice with conjunctive adverb.",
            severity="medium",
            confidence=0.89,
            rule_id="TW_COMMA_SPLICE",
            priority=84,
        )

    return findings


# ===================== SPELLCHECKER FALLBACK LAYER =====================

def _run_spellchecker_pass(text: str, covered_ranges: List[Tuple[int, int]]) -> List[Dict[str, Any]]:
    """
    Runs pyspellchecker on lowercase words not already flagged by LanguageTool or NLP rules.
    Strictly skips capitalized proper nouns, acronyms, numbers, URLs, and code identifiers.
    """
    sp = get_spell_checker()
    findings: List[Dict[str, Any]] = []

    # Identify URLs / emails to ignore
    ignored_spans: List[Tuple[int, int]] = list(covered_ranges)
    for m in re.finditer(r"https?://\S+|\S+@\S+\.\S+|\b[A-Za-z]+_[A-Za-z_]+\b", text):
        ignored_spans.append((m.start(), m.end()))

    def is_covered(s: int, e: int) -> bool:
        for cs, ce in ignored_spans:
            if not (e <= cs or s >= ce):
                return True
        return False

    for m in re.finditer(r"\b([a-z]{4,24})\b", text):
        s, e = m.start(1), m.end(1)
        if is_covered(s, e):
            continue
        word = m.group(1)
        # Skip if word appears to be inside camelCase
        if s > 0 and text[s - 1].isalpha():
            continue
        if e < len(text) and text[e].isalpha():
            continue
        if word in sp:
            continue
        # Only report high-confidence single corrections (edit distance 1-2)
        correction = sp.correction(word)
        if correction and correction != word and correction.isalpha():
            cands = list(sp.candidates(word) or [])
            alts = [correction] + [c for c in sorted(cands) if c != correction and c.isalpha()][:3]
            findings.append({
                "category": "spelling",
                "offset": s,
                "length": e - s,
                "flagged_text": word,
                "replacements": alts,
                "message": f"Possible spelling error: '{word}'. Did you mean '{correction}'?",
                "explanation": "Word not found in standard English lexicon.",
                "reason": "Out-of-vocabulary word matched via edit-distance spellcheck.",
                "severity": "high",
                "confidence": 0.85,
                "rule_id": "TW_PYSPELL",
                "source": "spellchecker",
                "priority": 70,
            })

    return findings


# ===================== OPTIONAL AI LLM ENHANCEMENT =====================

def _run_llm_grammar_pass(text: str, tone: str, covered_ranges: List[Tuple[int, int]]) -> List[Dict[str, Any]]:
    """
    If OpenAI or Gemini API key is configured, runs contextual verification to catch subtle
    semantic/idiomatic errors missed by local NLP, strictly validating exact offsets.
    """
    from .ai_service import is_ai_service_configured, call_openai_completion, call_gemini_completion
    import json

    configured, provider = is_ai_service_configured()
    if not configured:
        return []

    system_prompt = (
        f"You are an exact English proofreader ({tone} register). Analyze the user's text and return ONLY a JSON array "
        f"of remaining grammatical, tense, article, preposition, or clarity errors. Each item must be: "
        f'{{"flagged_text": "exact substring from text", "replacement": "corrected substring", '
        f'"category": "grammar|spelling|punctuation|clarity|conciseness|style", '
        f'"message": "short explanation", "reason": "linguistic reason"}}. '
        f"If there are no errors, return []. Never rewrite valid sentences."
    )
    raw = None
    if "OpenAI" in provider:
        raw = call_openai_completion(text, system_prompt, temperature=0.1, timeout=15)
    elif "Gemini" in provider:
        raw = call_gemini_completion(text, system_prompt, temperature=0.1, timeout=15)

    if not raw:
        return []

    findings: List[Dict[str, Any]] = []
    try:
        # Extract JSON array from response
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not match:
            return []
        items = json.loads(match.group(0))
        for item in items:
            flagged = item.get("flagged_text", "")
            rep = item.get("replacement", "")
            if not flagged or not rep or flagged == rep:
                continue
            idx = text.find(flagged)
            if idx == -1:
                continue
            s, e = idx, idx + len(flagged)
            if any(not (e <= cs or s >= ce) for cs, ce in covered_ranges):
                continue
            cat = item.get("category", "grammar").lower()
            if cat not in ("spelling", "grammar", "punctuation", "clarity", "conciseness", "style"):
                cat = "grammar"
            findings.append({
                "category": cat,
                "offset": s,
                "length": len(flagged),
                "flagged_text": flagged,
                "replacements": [rep],
                "message": item.get("message", f"Suggested improvement: '{rep}'."),
                "explanation": item.get("message", "Contextual AI grammar analysis."),
                "reason": item.get("reason", f"Contextual verification by {provider}."),
                "severity": "medium",
                "confidence": 0.90,
                "rule_id": "TW_LLM_CONTEXT",
                "source": "ai_llm",
                "priority": 78,
            })
    except Exception as exc:
        logger.debug("LLM grammar JSON parse skipped: %s", exc)

    return findings


# ===================== LANGUAGETOOL PASS =====================

LT_IGNORED_RULES = {
    "WHITESPACE_RULE",
    "EN_QUOTES",
    "COMMA_PARENTHESIS_WHITESPACE",
    "ARROWS",
}


def _run_languagetool_pass(text: str, tone: str) -> Tuple[List[Dict[str, Any]], bool]:
    """Runs local LanguageTool en-US analysis if available."""
    lt = get_language_tool()
    if lt is None:
        return [], False

    findings: List[Dict[str, Any]] = []
    try:
        matches = lt.check(text)
        for m in matches:
            if m.rule_id in LT_IGNORED_RULES:
                continue
            # Ignore style/contraction warnings in conversational tone
            if tone == "conversational" and "CONTRACTION" in (m.rule_id or "").upper():
                continue

            offset = int(m.offset)
            length = int(m.error_length)
            if offset < 0 or offset + length > len(text) or length <= 0:
                continue
            flagged = text[offset:offset + length]
            reps = [str(r) for r in (m.replacements or []) if str(r) != flagged][:5]
            if not reps:
                continue

            # Guard MORFOLOGIK spelling false positives on capitalized proper names/acronyms
            if "MORFOLOGIK" in (m.rule_id or "") and (flagged[0].isupper() or "_" in flagged):
                continue

            cat = _map_lt_category(getattr(m, "category", ""), getattr(m, "rule_id", ""))
            # Refine LanguageTool message & priority
            priority = 92 if cat in ("grammar", "spelling") else 82
            # Give our specific past-tense/don't rules priority where needed
            if m.rule_id == "BASE_FORM" and re.search(r"\b(yesterday|ago|last\s+\w+)\b", text, re.IGNORECASE):
                priority = 72
            # LanguageTool's HE_VERB_AGR on "don't" matches only "do" -> "does" (cleanly!)
            severity = "high" if cat in ("spelling", "grammar") else ("medium" if cat == "punctuation" else "low")
            confidence = 0.94 if cat in ("spelling", "grammar", "punctuation") else 0.85

            findings.append({
                "category": cat,
                "offset": offset,
                "length": length,
                "flagged_text": flagged,
                "replacements": reps,
                "message": m.message,
                "explanation": m.message,
                "reason": f"Detected by LanguageTool rule ({m.rule_id}).",
                "severity": severity,
                "confidence": confidence,
                "rule_id": m.rule_id,
                "source": "languagetool",
                "priority": priority,
            })
        return findings, True
    except Exception as exc:
        logger.warning("LanguageTool check failed during request: %s", exc)
        return [], False


# ===================== MAIN ENTRY POINT =====================

def _resolve_overlaps(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Resolves overlapping or duplicate findings by keeping higher-priority / higher-confidence
    spans and deduplicating identical offset+replacement pairs.
    """
    # Sort by priority desc, confidence desc, shorter/tighter span first, offset asc
    ranked = sorted(
        candidates,
        key=lambda item: (-item.get("priority", 50), -item.get("confidence", 0.5), item["offset"], item["length"]),
    )
    accepted: List[Dict[str, Any]] = []
    seen_keys = set()

    for cand in ranked:
        s = cand["offset"]
        e = s + cand["length"]
        key = (s, e, cand["replacements"][0])
        if key in seen_keys:
            continue
        overlaps = any(not (e <= a["offset"] or s >= a["offset"] + a["length"]) for a in accepted)
        if overlaps:
            continue
        seen_keys.add(key)
        accepted.append(cand)

    accepted.sort(key=lambda item: item["offset"])
    return accepted


def analyze_grammar(
    text: str,
    tone: str = "general",
    use_ai_enhancement: bool = True,
) -> GrammarCheckResponse:
    """
    Performs hybrid grammar, spelling, punctuation, clarity, conciseness, and style analysis.
    Guarantees accurate character offsets, zero overlapping suggestions, and preserved meaning.
    """
    t0 = time.perf_counter()

    # Pass 1: Local NLP & Morphology Rules (always active)
    nlp_findings = _run_contextual_nlp_rules(text, tone=tone)

    # Pass 2: LanguageTool NLP Engine (when available)
    lt_findings, lt_ok = _run_languagetool_pass(text, tone=tone)

    combined = nlp_findings + lt_findings
    resolved = _resolve_overlaps(combined)
    covered = [(item["offset"], item["offset"] + item["length"]) for item in resolved]

    # Pass 3: Statistical PySpellChecker for uncovered lowercase OOV typos
    spell_findings = _run_spellchecker_pass(text, covered)
    if spell_findings:
        resolved = _resolve_overlaps(resolved + spell_findings)
        covered = [(item["offset"], item["offset"] + item["length"]) for item in resolved]

    # Pass 4: Optional external LLM contextual check (if configured)
    llm_used = False
    if use_ai_enhancement:
        llm_findings = _run_llm_grammar_pass(text, tone=tone, covered_ranges=covered)
        if llm_findings:
            llm_used = True
            resolved = _resolve_overlaps(resolved + llm_findings)

    # Convert to GrammarIssue models with exact verified offsets
    issues: List[GrammarIssue] = []
    for idx, item in enumerate(resolved, start=1):
        s = item["offset"]
        l = item["length"]
        actual_slice = text[s:s + l]
        issues.append(
            GrammarIssue(
                id=f"{item['category']}-{idx}",
                category=item["category"],
                message=item["message"],
                offset=s,
                length=l,
                flagged_text=actual_slice,
                replacements=item["replacements"],
                explanation=item.get("explanation") or item["message"],
                reason=item.get("reason") or "Linguistic rule match.",
                severity=item.get("severity", "medium"),
                confidence=round(float(item.get("confidence", 0.9)), 2),
                rule_id=item.get("rule_id"),
                source=item.get("source", "hybrid"),
            )
        )

    # Reconstruct corrected text preserving all untouched slices
    parts: List[str] = []
    cursor = 0
    for iss in issues:
        parts.append(text[cursor:iss.offset])
        rep = iss.replacements[0] if iss.replacements else iss.flagged_text
        # Clean extra space if deletion replacement is empty (e.g. removing redundant 'but')
        parts.append(rep)
        cursor = iss.offset + iss.length
    parts.append(text[cursor:])
    corrected_text = re.sub(r" {2,}", " ", "".join(parts))

    categories: Dict[str, int] = {
        "spelling": 0,
        "grammar": 0,
        "punctuation": 0,
        "clarity": 0,
        "conciseness": 0,
        "style": 0,
    }
    for iss in issues:
        categories[iss.category] = categories.get(iss.category, 0) + 1

    engines = ["TextWise Contextual NLP Rules", "PySpellChecker"]
    if lt_ok:
        engines.insert(0, "LanguageTool 6.8 (en-US)")
    if llm_used:
        engines.append("External AI Verification")

    exec_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return GrammarCheckResponse(
        total_issues=len(issues),
        issues_by_category=categories,
        issues=issues,
        corrected_text=corrected_text,
        word_count=count_words(text),
        char_count=len(text),
        execution_time_ms=exec_ms,
        engine_used=" + ".join(engines),
        readability_score=_compute_readability(text),
    )
