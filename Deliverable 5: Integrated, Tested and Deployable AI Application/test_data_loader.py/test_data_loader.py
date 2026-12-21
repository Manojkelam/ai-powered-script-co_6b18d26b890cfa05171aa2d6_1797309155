import json

import pytest

import config
from data_loader import character_index, load_scenes


def test_sample_script_loads():
    scenes = load_scenes(config.SCRIPT_PATH)
    assert len(scenes) >= 10
    assert scenes[0]["scene_id"] == "E1S1"


def test_character_index():
    idx = character_index(load_scenes(config.SCRIPT_PATH))
    assert "Arjun" in idx and len(idx["Arjun"]) > 3


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        load_scenes("nope.json")


def test_invalid_json(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{oops")
    with pytest.raises(ValueError):
        load_scenes(p)


def test_missing_field(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"scenes": [{"episode": 1}]}))
    with pytest.raises(ValueError):
        load_scenes(p)
