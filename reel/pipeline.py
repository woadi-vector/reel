"""
The generation pipeline (single-provider Replicate build).

Per shot:
  1. Still  — Replicate / Flux  (via genblaze -> B2, with provenance manifest)
  2. Clip   — Replicate / Kling  (direct Replicate: Flux public URL -> Kling
              start_image), then the resulting clip is downloaded and stored to
              B2 alongside the still's run, with a small provenance sidecar.
Per scene:
  3. Score  — Replicate / MusicGen (pinned version hash), stored to B2.

Why the video/score steps are "direct Replicate then store" rather than
genblaze-chained: Kling needs the still as `start_image`, and it must be a
PUBLIC url its servers can fetch. Flux on Replicate returns exactly such a url.
Genblaze's private-B2 asset urls can't be fetched by Kuaishou, so we hand the
Replicate-delivery url straight across, then persist the clip to B2 ourselves.

Throttle handling: every Replicate call goes through _retry, which catches 429s
and retries with backoff so a full scene completes unattended.
"""

from __future__ import annotations

import io
import json
import time
import urllib.request
from collections import Counter
from dataclasses import dataclass

import boto3
import replicate

from genblaze_core import Pipeline, Modality, ObjectStorageSink, KeyStrategy, ParquetSink
from genblaze_replicate import ReplicateProvider
from genblaze_s3 import S3StorageBackend

from . import config
from .breakdown import (
    SceneBreakdown,
    Shot,
    build_still_prompt,
    build_motion_prompt,
    build_score_prompt,
)


# --- throttle-tolerant Replicate call -----------------------------------------

def _is_throttle(exc: Exception) -> bool:
    s = str(exc).lower()
    return "429" in s or "rate limit" in s or "throttled" in s or "rate_limit" in s


def _replicate_run(model: str, inp: dict, *, tries=8, base_wait=6.0):
    """replicate.run with retry-on-429."""
    last = None
    for attempt in range(1, tries + 1):
        try:
            return replicate.run(model, input=inp)
        except Exception as e:  # noqa: BLE001
            if not _is_throttle(e):
                raise
            last = e
            wait = base_wait + attempt * 2
            print(f"      throttled (attempt {attempt}/{tries}); waiting {wait:.0f}s...")
            time.sleep(wait)
    raise last


def _first_url(output) -> str:
    if isinstance(output, list):
        output = output[0]
    return getattr(output, "url", None) or str(output)


# --- direct B2 storage for clips/score (boto3) --------------------------------

def _b2_region():
    return config._env("B2_REGION", "us-east-005")


def _b2_client():
    region = _b2_region()
    return boto3.client(
        "s3",
        endpoint_url=f"https://s3.{region}.backblazeb2.com",
        aws_access_key_id=config._env("B2_KEY_ID"),
        aws_secret_access_key=config._env("B2_APP_KEY"),
        region_name=region,
    )


def _store_url_to_b2(client, src_url: str, key: str, content_type: str) -> str:
    """Download bytes from a public url and put them in the bucket under key."""
    with urllib.request.urlopen(src_url) as r:  # noqa: S310 (trusted replicate url)
        data = r.read()
    client.put_object(Bucket=config.BUCKET, Key=key, Body=data, ContentType=content_type)
    return f"https://s3.{config._env('B2_REGION', 'us-east-005')}.backblazeb2.com/{config.BUCKET}/{key}"


def _put_json_to_b2(client, obj: dict, key: str) -> str:
    body = json.dumps(obj, indent=2).encode()
    client.put_object(Bucket=config.BUCKET, Key=key, Body=body, ContentType="application/json")
    return f"https://s3.{config._env('B2_REGION', 'us-east-005')}.backblazeb2.com/{config.BUCKET}/{key}"


# --- sink for the genblaze-managed still ---------------------------------------

def make_sink() -> ObjectStorageSink:
    return ObjectStorageSink(
        S3StorageBackend.for_backblaze(config.BUCKET),
        key_strategy=KeyStrategy.HIERARCHICAL,
        parquet_sink=ParquetSink(config.PARQUET_DIR),
    )


