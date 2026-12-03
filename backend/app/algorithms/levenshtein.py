"""
Levenshtein Edit Distance Algorithm Implementation.
Computes minimum number of single-character edits (insertions, deletions, substitutions)
needed to transform string s1 into s2 using Dynamic Programming O(mn).
Provides operation traceback and DP matrix extraction.
"""

from typing import List, Tuple, Dict, Any


def compute_levenshtein(s1: str, s2: str) -> Tuple[int, List[Dict[str, Any]], List[List[int]]]:
    """
    Computes Levenshtein edit distance between s1 and s2 using Dynamic Programming.
    
    Recurrence:
        dp[i][j] = i if j == 0
        dp[i][j] = j if i == 0
        if s1[i-1] == s2[j-1]: dp[i-1][j-1]
        else: 1 + min(dp[i-1][j] (delete), dp[i][j-1] (insert), dp[i-1][j-1] (substitute))
        
    Returns:
        distance: Edit distance
        operations: List of edit operations from s1 to s2
        dp_table: Full DP matrix
    """
    m, n = len(s1), len(s2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
        
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if s1[i - 1] == s2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(
                    dp[i - 1][j],       # deletion from s1
                    dp[i][j - 1],       # insertion into s1
                    dp[i - 1][j - 1]    # substitution
                )
                
    # Backtrack to reconstruct operations
    operations = []
    i, j = m, n
    
    while i > 0 or j > 0:
        if i > 0 and j > 0 and s1[i - 1] == s2[j - 1]:
            operations.append({
                "type": "match",
                "char_s1": s1[i - 1],
                "char_s2": s2[j - 1],
                "pos_s1": i - 1,
                "pos_s2": j - 1
            })
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            operations.append({
                "type": "substitute",
                "char_s1": s1[i - 1],
                "char_s2": s2[j - 1],
                "pos_s1": i - 1,
                "pos_s2": j - 1
            })
            i -= 1
            j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            operations.append({
                "type": "delete",
                "char_s1": s1[i - 1],
                "char_s2": "",
                "pos_s1": i - 1,
                "pos_s2": j
            })
            i -= 1
        else:
            operations.append({
                "type": "insert",
                "char_s1": "",
                "char_s2": s2[j - 1],
                "pos_s1": i,
                "pos_s2": j - 1
            })
            j -= 1
            
    operations.reverse()
    return dp[m][n], operations, dp


def extract_levenshtein_visualization(
    s1: str,
    s2: str,
    max_cells: int = 30
) -> Dict[str, Any]:
    """
    Generates a visualizable Levenshtein DP matrix with optimal alignment path.
    """
    sub1 = s1[:max_cells]
    sub2 = s2[:max_cells]
    m, n = len(sub1), len(sub2)
    
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
        
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if sub1[i - 1] == sub2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(
                    dp[i - 1][j],
                    dp[i][j - 1],
                    dp[i - 1][j - 1]
                )
                
    path = set()
    i, j = m, n
    path.add((i, j))
    while i > 0 or j > 0:
        if i > 0 and j > 0 and sub1[i - 1] == sub2[j - 1]:
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            i -= 1
            j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
        path.add((i, j))
        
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
        "distance": dp[m][n],
        "s1_truncated": len(s1) > max_cells,
        "s2_truncated": len(s2) > max_cells,
        "displayed_s1": sub1,
        "displayed_s2": sub2
    }
