---
name: seedance-2-0
description: Generate Seedance 2.0 videos via the BytePlus ModelArk API. Use when the user asks to create a video, animate an image, or use a reference image/video/audio. Enforces uploading reference inputs to the Private Virtual Portrait Library before generation when the input contains a real human face.
---

# Seedance 2.0 video generation

## The rule (read first)

**If the reference input contains a real human face, you MUST upload it to the Private Virtual Portrait Library first, then pass `asset://<id>` as the reference.** Direct https URLs for human-face references are rejected by Seedance 2.0 — moderation will fail the task. Object / scene / animal references can be passed as a URL or `asset://` directly (the `asset://` form is still safer because BytePlus has already validated the asset).

This rule is from BytePlus, not a stylistic preference. The supported path is the asset library.

## Decision flow

```
User asks for a video
  │
  ├── No reference media (text-only)
  │     └─→ scripts/generate_video.py --prompt "..."
  │
  └── Has reference (image / video / audio)
        │
        ├── Contains a real human face?
        │     ├── YES → scripts/upload_asset.py --url <url>
        │     │         (wait for asset://<id>)
        │     │       → scripts/generate_video.py --image asset://<id> ...
        │     │
        │     └── NO  → scripts/generate_video.py --image <url> ...
        │              (asset:// still preferred for repeated reuse)
        │
        └── Multiple references (1–9 images)?
              └─→ repeat --image flag for each
```

## Configuration

All credentials and runtime defaults live in `config.json` next to this file. The scripts read it directly — there is no `.env`.

| `config.json` key | Used by | Purpose |
|---|---|---|
| `credentials.api_key` | `generate_video.py` | Bearer token for `/api/v3/contents/generations/tasks` |
| `credentials.access_key` | `upload_asset.py` | AK for Signature V4 against the asset library |
| `credentials.secret_key` | `upload_asset.py` | SK for Signature V4 |
| `model.endpoint_id` | `generate_video.py` | Default model / endpoint id (e.g. `ep-20260521xxxxxx-xxxxx`) |
| `defaults.*` | `generate_video.py` | Default ratio / duration / resolution / audio / watermark |
| `polling.*` | `generate_video.py` | Generation poll interval and max attempts |
| `asset_library.*` | `upload_asset.py` | Region, host, project, poll cadence |

`config.json` contains live secrets — it must stay gitignored. Commit `config.example.json` as the template. Never print, hardcode in code, or paste the live `config.json` into shared channels.

**First-time setup?** Read `install.md` (in this folder) — it walks through getting a BytePlus account, enabling the asset library, copying `config.example.json` → `config.json`, and filling in the values.

## Quick examples

```bash
# 1. Text-only generation
python3 .claude/skills/seedance-2-0/scripts/generate_video.py \
  --prompt "a sleek black sports car driving along a coastal road at golden hour"

# 2. Object / scene reference (no human face) — direct URL is fine
python3 .claude/skills/seedance-2-0/scripts/generate_video.py \
  --prompt "the car drifts around a sharp bend, ocean glittering on the right" \
  --image https://example.com/car.jpg

# 3. Human-face reference — REQUIRED two-step
ASSET=$(python3 .claude/skills/seedance-2-0/scripts/upload_asset.py \
  --url https://example.com/portrait.png --quiet)
# ASSET is now: asset://asset-20260521xxxxxx-xxxxx
python3 .claude/skills/seedance-2-0/scripts/generate_video.py \
  --prompt "the subject walks slowly toward the camera on a beach at sunset" \
  --image "$ASSET" --duration 6

# 4. Multimodal reference (Seedance 2.0 specialty: 1–9 images, plus video and audio)
python3 .claude/skills/seedance-2-0/scripts/generate_video.py \
  --prompt "[Image 1] holds [Image 2], background music from [Audio 1]" \
  --image asset://asset-...subject \
  --image asset://asset-...product \
  --audio-ref asset://asset-...music

# 5. Image-to-video with explicit first/last frames
python3 .claude/skills/seedance-2-0/scripts/generate_video.py \
  --prompt "smooth tracking shot, camera pushes in" \
  --first-frame https://example.com/start.jpg \
  --last-frame  https://example.com/end.jpg \
  --duration 5
```

