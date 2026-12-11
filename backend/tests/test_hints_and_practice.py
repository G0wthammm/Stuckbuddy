from stuckbuddy.analysis import build_profile
from stuckbuddy.hints import HintEngine, related_solved
from stuckbuddy.llm import LLMError, OfflineProvider
from stuckbuddy.models import Problem, Submission
from stuckbuddy.recommender import recommend
from stuckbuddy.scheduler import DAY, TopicCard, review

PROBLEM = Problem(9, "C", "Machines", 1500, ("binary search",))


class ScriptedLLM:
    """Returns canned answers in order, and records the prompts it saw."""

    name = "scripted"

    def __init__(self, *answers):
        self.answers = list(answers)
        self.prompts = []

    def complete(self, system, user, max_tokens=400):
        self.prompts.append(user)
        return self.answers.pop(0)


class FailingLLM:
    name = "failing"

    def complete(self, system, user, max_tokens=400):
        raise LLMError("no key")


def test_retry_after_violation_tells_model_what_went_wrong(retriever, guard):
    llm = ScriptedLLM("Use binary search on the answer.", "What if the time limit were a little larger?")
    result = HintEngine(retriever, llm, guard).hint(PROBLEM, level=1)
    assert result.attempts == 2 and result.guardrail.passed and not result.enforced
    assert "BROKE THE RULES" in llm.prompts[1]
    assert "TAGS:" not in llm.prompts[0]  # tags would spoil a level-1 nudge


def test_two_violations_fall_back_to_cleanup(retriever, guard):
    llm = ScriptedLLM("Binary search!", "binary search, really")
    result = HintEngine(retriever, llm, guard).hint(PROBLEM, level=1)
    assert result.enforced and result.guardrail.passed
    assert "binary search" not in result.text.lower()


def test_llm_failure_still_returns_safe_text(retriever, guard):
    result = HintEngine(retriever, FailingLLM(), guard).hint(PROBLEM, level=2)
    assert result.text and result.errors == ["no key"]


def test_offline_provider_passes_guardrail_at_every_level(retriever, guard):
    engine = HintEngine(retriever, OfflineProvider(), guard)
    for level in (1, 2, 3):
        r = engine.hint(PROBLEM, level)
        assert r.guardrail.passed, (level, r.text)
        assert r.sources[0]["id"].startswith("binary-search")


def _profile():
    solved = Problem(5, "B", "Old search", 1300, ("binary search", "greedy"))
    other = Problem(6, "B", "Strings", 1300, ("strings",))
    subs = [Submission(1, solved, "OK", 1), Submission(2, other, "OK", 2)]
    for i in range(4):
        p = Problem(20 + i, "A", f"dp {i}", 1200, ("dp",))
        subs.append(Submission(10 + i, p, "WRONG_ANSWER", 10 + i))
    return build_profile(subs, 1300)


def test_related_solved_uses_tag_overlap():
    assert [p.key for p in related_solved(PROBLEM, _profile())] == ["5B"]


def test_sm2_intervals_grow_on_success_and_reset_on_failure():
    now = 1_000_000.0
    card = TopicCard("dp")
    card = review(card, 5, now)
    assert card.interval_days == 1 and card.repetitions == 1
    card = review(card, 5, now)
    assert card.interval_days == 3
    card = review(card, 4, now)
    assert card.interval_days > 3
    failed = review(card, 1, now)
    assert failed.repetitions == 0 and failed.interval_days == 1
    assert failed.ease < card.ease and failed.due_at == now + DAY


def test_recommend_picks_unsolved_problems_on_weak_due_topics():
    profile = _profile()
    problemset = [
        Problem(100, "A", "Focused dp", 1200, ("dp",), solved_count=5000),
        Problem(101, "A", "Too hard", 2400, ("dp",)),
        Problem(20, "A", "dp 0", 1200, ("dp",)),  # already attempted
    ]
    recs = recommend(profile, problemset, cards={})
    assert [r.problem.key for r in recs] == ["100A"]
    assert recs[0].tag == "dp"
