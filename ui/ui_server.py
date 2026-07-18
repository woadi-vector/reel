"""
Reel — Gallery UI server.

Reads the finished scene from B2 and serves a viewing surface: shot board
(stills), the assembled scene (video + score), provenance.

B2 assets are PRIVATE, so this server proxies them — fetches with credentials,
streams to the browser. Nothing is publicly exposed.

Deliberately does NOT import the generation pipeline: the gallery only READS,
so it needs boto3 and nothing else. Keeps the deploy light and robust.

Run locally:  python runreel.py ui.serve
Deployed:     uvicorn ui.server:app --host 0.0.0.0 --port $PORT
"""

from __future__ import annotations

import os
from pathlib import Path

import boto3
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response, JSONResponse

app = FastAPI(title="Reel")
_UI = Path(__file__).parent / "index.html"


# --- config straight from env (no pipeline import) ---------------------------

def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


BUCKET = _env("B2_BUCKET", "jw-reel-previs")
REGION = _env("B2_REGION", "us-east-005")
PROJECT = _env("REEL_PROJECT", "carrier")
DRAFT = _env("REEL_DRAFT", "v26")


def _b2():
    return boto3.client(
        "s3",
        endpoint_url=f"https://s3.{REGION}.backblazeb2.com",
        aws_access_key_id=_env("B2_KEY_ID"),
        aws_secret_access_key=_env("B2_APP_KEY"),
        region_name=REGION,
    )


def _list(prefix: str):
    resp = _b2().list_objects_v2(Bucket=BUCKET, Prefix=prefix)
    return sorted(o["Key"] for o in resp.get("Contents", []))


# --- routes ------------------------------------------------------------------

@app.get("/")
def home() -> FileResponse:
    return FileResponse(_UI)


@app.get("/healthz")
def healthz():
    return {"ok": True, "bucket": BUCKET, "region": REGION}


@app.get("/api/scene/{scene_id}")
def scene(scene_id: str):
    base = f"reel/{PROJECT}/{DRAFT}"
    try:
        keys = _list(base + "/")
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, f"could not read bucket: {e}")

    shots = []
    for k in keys:
        if k.endswith("/still.webp"):
            shots.append({
                "shot_id": k.split("/")[-2],
                "still": f"/api/asset?key={k}",
            })
    shots.sort(key=lambda s: s["shot_id"])

    scene_key = f"{base}/scenes/{scene_id}.mp4"
    scene_video = f"/api/asset?key={scene_key}" if scene_key in keys else None

    return JSONResponse({
        "project": PROJECT,
        "draft": DRAFT,
        "scene_id": scene_id,
        "shots": shots,
        "scene_video": scene_video,
        "shot_count": len(shots),
    })


@app.get("/api/asset")
def asset(key: str):
    if not key.startswith("reel/"):
        raise HTTPException(400, "bad key")
    try:
        obj = _b2().get_object(Bucket=BUCKET, Key=key)
        data = obj["Body"].read()
        ctype = obj.get("ContentType", "application/octet-stream")
    except Exception as e:  # noqa: BLE001
        raise HTTPException(404, f"not found: {e}")
    return Response(content=data, media_type=ctype)
