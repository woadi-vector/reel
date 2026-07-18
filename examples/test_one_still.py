"""Second test: ONE Flux still, written to B2. A few cents."""

from reel.breakdown import breakdown_scene
from reel.pipeline import generate_still, make_sink

SCENE = """INT. CARGO HOLD - NIGHT

The hold breathes in the dark. CALLAHAN moves between the containers,
flashlight cutting narrow. Something shifts behind the steel.
"""


def main():
    print("1) Breaking scene into shots (Llama)...")
    bd = breakdown_scene(SCENE, scene_index=14)
    shot = bd.shots[0]
    print(f"   using {shot.id}: {shot.description}\n")

    print("2) Building B2 sink...")
    sink = make_sink()
    print("   sink ready\n")

    print("3) Generating ONE Flux still and writing to B2 (a few cents)...")
    run = generate_still(shot, sink)
    asset = run.run.steps[0].assets[0]

    print("\n   STILL OK")
    print(f"   url      : {asset.url}")
    print(f"   sha256   : {asset.sha256}")
    print(f"   manifest : {run.manifest.manifest_uri}")
    print(f"   run_id   : {run.run.run_id}")
    print("\nCheck your B2 bucket 'jw-reel-previs' — the image should be there.")


if __name__ == "__main__":
    main()