## Parameter cheat sheet

| Flag | Values | Default | Notes |
|---|---|---|---|
| `--prompt` | string | required | English, JP, ID, ES, PT (Seedance 2.0/Fast) |
| `--image` | url \| asset:// | — | Repeat for 1–9 references (Seedance 2.0) |
| `--first-frame` | url \| asset:// | — | Start frame for image-to-video |
| `--last-frame` | url \| asset:// | — | End frame |
| `--video` | url \| asset:// | — | `reference_video`, Seedance 2.0 only |
| `--audio-ref` | url \| asset:// | — | `reference_audio`, Seedance 2.0 only |
| `--ratio` | 16:9, 9:16, 1:1, 4:3, 3:4, 21:9, adaptive | 16:9 | |
| `--duration` | int seconds | 5 | Seedance 2.0: 4–15 |
| `--resolution` | 480p, 720p, 1080p | 720p | 1080p NOT on Seedance 2.0 Fast |
| `--audio` | flag | false | Sets `generate_audio: true` |
| `--no-watermark` | flag | watermark on | |
| `--model` | endpoint id | from `config.json` | Override |
| `--out` | path | `seedance-<ts>.mp4` | Output mp4 path |

For full parameter semantics, see `references/api.md`.

## Inline parameter syntax (legacy, also supported)

You can put parameters inline in the prompt text — both forms are equivalent:

```
"a kitten yawns at the camera --resolution 720p --ratio 16:9 --duration 5 --seed 11 --camerafixed false --watermark true"
```

## upload_asset.py CLI

```
upload_asset.py --url <https url>
                [--type Image|Video|Audio]    # default Image
                [--group <existing-group-id>] # default: create new group
                [--name <asset-name>]
                [--project <project-name>]    # default 'default'
                [--quiet]                      # print only asset:// URI on success
```

Returns `0` on `Active`, `2` on `Failed`/timeout, `1` on auth/config errors.

The `--quiet` flag is what you want when chaining via `$(...)` — it suppresses progress output and prints only the final `asset://...` URI on stdout.

## When to consult adjacent files

| If you need... | Read |
|---|---|
| First-time setup (account, console, `.env`) | `install.md` |
| Full request body shape, content roles, ratio→pixel grid, sample payloads | `references/api.md` |
| Prompt structure, language support, multimodal cues, example prompts | `references/prompt-guide.md` |
| Which model to pick, capability differences, pricing, packs, release dates | `references/models-and-pricing.md` |
| Asset library APIs, Signature V4 details, real-human library, troubleshooting | `references/asset-library.md` |

These references are condensed from the BytePlus ModelArk docs. Don't re-fetch them online unless you suspect they're stale.

## Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| `403 SignatureDoesNotMatch` from upload | Signing bug or wrong AK/SK | Check `credentials.access_key` / `credentials.secret_key` in `config.json` |
| `must sign authorization letter` | One-time console step pending | Console → My assets → Virtual Portrait → Manage assets |
| Asset stays `Processing` then `Failed` | URL not reachable or moderation | Try a different URL; for human faces, this is the wrong path — must be virtual library |
| Generation `failed` with moderation message | Direct URL of a human face | Upload to virtual portrait library first, retry with `asset://` |
| `task did not succeed (status=timeout)` | Generation > 15 min | Re-run with shorter duration or lower resolution |

## Out of scope (not implemented in this skill)

- Local-file upload via TOS pre-signed URL — `upload_asset.py` requires a public `--url`. If you have a local file, host it somewhere reachable (TOS, S3, GitHub raw, etc.) first.
- Cleanup (`DeleteAsset`, `DeleteAssetGroup`) — assets persist; manage them in the BytePlus console.
- Real-human portrait library workflow — covered in `references/asset-library.md`, no helper script yet.
- Batch / concurrent generation — one task at a time.
- Webhook callbacks — polling only.
