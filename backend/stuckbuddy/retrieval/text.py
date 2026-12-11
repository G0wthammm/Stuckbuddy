"""Tokenization shared by the keyword retriever."""

from __future__ import annotations

import re

TOKEN_RE = re.compile(r"[a-z0-9]+")
# Constraint numbers such as 2e5 or 1000000007 appear in almost every problem,
# so as keywords they add noise instead of signal.
NUMBER_RE = re.compile(r"^\d+(e\d+)?$")

STOPWORDS = {
    "a", "an", "the", "of", "to", "and", "or", "in", "on", "for", "is", "are", "be",
    "it", "its", "that", "this", "with", "as", "by", "at", "from", "you", "your",
    "can", "if", "then", "each", "all", "any", "one", "so", "such", "how", "what",
    "we", "do", "does", "not", "but", "into", "than", "there", "their", "they",
}

# Codeforces tags and common shorthand mapped to a canonical token, so that a
# query saying "dp" matches a note saying "dynamic programming".
SYNONYMS = {
    "dynamic": "dp", "programming": "dp", "dfs": "traversal", "bfs": "traversal",
    "bisection": "binary", "union": "dsu", "subarray": "range",
    "substring": "range", "segment": "range", "interval": "range",
    "prime": "primes", "primes": "primes", "divisor": "divisors", "divisors": "divisors",
}


def tokenize(text: str) -> list[str]:
    tokens = []
    for tok in TOKEN_RE.findall(text.lower()):
        if tok in STOPWORDS or NUMBER_RE.match(tok):
            continue
        tokens.append(tok)
        if tok in SYNONYMS:
            tokens.append(SYNONYMS[tok])
    return tokens
