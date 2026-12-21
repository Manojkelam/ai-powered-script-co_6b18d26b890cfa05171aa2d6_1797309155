"""Offline indexing: python index_script.py  (close the Streamlit app first - Qdrant local mode allows one process)."""
import config
from data_loader import load_scenes
from engine import build_index, get_client, get_embed_model


def main():
    scenes = load_scenes(config.SCRIPT_PATH)
    print(f"Loaded {len(scenes)} scenes from {config.SCRIPT_PATH}")
    client = get_client()
    build_index(client, get_embed_model(), scenes, rebuild=True)
    print(f"Indexed {client.count(config.COLLECTION_NAME).count} vectors into Qdrant at {config.QDRANT_PATH}")
    client.close()


if __name__ == "__main__":
    main()
