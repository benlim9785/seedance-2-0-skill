# Seedance Models, Capabilities, and Pricing

Reference for selecting the right `--model` for `generate_video.py`. All data sourced from BytePlus ModelArk docs (Model list 1330310, Pricing 1544106, Resource packs 2191775, Release notes 1159178). Prices in USD.

Endpoint IDs use a `YYMMDD` date suffix. Pass the full ID (e.g. `dreamina-seedance-2-0-260128`) to the API.

## 1. Model lineup

| Short name | Endpoint ID | Released | Use case |
|---|---|---|---|
| Seedance 2.0 | `dreamina-seedance-2-0-260128` | 2026-01-28 | Top-tier multimodal video. Image / video / audio references, video editing, video extension, audio-visual sync, character stability. Optimised for commercial ads, film/TV, social marketing. |
| Seedance 2.0 Fast | `dreamina-seedance-2-0-fast-260128` | 2026-01-28 | Same multimodal feature set as 2.0 with faster generation; **no 1080p**. |
| Seedance 1.5 Pro | `seedance-1-5-pro-251215` | 2025-12-15 | Audio-visual sync, draft mode, T2V / I2V (first frame, first+last frame). No multimodal references. |
| Seedance 1.0 Pro | `seedance-1-0-pro-250528` | 2025-05-28 | T2V / I2V (first frame, first+last frame). Silent only. No reference image. |
| Seedance 1.0 Pro Fast | `seedance-1-0-pro-fast-251015` | 2025-10-15 | Cheap/fast tier. T2V and I2V first-frame only (no last frame, no audio). |

## 2. Capability matrix

| Capability | 2.0 | 2.0 Fast | 1.5 Pro | 1.0 Pro | 1.0 Pro Fast |
|---|---|---|---|---|---|
| Text-to-video | yes | yes | yes | yes | yes |
| Image-to-video — first frame | yes | yes | yes | yes | yes |
| Image-to-video — first + last frame | yes | yes | yes | yes | no |
| Multimodal `reference_image` | 1–9 images | 1–9 images | no | no | no |
| `reference_video` (role) | yes | yes | no | no | no |
| `reference_audio` (role) | yes | yes | no | no | no |
| Video modification / extension | yes | yes | no | no | no |
| `generate_audio` (audio output) | yes (default true) | yes (default true) | yes | no | no |
| Resolutions | 480p, 720p, 1080p | 480p, 720p | 480p, 720p, 1080p | 480p, 720p, 1080p | (T2V/I2V; resolutions per pricing tier) |
| Frame rate | 24 fps | 24 fps | 24 fps | 24 fps | 24 fps |
| Duration | 4–15 s | 4–15 s | 4–12 s | 2–12 s | per spec |
| Output format | .mp4 | .mp4 | .mp4 | .mp4 | .mp4 |
| Prompt languages | EN, JA, ID, ES, PT | EN, JA, ID, ES, PT | EN | EN | EN |
| `draft` / `draft_task` mode | no | no | yes (480p only) | no | no |
| Legacy `camera_fixed` flag | not supported | not supported | not supported | yes | yes |
| `priority` (0–9 queue) | yes | (Seedance 2.0 only) | no | no | no |
| `service_tier=flex` (offline / 50% price) | no (online only) | no (online only) | yes (TPD 500B) | yes (TPD 500B) | yes (TPD 500B) |
| Aspect ratio `adaptive` | yes | yes | yes | I2V only | I2V only |

Notes:
- Reference video: up to 3 reference videos, total ≤ 15 s, per-file ≤ 50 MB, 480p–1080p, 24–60 fps, mp4/mov (H.264/H.265, AAC/MP3).
- Reference audio: up to 3 audio segments, total ≤ 15 s, per-file ≤ 15 MB, wav/mp3. Audio cannot be input alone — must be paired with at least one reference video or image.
- All audio output is mono regardless of input channels.
- `first_frame` / `last_frame` and multimodal `reference_image` are mutually exclusive scenarios per request.

## 3. Pricing (per-token rates)

Online inference (default), USD per 1M tokens:

| Model | Input includes video | 480p / 720p | 1080p |
|---|---|---|---|
| Seedance 2.0 | no | 7.0 | 7.7 |
| Seedance 2.0 | yes | 4.3 | 4.7 |
| Seedance 2.0 Fast | no | 5.6 | n/a |
| Seedance 2.0 Fast | yes | 3.3 | n/a |
| Seedance 1.5 Pro | n/a (with audio) | 2.4 | 2.4 |
| Seedance 1.5 Pro | n/a (silent) | 1.2 | 1.2 |
| Seedance 1.0 Pro | n/a | 2.5 | 2.5 |
| Seedance 1.0 Pro Fast | n/a | 1.0 | 1.0 |

Offline inference (`service_tier=flex`) is 50% of online for Seedance 1.x; the Seedance 2.0 series does **not** support offline inference.

