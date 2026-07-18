"""Shot breakdown on Replicate/Llama with defensive JSON extraction."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field

from . import config


@dataclass
class Shot:
    id: str
    size: str
    description: str
    mood: str
    tod: str = "night"
    motion: str = ""
    animatic: bool = True


@dataclass
class SceneBreakdown:
    scene_id: str
    heading: str
    source_hash: str
    shots: list[Shot] = field(default_factory=list)


SYSTEM = (
    "You are a film previs supervisor. Break a screenplay scene into shots the "
    "way a DP would: establish the space, then cover the beats. Descriptions are "
    "purely visual - what the lens sees, never plot or interiority."
)

INSTRUCTION = """Break the scene below into 4-10 shots.

Return ONLY a JSON array. No prose, no markdown fences, nothing before or after.
Each element must be exactly:
{"size":"WIDE|MEDIUM|CLOSE|INSERT|OTS|POV","description":"visual content of the frame","mood":"one word","tod":"day|night|dusk|dawn","motion":"camera move","animatic":true}

SCENE:
"""


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def _scene_heading(scene_text: str) -> str:
    for line in scene_text.splitlines():
        s = line.strip()
        if s[:4] in ("INT.", "EXT.") or s[:5] in ("INT./", "I/E."):
            return s
    stripped = scene_text.strip().splitlines()
    return stripped[0][:80] if stripped else "UNTITLED SCENE"


def _extract_json_array(raw: str) -> list:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?", "", raw).strip()
    raw = re.sub(r"```$", "", raw).strip()
    m = re.search(r"\[.*\]", raw, re.DOTALL)
    if not m:
        raise ValueError(f"no JSON array found in: {raw[:200]!r}")
    return json.loads(m.group(0))


def _run_llama(scene_text: str, strict: bool = False) -> str:
    import replicate

    nudge = "\n\nReturn ONLY the JSON array. Your last reply had extra text." if strict else ""
    output = replicate.run(
        config.CHAT_MODEL,
        input={
            "prompt": INSTRUCTION + scene_text + nudge,
            "system_prompt": SYSTEM,
            "max_tokens": 1500,
            "temperature": 0.6,
        },
    )
    if isinstance(output, (list, tuple)):
        return "".join(str(x) for x in output)
    return str(output)


def breakdown_scene(scene_text: str, scene_index: int = 1) -> SceneBreakdown:
    heading = _scene_heading(scene_text)
    source_hash = "sha256:" + hashlib.sha256(scene_text.encode()).hexdigest()
    scene_id = f"sc{scene_index:03d}_{_slug(heading)}"

    raw = _run_llama(scene_text)
    try:
        rows = _extract_json_array(raw)
    except (ValueError, json.JSONDecodeError):
        raw = _run_llama(scene_text, strict=True)
        rows = _extract_json_array(raw)

    shots = [
        Shot(
            id=f"sh{i + 1:02d}",
            size=r.get("size", "MEDIUM"),
            description=r.get("description", ""),
            mood=r.get("mood", "neutral"),
            tod=r.get("tod", "night"),
            motion=r.get("motion", "locked static"),
            animatic=bool(r.get("animatic", True)),
        )
        for i, r in enumerate(rows)
    ]
    return SceneBreakdown(scene_id, heading, source_hash, shots)


def build_still_prompt(shot: Shot) -> str:
    return f"{config.STYLE_ANCHOR}. {shot.size} shot, {shot.tod}. {shot.description}"


def build_motion_prompt(shot: Shot) -> str:
    return shot.motion or "subtle handheld drift"


def build_score_prompt(mood: str) -> str:
    return (
        f"Tense cinematic underscore, {mood} register. Sparse low strings, sub-bass drone, "
        f"no melody, no drums. Horror film bed that builds slowly."
    )