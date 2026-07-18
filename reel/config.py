"""
Central configuration for the Reel previs pipeline.
Single-provider (Replicate) + Backblaze B2 storage.

Model IDs are verified Replicate slugs. MusicGen needs a pinned version hash
(bare meta/musicgen 404s on the run endpoint).
"""

from __future__ import annotations

import os


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


# --- Storage -----------------------------------------------------------------
BUCKET = _env("B2_BUCKET", "jw-reel-previs")

# --- Models (verified Replicate slugs) ---------------------------------------
CHAT_MODEL = _env("REEL_CHAT_MODEL", "meta/meta-llama-3-8b-instruct")
IMAGE_MODEL = _env("REEL_IMAGE_MODEL", "black-forest-labs/flux-dev")
VIDEO_MODEL = _env("REEL_VIDEO_MODEL", "kwaivgi/kling-v2.1")
# MusicGen pinned to a published version hash — bare name 404s.
AUDIO_MODEL = _env(
    "REEL_AUDIO_MODEL",
    "meta/musicgen:671ac645ce5e552cc63a54a2bbff63fcf798043055d2dac5fc9e36a837eedcfb",
)

# --- Project / dogfood asset -------------------------------------------------
PROJECT = _env("REEL_PROJECT", "carrier")
DRAFT = _env("REEL_DRAFT", "v26")

# --- Style anchor ------------------------------------------------------------
STYLE_ANCHOR = (
    "cinematic horror film still, anamorphic widescreen, desaturated cold palette, "
    "deep shadow with hard practical light sources, 35mm film grain, naturalistic skin, "
    "shot on Arri Alexa, shallow depth of field"
)
NEGATIVE = "cartoon, illustration, cgi sheen, oversaturated, text, logo, watermark, deformed hands"

# --- Local analytics ---------------------------------------------------------
PARQUET_DIR = _env("REEL_PARQUET_DIR", "data/")
