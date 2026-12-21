"""Environment smoke test. Run from the project root:  python check_setup.py [--gemini]"""
import importlib
import sys
import tempfile
from pathlib import Path

PACKAGES = [
    "dotenv",
    "llama_index.core",
    "llama_index.embeddings.huggingface",
    "llama_index.vector_stores.qdrant",
    "llama_index.llms.google_genai",
    "qdrant_client",
    "sentence_transformers",
    "streamlit",
    "pytest",
]

results = []


def check(label, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {label} {detail}".rstrip())
    results.append(bool(ok))


check("Python 3.10 or newer", sys.version_info >= (3, 10), sys.version.split()[0])

for name in PACKAGES:
    try:
        importlib.import_module(name)
        check(f"import {name}", True)
    except Exception as exc:
        check(f"import {name}", False, str(exc))

config = None
try:
    import config

    check("config.py imports", True)
    check("GOOGLE_API_KEY (or GEMINI_API_KEY) is set", bool(config.get_api_key()))
    check("data/script.json exists", Path(config.SCRIPT_PATH).exists())
except Exception as exc:
    check("config.py imports", False, str(exc))

if config is not None:
    try:
        from data_loader import load_scenes

        scenes = load_scenes(config.SCRIPT_PATH)
        check("Script loads and validates", len(scenes) > 0, f"({len(scenes)} scenes)")
    except Exception as exc:
        check("Script loads and validates", False, str(exc))

dim = getattr(config, "EMBED_DIM", 384)
model_name = getattr(config, "EMBED_MODEL_NAME", "BAAI/bge-small-en-v1.5")
vector = [0.1] * dim
try:
    from llama_index.embeddings.huggingface import HuggingFaceEmbedding

    model = HuggingFaceEmbedding(model_name=model_name)
    vector = model.get_text_embedding("Arjun drives a red Maruti Swift.")
    check(f"Embedding model returns {dim} dimensions", len(vector) == dim, f"({len(vector)})")
except Exception as exc:
    check("Embedding model loads", False, str(exc))

try:
    from qdrant_client import QdrantClient, models

    # temporary folder: this test never touches the real qdrant_db/ folder
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        client = QdrantClient(path=tmp)
        client.create_collection(
            "setup_test",
            vectors_config=models.VectorParams(size=len(vector), distance=models.Distance.COSINE),
        )
        client.upsert("setup_test", points=[models.PointStruct(id=1, vector=vector, payload={"episode": 1})])
        hits = client.query_points("setup_test", query=vector, limit=1).points
        check("Qdrant stores and searches a vector", len(hits) == 1)
        client.close()
except Exception as exc:
    check("Qdrant stores and searches a vector", False, str(exc))

if "--gemini" in sys.argv:
    try:
        from llama_index.llms.google_genai import GoogleGenAI

        llm_name = getattr(config, "LLM_MODEL", "gemini-2.5-flash")
        reply = GoogleGenAI(model=llm_name, api_key=config.get_api_key()).complete("Reply with the single word OK").text
        check(f"Gemini ({llm_name}) responds", "OK" in reply.upper(), reply.strip()[:20])
    except Exception as exc:
        check("Gemini responds", False, str(exc))

print()
print("ALL CHECKS PASSED" if all(results) else "SOME CHECKS FAILED - fix the FAIL lines above")
sys.exit(0 if all(results) else 1)
