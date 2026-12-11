"""Codeforces API client with rate limiting, a disk cache, and an offline mode.

Three things make this more than a thin wrapper:
1. Rate limiting: Codeforces asks for at most one call every 2 seconds.
2. Disk cache: the full problemset is ~10k problems; we fetch it rarely.
3. Offline mode: serves bundled fixtures so the app and tests run without network.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Any

import httpx

from .config import Settings
from .models import Problem, RatingChange, Submission, UserInfo


class CodeforcesError(RuntimeError):
    pass


class CodeforcesClient:
    def __init__(self, settings: Settings, http: httpx.Client | None = None):
        self.settings = settings
        self._http = http or httpx.Client(timeout=20.0)
        self._lock = threading.Lock()
        self._last_call = 0.0
        settings.cache_dir.mkdir(parents=True, exist_ok=True)

    # ---------- low level ----------

    def _cache_path(self, method: str, params: dict[str, Any]) -> Path:
        raw = method + json.dumps(params, sort_keys=True)
        digest = hashlib.sha1(raw.encode()).hexdigest()[:16]
        return self.settings.cache_dir / f"{method}-{digest}.json"

    def _fixture(self, method: str, params: dict[str, Any]) -> Any:
        path = self.settings.fixtures_dir / f"{method}.json"
        if not path.exists():
            raise CodeforcesError(f"No offline fixture for {method}")
        data = json.loads(path.read_text())
        handle = params.get("handle") or params.get("handles")
        # Fixtures hold one demo user; serve it for any handle in offline mode
        # but rewrite the handle so the UI shows what was typed.
        if method == "user.info" and handle:
            data = [{**data[0], "handle": handle}]
        return data

    def _throttle(self) -> None:
        with self._lock:
            wait = self.settings.codeforces_min_interval - (time.monotonic() - self._last_call)
            if wait > 0:
                time.sleep(wait)
            self._last_call = time.monotonic()

    def _is_demo(self, method: str, params: dict[str, Any]) -> bool:
        handle = str(params.get("handle") or params.get("handles") or "").lower()
        return method.startswith("user.") and bool(handle) and handle == self.settings.demo_handle

    def call(self, method: str, params: dict[str, Any] | None = None, ttl: int | None = None) -> Any:
        params = params or {}
        if self.settings.offline or self._is_demo(method, params):
            return self._fixture(method, params)

        ttl = self.settings.cache_ttl_seconds if ttl is None else ttl
        cache = self._cache_path(method, params)
        if cache.exists() and time.time() - cache.stat().st_mtime < ttl:
            return json.loads(cache.read_text())

        self._throttle()
        try:
            resp = self._http.get(f"{self.settings.codeforces_base_url}/{method}", params=params)
        except httpx.HTTPError as exc:
            if cache.exists():  # stale cache beats an error page
                return json.loads(cache.read_text())
            raise CodeforcesError(f"Network error calling {method}: {exc}") from exc

        body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
        if resp.status_code != 200 or body.get("status") != "OK":
            raise CodeforcesError(body.get("comment") or f"{method} failed with HTTP {resp.status_code}")

        cache.write_text(json.dumps(body["result"]))
        return body["result"]

    # ---------- typed helpers ----------

    def user_info(self, handle: str) -> UserInfo:
        return UserInfo.from_api(self.call("user.info", {"handles": handle})[0])

    def user_submissions(self, handle: str) -> list[Submission]:
        rows = self.call("user.status", {"handle": handle})
        return [Submission.from_api(r) for r in rows if "problem" in r]

    def user_rating(self, handle: str) -> list[RatingChange]:
        return [RatingChange.from_api(r) for r in self.call("user.rating", {"handle": handle})]

    def problemset(self) -> list[Problem]:
        # The problemset changes slowly, so cache it for a day.
        result = self.call("problemset.problems", ttl=86_400)
        stats = {
            f"{s['contestId']}{s['index']}": s.get("solvedCount", 0)
            for s in result.get("problemStatistics", [])
        }
        return [
            Problem.from_api(p, stats.get(f"{p.get('contestId')}{p.get('index')}", 0))
            for p in result.get("problems", [])
        ]
