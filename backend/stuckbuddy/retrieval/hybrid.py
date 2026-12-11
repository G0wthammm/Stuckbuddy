"""Hybrid retrieval: BM25 + dense, fused with Reciprocal Rank Fusion, then reranked.

Why hybrid? Keyword search (BM25) is precise when the query uses the same words
as the note ("binary search"). Dense search catches paraphrases ("smallest
possible maximum time"). They fail in different places, so combining them
usually beats either one. eval/run_eval.py measures exactly that.

Reciprocal Rank Fusion (RRF) combines rankings, not raw scores, so we never
need to calibrate BM25 scores against cosine similarities:

    rrf(doc) = sum over rankers of 1 / (k + rank_in_that_ranker)

The reranker then uses information neither text ranker sees: the problem's
Codeforces tags and which section the current hint level needs.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from rank_bm25 import BM25Okapi

from ..corpus import Chunk
from .dense import DenseIndex, Embedder, LSAEmbedder
from .text import tokenize

RRF_K = 60
MODES = ("bm25", "dense", "hybrid")

# Which note section each hint level should lean on.
LEVEL_SECTIONS = {1: "Signals", 2: "Core idea", 3: "Sketch"}


@dataclass
class Query:
    text: str  # problem name + statement + what the user tried
    tags: list[str] = field(default_factory=list)
    level: int | None = None


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float
    ranks: dict[str, int]  # rank in each sub-retriever, for debugging and the UI

    def to_dict(self) -> dict:
        return {
            "id": self.chunk.id,
            "note_id": self.chunk.note_id,
            "title": self.chunk.title,
            "section": self.chunk.section,
            "text": self.chunk.text,
            "score": round(self.score, 4),
            "ranks": self.ranks,
        }


class HybridRetriever:
    def __init__(self, chunks: list[Chunk], embedder: Embedder | None = None):
        self.chunks = chunks
        texts = [c.search_text for c in chunks]
        self.bm25 = BM25Okapi([tokenize(t) for t in texts])
        self.dense = DenseIndex(texts, embedder or LSAEmbedder())

    # ---- individual rankers ----

    def _bm25_order(self, q: str) -> list[int]:
        scores = self.bm25.get_scores(tokenize(q))
        return list(np.argsort(-scores))

    def _dense_order(self, q: str) -> list[int]:
        return list(np.argsort(-self.dense.scores(q)))

    # ---- public API ----

    def search(self, query: Query, k: int = 5, mode: str = "hybrid", rerank: bool = True) -> list[RetrievedChunk]:
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        # Tags are strong evidence, so they go into the text query as well.
        text = f"{query.text} {' '.join(query.tags)}".strip()

        orders: dict[str, list[int]] = {}
        if mode in ("bm25", "hybrid"):
            orders["bm25"] = self._bm25_order(text)
        if mode in ("dense", "hybrid"):
            orders["dense"] = self._dense_order(text)

        fused: dict[int, float] = {}
        ranks: dict[int, dict[str, int]] = {}
        for name, order in orders.items():
            for rank, idx in enumerate(order, start=1):
                fused[idx] = fused.get(idx, 0.0) + 1.0 / (RRF_K + rank)
                ranks.setdefault(idx, {})[name] = rank

        if rerank:
            fused = self._rerank(fused, query)

        best = sorted(fused, key=fused.get, reverse=True)[:k]
        return [RetrievedChunk(self.chunks[i], fused[i], ranks[i]) for i in best]

    def _rerank(self, fused: dict[int, float], query: Query) -> dict[int, float]:
        """Boost chunks whose note shares a tag with the problem, and chunks from
        the section the requested hint level needs. Boosts are multiplicative so
        a strong text match still wins over a weak one with a matching tag."""
        tags = {t.lower() for t in query.tags}
        want_section = LEVEL_SECTIONS.get(query.level or 0)
        out = {}
        for idx, score in fused.items():
            chunk = self.chunks[idx]
            boost = 1.0
            overlap = len(tags & {t.lower() for t in chunk.tags})
            if overlap:
                boost *= 1.0 + 0.25 * overlap
            if want_section and chunk.section == want_section:
                boost *= 1.3
            elif chunk.section == "Pitfalls":
                boost *= 1.1
            out[idx] = score * boost
        return out

    def top_notes(self, query: Query, k: int = 3, mode: str = "hybrid", rerank: bool = True) -> list[str]:
        """Distinct note ids in rank order (used by the evaluation)."""
        seen: list[str] = []
        for r in self.search(query, k=len(self.chunks), mode=mode, rerank=rerank):
            if r.chunk.note_id not in seen:
                seen.append(r.chunk.note_id)
            if len(seen) == k:
                break
        return seen
