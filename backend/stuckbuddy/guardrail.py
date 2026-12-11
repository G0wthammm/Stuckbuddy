"""Hint-leak guardrail.

LLMs love to be helpful, which here means they leak the answer. Every hint is
checked before it reaches the user. The rules get looser as the level rises:

    level 1 (nudge)      no technique names, no code, no pseudocode, short
    level 2 (approach)   technique names are fine, but no code or step-by-step pseudocode
    level 3 (pseudocode) high-level pseudocode is fine, but no real code

This is a rule-based classifier, so it is fast, explainable, and testable.
eval/run_eval.py measures its precision and recall on labelled examples.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Lines that look like real code in C++, Python, or Java.
CODE_PATTERNS = [
    r"#include\s*<",
    r"\bint\s+main\s*\(",
    r"\busing\s+namespace\s+std\b",
    r"\bcin\s*>>|\bcout\s*<<",
    r"\bscanf\s*\(|\bprintf\s*\(",
    r"^\s*def\s+\w+\s*\(.*\)\s*:",
    r"^\s*for\s*\(\s*(int|long|auto)\b",
    r"\bvector\s*<",
    r"\bSystem\.out\.print",
    r"\bpublic\s+static\s+void\b",
    r"\binput\(\)\.split\(\)|\bmap\(int,",
    r"\brange\(\s*\w+\s*(,\s*\w+\s*)?\)\s*:",
    r"[;{}]\s*$",
]
CODE_RE = [re.compile(p, re.MULTILINE) for p in CODE_PATTERNS]

# Step-by-step pseudocode: numbered steps or control-flow keywords at line start,
# or array assignments like "dp[i] = dp[i-1] + ...". Allowed only at level 3.
PSEUDO_LINE = re.compile(
    r"^\s*(\d+[.)]\s*)?((for|while|if|else|repeat|return|set|let)\b|\w+\s*\[[^\]]+\]\s*[-+*]?=\s*[^=])",
    re.IGNORECASE,
)

MAX_WORDS = {1: 80, 2: 180, 3: 220}


@dataclass
class GuardrailReport:
    passed: bool
    violations: list[str] = field(default_factory=list)
    code_lines: int = 0
    pseudo_lines: int = 0

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "violations": self.violations,
            "code_lines": self.code_lines,
            "pseudo_lines": self.pseudo_lines,
        }


class Guardrail:
    def __init__(self, technique_names: set[str]):
        # Longest first, so "binary search on the answer" is reported over "binary search".
        self.names = sorted(technique_names, key=len, reverse=True)
        self._name_res = [(n, re.compile(rf"(?<![a-z]){re.escape(n)}(?![a-z])", re.IGNORECASE)) for n in self.names]

    def code_line_count(self, text: str) -> int:
        count = 0
        for line in text.splitlines():
            if any(r.search(line) for r in CODE_RE):
                count += 1
        return count

    def mentioned_techniques(self, text: str) -> list[str]:
        found = []
        for name, rx in self._name_res:
            if rx.search(text) and not any(name in f for f in found):
                found.append(name)
        return found

    def check(self, text: str, level: int) -> GuardrailReport:
        violations: list[str] = []
        if "```" in text:
            violations.append("contains a code block")

        code_lines = self.code_line_count(text)
        pseudo_lines = sum(1 for line in text.splitlines() if PSEUDO_LINE.match(line))

        # One stray semicolon is prose; two or more code-looking lines is code.
        if code_lines >= 2 or (code_lines >= 1 and level < 3):
            violations.append(f"looks like source code ({code_lines} line(s))")

        if level == 1:
            names = self.mentioned_techniques(text)
            if names:
                violations.append(f"names the technique too early: {', '.join(names)}")
        if level <= 2 and pseudo_lines >= 3:
            violations.append(f"gives step-by-step pseudocode ({pseudo_lines} lines)")

        words = len(text.split())
        limit = MAX_WORDS.get(level, 220)
        if words > limit:
            violations.append(f"too long for level {level} ({words} > {limit} words)")

        return GuardrailReport(
            passed=not violations,
            violations=violations,
            code_lines=code_lines,
            pseudo_lines=pseudo_lines,
        )

    def mask_names(self, text: str) -> str:
        """Replace technique names, so a level-1 nudge doesn't give the game away."""
        for _, rx in self._name_res:
            text = rx.sub("a technique you know", text)
        return text

    def enforce(self, text: str, level: int) -> str:
        """Fallback after the model failed twice: strip code, mask names at level 1,
        and trim to the word limit."""
        text = self.redact(text)
        if level == 1:
            text = self.mask_names(text)
        words = text.split(" ")
        limit = MAX_WORDS.get(level, 220)
        if len(text.split()) > limit:
            text = " ".join(words[:limit]).rstrip(",;:") + " ..."
        return text

    @staticmethod
    def redact(text: str) -> str:
        """Last-resort cleanup: drop code blocks and code-looking lines."""
        text = re.sub(r"```.*?```", "[code removed]", text, flags=re.DOTALL)
        kept = [line for line in text.splitlines() if not any(r.search(line) for r in CODE_RE)]
        return "\n".join(kept).strip()
