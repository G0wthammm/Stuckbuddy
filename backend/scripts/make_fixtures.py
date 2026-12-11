"""Generate the synthetic offline fixtures in data/fixtures/.

The files have exactly the same shape as real Codeforces API responses, so the
app can't tell the difference. The problems and the demo user are made up
(seeded, so the output is the same every run). The demo user is a pupil who is
solid on implementation and math but weak on binary search, dp and graphs,
which gives the weakness analysis something real to find.

Run:  python scripts/make_fixtures.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "fixtures"
rng = random.Random(42)

EASY_TAGS = ["implementation", "math", "greedy", "brute force", "sortings", "strings", "constructive algorithms"]
MID_TAGS = ["binary search", "two pointers", "dp", "number theory", "graphs", "dfs and similar",
            "data structures", "bitmasks", "combinatorics"]
HARD_TAGS = ["trees", "dsu", "shortest paths", "hashing", "games", "divide and conquer"]

ADJ = ["Balanced", "Lucky", "Strange", "Magic", "Tricky", "Shortest", "Maximum", "Minimal", "Odd", "Even",
       "Sweet", "Broken", "Hidden", "Circular", "Equal", "Perfect", "Lazy", "Fast", "Secret", "Colorful"]
NOUN = ["Array", "String", "Permutation", "Segments", "Robot", "Candies", "Matrix", "Tree", "Graph", "Coins",
        "Queries", "Towers", "Painting", "Game", "Subsequence", "Bracket Sequence", "Teams", "Shop", "Path", "Grid"]

INDEX_RATING = {"A": (800, 1000), "B": (900, 1300), "C": (1200, 1600), "D": (1500, 2000), "E": (1800, 2400),
                "F": (2100, 2800)}


def pick_tags(rating: int) -> list[str]:
    pool = EASY_TAGS * 3 + MID_TAGS if rating < 1200 else EASY_TAGS + MID_TAGS * 2 + HARD_TAGS
    if rating >= 1900:
        pool = EASY_TAGS + MID_TAGS * 2 + HARD_TAGS * 3
    k = rng.choice([1, 1, 2, 2, 2, 3])
    tags: list[str] = []
    while len(tags) < k:
        t = rng.choice(pool)
        if t not in tags:
            tags.append(t)
    return sorted(tags)


def make_problemset() -> tuple[list[dict], list[dict]]:
    problems, stats = [], []
    for contest in range(1900, 1300, -1):
        for index in "ABCDEF":
            lo, hi = INDEX_RATING[index]
            rating = int(round(rng.randint(lo, hi) / 100.0) * 100)
            name = f"{rng.choice(ADJ)} {rng.choice(NOUN)}"
            problems.append({"contestId": contest, "index": index, "name": name, "type": "PROGRAMMING",
                             "rating": rating, "tags": pick_tags(rating)})
            solved = int(40000 * math.exp(-(rating - 800) / 350) * rng.uniform(0.6, 1.4)) + 20
            stats.append({"contestId": contest, "index": index, "solvedCount": solved})
    return problems, stats


# How good the demo user is at each tag, on the rating scale.
SKILL = {
    "implementation": 1650, "math": 1550, "greedy": 1500, "brute force": 1650, "sortings": 1600,
    "strings": 1500, "constructive algorithms": 1400,
    "binary search": 950, "dp": 1000, "graphs": 1000, "dfs and similar": 1050, "number theory": 1100,
    "two pointers": 1150, "data structures": 1100, "bitmasks": 1100, "combinatorics": 1150,
}
FAIL_STYLE = {
    "binary search": ["TIME_LIMIT_EXCEEDED", "WRONG_ANSWER"],
    "dp": ["WRONG_ANSWER", "WRONG_ANSWER", "MEMORY_LIMIT_EXCEEDED"],
    "graphs": ["TIME_LIMIT_EXCEEDED", "RUNTIME_ERROR"],
    "dfs and similar": ["TIME_LIMIT_EXCEEDED", "RUNTIME_ERROR"],
    "number theory": ["WRONG_ANSWER"],
    "data structures": ["TIME_LIMIT_EXCEEDED"],
}


def make_user(problems: list[dict]) -> tuple[list[dict], list[dict], dict]:
    pool = [p for p in problems if 800 <= p["rating"] <= 1700 and not set(p["tags"]) & set(HARD_TAGS)]
    chosen = rng.sample(pool, 190)
    t = 1_700_000_000
    subs, sid = [], 250_000_000
    for p in chosen:
        weakest = min(p["tags"], key=lambda tag: SKILL.get(tag, 1100))
        skill = SKILL.get(weakest, 1100)
        p_solve = 1 / (1 + math.exp(-(skill - p["rating"]) / 160))
        will_solve = rng.random() < p_solve
        # Failures look like the weakest topic's typical mistake.
        fail_pool = FAIL_STYLE.get(weakest, ["WRONG_ANSWER", "WRONG_ANSWER", "TIME_LIMIT_EXCEEDED"])
        n_fail = rng.choices([0, 1, 2, 3, 4], weights=[5, 3, 2, 1, 1])[0]
        if not will_solve:
            n_fail = max(1, n_fail)
        else:
            n_fail = int(n_fail * (1.5 - p_solve))
        verdicts = [rng.choice(fail_pool) for _ in range(n_fail)]
        if rng.random() < 0.1:
            verdicts.insert(0, "COMPILATION_ERROR")
        if will_solve:
            verdicts.append("OK")
        for v in verdicts:
            t += rng.randint(300, 60_000)
            sid += 1
            subs.append({
                "id": sid, "contestId": p["contestId"], "creationTimeSeconds": t, "relativeTimeSeconds": 2147483647,
                "problem": p, "author": {"contestId": p["contestId"], "members": [{"handle": "demo_user"}],
                                         "participantType": "PRACTICE"},
                "programmingLanguage": "C++17 (GCC 7-32)", "verdict": v, "testset": "TESTS",
                "passedTestCount": rng.randint(0, 30) if v != "OK" else 40,
                "timeConsumedMillis": rng.randint(15, 2000), "memoryConsumedBytes": rng.randint(0, 2 ** 26),
            })
    subs.reverse()  # the API returns newest first

    rating, history, ct = 0, [], 1_690_000_000
    for i, contest in enumerate(range(1840, 1900, 3)):
        old = rating
        target = 1260
        new = int(old + (target - old) * 0.25 + rng.randint(-60, 70)) if i else 750
        new = max(new, 600)
        ct += rng.randint(400_000, 1_400_000)
        history.append({"contestId": contest, "contestName": f"Codeforces Round {contest - 900} (Div. 2)",
                        "handle": "demo_user", "rank": rng.randint(2000, 12000),
                        "ratingUpdateTimeSeconds": ct, "oldRating": old, "newRating": new})
        rating = new
    max_rating = max(h["newRating"] for h in history)
    info = {"handle": "demo_user", "rating": rating, "maxRating": max_rating,
            "rank": "pupil" if rating >= 1200 else "newbie",
            "maxRank": "pupil" if max_rating >= 1200 else "newbie",
            "titlePhoto": "https://userpic.codeforces.org/no-title.jpg"}
    return subs, history, info


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    problems, stats = make_problemset()
    subs, history, info = make_user(problems)
    (OUT / "problemset.problems.json").write_text(json.dumps({"problems": problems, "problemStatistics": stats}))
    (OUT / "user.status.json").write_text(json.dumps(subs))
    (OUT / "user.rating.json").write_text(json.dumps(history, indent=1))
    (OUT / "user.info.json").write_text(json.dumps([info], indent=1))
    print(f"{len(problems)} problems, {len(subs)} submissions, {len(history)} contests, rating {info['rating']}")


if __name__ == "__main__":
    main()
