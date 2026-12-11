"""Load the technique notes in knowledge/*.md and split them into chunks.

Each note has YAML-like frontmatter (id, title, tags, names) and four sections.
We chunk by section, because each hint level needs a different kind of text:

    level 1 (nudge)      <- "Signals"  (when does this technique apply?)
    level 2 (approach)   <- "Core idea"
    level 3 (pseudocode) <- "Sketch"
    "Pitfalls" is useful at every level.

Chunking by meaning instead of by a fixed number of characters is one of the
easiest wins in RAG: each chunk answers one question.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SECTION_RE = re.compile(r"^##\s+(.+)$", re.MULTILINE)


@dataclass(frozen=True)
class Note:
    id: str
    title: str
    tags: tuple[str, ...]
    names: tuple[str, ...]  # technique names; the guardrail uses these
    sections: dict[str, str]


@dataclass(frozen=True)
class Chunk:
    id: str  # "<note id>#<section>"
    note_id: str
    title: str
    section: str
    text: str
    tags: tuple[str, ...]

    @property
    def search_text(self) -> str:
        # Title and tags are repeated into the indexed text so that keyword
        # search can match "dp" or "binary search" even if the body doesn't.
        return f"{self.title}. {' '.join(self.tags)}. {self.section}. {self.text}"


def _parse_list(raw: str) -> tuple[str, ...]:
    raw = raw.strip().strip("[]")
    return tuple(x.strip().strip("'\"") for x in raw.split(",") if x.strip())


def parse_note(text: str) -> Note:
    if not text.startswith("---"):
        raise ValueError("note is missing frontmatter")
    _, front, body = text.split("---", 2)
    meta: dict[str, str] = {}
    for line in front.strip().splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()

    sections: dict[str, str] = {}
    parts = SECTION_RE.split(body)
    # parts = [preamble, name1, text1, name2, text2, ...]
    for name, content in zip(parts[1::2], parts[2::2], strict=True):
        sections[name.strip()] = " ".join(content.split())

    return Note(
        id=meta["id"],
        title=meta["title"],
        tags=_parse_list(meta.get("tags", "")),
        names=_parse_list(meta.get("names", "")),
        sections=sections,
    )


def load_notes(directory: Path) -> list[Note]:
    return [parse_note(p.read_text()) for p in sorted(directory.glob("*.md"))]


def chunk_notes(notes: list[Note]) -> list[Chunk]:
    chunks = []
    for note in notes:
        for section, text in note.sections.items():
            slug = section.lower().replace(" ", "-")
            chunks.append(
                Chunk(
                    id=f"{note.id}#{slug}",
                    note_id=note.id,
                    title=note.title,
                    section=section,
                    text=text,
                    tags=note.tags,
                )
            )
    return chunks


def technique_names(notes: list[Note]) -> set[str]:
    """Every technique name in the corpus, lowercased (for leak detection)."""
    names = set()
    for note in notes:
        names.update(n.lower() for n in note.names)
    return names
