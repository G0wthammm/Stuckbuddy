"""Plain data classes for the Codeforces objects we use.

The Codeforces API returns camelCase JSON; the `from_api` constructors convert
it once at the edge so the rest of the code works with typed Python objects.
API reference: https://codeforces.com/apiHelp/objects
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Problem:
    contest_id: int
    index: str
    name: str
    rating: int | None = None
    tags: tuple[str, ...] = ()
    solved_count: int = 0  # from problemStatistics; a rough popularity signal

    @property
    def key(self) -> str:
        return f"{self.contest_id}{self.index}"

    @property
    def url(self) -> str:
        return f"https://codeforces.com/problemset/problem/{self.contest_id}/{self.index}"

    @classmethod
    def from_api(cls, d: dict[str, Any], solved_count: int = 0) -> Problem:
        return cls(
            contest_id=int(d.get("contestId", 0)),
            index=str(d.get("index", "")),
            name=d.get("name", ""),
            rating=d.get("rating"),
            tags=tuple(d.get("tags", [])),
            solved_count=solved_count,
        )

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["tags"] = list(self.tags)
        out["key"] = self.key
        out["url"] = self.url
        return out


@dataclass(frozen=True)
class Submission:
    id: int
    problem: Problem
    verdict: str  # "OK", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED", ...
    creation_time: int
    language: str = ""
    passed_test_count: int = 0

    @property
    def accepted(self) -> bool:
        return self.verdict == "OK"

    @classmethod
    def from_api(cls, d: dict[str, Any]) -> Submission:
        return cls(
            id=int(d["id"]),
            problem=Problem.from_api(d["problem"]),
            verdict=d.get("verdict", "TESTING"),
            creation_time=int(d.get("creationTimeSeconds", 0)),
            language=d.get("programmingLanguage", ""),
            passed_test_count=int(d.get("passedTestCount", 0)),
        )


@dataclass(frozen=True)
class RatingChange:
    contest_id: int
    contest_name: str
    rank: int
    old_rating: int
    new_rating: int
    time: int

    @classmethod
    def from_api(cls, d: dict[str, Any]) -> RatingChange:
        return cls(
            contest_id=int(d["contestId"]),
            contest_name=d.get("contestName", ""),
            rank=int(d.get("rank", 0)),
            old_rating=int(d.get("oldRating", 0)),
            new_rating=int(d.get("newRating", 0)),
            time=int(d.get("ratingUpdateTimeSeconds", 0)),
        )


@dataclass
class UserInfo:
    handle: str
    rating: int | None = None
    max_rating: int | None = None
    rank: str = "unrated"
    max_rank: str = "unrated"
    avatar: str = ""

    @classmethod
    def from_api(cls, d: dict[str, Any]) -> UserInfo:
        return cls(
            handle=d["handle"],
            rating=d.get("rating"),
            max_rating=d.get("maxRating"),
            rank=d.get("rank", "unrated"),
            max_rank=d.get("maxRank", "unrated"),
            avatar=d.get("titlePhoto", ""),
        )


@dataclass
class TagStat:
    """How a user performs on one Codeforces tag."""

    tag: str
    attempted: int = 0
    solved: int = 0
    wrong_before_ac: float = 0.0  # average failed tries before the first AC
    verdicts: dict[str, int] = field(default_factory=dict)
    max_solved_rating: int | None = None
    weakness: float = 0.0  # 0 = strong, 1 = very weak
    confidence: float = 0.0  # grows with sample size
    insight: str = ""

    @property
    def solve_rate(self) -> float:
        return self.solved / self.attempted if self.attempted else 0.0
