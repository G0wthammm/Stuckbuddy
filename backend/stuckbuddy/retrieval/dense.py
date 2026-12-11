"""Dense (embedding) retrieval.

Two embedders share one interface:

* LSAEmbedder - TF-IDF followed by truncated SVD (latent semantic analysis).
  Runs fully offline with scikit-learn and captures co-occurrence ("window" and
  "subarray" end up close together) better than raw keywords.
* SentenceTransformerEmbedder - a neural model (all-MiniLM-L6-v2 by default).
  Better semantics, but needs `pip install sentence-transformers` and a model
  download. Enable with STUCKBUDDY_EMBEDDER=st.

Vectors are L2-normalised, so cosine similarity is a plain dot product.
"""

from __future__ import annotations

from typing import Protocol

import numpy as np


class Embedder(Protocol):
    name: str

    def fit(self, texts: list[str]) -> None: ...

    def embed(self, texts: list[str]) -> np.ndarray: ...


def _normalize(m: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(m, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return m / norms


class LSAEmbedder:
    name = "lsa"

    def __init__(self, dims: int = 64):
        self.dims = dims
        self._tfidf = None
        self._svd = None

    def fit(self, texts: list[str]) -> None:
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer

        self._tfidf = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        x = self._tfidf.fit_transform(texts)
        dims = max(2, min(self.dims, x.shape[0] - 1, x.shape[1] - 1))
        self._svd = TruncatedSVD(n_components=dims, random_state=0)
        self._svd.fit(x)

    def embed(self, texts: list[str]) -> np.ndarray:
        if self._tfidf is None or self._svd is None:
            raise RuntimeError("call fit() before embed()")
        return _normalize(self._svd.transform(self._tfidf.transform(texts)))


class SentenceTransformerEmbedder:
    name = "sentence-transformers"

    def __init__(self, model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer  # optional dependency

        self._model = SentenceTransformer(model)

    def fit(self, texts: list[str]) -> None:  # pretrained: nothing to fit
        return None

    def embed(self, texts: list[str]) -> np.ndarray:
        return _normalize(np.asarray(self._model.encode(texts, show_progress_bar=False)))


def make_embedder(kind: str) -> Embedder:
    if kind == "st":
        return SentenceTransformerEmbedder()
    return LSAEmbedder()


class DenseIndex:
    def __init__(self, texts: list[str], embedder: Embedder):
        self.embedder = embedder
        embedder.fit(texts)
        self.matrix = embedder.embed(texts)

    def scores(self, query: str) -> np.ndarray:
        q = self.embedder.embed([query])[0]
        return self.matrix @ q
