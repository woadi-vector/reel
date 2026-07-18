"""Score-only test. Isolates the MusicGen step. Pennies."""

from reel.breakdown import breakdown_scene
from reel.pipeline import _b2_client, generate_score

SCENE = "INT. CARGO HOLD - NIGHT\n\nCallahan waits in the dark, listening."


def main():
    print("Breaking scene...")
    bd = breakdown_scene(SCENE, scene_index=14)
    print(f"dominant mood from {len(bd.shots)} shots\n")

    print("Generating score (MusicGen)...")
    try:
        url = generate_score(bd, _b2_client())
        print(f"\nSCORE OK\n  {url}")
    except Exception as e:
        import traceback
        print("\nSCORE FAILED — full error:")
        traceback.print_exc()


if __name__ == "__main__":
    main()