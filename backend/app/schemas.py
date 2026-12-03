"""Pydantic Request and Response Schemas."""

import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field


# ===================== AUTH SCHEMAS =====================

class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime.datetime

    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str
    dev_reset_token: Optional[str] = None  # Only exposed in dev mode when SMTP is unavailable


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    exp: Optional[int] = None


# ===================== SIMILARITY & DAA SCHEMAS =====================

class SimilarityRequest(BaseModel):
    doc1: str
    doc2: str
    case_sensitive: bool = False
    normalize_whitespace: bool = True
    ignore_punctuation: bool = False
    include_dp_table: bool = True
    dp_table_limit: int = 25
    save_to_history: bool = False
    doc1_title: Optional[str] = "Document A"
    doc2_title: Optional[str] = "Document B"


class SimilarityResponse(BaseModel):
    status: str
    scores: Dict[str, float]
    raw_metrics: Dict[str, Any]
    benchmarks: Dict[str, Any]
    complexity: Dict[str, str]
    reconstructed_lcs_excerpt: str
    common_words_sample: List[str]
    diff_visualization: Dict[str, Any]
    dp_lcs_visualization: Optional[Dict[str, Any]] = None
    dp_lev_visualization: Optional[Dict[str, Any]] = None
    normalization_applied: Dict[str, bool]
    record_id: Optional[int] = None


# ===================== PLAGIARISM CHECK SCHEMAS =====================

class PlagiarismRequest(BaseModel):
    source_doc: str
    target_doc: str
    case_sensitive: bool = False
    normalize_whitespace: bool = True
    save_to_history: bool = False
    source_title: Optional[str] = "Original Source"
    target_title: Optional[str] = "Compared Document"
    check_public_sources: bool = False


class PlagiarismResponse(BaseModel):
    similarity_percentage: float
    lcs_percentage: float
    edit_similarity_percentage: float
    matched_word_count: int
    source_word_count: int
    target_word_count: int
    matching_segments: List[Dict[str, Any]]
    segments_source: List[Dict[str, Any]]
    segments_target: List[Dict[str, Any]]
    execution_time_ms: float
    disclaimer: str
    record_id: Optional[int] = None
    # Enhanced hybrid metrics
    exact_matching_percentage: float = 0.0
    partial_matching_percentage: float = 0.0
    semantic_similarity_percentage: float = 0.0
    structural_similarity_percentage: float = 0.0
    word_overlap_percentage: float = 0.0
    tfidf_cosine_percentage: float = 0.0
    ngram_jaccard_percentage: float = 0.0
    word_lcs_percentage: float = 0.0
    matching_phrase_count: int = 0
    matching_sentence_count: int = 0
    matching_paragraph_count: int = 0
    common_expression_count: int = 0
    unique_source_percentage: float = 0.0
    unique_target_percentage: float = 0.0
    algorithms_used: List[str] = []
    metric_contributions: List[Dict[str, Any]] = []
    sentence_matches: List[Dict[str, Any]] = []
    paragraph_matches: List[Dict[str, Any]] = []
    analysis_mode: str = "document_to_document"
    external_sources: List[Dict[str, Any]] = []
    external_source_status: Optional[str] = None


# ===================== GRAMMAR CHECK SCHEMAS =====================

class GrammarCheckRequest(BaseModel):
    text: str
    tone: Optional[str] = "general"  # academic, professional, conversational, general
    use_ai_enhancement: bool = True


class GrammarIssue(BaseModel):
    id: str
    category: str  # spelling, grammar, punctuation, clarity, conciseness, style
    message: str
    offset: int
    length: int
    flagged_text: str
    replacements: List[str]
    explanation: Optional[str] = None
    reason: Optional[str] = None
    severity: str = "medium"  # high, medium, low
    confidence: float = 0.9
    rule_id: Optional[str] = None
    source: str = "hybrid"


class GrammarCheckResponse(BaseModel):
    total_issues: int
    issues_by_category: Dict[str, int]
    issues: List[GrammarIssue]
    corrected_text: str
    word_count: int
    char_count: int
    engine_used: str
    execution_time_ms: float = 0.0
    readability_score: Optional[float] = None


# ===================== PARAPHRASER SCHEMAS =====================

