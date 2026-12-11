import pytest


@pytest.mark.parametrize(
    "text,level",
    [
        ("Have you thought about what happens if the answer gets bigger?", 1),
        ("Use binary search on the answer, because the check is monotonic.", 2),
        ("- Pick low and high bounds.\n- Test the middle.\n- Keep the half with the boundary.", 3),
        ("1. Set dp[0] = 1.\n2. For each i, add the previous counts.\n3. Return dp[n].", 3),
    ],
)
def test_safe_hints_pass(guard, text, level):
    report = guard.check(text, level)
    assert report.passed, report.violations


@pytest.mark.parametrize(
    "text,level,reason",
    [
        ("Try a sliding window.", 1, "names the technique"),
        ("```cpp\nint x;\n```", 3, "code block"),
        ("#include <bits/stdc++.h>\nint main() { return 0; }", 3, "source code"),
        ("for (int i = 0; i < n; i++) ans += a[i];", 2, "source code"),
        ("for each i:\nif a[i] > x:\nreturn i", 2, "pseudocode"),
        ("word " * 200, 1, "too long"),
    ],
)
def test_leaky_hints_fail(guard, text, level, reason):
    report = guard.check(text, level)
    assert not report.passed
    assert any(reason in v for v in report.violations), report.violations


def test_enforce_makes_a_failing_hint_pass(guard):
    text = "Use DSU here.\nint main() { cin >> n; }"
    fixed = guard.enforce(text, level=1)
    assert guard.check(fixed, 1).passed
    assert "DSU" not in fixed and "main" not in fixed


def test_name_matching_respects_word_boundaries(guard):
    # "dp" is a technique name, but "adpt" or "dpi" must not match.
    assert guard.mentioned_techniques("adjust the dpi setting") == []
    assert guard.mentioned_techniques("a simple dp works") == ["dp"]
