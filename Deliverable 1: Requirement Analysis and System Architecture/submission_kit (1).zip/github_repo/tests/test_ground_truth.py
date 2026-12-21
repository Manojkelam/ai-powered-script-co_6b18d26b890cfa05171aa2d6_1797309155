import json

import config
from data_loader import load_scenes
from report import ALLOWED_TYPES, SEVERITIES

GT_PATH = config.BASE_DIR / "data" / "ground_truth.json"


def _gt():
    return json.loads(GT_PATH.read_text(encoding="utf-8"))["contradictions"]


def test_ground_truth_has_seven_entries():
    assert len(_gt()) == 7


def test_ground_truth_scenes_exist_in_script():
    ids = {s["scene_id"] for s in load_scenes(config.SCRIPT_PATH)}
    for item in _gt():
        assert set(item["scenes"]) <= ids, item["id"]


def test_ground_truth_values_are_valid():
    for item in _gt():
        assert item["type"] in ALLOWED_TYPES
        assert item["severity"] in SEVERITIES
        assert item["query"].strip() and item["description"].strip()
