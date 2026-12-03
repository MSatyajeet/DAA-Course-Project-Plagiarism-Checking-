"""
Longest Common Subsequence (LCS) Algorithm Implementation.
Provides character-level and word/token-level LCS using Dynamic Programming,
backtracking for sequence reconstruction, and DP table generation for educational visualization.
"""

from typing import List, Tuple, Dict, Any


def compute_lcs_char(s1: str, s2: str) -> Tuple[int, str, List[Tuple[int, int]], List[List[int]]]:
    """
    Computes character-level LCS between s1 and s2 using Dynamic Programming.
    
    Returns:
        lcs_length: Length of LCS
        lcs_str: The reconstructed LCS string
        matching_indices: List of (index_in_s1, index_in_s2) for matching characters
        dp_table: Full (m+1) x (n+1) DP matrix
    """
    m, n = len(s1), len(s2)
    
    # dp[i][j] stores length of LCS of s1[0..i-1] and s2[0..j-1]
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
                
    # Backtrack to reconstruct the LCS string and matching indices
    lcs_chars = []
    matching_indices = []
    i, j = m, n
    
    while i > 0 and j > 0:
        if s1[i - 1] == s2[j - 1]:
            lcs_chars.append(s1[i - 1])
            matching_indices.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
            
    lcs_chars.reverse()
    matching_indices.reverse()
    lcs_str = "".join(lcs_chars)
    
    return dp[m][n], lcs_str, matching_indices, dp


def compute_lcs_tokens(tokens1: List[str], tokens2: List[str]) -> Tuple[int, List[str], List[Tuple[int, int]], List[List[int]]]:
    """
    Computes token-level (word-level) LCS using Dynamic Programming.
    """
    m, n = len(tokens1), len(tokens2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if tokens1[i - 1] == tokens2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
                
    lcs_tokens = []
    matching_indices = []
    i, j = m, n
    
    while i > 0 and j > 0:
        if tokens1[i - 1] == tokens2[j - 1]:
            lcs_tokens.append(tokens1[i - 1])
            matching_indices.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
            
    lcs_tokens.reverse()
    matching_indices.reverse()
    
    return dp[m][n], lcs_tokens, matching_indices, dp


def extract_dp_visualization(
    s1: str,
    s2: str,
    max_cells: int = 30
) -> Dict[str, Any]:
    """
    Generates a visualizable DP table with row/column labels and backtrack path highlighted.
    Truncates strings if longer than max_cells for crisp UI display.
    """
    sub1 = s1[:max_cells]
    sub2 = s2[:max_cells]
    m, n = len(sub1), len(sub2)
    
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if sub1[i - 1] == sub2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
                
    # Trace path
    path = set()
    i, j = m, n
    while i > 0 and j > 0:
        path.add((i, j))
        if sub1[i - 1] == sub2[j - 1]:
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    path.add((0, 0))
    
    table_data = []
    for r in range(m + 1):
        row_label = "ε" if r == 0 else sub1[r - 1]
        row_cells = []
        for c in range(n + 1):
            row_cells.append({
                "value": dp[r][c],
                "is_path": (r, c) in path
            })
        table_data.append({
            "row_label": row_label,
            "cells": row_cells
        })
        
    col_labels = ["ε"] + list(sub2)
    
    return {
        "col_labels": col_labels,
        "rows": table_data,
        "lcs_length": dp[m][n],
        "s1_truncated": len(s1) > max_cells,
        "s2_truncated": len(s2) > max_cells,
        "displayed_s1": sub1,
        "displayed_s2": sub2
    }
