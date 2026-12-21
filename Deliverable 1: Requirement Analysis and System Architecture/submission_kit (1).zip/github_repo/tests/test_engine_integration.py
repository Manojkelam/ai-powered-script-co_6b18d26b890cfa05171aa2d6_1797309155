"""Integration test of indexing + retrieval + report generation using a mock embedding and a fake LLM
(no internet / API key needed)."""
import pytest

pytest.importorskip("llama_index.vector_stores.qdrant")

from llama_index.core.embeddings import MockEmbedding
from qdrant_client import QdrantClient

import config
from data_loader import load_scenes
from engine import EngineError, ScriptConsistencyEngine, build_index, index_exists, load_index


class FakeLLM:
    def __init__(self, text):
        self.text = text

    def complete(self, prompt):
        class R:  # noqa
            pass

        r = R()
        r.text = self.text
        return r


@pytest.fixture()
def engine_parts(tmp_path):
    client = QdrantClient(path=str(tmp_path / "q"))
    embed = MockEmbedding(embed_dim=config.EMBED_DIM)
    build_index(client, embed, load_scenes(config.SCRIPT_PATH), rebuild=True)
    return client, embed


def test_index_persisted_and_retrieval_top5(engine_parts):
    client, embed = engine_parts
    assert index_exists(client)
    eng = ScriptConsistencyEngine(load_index(client, embed), FakeLLM("{}"))
    scenes = eng.retrieve("red car")
    assert len(scenes) == 5
    assert {"scene_id", "episode", "timeline_day", "location", "characters"} <= scenes[0].keys()


def test_analyze_with_fenced_json(engine_parts):
    client, embed = engine_parts
    llm = FakeLLM('```json\n{"summary":"ok","contradictions":[{"type":"Object Continuity","severity":"High",'
                  '"explanation":"car changed","related_scenes":["E1S1","E2S1"],"suggested_fix":"fix"}]}\n```')
    result = ScriptConsistencyEngine(load_index(client, embed), llm).analyze("car")
    assert result["report"]["contradictions"][0]["severity"] == "High"


def test_bad_json_raises_friendly_error(engine_parts):
    client, embed = engine_parts
    eng = ScriptConsistencyEngine(load_index(client, embed), FakeLLM("not json"))
    with pytest.raises(EngineError):
        eng.analyze("car")


def test_empty_query(engine_parts):
    client, embed = engine_parts
    with pytest.raises(EngineError):
        ScriptConsistencyEngine(load_index(client, embed), FakeLLM("{}")).analyze("  ")


def test_rebuild_reindexes_with_same_client(engine_parts):
    client, embed = engine_parts
    eng = ScriptConsistencyEngine(load_index(client, embed), FakeLLM("{}"), client=client, embed_model=embed)
    eng.rebuild()
    assert index_exists(client)
    assert len(eng.retrieve("car")) == 5


def test_get_client_reuses_one_instance(tmp_path):
    import engine

    path = str(tmp_path / "db")
    first = engine.get_client(path)
    assert engine.get_client(path) is first
    first.close()
    engine._CLIENTS.pop(path, None)
