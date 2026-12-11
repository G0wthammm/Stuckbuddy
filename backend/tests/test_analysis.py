from stuckbuddy.analysis import build_profile, group_attempts
from stuckbuddy.models import Problem, Submission

BS = Problem(1, "A", "Search", 1200, ("binary search",))
BS2 = Problem(2, "A", "Search 2", 1300, ("binary search",))
IMPL = Problem(3, "A", "Easy", 800, ("implementation",))
IMPL2 = Problem(4, "A", "Easy 2", 900, ("implementation",))


def sub(i, problem, verdict, t):
    return Submission(id=i, problem=problem, verdict=verdict, creation_time=t)


def test_group_attempts_counts_wrong_tries_before_ac_only():
    subs = [
        sub(1, BS, "WRONG_ANSWER", 1),
        sub(2, BS, "COMPILATION_ERROR", 2),  # ignored
        sub(3, BS, "TIME_LIMIT_EXCEEDED", 3),
        sub(4, BS, "OK", 4),
        sub(5, BS, "WRONG_ANSWER", 5),  # after AC: doesn't count as struggle
    ]
    a = group_attempts(subs)["1A"]
    assert a.solved
    assert a.wrong_before_ac == 2
    assert a.tries == 4


def test_weak_tag_ranks_above_strong_tag():
    subs = [
        sub(1, BS, "WRONG_ANSWER", 1), sub(2, BS, "TIME_LIMIT_EXCEEDED", 2),
        sub(3, BS2, "TIME_LIMIT_EXCEEDED", 3), sub(4, BS2, "TIME_LIMIT_EXCEEDED", 4),
        sub(5, IMPL, "OK", 5), sub(6, IMPL2, "OK", 6),
    ]
    profile = build_profile(subs, user_rating=1200)
    assert profile.tags[0].tag == "binary search"
    bs = profile.tag("binary search")
    assert bs.solved == 0 and bs.attempted == 2
    assert "slow" in bs.insight  # TLE is the most common failure
    assert {a.problem.key for a in profile.stuck} == {"1A", "2A"}


def test_small_samples_are_shrunk_toward_prior():
    # One failure on a rare tag should not be as weak as many failures.
    one = build_profile([sub(1, BS, "WRONG_ANSWER", 1)], 1200).tag("binary search")
    many_subs = [sub(i, Problem(10 + i, "A", "x", 1200, ("binary search",)), "WRONG_ANSWER", i) for i in range(10)]
    many = build_profile(many_subs, 1200).tag("binary search")
    assert many.weakness > one.weakness
    assert many.confidence > one.confidence


def test_unrated_user_gets_estimated_rating():
    profile = build_profile([sub(1, IMPL, "OK", 1), sub(2, IMPL2, "OK", 2)], user_rating=None)
    assert profile.user_rating in (800, 900)
