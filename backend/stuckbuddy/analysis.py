"""Turn raw submissions into a per-tag weakness profile.

No AI here: this is plain data analysis, and it is what makes the hints
personal. The weakness score blends three signals:

* failure rate  - how often you attempt a tag and never get AC
* struggle      - how many wrong tries you need before AC
* rating gap    - how far below your rating your best solve on that tag is

Small samples are shrunk toward a neutral prior (a Bayesian average), so one
unlucky WA on a rare tag doesn't mark it as your biggest weakness.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .models import Problem, Submission, TagStat

FAIL_VERDICTS = {
    "WRONG_ANSWER",
    "TIME_LIMIT_EXCEEDED",
    "MEMORY_LIMIT_EXCEEDED",
    "RUNTIME_ERROR",
    "IDLENESS_LIMIT_EXCEEDED",
}
# Verdicts that say nothing about the solution itself.
IGNORED_VERDICTS = {"COMPILATION_ERROR", "SKIPPED", "TESTING", "CHALLENGED", "REJECTED"}

INSIGHTS = {
    "WRONG_ANSWER": "Mostly wrong answers: re-check edge cases and the core observation before coding.",
    "TIME_LIMIT_EXCEEDED": "Often too slow: estimate complexity against the constraints before coding.",
    "MEMORY_LIMIT_EXCEEDED": "Memory limits bite: look at state size and avoid storing what you can recompute.",
    "RUNTIME_ERROR": "Runtime errors: watch array bounds, recursion depth, and empty inputs.",
}

PRIOR_FAIL_RATE = 0.3  # what we assume before seeing data
PRIOR_WEIGHT = 3.0  # how many "virtual attempts" the prior is worth


@dataclass
class ProblemAttempt:
    problem: Problem
    tries: int = 0
    solved: bool = False
    wrong_before_ac: int = 0
    verdicts: Counter = field(default_factory=Counter)
    last_time: int = 0


@dataclass
class Profile:
    attempts: dict[str, ProblemAttempt]
    tags: list[TagStat]
    user_rating: int

    @property
    def solved(self) -> list[ProblemAttempt]:
        return [a for a in self.attempts.values() if a.solved]

    @property
    def stuck(self) -> list[ProblemAttempt]:
        """Problems you tried but never solved, most recent first."""
        return sorted(
            (a for a in self.attempts.values() if not a.solved),
            key=lambda a: a.last_time,
            reverse=True,
        )

    def tag(self, name: str) -> TagStat | None:
        return next((t for t in self.tags if t.tag == name), None)


def group_attempts(submissions: list[Submission]) -> dict[str, ProblemAttempt]:
    attempts: dict[str, ProblemAttempt] = {}
    for sub in sorted(submissions, key=lambda s: s.creation_time):
        if sub.verdict in IGNORED_VERDICTS:
            continue
        a = attempts.setdefault(sub.problem.key, ProblemAttempt(problem=sub.problem))
        a.tries += 1
        a.verdicts[sub.verdict] += 1
        a.last_time = max(a.last_time, sub.creation_time)
        if sub.accepted:
            a.solved = True
        elif sub.verdict in FAIL_VERDICTS and not a.solved:
            a.wrong_before_ac += 1
    return attempts


def build_profile(submissions: list[Submission], user_rating: int | None) -> Profile:
    attempts = group_attempts(submissions)
    rating = user_rating or _estimate_rating(attempts.values())

    by_tag: dict[str, list[ProblemAttempt]] = defaultdict(list)
    for a in attempts.values():
        for tag in a.problem.tags:
            if tag.startswith("*"):  # e.g. "*special problem"
                continue
            by_tag[tag].append(a)

    tags = [_tag_stat(tag, items, rating) for tag, items in by_tag.items()]
    tags.sort(key=lambda t: t.weakness * (0.5 + 0.5 * t.confidence), reverse=True)
    return Profile(attempts=attempts, tags=tags, user_rating=rating)


def _tag_stat(tag: str, items: list[ProblemAttempt], rating: int) -> TagStat:
    stat = TagStat(tag=tag, attempted=len(items))
    solved = [a for a in items if a.solved]
    stat.solved = len(solved)

    verdicts: Counter = Counter()
    for a in items:
        verdicts.update({v: c for v, c in a.verdicts.items() if v in FAIL_VERDICTS})
    stat.verdicts = dict(verdicts)

    stat.wrong_before_ac = (sum(a.wrong_before_ac for a in solved) / len(solved)) if solved else 0.0
    rated = [a.problem.rating for a in solved if a.problem.rating]
    stat.max_solved_rating = max(rated) if rated else None

    fails = stat.attempted - stat.solved
    fail_rate = (fails + PRIOR_FAIL_RATE * PRIOR_WEIGHT) / (stat.attempted + PRIOR_WEIGHT)
    struggle = min(stat.wrong_before_ac / 3.0, 1.0)
    if stat.max_solved_rating is None:
        gap = 1.0
    else:
        gap = min(max(rating - stat.max_solved_rating, 0) / 600.0, 1.0)

    stat.weakness = round(0.5 * fail_rate + 0.3 * struggle + 0.2 * gap, 3)
    stat.confidence = round(stat.attempted / (stat.attempted + 5.0), 3)

    if verdicts:
        top_verdict, _ = verdicts.most_common(1)[0]
        stat.insight = INSIGHTS.get(top_verdict, "")
    if not stat.insight and stat.solved == 0:
        stat.insight = "No accepted solutions yet on this topic."
    return stat


def _estimate_rating(attempts) -> int:
    """For unrated users: the median rating of what they've solved, or 800."""
    rated = sorted(a.problem.rating for a in attempts if a.solved and a.problem.rating)
    return rated[len(rated) // 2] if rated else 800
