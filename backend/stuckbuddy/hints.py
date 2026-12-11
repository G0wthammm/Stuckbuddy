"""The hint engine: retrieve -> prompt -> generate -> guardrail -> (retry) -> return.

The flow for one hint:

1. Build a retrieval query from the problem name, tags, optional statement and
   "what I tried" text, and retrieve technique notes (hybrid retrieval).
2. Find problems you've already solved that share tags and are close in rating.
   "You solved 1352C with the same idea" is often the best nudge of all.
3. Build a level-specific prompt. The notes are the only knowledge the model
   is told to use (grounding), and the rules say what each level may reveal.
4. Run the guardrail. On a violation, retry once and tell the model what it
   did wrong. If it fails again, apply a deterministic cleanup.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .analysis import Profile
from .guardrail import Guardrail, GuardrailReport
from .llm import LLMError, LLMProvider
from .models import Problem
from .retrieval import HybridRetriever, Query

LEVEL_RULES = {
    1: (
        "Give a NUDGE: one or two sentences, ideally a guiding question that points at the key "
        "observation. Do NOT name any algorithm, data structure or technique. No code, no steps."
    ),
    2: (
        "Give the APPROACH: name the technique and explain the main idea in 3 to 5 sentences, "
        "including why it fits the constraints. No code and no step-by-step pseudocode."
    ),
    3: (
        "Give HIGH-LEVEL PSEUDOCODE: at most 10 short lines in plain English. Leave details such as "
        "exact loop bounds and edge cases for the student. Never write code in a real programming language."
    ),
}

SYSTEM_PROMPT = (
    "You are StuckBuddy, a competitive programming coach. Your job is to get the student unstuck "
    "without solving the problem for them. Use only the technique notes provided as background "
    "knowledge. If the notes don't fit the problem, say what to think about instead of guessing. "
    "Never output source code."
)


@dataclass
class HintResult:
    level: int
    text: str
    problem: Problem
    sources: list[dict]
    related_solved: list[dict]
    guardrail: GuardrailReport
    attempts: int
    enforced: bool = False  # True if the deterministic fallback had to clean it up
    provider: str = ""
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "level": self.level,
            "text": self.text,
            "problem": self.problem.to_dict(),
            "sources": self.sources,
            "related_solved": self.related_solved,
            "guardrail": self.guardrail.to_dict(),
            "attempts": self.attempts,
            "enforced": self.enforced,
            "provider": self.provider,
            "errors": self.errors,
        }


def related_solved(problem: Problem, profile: Profile | None, k: int = 3) -> list[Problem]:
    """Solved problems that share the most tags, then the closest rating."""
    if profile is None:
        return []
    tags = set(problem.tags)
    scored = []
    for a in profile.solved:
        p = a.problem
        if p.key == problem.key:
            continue
        overlap = len(tags & set(p.tags))
        if overlap == 0:
            continue
        rating_gap = abs((p.rating or 1200) - (problem.rating or 1200))
        scored.append((-overlap, rating_gap, p))
    scored.sort(key=lambda t: (t[0], t[1]))
    return [p for _, _, p in scored[:k]]


class HintEngine:
    def __init__(self, retriever: HybridRetriever, llm: LLMProvider, guardrail: Guardrail, mode: str = "hybrid"):
        self.retriever = retriever
        self.mode = mode
        self.llm = llm
        self.guardrail = guardrail

    def build_prompt(
        self,
        problem: Problem,
        level: int,
        notes: list[dict],
        statement: str = "",
        tried: str = "",
        weakness: str = "",
        related: list[Problem] | None = None,
        feedback: str = "",
    ) -> str:
        parts = [
            f"HINT LEVEL: {level}",
            f"RULES: {LEVEL_RULES[level]}",
            f"PROBLEM: {problem.name} (Codeforces {problem.key}, rating {problem.rating or 'unknown'})",
        ]
        # Tags are a spoiler at level 1, so the model only sees them later.
        if level >= 2 and problem.tags:
            parts.append(f"TAGS: {', '.join(problem.tags)}")
        if statement:
            parts.append(f"STATEMENT (from the student):\n{statement.strip()[:2500]}")
        if tried:
            parts.append(f"WHAT THE STUDENT TRIED:\n{tried.strip()[:1000]}")
        if related:
            names = "; ".join(f"{p.key} {p.name}" for p in related)
            parts.append(f"SIMILAR PROBLEMS THE STUDENT HAS SOLVED: {names}")
        if weakness:
            parts.append(f"WEAKNESS NOTE: {weakness}")
        compact = [{"title": n["title"], "section": n["section"], "text": n["text"]} for n in notes]
        parts.append(f"<notes>{json.dumps(compact)}</notes>")
        if feedback:
            parts.append(f"YOUR PREVIOUS ANSWER BROKE THE RULES: {feedback}. Try again and follow the rules.")
        return "\n\n".join(parts)

    def hint(
        self,
        problem: Problem,
        level: int,
        profile: Profile | None = None,
        statement: str = "",
        tried: str = "",
        k: int = 4,
    ) -> HintResult:
        if level not in LEVEL_RULES:
            raise ValueError("level must be 1, 2 or 3")

        query = Query(text=f"{problem.name}. {statement} {tried}", tags=list(problem.tags), level=level)
        retrieved = self.retriever.search(query, k=k, mode=self.mode)
        notes = [r.to_dict() for r in retrieved]

        related = related_solved(problem, profile)
        weakness = ""
        if profile:
            stats = [profile.tag(t) for t in problem.tags]
            weak = [s for s in stats if s and s.insight and s.weakness >= 0.4]
            if weak:
                worst = max(weak, key=lambda s: s.weakness)
                # At level 1 the tag name is a spoiler, so only pass the advice.
                weakness = worst.insight if level == 1 else f"On '{worst.tag}' problems: {worst.insight}"

        errors: list[str] = []
        text, report, attempts, feedback = "", None, 0, ""
        for attempts in (1, 2):  # noqa: B007 (the final value is reported)
            prompt = self.build_prompt(problem, level, notes, statement, tried, weakness, related, feedback)
            try:
                text = self.llm.complete(SYSTEM_PROMPT, prompt)
            except LLMError as exc:
                errors.append(str(exc))
                break
            report = self.guardrail.check(text, level)
            if report.passed:
                break
            feedback = "; ".join(report.violations)

        enforced = False
        if not text:
            text = "The hint service is unavailable right now. Re-read the constraints: what complexity do they allow?"
        if report is None or not report.passed:
            text = self.guardrail.enforce(text, level)
            enforced = True
            report = self.guardrail.check(text, level)

        return HintResult(
            level=level,
            text=text,
            problem=problem,
            sources=[{"id": n["id"], "title": n["title"], "section": n["section"], "score": n["score"]} for n in notes],
            related_solved=[p.to_dict() for p in related],
            guardrail=report,
            attempts=attempts,
            enforced=enforced,
            provider=getattr(self.llm, "name", "unknown"),
            errors=errors,
        )
