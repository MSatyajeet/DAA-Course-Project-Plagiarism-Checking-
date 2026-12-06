"""
Diff and Matching Sequence Reconstruction.
Identifies matching phrases, token alignments, and visual diff segments
for side-by-side and highlighted comparison views.
"""

import re
import difflib
from typing import List, Dict, Any, Tuple


def tokenize_words(text: str) -> List[str]:
    """Tokenizes text into words while keeping contractions and words intact."""
    return re.findall(r"\b\w+(?:'\w+)?\b|[^\w\s]", text)


def reconstruct_word_diff(text1: str, text2: str) -> Dict[str, Any]:
    """
    Computes word-level diff and segment highlights for text1 and text2.
    
    Returns:
        segments_doc_a: List of {text, type: 'match' | 'deleted'}
        segments_doc_b: List of {text, type: 'match' | 'inserted'}
        matching_blocks: List of matching substrings with lengths
    """
    words1 = text1.split()
    words2 = text2.split()
    
    matcher = difflib.SequenceMatcher(None, words1, words2)
    matching_blocks = matcher.get_matching_blocks()
    
    segments_a = []
    segments_b = []
    
    last_a = 0
    last_b = 0
    
    matching_phrases = []
    
    for block in matching_blocks:
        a_idx, b_idx, length = block.a, block.b, block.size
        
        # Doc A deleted / changed words before this match
        if a_idx > last_a:
            segments_a.append({
                "text": " ".join(words1[last_a:a_idx]),
                "type": "deleted"
            })
        # Doc B inserted / new words before this match
        if b_idx > last_b:
            segments_b.append({
                "text": " ".join(words2[last_b:b_idx]),
                "type": "inserted"
            })
            
        # The matching words
        if length > 0:
            match_str = " ".join(words1[a_idx:a_idx + length])
            segments_a.append({
                "text": match_str,
                "type": "match"
            })
            segments_b.append({
                "text": match_str,
                "type": "match"
            })
            matching_phrases.append({
                "phrase": match_str,
                "word_count": length,
                "start_a": a_idx,
                "start_b": b_idx
            })
            
        last_a = a_idx + length
        last_b = b_idx + length
        
    return {
        "segments_a": segments_a,
        "segments_b": segments_b,
        "matching_phrases": matching_phrases,
        "total_matched_words": sum(p["word_count"] for p in matching_phrases),
        "total_words_a": len(words1),
        "total_words_b": len(words2)
    }
