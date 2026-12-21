"""Central configuration. API key is read from .env or Streamlit secrets, never hard-coded."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env")

SCRIPT_PATH = BASE_DIR / "data" / "script.json"
QDRANT_PATH = str(BASE_DIR / "qdrant_db")
COLLECTION_NAME = "script_scenes"

EMBED_MODEL_NAME = "BAAI/bge-small-en-v1.5"  # 384-dimensional embeddings
EMBED_DIM = 384
LLM_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")  # override via GEMINI_MODEL in .env
TOP_K = 5


def get_api_key():
    """Return the Gemini API key from env / .env, or Streamlit secrets as fallback."""
    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if key:
        return key.strip()
    try:
        import streamlit as st

        key = st.secrets.get("GOOGLE_API_KEY")
        return key.strip() if key else None
    except Exception:
        return None
