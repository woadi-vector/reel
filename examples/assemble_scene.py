"""
Stitch the CARRIER scene's clips + score into one scene.mp4.
Uses the clips already in B2 — no regeneration, no new spend (just B2 egress).

Run:  python runreel.py examples.assemble_scene
"""

from reel.assemble import assemble_scene

SCENE_ID = "sc014_int-cargo-hold-night"


def main():
    print(f"Assembling {SCENE_ID}...\n")
    url = assemble_scene(SCENE_ID)
    print("\nDone. Open the local .mp4 to watch the full scene with score.")


if __name__ == "__main__":
    main()
