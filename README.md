# Reel

**Screenplay to screen, before you roll a camera.**

Reel turns a screenplay scene into a fully previsualized cut — shot breakdown,
stills, motion, and score — assembled into one watchable scene and stored
durably on Backblaze B2 with full provenance.

Built for the **Backblaze Generative Media Hackathon** using
[Genblaze](https://github.com/backblaze-labs/genblaze) + Backblaze B2.

---

## The problem

A scene lives as words until someone spends real money — a location, a crew, a
shoot day — to find out if it works visually. Previsualization solves that, but
it's slow and expensive, so writers almost never get it.

Reel shifts that discovery **left**: to the writer's desk, before anyone's hired.
Iterate on a scene until it feels right, then hand the director something that's
already been visually pressure-tested.

## What it does

```
screenplay scene
      ↓
  shot breakdown      (LLM → structured shot list: size, mood, TOD, camera move)
      ↓
  stills              (one per shot, consistent "look bible" style anchor)
      ↓
  motion clips        (each still animated — movement matches its frame)
      ↓
  score               (underscore matched to the scene's dominant mood)
      ↓
  assembled cut       (ffmpeg: clips concatenated in order, score mixed under)
      ↓
  Backblaze B2        (every asset + provenance, versioned by draft)
```

## Backblaze B2 usage

B2 is the backbone, not an afterthought:

- **Hierarchical, versioned layout** — `reel/<project>/<draft>/sh01/…` so a `v27`
  pass forks cleanly off `v26` instead of overwriting it. You can compare how a
  scene looked across rewrites.
- **Provenance per shot** — each shot carries a `provenance.json` recording
  provider, model, prompt, and source hash. Auditable, not decorative.
- **The finished cut lives with its parts** — `scenes/<scene_id>.mp4` alongside
  the stills and clips it was built from.
- **Private by default** — the gallery UI proxies assets through an authenticated
  server; nothing is publicly exposed.

## Quickstart

```bash
pip install -e .

cp .env.example .env      # then fill in your keys
```

`.env` needs:

```
B2_KEY_ID=
B2_APP_KEY=
B2_BUCKET=your-bucket
B2_REGION=us-east-005
REPLICATE_API_TOKEN=
REEL_CHAT_MODEL=meta/meta-llama-3-8b-instruct
REEL_IMAGE_MODEL=black-forest-labs/flux-dev
REEL_VIDEO_MODEL=kwaivgi/kling-v2.1
REEL_AUDIO_MODEL=meta/musicgen
```

Then:

```bash
# generate a full scene (stills + clips + score → B2)
python runreel.py examples.run_scene

# stitch it into one watchable cut
python runreel.py examples.assemble_scene

# view it
python runreel.py ui.serve      # → http://localhost:8000
```

`runreel.py` loads `.env` into the environment, so you never hand-set variables.

Requires **ffmpeg** on PATH for the assembly step.

## Layout

```
reel/
  config.py      model IDs, bucket, style anchor
  breakdown.py   scene text → structured shot list
  pipeline.py    per-shot still + clip, per-scene score, B2 storage, retry
  assemble.py    ffmpeg: concat clips + mix score → scene.mp4
ui/
  server.py      FastAPI; proxies private B2 assets
  index.html     gallery: assembled scene + shot board
examples/        runnable entry points
runreel.py       env loader + module runner
```

## Notes from the build

- **Verify model IDs against the live registry** — most failures traced to model
  strings from doc examples that didn't resolve. Introspect the SDK or read the
  provider's model page before coding against it.
- **Image-to-video needs a publicly fetchable start image.** Private B2 URLs
  can't be fetched by the video provider — hand the image provider's own public
  delivery URL across, then persist the clip to B2 yourself.
- **Non-official models may need a version *object*, not a `name:hash` string.**
- **Rate limiting under a low credit balance** throttles to burst-of-one; every
  call is wrapped in retry-with-backoff so a multi-shot scene completes
  unattended.

## Roadmap

- Full-feature previs (character consistency + cost management at 94 pages)
- Voices and dialogue (screenplays already contain formatted dialogue)
- Casting discovery — surface the implicit character decisions as a casting brief
- Human-in-the-loop approval gates (approve stills before spending on video)
- Other story inputs: spoken stories, lyrics, prose manuscripts

## License

MIT — see [LICENSE](LICENSE).
