"""Prompt building, JSON extraction and validation of the contradiction report."""
import json
import re

ALLOWED_TYPES = [
    "Character Contradiction",
    "Object Continuity",
    "Timeline Conflict",
    "Dialogue Conflict",
    "Storyline Inconsistency",
]
SEVERITIES = ["High", "Medium", "Low"]


class ReportParseError(ValueError):
    """Raised when the LLM output cannot be turned into a valid report."""


def build_prompt(query: str, scenes: list) -> str:
    blocks = []
    for sc in scenes:
        blocks.append(
            f"[{sc['scene_id']}] Episode {sc['episode']}, Scene {sc['scene']} | "
            f"Timeline Day {sc['timeline_day']} | Location: {sc['location']} | "
            f"Characters: {', '.join(sc['characters'])}\n{sc['text']}"
        )
    context = "\n\n".join(blocks)
    return f"""You are a professional script continuity supervisor for TV series.
Use ONLY the scenes below. Do not invent facts that are not in the scenes.

SCENES:
{context}

USER QUERY: {query}

Find narrative contradictions relevant to the query: character knowledge/trait contradictions,
object continuity errors, timeline conflicts, dialogue conflicts, and storyline inconsistencies.
If the scenes show no contradiction, return an empty "contradictions" list.

Respond with ONLY valid JSON (no markdown, no commentary) in exactly this format:
{{
  "summary": "one or two sentence overview",
  "contradictions": [
    {{
      "type": "one of: {', '.join(ALLOWED_TYPES)}",
      "severity": "High | Medium | Low",
      "explanation": "what exactly conflicts and why",
      "related_scenes": ["E1S2", "E2S3"],
      "suggested_fix": "a concrete narrative correction"
    }}
  ]
}}"""


def extract_json(text: str) -> dict:
    """Pull a JSON object out of raw LLM text (handles ```json fences and extra prose)."""
    if not text or not text.strip():
        raise ReportParseError("The model returned an empty response.")
    cleaned = re.sub(r"```(?:json)?", "", text).strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ReportParseError("No JSON object found in the model response.")
    try:
        data = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ReportParseError(f"Invalid JSON from model: {exc}") from exc
    if not isinstance(data, dict):
        raise ReportParseError("Model JSON must be an object.")
    return data


def _normalize_type(value) -> str:
    v = str(value or "").lower()
    for t in ALLOWED_TYPES:
        if t.lower() == v:
            return t
    keywords = {
        "character": "Character Contradiction",
        "object": "Object Continuity",
        "continuity": "Object Continuity",
        "timeline": "Timeline Conflict",
        "dialogue": "Dialogue Conflict",
    }
    for key, label in keywords.items():
        if key in v:
            return label
    return "Storyline Inconsistency"


def _normalize_severity(value) -> str:
    v = str(value or "").strip().lower()
    for s in SEVERITIES:
        if s.lower() == v:
            return s
    return "Medium"


def _normalize_scenes(value) -> list:
    if not isinstance(value, list):
        value = [value] if value else []
    out = []
    for item in value:
        if isinstance(item, dict) and "episode" in item and "scene" in item:
            out.append(f"E{item['episode']}S{item['scene']}")
        elif item:
            out.append(str(item))
    return out


def normalize_report(data: dict) -> dict:
    """Validate the structure and fill safe defaults so the UI never breaks."""
    items = data.get("contradictions", [])
    if not isinstance(items, list):
        raise ReportParseError("'contradictions' must be a list.")
    contradictions = []
    for it in items:
        if not isinstance(it, dict):
            continue
        contradictions.append(
            {
                "type": _normalize_type(it.get("type")),
                "severity": _normalize_severity(it.get("severity")),
                "explanation": str(it.get("explanation", "")).strip() or "No explanation provided.",
                "related_scenes": _normalize_scenes(it.get("related_scenes")),
                "suggested_fix": str(it.get("suggested_fix", "")).strip() or "No fix suggested.",
            }
        )
    order = {s: i for i, s in enumerate(SEVERITIES)}
    contradictions.sort(key=lambda c: order[c["severity"]])
    return {"summary": str(data.get("summary", "")).strip(), "contradictions": contradictions}


def parse_report(text: str) -> dict:
    return normalize_report(extract_json(text))
