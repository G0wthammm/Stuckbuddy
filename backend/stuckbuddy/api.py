"""FastAPI app. Run with:  uvicorn stuckbuddy.api:app --reload

Routes (all JSON):
    GET  /api/health
    GET  /api/profile/{handle}           rating, rating history, summary
    GET  /api/weaknesses/{handle}        per-tag stats and stuck problems
    POST /api/hint                       a graded hint for one problem
    GET  /api/practice/{handle}          next problems (spaced repetition)
    POST /api/practice/{handle}/review   record how a practice problem went
    GET  /api/hints/{handle}             hint history
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .analysis import Profile, build_profile
from .codeforces import CodeforcesClient, CodeforcesError
from .config import Settings, get_settings
from .corpus import chunk_notes, load_notes, technique_names
from .guardrail import Guardrail
from .hints import HintEngine
from .llm import LLMProvider, make_provider
from .models import Problem
from .recommender import recommend
from .retrieval import HybridRetriever
from .retrieval.dense import make_embedder
from .scheduler import OUTCOME_QUALITY, TopicCard, review
from .store import Store

PROFILE_TTL = 300  # seconds


@dataclass
class _CachedProfile:
    profile: Profile
    at: float


class Services:
    """Everything the routes need, built once. Tests pass their own pieces in."""

    def __init__(self, settings: Settings, llm: LLMProvider | None = None,
                 client: CodeforcesClient | None = None, store: Store | None = None):
        self.settings = settings
        self.client = client or CodeforcesClient(settings)
        self.store = store or Store(settings.db_path)
        self._llm = llm
        self._profiles: dict[str, _CachedProfile] = {}

    @cached_property
    def notes(self):
        return load_notes(self.settings.knowledge_dir)

    @cached_property
    def retriever(self) -> HybridRetriever:
        return HybridRetriever(chunk_notes(self.notes), make_embedder(self.settings.embedder))

    @cached_property
    def engine(self) -> HintEngine:
        llm = self._llm or make_provider(self.settings)
        return HintEngine(self.retriever, llm, Guardrail(technique_names(self.notes)), self.settings.retrieval_mode)

    @cached_property
    def problemset(self) -> list[Problem]:
        return self.client.problemset()

    @cached_property
    def problem_index(self) -> dict[str, Problem]:
        return {p.key: p for p in self.problemset}

    def profile(self, handle: str) -> Profile:
        key = handle.lower()
        cached = self._profiles.get(key)
        if cached and time.time() - cached.at < PROFILE_TTL:
            return cached.profile
        info = self.client.user_info(handle)
        profile = build_profile(self.client.user_submissions(handle), info.rating)
        self._profiles[key] = _CachedProfile(profile, time.time())
        return profile


class HintRequest(BaseModel):
    problem_key: str = Field(..., examples=["1352C"])
    level: int = Field(1, ge=1, le=3)
    handle: str | None = None
    statement: str = ""
    tried: str = ""


class ReviewRequest(BaseModel):
    tag: str
    outcome: str = Field(..., examples=list(OUTCOME_QUALITY))


def create_app(services: Services | None = None) -> FastAPI:
    svc = services or Services(get_settings())
    app = FastAPI(title="StuckBuddy", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def cf(fn, *args):
        try:
            return fn(*args)
        except CodeforcesError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.get("/api/health")
    def health():
        return {
            "ok": True,
            "offline": svc.settings.offline,
            "llm": svc.settings.llm_provider,
            "embedder": svc.settings.embedder,
            "retrieval": svc.settings.retrieval_mode,
            "demo_handle": svc.settings.demo_handle,
        }

    @app.get("/api/profile/{handle}")
    def profile(handle: str):
        info = cf(svc.client.user_info, handle)
        history = cf(svc.client.user_rating, handle)
        prof = cf(svc.profile, handle)
        return {
            "user": info.__dict__,
            "rating_history": [
                {"contest": r.contest_name, "rating": r.new_rating, "delta": r.new_rating - r.old_rating,
                 "rank": r.rank, "time": r.time}
                for r in history
            ],
            "summary": {
                "attempted": len(prof.attempts),
                "solved": len(prof.solved),
                "stuck": len(prof.stuck),
                "estimated_level": prof.user_rating,
            },
        }

    @app.get("/api/weaknesses/{handle}")
    def weaknesses(handle: str):
        prof = cf(svc.profile, handle)
        return {
            "tags": [
                {
                    "tag": t.tag, "attempted": t.attempted, "solved": t.solved,
                    "solve_rate": round(t.solve_rate, 3), "wrong_before_ac": round(t.wrong_before_ac, 2),
                    "verdicts": t.verdicts, "max_solved_rating": t.max_solved_rating,
                    "weakness": t.weakness, "confidence": t.confidence, "insight": t.insight,
                }
                for t in prof.tags
            ],
            "stuck": [
                {**a.problem.to_dict(), "tries": a.tries, "verdicts": dict(a.verdicts)}
                for a in prof.stuck[:20]
            ],
        }

    @app.post("/api/hint")
    def hint(req: HintRequest):
        key = req.problem_key.strip().upper()
        prof = cf(svc.profile, req.handle) if req.handle else None
        try:
            problem = svc.problem_index.get(key)
        except CodeforcesError:
            problem = None  # problemset unavailable; the user's submissions may still have it
        if problem is None and prof is not None and key in prof.attempts:
            # Submissions carry the full problem, which covers problems missing from
            # the problemset (old or gym problems, or the demo user's problems).
            problem = prof.attempts[key].problem
        if problem is None:
            raise HTTPException(status_code=404, detail=f"Unknown problem {req.problem_key}")
        result = svc.engine.hint(problem, req.level, prof, req.statement, req.tried)
        if req.handle:
            svc.store.log_hint(req.handle, problem.key, problem.name, req.level, result.text,
                               result.guardrail.passed, result.enforced)
        return result.to_dict()

    @app.get("/api/practice/{handle}")
    def practice(handle: str, n: int = 3):
        prof = cf(svc.profile, handle)
        cards = svc.store.cards(handle)
        recs = recommend(prof, cf(lambda: svc.problemset), cards, n=n)
        now = time.time()
        return {
            "recommendations": [r.to_dict() for r in recs],
            "topics": [
                {"tag": c.tag, "due": c.is_due(now), "due_in_days": max(0.0, round((c.due_at - now) / 86400, 1)),
                 "interval_days": c.interval_days, "ease": c.ease}
                for c in cards.values()
            ],
        }

    @app.post("/api/practice/{handle}/review")
    def practice_review(handle: str, req: ReviewRequest):
        if req.outcome not in OUTCOME_QUALITY:
            raise HTTPException(status_code=422, detail=f"outcome must be one of {list(OUTCOME_QUALITY)}")
        card = svc.store.cards(handle).get(req.tag, TopicCard(req.tag))
        updated = review(card, OUTCOME_QUALITY[req.outcome])
        svc.store.save_card(handle, updated)
        return {"tag": updated.tag, "interval_days": updated.interval_days, "ease": updated.ease,
                "due_at": updated.due_at}

    @app.get("/api/hints/{handle}")
    def hints(handle: str, limit: int = 50):
        return {"hints": svc.store.hint_history(handle, limit)}

    # In production one server hosts both: the API above and the built dashboard here.
    static = Path(svc.settings.static_dir) if svc.settings.static_dir else None
    if static and static.is_dir():
        app.mount("/", StaticFiles(directory=static, html=True), name="dashboard")

    return app


app = create_app()
