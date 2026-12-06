"""
Jaccard Similarity Algorithm Implementation.
Computes set-based similarity between word tokens and character n-grams.
Formula: J(A, B) = |A ∩ B| / |A ∪ B|
"""

from typing import List, Set, Tuple, Dict, Any


def compute_jaccard_tokens(tokens1: List[str], tokens2: List[str]) -> Tuple[float, int, int, List[str], List[str]]:
    """
    Computes Jaccard similarity between two lists of tokens.
    
    Returns:
        similarity: float percentage 0.0 to 100.0
        intersection_size: count of common tokens
        union_size: count of unique tokens across both
        intersection_tokens: sorted list of common tokens
        union_tokens: sorted list of all unique tokens
    """
    set1: Set[str] = set(tokens1)
    set2: Set[str] = set(tokens2)
    
    if not set1 and not set2:
        return 100.0, 0, 0, [], []
        
    intersection = set1.intersection(set2)
    union = set1.union(set2)
    
    sim = (len(intersection) / len(union)) * 100.0 if union else 0.0
    return round(sim, 2), len(intersection), len(union), sorted(list(intersection)), sorted(list(union))


def compute_ngram_jaccard(s1: str, s2: str, n: int = 3) -> Tuple[float, int, int]:
    """
    Computes character n-gram Jaccard similarity.
    """
    def get_ngrams(text: str, n_size: int) -> Set[str]:
        if len(text) < n_size:
            return {text} if text else set()
        return {text[i:i + n_size] for i in range(len(text) - n_size + 1)}
        
    ng1 = get_ngrams(s1, n)
    ng2 = get_ngrams(s2, n)
    
    if not ng1 and not ng2:
        return 100.0, 0, 0
    if not ng1 or not ng2:
        return 0.0, 0, len(ng1.union(ng2))
        
    inter = ng1.intersection(ng2)
    union = ng1.union(ng2)
    sim = (len(inter) / len(union)) * 100.0 if union else 0.0
    return round(sim, 2), len(inter), len(union)
