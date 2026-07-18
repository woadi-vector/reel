"""
Reel — Gallery UI server. Reads the finished scene from B2 and serves a viewing
surface: shot board (stills), the assembled scene (video+score), provenance.

B2 assets are PRIVATE, so this server proxies them (fetches with credentials,
streams to the browser).

Run:  python runreel.py ui.serve
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response, JSONResponse

from reel import config
from reel.pipeline import _b2_client

app = FastAPI(title="Reel")
_UI = Path(__file__).parent / "index.html"


def _list(prefix: str):
    resp = _b2_client().list_objects_v2(Bucket=config.BUCKET, Prefix=prefix)
    return sorted(o["Key"] for o in resp.get("Contents", []))


def _get_bytes(key: str):
    obj = _b2_client().get_object(Bucket=config.BUCKET, Key=key)
    return obj["Body"].read(), obj.get("ContentType", "application/octet-stream")


@app.get("/")
def home() -> FileResponse:
    return FileResponse(_UI)


@app.get("/api/scene/{scene_id}")
def scene(scene_id: str):
    base = f"reel/{config.PROJECT}/{config.DRAFT}"
    keys = _list(base + "/")

    shots = []
    for k in keys:
        if k.endswith("/still.webp"):
            shot_id = k.split("/")[-2]
            shots.append({
                "shot_id": shot_id,
                "still": f"/api/asset?key={k}",
                "provenance_key": f"{k.rsplit('/', 1)[0]}/provenance.json",
            })
    shots.sort(key=lambda s: s["shot_id"])

    scene_video = None
    scene_key = f"{base}/scenes/{scene_id}.mp4"
    if scene_key in keys:
        scene_video = f"/api/asset?key={scene_key}"

    return JSONResponse({
        "project": config.PROJECT,
        "draft": config.DRAFT,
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
        data, ctype = _get_bytes(key)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(404, f"not found: {e}")
    return Response(content=data, media_type=ctype)
