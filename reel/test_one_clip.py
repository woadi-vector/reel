"""
Probe: ONE still -> ONE clip, driven directly through the Replicate client.

Answers the whole video question cheaply (~$0.25). Flux returns a PUBLIC
replicate.delivery URL for the still; we hand THAT straight to Kling as
`start_image` (Replicate-to-Replicate, both public, no private-B2 fetch problem).

Run:  python runreel.py examples.test_one_clip
"""

import replicate

from reel import config
from reel.breakdown import breakdown_scene, build_still_prompt, build_motion_prompt

SCENE = """INT. CARGO HOLD - NIGHT

The hold breathes in the dark. CALLAHAN moves between the containers,
flashlight cutting narrow. Something shifts behind the steel.
"""


def _first_url(output):
    """Replicate outputs vary: FileOutput, list, or str. Get a URL string."""
    if isinstance(output, list):
        output = output[0]
    # replicate FileOutput has .url; else it's already a str
    return getattr(output, "url", None) or str(output)


def main():
    print("1) Breaking scene (Llama)...")
    bd = breakdown_scene(SCENE, scene_index=14)
    shot = bd.shots[0]
    print(f"   shot {shot.id}: {shot.description}\n")

    print("2) Flux still (direct Replicate)...")
    still_out = replicate.run(
        config.IMAGE_MODEL,
        input={
            "prompt": build_still_prompt(shot),
            "aspect_ratio": "21:9",
        },
    )
    still_url = _first_url(still_out)
    print(f"   still URL (public): {still_url}\n")

    print("3) Kling clip from that still (start_image = the Flux URL)...")
    clip_out = replicate.run(
        config.VIDEO_MODEL,
        input={
            "prompt": build_motion_prompt(shot),
            "start_image": still_url,
            "duration": 5,
        },
    )
    clip_url = _first_url(clip_out)

    print("\n   CLIP OK")
    print(f"   still : {still_url}")
    print(f"   clip  : {clip_url}")
    print("\nOpen the clip URL in a browser to watch it.")


if __name__ == "__main__":
    main()
