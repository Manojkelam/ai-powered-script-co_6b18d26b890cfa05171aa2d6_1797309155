import pytest

from report import ReportParseError, build_prompt, extract_json, parse_report

GOOD = '{"summary":"s","contradictions":[{"type":"object continuity","severity":"high","explanation":"e","related_scenes":["E1S1",{"episode":2,"scene":1}],"suggested_fix":"f"}]}'


def test_extract_plain_json():
    assert extract_json(GOOD)["summary"] == "s"


def test_extract_fenced_json_with_prose():
    assert extract_json("Here you go:\n```json\n" + GOOD + "\n```\nDone")["summary"] == "s"


@pytest.mark.parametrize("bad", ["", "no json here", "{broken json}"])
def test_extract_bad_raises(bad):
    with pytest.raises(ReportParseError):
        extract_json(bad)


def test_normalization():
    rep = parse_report(GOOD)
    c = rep["contradictions"][0]
    assert c["type"] == "Object Continuity"
    assert c["severity"] == "High"
    assert c["related_scenes"] == ["E1S1", "E2S1"]


def test_defaults_and_sorting():
    raw = '{"contradictions":[{"severity":"low"},{"severity":"weird","type":"timeline"},{"severity":"High"}]}'
    sev = [c["severity"] for c in parse_report(raw)["contradictions"]]
    assert sev == ["High", "Medium", "Low"]


def test_empty_contradictions_ok():
    assert parse_report('{"summary":"fine","contradictions":[]}')["contradictions"] == []


def test_contradictions_must_be_list():
    with pytest.raises(ReportParseError):
        parse_report('{"contradictions":"nope"}')


def test_prompt_contains_scene_and_query():
    scene = {"scene_id": "E1S1", "episode": 1, "scene": 1, "timeline_day": 1,
             "location": "X", "characters": ["A"], "text": "hello"}
    p = build_prompt("my question", [scene])
    assert "[E1S1]" in p and "my question" in p and "ONLY valid JSON" in p
