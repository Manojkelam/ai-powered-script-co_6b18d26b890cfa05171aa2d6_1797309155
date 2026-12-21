"""Load and validate the script dataset (JSON) into scene dictionaries."""
import json
from collections import defaultdict
from pathlib import Path

REQUIRED_FIELDS = ["episode", "scene", "timeline_day", "location", "characters", "text"]


def scene_id(scene: dict) -> str:
    return f"E{scene['episode']}S{scene['scene']}"


def load_scenes(path) -> list:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Script file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Script file is not valid JSON: {exc}") from exc

    scenes = data["scenes"] if isinstance(data, dict) else data
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("Script file must contain a non-empty list of scenes.")

    cleaned = []
    for i, sc in enumerate(scenes, start=1):
        missing = [f for f in REQUIRED_FIELDS if f not in sc]
        if missing:
            raise ValueError(f"Scene #{i} is missing fields: {missing}")
        if not isinstance(sc["characters"], list):
            raise ValueError(f"Scene #{i}: 'characters' must be a list.")
        item = dict(sc)
        item["scene_id"] = scene_id(sc)
        cleaned.append(item)
    return cleaned


def character_index(scenes: list) -> dict:
    """Map character name -> list of scene ids where they appear."""
    result = defaultdict(list)
    for sc in scenes:
        for name in sc["characters"]:
            result[name].append(sc["scene_id"] if "scene_id" in sc else scene_id(sc))
    return dict(sorted(result.items()))