Token formula: `(input_video_duration + output_video_duration) × output_width × output_height × output_fps / 1024`. Charged only on success. Actual consumption returned in `usage.completion_tokens`.

Seedance 1.5 Pro draft mode multiplier: 0.7 silent, 0.6 audio. Seedance 2.0 series has minimum-token-consumption floors when input includes video (see Price Calculator - SD 2.0).

### Indicative per-video prices (5 s output, 16:9)

Input without video:

| | 480p | 720p | 1080p |
|---|---|---|---|
| Seedance 2.0 | $0.35 | $0.76 | $1.87 |
| Seedance 2.0 Fast | $0.28 | $0.60 | n/a |

Input with video (range = 2–4 s input → 15 s input):

| | 480p | 720p | 1080p |
|---|---|---|---|
| Seedance 2.0 | $0.39–0.86 | $0.84–1.86 | $2.06–4.57 |
| Seedance 2.0 Fast | $0.30–0.66 | $0.64–1.43 | n/a |

Seedance 1.5 Pro (5 s, 16:9):

| Resolution | Audio video | Draft audio | Silent | Draft silent |
|---|---|---|---|---|
| 480p | $0.12 | $0.07 | $0.06 | $0.04 |
| 720p | $0.26 | n/a | $0.13 | n/a |

## 4. Resource packages (Seedance 2.0 series only)

Token-based prepaid packs that deduct against online-inference consumption only. After expiry or exhaustion, billing falls through to pay-as-you-go automatically.

| Model | Spec | List price (USD) | Min purchase |
|---|---|---|---|
| Seedance 2.0 | 1M tokens | 4.3 | 7 packs (≈ 7M tokens) |
| Seedance 2.0 | 10M tokens | 43 | no limit |
| Seedance 2.0 | 100M tokens | 430 | no limit |
| Seedance 2.0 Fast | 1M tokens | 3.3 | 9 packs (≈ 9M tokens) |
| Seedance 2.0 Fast | 10M tokens | 33 | no limit |
| Seedance 2.0 Fast | 100M tokens | 330 | no limit |

Rules:
- Validity: **90 days** from purchase. Remaining tokens expire.
- Activated immediately, no manual binding.
- Non-refundable, no vouchers.
- Deduction order: resource pack > pay-as-you-go. Earliest-expiring pack first; if tied, earliest-purchased first.
- Packs are **per model**: Seedance 2.0 packs cannot be used by 2.0 Fast and vice versa. No older Seedance 1.x packs.

### Deduction-ratio table

Because pack tokens are priced at the cheap "video-input" rate, no-video usage burns tokens faster:

| Model | Input | Resolution | Token unit price (USD/K) | Ratio (consumed → deducted) |
|---|---|---|---|---|
| Seedance 2.0 | with video | 480p / 720p | 0.0043 | 1 : 1 |
| Seedance 2.0 | without video | 480p / 720p | 0.0070 | 1 : 1.6279 |
| Seedance 2.0 | with video | 1080p | 0.0047 | 1 : 1.0930 |
| Seedance 2.0 | without video | 1080p | 0.0077 | 1 : 1.7907 |
| Seedance 2.0 Fast | with video | 480p / 720p | 0.0033 | 1 : 1 |
| Seedance 2.0 Fast | without video | 480p / 720p | 0.0056 | 1 : 1.6970 |

## 5. Release timeline

| Date | Event |
|---|---|
| 2025-05-28 | Seedance 1.0 Pro (`seedance-1-0-pro-250528`) released. |
| 2025-10-15 | Seedance 1.0 Pro Fast (`seedance-1-0-pro-fast-251015`) released. |
| 2025-12-15 | Seedance 1.5 Pro (`seedance-1-5-pro-251215`) released — adds audio-visual sync and draft mode. |
| 2026-01-28 | **Seedance 2.0** and **Seedance 2.0 Fast** released (`dreamina-seedance-2-0-260128`, `dreamina-seedance-2-0-fast-260128`) — multimodal references (image/video/audio), video modification, video extension, 5-language prompts. |
| 2026-02 | `seedance-2.0-260128-cc-beta` Content Generation API (Ark for TT) version update. |

## 6. Quick-pick guide

- **Top quality, multimodal references (image+video+audio), full audio-visual control**: `dreamina-seedance-2-0-260128`.
- **Speed-optimised multimodal with same features minus 1080p**: `dreamina-seedance-2-0-fast-260128`.
- **Audio video at lowest cost; or want draft-mode preview before final**: `seedance-1-5-pro-251215`.
- **Silent video at 1080p, simple T2V/I2V, mature pipeline**: `seedance-1-0-pro-250528`.
- **Cheapest silent T2V or first-frame I2V**: `seedance-1-0-pro-fast-251015`.

Defaults to start with: `dreamina-seedance-2-0-260128`, `ratio="adaptive"`, `duration=5`, `generate_audio=true`, `watermark=false`.
