"""
Run one CARRIER scene end-to-end: breakdown -> per-shot still+clip -> score,
all stored to B2.

Run:  python runreel.py examples.run_scene
"""

from reel.breakdown import breakdown_scene
from reel.pipeline import generate_scene

SCENE = """INT. CARGO HOLD - NIGHT

The hold breathes in the dark. CALLAHAN moves between the containers,
flashlight cutting narrow. Something shifts behind the steel.

She stops. Listens. The beam finds a smear on the floor that wasn't
there an hour ago. It leads toward the bulkhead door, hanging open.
"""


def main():
    bd = breakdown_scene(SCENE, scene_index=14)
    print(f"\n{bd.heading}  [{bd.scene_id}]")
    print(f"{len(bd.shots)} shots\n")

    print("Generating (still + clip per shot, then score)...\n")
    shot_results, score_url = generate_scene(bd, with_score=True)

    print("\n--- RESULTS ---")
    for r in shot_results:
        if r.error:
            print(f"  {r.shot_id}  PARTIAL/ERROR: {r.error}")
            if r.still_url:
                print(f"        still: {r.still_url}")
        else:
            print(f"  {r.shot_id}  OK")
            print(f"        still: {r.still_url}")
            if r.clip_url:
                print(f"        clip : {r.clip_url}")
    if score_url:
        print(f"\n  score: {score_url}")
    print("\nAll assets are in bucket 'jw-reel-previs' under reel/carrier/v26/")


if __name__ == "__main__":
    main()