class ParaphraseRequest(BaseModel):
    text: str
    mode: str = "Standard"  # Standard, Fluency, Formal, Simple, Creative
    regenerate: bool = False
    variation_seed: int = 0
    save_to_history: bool = False


class ParaphraseResponse(BaseModel):
    original_text: str
    paraphrased_text: str
    mode: str
    original_word_count: int
    paraphrased_word_count: int
    diff_segments: List[Dict[str, Any]]
    engine_configured: bool
    status_note: Optional[str] = None
    # Validation, provider transparency & regeneration metadata
    status: str = "success"  # success, warning, failed
    provider_used: str = "Local Context-Aware NLP Engine"
    model_used: Optional[str] = None
    validation_passed: bool = True
    meaning_preserved: bool = True
    validation_details: Dict[str, Any] = {}
    changes_made: List[str] = []
    warnings: List[str] = []
    can_retry: bool = True
    variation_seed: int = 0
    execution_time_ms: float = 0.0
    record_id: Optional[int] = None


# ===================== AI DETECTOR SCHEMAS =====================

class AIDetectorRequest(BaseModel):
    text: str


class SentenceAnalysis(BaseModel):
    sentence: str
    ai_probability: float
    is_flagged: bool
    label: str  # AI-like, Human-like, Mixed
    perplexity: Optional[float] = None
    burstiness: Optional[float] = None
    word_count: int = 0
    reasons: List[str] = []
    structural_pattern: Optional[str] = None


class AIDetectorResponse(BaseModel):
    overall_ai_probability: float
    classification: str
    confidence_level: str
    sentences: List[SentenceAnalysis]
    word_count: int
    perplexity_score: float
    burstiness_score: float
    detector_service: str
    service_configured: bool
    disclaimer: str
    # Enhanced multi-feature diagnostics
    human_likelihood: float = 50.0
    uncertainty_margin: float = 15.0
    insufficient_data: bool = False
    insufficient_data_warning: Optional[str] = None
    lexical_diversity_score: float = 0.0
    repetition_score: float = 0.0
    transition_density: float = 0.0
    structure_variation_score: float = 0.0
    complexity_score: float = 0.0
    paragraph_consistency_score: float = 0.0
    predictability_indicators: List[Dict[str, Any]] = []
    human_indicators: List[str] = []
    paragraph_analyses: List[Dict[str, Any]] = []
    analysis_summary: str = ""
    feature_breakdown: Dict[str, Any] = {}


# ===================== AI HUMANIZER SCHEMAS =====================

class AIHumanizerRequest(BaseModel):
    text: str
    style: str = "Natural"  # Natural, Conversational, Clear, Professional
    regenerate: bool = False
    variation_seed: int = 0
    save_to_history: bool = False


class AIHumanizerResponse(BaseModel):
    original_text: str
    humanized_text: str
    style: str
    original_word_count: int
    humanized_word_count: int
    diff_segments: List[Dict[str, Any]]
    engine_configured: bool
    disclaimer: str
    engine_used: str = "TextWise Context-Aware Rewriting Engine"
    changes_made: List[str] = []
    quality_metrics: Dict[str, Any] = {}
    variation_seed: int = 0
    status_note: Optional[str] = None
    status: str = "success"  # success, warning, failed
    provider_used: str = "Local Context-Aware NLP Engine"
    model_used: Optional[str] = None
    validation_passed: bool = True
    meaning_preserved: bool = True
    validation_details: Dict[str, Any] = {}
    warnings: List[str] = []
    can_retry: bool = True
    execution_time_ms: float = 0.0
    record_id: Optional[int] = None


# ===================== HISTORY SCHEMAS =====================

class HistoryItemResponse(BaseModel):
    id: int
    tool_type: str
    title: Optional[str]
    doc1_excerpt: Optional[str]
    doc2_excerpt: Optional[str]
    similarity_score: Optional[float]
    save_content: bool
    created_at: datetime.datetime

    class Config:
        from_attributes = True


class HistoryDetailResponse(HistoryItemResponse):
    doc1_full_text: Optional[str]
    doc2_full_text: Optional[str]
    algorithm_metrics_json: Optional[str]


# ===================== FILE UPLOAD SCHEMAS =====================

class FileExtractResponse(BaseModel):
    filename: str
    text: str
    word_count: int
    char_count: int
    file_type: str
