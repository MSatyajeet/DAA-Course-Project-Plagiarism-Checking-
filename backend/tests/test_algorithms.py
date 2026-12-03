"""Unit tests for DAA algorithms (LCS, Levenshtein, Jaccard, Diff)."""

import pytest
from backend.app.algorithms.lcs import compute_lcs_char, compute_lcs_tokens, extract_dp_visualization
from backend.app.algorithms.levenshtein import compute_levenshtein, extract_levenshtein_visualization
from backend.app.algorithms.jaccard import compute_jaccard_tokens, compute_ngram_jaccard
from backend.app.algorithms.similarity import compute_comprehensive_similarity, normalize_text
from backend.app.algorithms.diff_reconstruction import reconstruct_word_diff


def test_lcs_identical_strings():
    s = "algorithm"
    length, lcs_str, matches, dp = compute_lcs_char(s, s)
    assert length == len(s)
    assert lcs_str == s
    assert len(matches) == len(s)


def test_lcs_completely_unrelated():
    s1 = "abcdef"
    s2 = "uvwxyz"
    length, lcs_str, matches, dp = compute_lcs_char(s1, s2)
    assert length == 0
    assert lcs_str == ""
    assert len(matches) == 0


def test_lcs_classic_substring():
    s1 = "AGGTAB"
    s2 = "GXTXAYB"
    length, lcs_str, matches, dp = compute_lcs_char(s1, s2)
    assert length == 4
    assert lcs_str == "GTAB"


def test_lcs_tokens():
    t1 = ["The", "quick", "brown", "fox"]
    t2 = ["A", "quick", "brown", "dog"]
    length, tokens, matches, dp = compute_lcs_tokens(t1, t2)
    assert length == 2
    assert tokens == ["quick", "brown"]


def test_levenshtein_distance():
    # kitten -> sitting (sub k->s, sub e->i, ins g) = 3
    dist, ops, dp = compute_levenshtein("kitten", "sitting")
    assert dist == 3
    # identical
    dist2, _, _ = compute_levenshtein("dynamic", "dynamic")
    assert dist2 == 0
    # complete replace
    dist3, _, _ = compute_levenshtein("abc", "xyz")
    assert dist3 == 3


def test_jaccard_similarity():
    t1 = ["apple", "banana", "orange"]
    t2 = ["apple", "banana", "grape"]
    sim, inter, union, common, _ = compute_jaccard_tokens(t1, t2)
    assert inter == 2
    assert union == 4
    assert sim == 50.0
    assert "apple" in common and "banana" in common


def test_similarity_formulas_and_empty():
    # Empty inputs
    res_empty = compute_comprehensive_similarity("", "some text")
    assert res_empty["status"] == "invalid_input"
    
    # Identical
    res_id = compute_comprehensive_similarity("Dynamic Programming", "Dynamic Programming")
    assert res_id["scores"]["lcs_similarity"] == 100.0
    assert res_id["scores"]["edit_similarity"] == 100.0
    assert res_id["scores"]["jaccard_similarity"] == 100.0
    assert res_id["scores"]["composite_similarity"] == 100.0
    
    # Partial match
    res_part = compute_comprehensive_similarity("Write better with TextWise", "Write smarter with TextWise")
    assert 50.0 < res_part["scores"]["lcs_similarity"] < 100.0
    assert 50.0 < res_part["scores"]["edit_similarity"] < 100.0


def test_dp_table_visualization():
    viz = extract_dp_visualization("ABC", "AC", max_cells=10)
    assert viz["col_labels"] == ["ε", "A", "C"]
    assert len(viz["rows"]) == 4
    assert viz["lcs_length"] == 2


def test_word_diff_reconstruction():
    text1 = "The cat sat on the mat"
    text2 = "The dog sat on the rug"
    diff = reconstruct_word_diff(text1, text2)
    assert diff["total_matched_words"] >= 3
    assert len(diff["matching_phrases"]) > 0
