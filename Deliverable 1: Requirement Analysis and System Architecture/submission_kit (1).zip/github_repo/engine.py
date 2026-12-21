"""RAG pipeline: LlamaIndex + Qdrant (vector store) + BGE embeddings + Gemini 2.5 Flash."""
import config
from data_loader import load_scenes
from report import ReportParseError, build_prompt, parse_report

from llama_index.core import Document, StorageContext, VectorStoreIndex
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import QdrantClient


class EngineError(Exception):
    """Friendly, user-displayable engine error."""


def get_embed_model():
    from llama_index.embeddings.huggingface import HuggingFaceEmbedding

    return HuggingFaceEmbedding(model_name=config.EMBED_MODEL_NAME)


_CLIENTS = {}


def get_client(path=None) -> QdrantClient:
    """One shared client per folder: Qdrant local mode allows only one open client per process and folder."""
    path = str(path or config.QDRANT_PATH)
    if path not in _CLIENTS:
        _CLIENTS[path] = QdrantClient(path=path)
    return _CLIENTS[path]


def index_exists(client, collection=None) -> bool:
    collection = collection or config.COLLECTION_NAME
    try:
        return bool(client.collection_exists(collection)) and client.count(collection).count > 0
    except Exception:
        return False


def scenes_to_documents(scenes: list) -> list:
    docs = []
    for sc in scenes:
        docs.append(
            Document(
                text=sc["text"],
                doc_id=sc["scene_id"],
                metadata={
                    "scene_id": sc["scene_id"],
                    "episode": sc["episode"],
                    "scene": sc["scene"],
                    "timeline_day": sc["timeline_day"],
                    "location": sc["location"],
                    "characters": ", ".join(sc["characters"]),
                },
            )
        )
    return docs


def build_index(client, embed_model, scenes, collection=None, rebuild=False):
    """Embed every scene and store vectors + metadata persistently in Qdrant."""
    collection = collection or config.COLLECTION_NAME
    if rebuild and client.collection_exists(collection):
        client.delete_collection(collection)
    vector_store = QdrantVectorStore(client=client, collection_name=collection)
    storage = StorageContext.from_defaults(vector_store=vector_store)
    return VectorStoreIndex.from_documents(
        scenes_to_documents(scenes),
        storage_context=storage,
        embed_model=embed_model,
        show_progress=True,
    )


def load_index(client, embed_model, collection=None):
    collection = collection or config.COLLECTION_NAME
    vector_store = QdrantVectorStore(client=client, collection_name=collection)
    return VectorStoreIndex.from_vector_store(vector_store, embed_model=embed_model)


class ScriptConsistencyEngine:
    def __init__(self, index, llm, top_k=config.TOP_K, client=None, embed_model=None):
        self.index = index
        self.llm = llm
        self.top_k = top_k
        self.client = client
        self.embed_model = embed_model

    def rebuild(self):
        """Re-embed the script and replace the Qdrant collection, reusing the open client and model."""
        if self.client is None or self.embed_model is None:
            raise EngineError("This engine was created without a client and cannot rebuild the index.")
        self.index = build_index(self.client, self.embed_model, load_scenes(config.SCRIPT_PATH), rebuild=True)

    def retrieve(self, query: str) -> list:
        nodes = self.index.as_retriever(similarity_top_k=self.top_k).retrieve(query)
        scenes = []
        for n in nodes:
            m = n.node.metadata
            scenes.append(
                {
                    "scene_id": m.get("scene_id", ""),
                    "episode": m.get("episode"),
                    "scene": m.get("scene"),
                    "timeline_day": m.get("timeline_day"),
                    "location": m.get("location", ""),
                    "characters": [c.strip() for c in str(m.get("characters", "")).split(",") if c.strip()],
                    "text": n.node.get_content(),
                    "score": round(float(n.score or 0.0), 3),
                }
            )
        return scenes

    def analyze(self, query: str) -> dict:
        query = (query or "").strip()
        if not query:
            raise EngineError("Please enter a query.")
        scenes = self.retrieve(query)
        if not scenes:
            return {"retrieved": [], "report": {"summary": "No relevant scenes found.", "contradictions": []}}

        prompt = build_prompt(query, scenes)
        last_error = None
        for _ in range(2):  # one automatic retry if JSON is malformed
            try:
                raw = self.llm.complete(prompt).text
                return {"retrieved": scenes, "report": parse_report(raw)}
            except ReportParseError as exc:
                last_error = exc
            except Exception as exc:  # network, quota, auth ...
                raise EngineError(f"Gemini request failed: {exc}") from exc
        raise EngineError(f"Could not parse the model response after 2 attempts: {last_error}")


def create_engine(api_key: str, rebuild: bool = False) -> ScriptConsistencyEngine:
    if not api_key:
        raise EngineError("GOOGLE_API_KEY is missing. Create a .env file (see .env.example).")
    from llama_index.llms.google_genai import GoogleGenAI

    client = get_client()
    embed = get_embed_model()
    if rebuild or not index_exists(client):
        build_index(client, embed, load_scenes(config.SCRIPT_PATH), rebuild=True)
    index = load_index(client, embed)
    llm = GoogleGenAI(model=config.LLM_MODEL, api_key=api_key, temperature=0.1, max_tokens=4096)
    return ScriptConsistencyEngine(index, llm, client=client, embed_model=embed)
