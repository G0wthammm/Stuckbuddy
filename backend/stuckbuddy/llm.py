"""LLM providers behind one tiny interface: complete(system, user) -> str.

* OfflineProvider    - no network, no key. Writes hints from the retrieved
                       notes with templates. Deterministic, so tests use it.
* AnthropicProvider  - Claude through the Messages API.
* OpenAIProvider     - any OpenAI-compatible /chat/completions server:
                       OpenAI, Groq, or a free local model with Ollama
                       (OPENAI_BASE_URL=http://localhost:11434/v1).

We call the HTTP APIs directly with httpx instead of vendor SDKs, so you can
see exactly what goes over the wire.
"""

from __future__ import annotations

import json
import re
from typing import Protocol

import httpx

from .config import Settings


class LLMError(RuntimeError):
    pass


class LLMProvider(Protocol):
    name: str

    def complete(self, system: str, user: str, max_tokens: int = 400) -> str: ...


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str, model: str, http: httpx.Client | None = None):
        if not api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        self.api_key = api_key
        self.model = model or "claude-haiku-5-5"
        self.http = http or httpx.Client(timeout=60.0)

    def complete(self, system: str, user: str, max_tokens: int = 400) -> str:
        resp = self.http.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "max_tokens": max_tokens,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
        )
        if resp.status_code != 200:
            raise LLMError(f"Anthropic API error {resp.status_code}: {resp.text[:300]}")
        blocks = resp.json().get("content", [])
        return "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str, model: str, base_url: str, http: httpx.Client | None = None):
        self.api_key = api_key
        self.model = model or "gpt-4o-mini"
        self.base_url = base_url.rstrip("/")
        self.http = http or httpx.Client(timeout=60.0)

    def complete(self, system: str, user: str, max_tokens: int = 400) -> str:
        headers = {"content-type": "application/json"}
        if self.api_key:  # local servers such as Ollama don't need one
            headers["authorization"] = f"Bearer {self.api_key}"
        resp = self.http.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json={
                "model": self.model,
                "max_tokens": max_tokens,
                "temperature": 0.3,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
        )
        if resp.status_code != 200:
            raise LLMError(f"OpenAI-compatible API error {resp.status_code}: {resp.text[:300]}")
        return resp.json()["choices"][0]["message"]["content"].strip()


class OfflineProvider:
    """Template-based hints from the retrieved notes.

    The hint engine passes a JSON block of retrieved sections in the prompt
    (between <notes> tags). This provider reads that block and rephrases the
    section the requested level needs. It is not as good as a real model, but
    the whole app works without any API key, and tests are deterministic.
    """

    name = "offline"

    LEVEL_SECTION = {1: "Signals", 2: "Core idea", 3: "Sketch"}

    def complete(self, system: str, user: str, max_tokens: int = 400) -> str:
        level = int(re.search(r"HINT LEVEL:\s*(\d)", user).group(1))
        notes_match = re.search(r"<notes>(.*?)</notes>", user, re.DOTALL)
        notes = json.loads(notes_match.group(1)) if notes_match else []
        weak = re.search(r"WEAKNESS NOTE:\s*(.+)", user)

        want = self.LEVEL_SECTION[level]
        chosen = next((n for n in notes if n["section"] == want), notes[0] if notes else None)
        if chosen is None:
            return "Re-read the constraints and ask what a brute force would cost. Where is the time going?"

        if level == 1:
            first = _sentences(chosen["text"])[0]
            text = f"Re-read the statement with this in mind: {first} Does that describe this problem?"
        elif level == 2:
            text = f"Consider: {chosen['title']}. " + " ".join(_sentences(chosen["text"])[:3])
        else:
            text = "Outline:\n" + "\n".join(f"- {s}" for s in _sentences(chosen["text"])[:5])

        if weak:
            text += f"\n\nFrom your history: {weak.group(1).strip()}"
        return text


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def make_provider(settings: Settings) -> LLMProvider:
    kind = settings.llm_provider.lower()
    if kind == "anthropic":
        return AnthropicProvider(settings.anthropic_api_key, settings.llm_model)
    if kind == "openai":
        return OpenAIProvider(settings.openai_api_key, settings.llm_model, settings.openai_base_url)
    return OfflineProvider()
