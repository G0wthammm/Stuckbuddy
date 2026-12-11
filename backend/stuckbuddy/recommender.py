"""Pick the next problems to practise.

1. Topics: weak tags that are due for review come first (spaced repetition),
   ordered by weakness score.
2. Problems: for each topic, choose an unsolved problem slightly above your
   comfort zone, which is where you improve fastest:
       rating in [your level - 100, your level + 200]
   preferring problems with few tags (so practice stays focused on the topic)
   and many solvers (usually clearer statements).
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from .analysis import Profile
from .models import Problem
from .scheduler import TopicCard


@dataclass
class Recommendation:
    problem: Problem
    tag: str
    reason: str

    def to_dict(self) -> dict:
        return {"problem": self.problem.to_dict(), "tag": self.tag, "reason": self.reason}


def target_rating(profile: Profile, tag: str) -> int:
    """Aim just above your best solve on this tag, but not far above your rating."""
    stat = profile.tag(tag)
    base = profile.user_rating
    if stat and stat.max_solved_rating:
        base = min(base, stat.max_solved_rating + 100)
    return int(round(base / 100.0) * 100)


def recommend(
    profile: Profile,
    problemset: list[Problem],
    cards: dict[str, TopicCard],
    n: int = 3,
    now: float | None = None,
) -> list[Recommendation]:
    now = now or time.time()
    attempted = set(profile.attempts)

    weak_tags = [t for t in profile.tags if t.attempted >= 2 and t.weakness >= 0.3]

    def priority(stat):
        card = cards.get(stat.tag)
        due = card is None or card.is_due(now)
        return (0 if due else 1, -stat.weakness)

    weak_tags.sort(key=priority)

    picks: list[Recommendation] = []
    used: set[str] = set()
    for stat in weak_tags:
        if len(picks) >= n:
            break
        target = target_rating(profile, stat.tag)
        lo, hi = target - 100, target + 200
        candidates = [
            p
            for p in problemset
            if stat.tag in p.tags
            and p.rating is not None
            and lo <= p.rating <= hi
            and p.key not in attempted
            and p.key not in used
        ]
        if not candidates:
            continue
        candidates.sort(key=lambda p: (len(p.tags), abs(p.rating - target), -p.solved_count))
        best = candidates[0]
        used.add(best.key)
        card = cards.get(stat.tag)
        when = "due for review" if card is None or card.is_due(now) else "next up"
        reason = (
            f"'{stat.tag}' is {when}: you solved {stat.solved} of {stat.attempted} attempts"
            f" (weakness {stat.weakness:.2f}). Rated {best.rating}, near your target of {target}."
        )
        picks.append(Recommendation(best, stat.tag, reason))
    return picks
