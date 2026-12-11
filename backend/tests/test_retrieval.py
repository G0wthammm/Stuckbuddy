import pytest

from stuckbuddy.corpus import parse_note
from stuckbuddy.retrieval import Query
from stuckbuddy.retrieval.text import tokenize


def test_corpus_has_four_sections_per_note(notes):
    assert len(notes) >= 15
    for note in notes:
        assert set(note.sections) == {"Signals", "Core idea", "Pitfalls", "Sketch"}, note.id


def test_parse_note_reads_frontmatter():
    note = parse_note("---\nid: x\ntitle: X\ntags: [a, b]\nnames: [foo]\n---\n## Signals\nhello\nworld\n")
    assert note.tags == ("a", "b") and note.names == ("foo",)
    assert note.sections["Signals"] == "hello world"


def test_tokenize_drops_stopwords_and_constraint_numbers():
    assert tokenize("The answer is at most 2e5 and 1000000007") == ["answer", "most"]
    assert "dp" in tokenize("dynamic programming")


@pytest.mark.parametrize("mode", ["bm25", "dense", "hybrid"])
def test_obvious_queries_hit_the_right_note(retriever, mode):
    q = Query("longest contiguous window of books you can read within t minutes", tags=["two pointers"])
    assert retriever.top_notes(q, k=1, mode=mode)[0] == "two-pointers"


def test_level_boost_prefers_matching_section(retriever):
    q = Query("smallest time so that k tasks finish", tags=["binary search"], level=3)
    top = retriever.search(q, k=1)[0]
    assert top.chunk.note_id == "binary-search"
    assert top.chunk.section == "Sketch"


def test_unknown_mode_raises(retriever):
    with pytest.raises(ValueError):
        retriever.search(Query("x"), mode="magic")
