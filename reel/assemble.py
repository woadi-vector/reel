"""
Assemble a finished scene: stitch the per-shot clips together in order and lay
the score underneath, producing one continuous scene.mp4.

Pulls clips + score from B2 (they're private, so we use the boto3 client with
credentials — not public URLs), concatenates with ffmpeg, muxes the score, and
uploads the finished cut back to B2 under reel/<project>/<draft>/scenes/.

Requires ffmpeg on PATH.

Usage (via the example runner):  python runreel.py examples.assemble_scene
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from . import config
from .pipeline import _b2_client, _b2_region


def _download(b2, key: str, dest: Path):
    """Download one B2 object to a local path."""
    b2.download_file(config.BUCKET, key, str(dest))


def _list_keys(b2, prefix: str) -> list[str]:
    resp = b2.list_objects_v2(Bucket=config.BUCKET, Prefix=prefix)
    return sorted(o["Key"] for o in resp.get("Contents", []))


def assemble_scene(scene_id: str, project: str | None = None, draft: str | None = None) -> str:
    """Stitch clips + score for one scene into scene.mp4, upload to B2, return URL.

    Looks for clips at reel/<project>/<draft>/sh*/clip.mp4 and a score at
    reel/<project>/<draft>/<scene_id>-score.wav.
    """
    project = project or config.PROJECT
    draft = draft or config.DRAFT
    b2 = _b2_client()
    base = f"reel/{project}/{draft}"

    # find clips (one per shot folder), in shot order
    all_keys = _list_keys(b2, base + "/")
    clip_keys = sorted(k for k in all_keys if k.endswith("/clip.mp4"))
    if not clip_keys:
        raise RuntimeError(f"no clips found under {base}/sh*/clip.mp4")

    score_keys = [k for k in all_keys if k.endswith("-score.wav") and scene_id in k]
    score_key = score_keys[0] if score_keys else None

    print(f"found {len(clip_keys)} clips" + (f" + score" if score_key else " (no score)"))

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        # download clips
        local_clips = []
        for i, key in enumerate(clip_keys, 1):
            dest = tmp / f"clip_{i:02d}.mp4"
            _download(b2, key, dest)
            local_clips.append(dest)
            print(f"  downloaded {key}")

        # concat list file for ffmpeg
        concat_txt = tmp / "concat.txt"
        concat_txt.write_text("".join(f"file '{c.as_posix()}'\n" for c in local_clips))

        # 1) concatenate clips (re-encode for safety — clips may differ slightly)
        joined = tmp / "joined.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_txt),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            str(joined),
        ], check=True)

        out = tmp / "scene.mp4"
        if score_key:
            score_local = tmp / "score.wav"
            _download(b2, score_key, score_local)
            print(f"  downloaded {score_key}")
            # 2) mux score under the joined video; -shortest ends at whichever is shorter
            subprocess.run([
                "ffmpeg", "-y",
                "-i", str(joined),
                "-i", str(score_local),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-map", "0:v:0", "-map", "1:a:0",
                "-shortest",
                str(out),
            ], check=True)
        else:
            out = joined  # no score; the joined video is the result

        # 3) upload finished cut to B2
        out_key = f"{base}/scenes/{scene_id}.mp4"
        region = _b2_region()
        b2.upload_file(str(out), config.BUCKET, out_key,
                       ExtraArgs={"ContentType": "video/mp4"})
        url = f"https://s3.{region}.backblazeb2.com/{config.BUCKET}/{out_key}"

        # also save a local copy so you can watch it immediately
        local_out = Path.cwd() / f"{scene_id}.mp4"
        try:
            import shutil
            shutil.copy(out, local_out)
        except Exception:  # noqa: BLE001
            local_out = None

    print(f"\nASSEMBLED: {out_key}")
    print(f"  B2 url : {url}")
    if local_out:
        print(f"  local  : {local_out}  (open this to watch)")
    return url
