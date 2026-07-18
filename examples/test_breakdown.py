"""
Cheapest possible first test. ONE chat call. No image, no video, no B2.

Validates: GMI_API_KEY works, the chat model ID is right, and structured output
via response_format returns a schema-valid shot list.

Run:
    python -m examples.test_breakdown

If this passes, the expensive parts are worth trying.
"""

from reel.breakdown import breakdown_scene, build_still_prompt

SCENE = """INT. CARGO HOLD - NIGHT

The hold breathes in the dark. CALLAHAN moves between the containers,
flashlight cutting narrow. Something shifts behind the steel.

She stops. Listens. The beam finds a smear on the floor that wasn't
there an hour ago. It leads toward the bulkhead door, hanging open.
"""


def main():
    print("Calling GMICloud chat for shot breakdown...\n")
    bd = breakdown_scene(SCENE, scene_index=14)

    print(f"heading : {bd.heading}")
    print(f"scene_id: {bd.scene_id}")
    print(f"hash    : {bd.source_hash[:26]}...")
    print(f"shots   : {len(bd.shots)}\n")

    for s in bd.shots:
        print(f"  {s.id}  {s.size:6s} {s.tod:5s} {s.mood:10s} | {s.motion}")
        print(f"        {s.description}")
    print()

    if bd.shots:
        print("Sample still prompt that would go to Flux:")
        print(f"  {build_still_prompt(bd.shots[0])}\n")

    print("BREAKDOWN OK — structured output validated.")


if __name__ == "__main__":
    main()
