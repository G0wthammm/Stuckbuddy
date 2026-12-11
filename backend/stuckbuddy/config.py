"""All runtime settings come from environment variables (see .env.example).

Keeping config in one frozen dataclass makes it easy to build a different
Settings object in tests without touching os.environ.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # Data source: "offline" serves bundled fixture data (no network needed).
    offline: bool = field(default_factory=lambda: _bool("STUCKBUDDY_OFFLINE", False))
    # This handle always gets the bundled demo data, even in live mode, so anyone
    # can try a deployed instance without a Codeforces account.
    demo_handle: str = field(default_factory=lambda: os.getenv("STUCKBUDDY_DEMO_HANDLE", "demo").lower())
    codeforces_base_url: str = field(
        default_factory=lambda: os.getenv("CODEFORCES_BASE_URL", "https://codeforces.com/api")
    )
    # Codeforces asks clients to send at most 1 request every 2 seconds.
    codeforces_min_interval: float = 2.0
    cache_ttl_seconds: int = field(default_factory=lambda: int(os.getenv("STUCKBUDDY_CACHE_TTL", "900")))

    # LLM: "offline" (template hints, no key), "anthropic", or "openai"
    # ("openai" also covers any OpenAI-compatible server such as Ollama or Groq).
    llm_provider: str = field(default_factory=lambda: os.getenv("STUCKBUDDY_LLM", "offline"))
    llm_model: str = field(default_factory=lambda: os.getenv("STUCKBUDDY_MODEL", ""))
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    openai_base_url: str = field(
        default_factory=lambda: os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    )

    # Embeddings: "lsa" (scikit-learn, offline) or "st" (sentence-transformers).
    embedder: str = field(default_factory=lambda: os.getenv("STUCKBUDDY_EMBEDDER", "lsa"))
    # Retrieval: "hybrid", "dense" or "bm25". Run the eval to see which wins on your setup.
    retrieval_mode: str = field(default_factory=lambda: os.getenv("STUCKBUDDY_RETRIEVAL", "hybrid"))

    data_dir: Path = field(
        default_factory=lambda: Path(os.getenv("STUCKBUDDY_DATA_DIR", str(BACKEND_DIR / "data")))
    )

    # Built frontend to serve at "/" (set in the Docker image). Empty: API only.
    static_dir: str = field(default_factory=lambda: os.getenv("STUCKBUDDY_STATIC_DIR", ""))

    @property
    def fixtures_dir(self) -> Path:
        return BACKEND_DIR / "data" / "fixtures"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "stuckbuddy.db"

    @property
    def knowledge_dir(self) -> Path:
        return Path(__file__).resolve().parent / "knowledge"


def get_settings() -> Settings:
    return Settings()