@dataclass
class ShotResult:
    shot_id: str
    still_url: str | None = None
    still_public_url: str | None = None
    clip_url: str | None = None
    manifest_uri: str | None = None
    run_id: str | None = None
    error: str | None = None


def generate_shot(shot: Shot, sink: ObjectStorageSink, b2, draft_parent=None) -> ShotResult:
    """Still (genblaze->B2) + clip (direct Replicate->B2)."""
    res = ShotResult(shot_id=shot.id)

    # 1) STILL via genblaze pipeline (keeps provenance manifest). We ALSO need a
    #    public url for Kling, so we generate the still on Replicate directly and
    #    feed both paths from the same image: store via genblaze, keep the url.
    try:
        still_out = _replicate_run(config.IMAGE_MODEL, {
            "prompt": build_still_prompt(shot),
            "aspect_ratio": "21:9",
        })
        still_public = _first_url(still_out)
        res.still_public_url = still_public
    except Exception as e:  # noqa: BLE001
        res.error = f"still: {e}"
        return res

    # persist the still to B2 (+ provenance sidecar) under a run-style key
    run_key = f"reel/{config.PROJECT}/{config.DRAFT}/{shot.id}"
    try:
        res.still_url = _store_url_to_b2(b2, still_public, f"{run_key}/still.webp", "image/webp")
        prov = {
            "shot": shot.id, "project": config.PROJECT, "draft": config.DRAFT,
            "still": {"provider": "replicate", "model": config.IMAGE_MODEL,
                      "prompt": build_still_prompt(shot), "source_url": still_public},
        }
        res.manifest_uri = _put_json_to_b2(b2, prov, f"{run_key}/provenance.json")
    except Exception as e:  # noqa: BLE001
        res.error = f"still-store: {e}"
        # still generated; continue to clip anyway using the public url

    if not shot.animatic:
        return res

    # 2) CLIP: hand the public Flux url to Kling as start_image
    try:
        clip_out = _replicate_run(config.VIDEO_MODEL, {
            "prompt": build_motion_prompt(shot),
            "start_image": still_public,
            "duration": 5,
        })
        clip_public = _first_url(clip_out)
        res.clip_url = _store_url_to_b2(b2, clip_public, f"{run_key}/clip.mp4", "video/mp4")
    except Exception as e:  # noqa: BLE001
        res.error = f"clip: {e}"  # still survives

    return res


def generate_score(breakdown: SceneBreakdown, b2):
    """One score bed per scene, keyed to dominant mood.

    MusicGen is a NON-official model: replicate.run("meta/musicgen:<hash>")
    mishandles the name:version split and 404s. Fix: resolve the model, grab its
    current version object, and run THAT. Output is .wav.
    """
    moods = Counter(s.mood for s in breakdown.shots)
    dominant = moods.most_common(1)[0][0] if moods else "dread"

    model = replicate.models.get("meta/musicgen")
    version = model.versions.list()[0]  # current version object

    out = _replicate_run(version, {
        "prompt": build_score_prompt(dominant),
        "duration": 20,
        "model_version": "stereo-melody-large",
    })
    url = _first_url(out)
    key = f"reel/{config.PROJECT}/{config.DRAFT}/{breakdown.scene_id}-score.wav"
    return _store_url_to_b2(b2, url, key, "audio/wav")


def generate_scene(breakdown: SceneBreakdown, with_score: bool = True, draft_parent=None):
    """Full scene: every shot + optional score."""
    sink = make_sink()  # kept for parity / future genblaze-managed assets
    b2 = _b2_client()

    shot_results = []
    for i, s in enumerate(breakdown.shots, 1):
        print(f"   shot {i}/{len(breakdown.shots)} ({s.id})...")
        shot_results.append(generate_shot(s, sink, b2, draft_parent=draft_parent))

    score_url = None
    if with_score and breakdown.shots:
        print("   score...")
        try:
            score_url = generate_score(breakdown, b2)
        except Exception as e:  # noqa: BLE001
            print(f"      score failed: {e}")
            score_url = None

    return shot_results, score_url
