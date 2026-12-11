from __future__ import annotations

import dataclasses

import pytest

from stuckbuddy.config import Settings
from stuckbuddy.corpus import chunk_notes, load_notes, technique_names
from stuckbuddy.guardrail import Guardrail
from stuckbuddy.retrieval import HybridRetriever


@pytest.fixture(scope="session")
def settings(tmp_path_factory) -> Settings:
    data = tmp_path_factory.mktemp("data")
    return dataclasses.replace(Settings(), offline=True, llm_provider="offline", embedder="lsa", data_dir=data)


@pytest.fixture(scope="session")
def notes(settings):
    return load_notes(settings.knowledge_dir)


@pytest.fixture(scope="session")
def retriever(notes):
    return HybridRetriever(chunk_notes(notes))


@pytest.fixture(scope="session")
def guard(notes):
    return Guardrail(technique_names(notes))
