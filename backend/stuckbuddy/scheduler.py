"""Spaced repetition for topics (a version of the SM-2 algorithm used by Anki).

Each weak tag is a "card". After you practise a problem on that tag, you rate
how it went; good results push the next review further away, bad results bring
it back soon. That way practice time goes where your memory is weakest.

Quality scale (0-5), filled in from what actually happened:
    5 solved on the first try          3 solved after 3+ wrong tries
    4 solved with 1-2 wrong tries      2 solved, but needed a level-3 hint
    1 gave up
"""

from __future__ import annotations

import time
from dataclasses import dataclass

DAY = 86_400

OUTCOME_QUALITY = {
    "first_try": 5,
    "few_wrong": 4,
    "many_wrong": 3,
    "needed_hint": 2,
    "gave_up": 1,
}


@dataclass
class TopicCard:
    tag: str
    ease: float = 2.5
    interval_days: float = 0.0
    repetitions: int = 0
    due_at: float = 0.0  # unix time; 0 means "due now"

    def is_due(self, now: float | None = None) -> bool:
        return self.due_at <= (now or time.time())


def review(card: TopicCard, quality: int, now: float | None = None) -> TopicCard:
    """Return the updated card after one review (SM-2)."""
    now = now or time.time()
    q = max(0, min(5, quality))
    if q < 3:
        # Failed: start the sequence again, review tomorrow.
        reps, interval = 0, 1.0
    else:
        reps = card.repetitions + 1
        if reps == 1:
            interval = 1.0
        elif reps == 2:
            interval = 3.0
        else:
            interval = round(card.interval_days * card.ease, 1)
    ease = max(1.3, card.ease + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    return TopicCard(card.tag, round(ease, 3), interval, reps, now + interval * DAY)
