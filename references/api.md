# BytePlus ModelArk Seedance 2.0 — Video Generation API Reference

Condensed reference for Seedance 2.0 video generation. For asset upload (virtual portraits, reference assets), see `../SKILL.md` and `../scripts/upload_asset.py`.

## 1. Endpoint & auth

- **Base URL**: `https://ark.ap-southeast.bytepluses.com/api/v3`
- **Create task**: `POST {base}/contents/generations/tasks`
- **Retrieve**: `GET {base}/contents/generations/tasks/{id}`
- **List**: `GET {base}/contents/generations/tasks`
- **Cancel/delete**: `DELETE {base}/contents/generations/tasks/{id}` — endpoint exists but not scraped here; see https://docs.byteplus.com/en/docs/ModelArk/1521720
- **Headers**:
  - `Authorization: Bearer <BP_API_KEY>`
  - `Content-Type: application/json`

> Different credential and different endpoint from the asset library, which uses AK/SK Signature V4 against `ark.ap-southeast-1.byteplusapi.com`.

## 2. Create task — request body

| Field | Type | Required | Notes |
|---|---|---|---|
| `model` | string | yes | Endpoint id, e.g. `seedance-2-0-260128` (or `dreamina-seedance-2-0-260128`) |
| `content[]` | array | yes | First item must be `{type:"text", text:"..."}`; followed by reference image/video/audio blocks |
| `callback_url` | string | no | POST hook fired when status changes; payload matches Retrieve response |
| `return_last_frame` | bool | no | Default `false`. If `true`, Retrieve returns `content.last_frame_url` (PNG, no watermark) |
| `service_tier` | string | no | `default` (online) \| `flex` (offline, 50% price). **Seedance 2.0 only supports `default`.** |
| `execution_expires_after` | int | no | Seconds, default `172800` (48h). Range `[3600, 259200]`. Tasks past this become `expired` |
| `generate_audio` | bool | no | **Seedance 2.0 / 1.5 Pro only.** Default `true`. `true` produces synced voice/SFX/music; `false` is silent. Mono only. Put dialogue in double quotes for best result |
| `draft` | bool | no | **Seedance 1.5 Pro only.** Cheap 480p preview |
| `safety_identifier` | string | no | Hashed end-user id, ≤64 chars |
| `priority` | int | no | **Seedance 2.0 only.** `0–9`, default `0`. Higher = front of queue. Same-Endpoint only. Not supported on `flex` |
| `resolution` | string | no | `480p` \| `720p` \| `1080p`. Default `720p` (Seedance 2.0/1.5 Pro). 1080p **not** on Seedance 2.0 Fast |
| `ratio` | string | no | `16:9` \| `4:3` \| `1:1` \| `3:4` \| `9:16` \| `21:9` \| `adaptive`. Default `adaptive` on Seedance 2.0/1.5 Pro |
| `duration` | int | no | Seconds, default `5`. Seedance 2.0: `[4,15]` or `-1` (model picks). Either `duration` or `frames` — `frames` wins |
| `frames` | int | no | **Not supported by Seedance 2.0/1.5 Pro.** Format `25 + 4n`, range `[29, 289]` |
| `seed` | int | no | Default `-1` (random). Range `[-1, 2^32-1]`. Same seed ≈ similar (not identical) result |
| `camera_fixed` | bool | no | **Not supported by Seedance 2.0** (and not in reference-to-image scenarios). Default `false` |
| `watermark` | bool | no | Default `false`. `true` adds "AI Generated" mark in lower-right |

### Content block roles & types

| Role | Type | Models | Notes |
|---|---|---|---|
| (none) or `first_frame` | `image_url` | All | Image-to-video first frame, 1 image |
| `first_frame` + `last_frame` | `image_url` ×2 | Seedance 2.0/2.0 Fast/1.5 Pro/1.0 Pro | Both required. First-frame ratio wins |
| `reference_image` | `image_url` | Seedance 2.0 series | 1–9 images for multimodal-reference |
| `reference_video` | `video_url` | **Seedance 2.0 only** | Up to 3, total ≤15s |
| `reference_audio` | `audio_url` | **Seedance 2.0 only** | Up to 3, total ≤15s. Cannot be input alone |
| `draft_task` | `draft_task` | Seedance 1.5 Pro | `content.draft_task.id` references a draft task |

The three modes (first-frame, first+last, multimodal-reference) are **mutually exclusive**. For multimodal-reference, first/last frame can be hinted in the prompt text.

### URL value sources

For `image_url.url`, `video_url.url`, `audio_url.url`:

- **Public HTTPS URL**: any reachable URL.
- **Base64**: `data:image/<format>;base64,<...>` / `data:audio/<format>;base64,<...>`. `<format>` lowercase. Don't use for large files. Request body ≤ 64MB.
- **Asset ID**: `asset://<ASSET_ID>` from the Elements & Digital Characters Library (uploaded via `scripts/upload_asset.py`).

## 3. Aspect-ratio → pixel grid

| Resolution | Ratio | Seedance 1.0 series | Seedance 1.5 Pro / 2.0 series |
|---|---|---|---|
| 480p | 16:9 | 864×480 | 864×496 |
| 480p | 4:3 | 736×544 | 752×560 |
| 480p | 1:1 | 640×640 | 640×640 |
| 480p | 3:4 | 544×736 | 560×752 |
| 480p | 9:16 | 480×864 | 496×864 |
| 480p | 21:9 | 960×416 | 992×432 |
| 720p | 16:9 | 1248×704 | 1280×720 |
| 720p | 4:3 | 1120×832 | 1112×834 |
| 720p | 1:1 | 960×960 | 960×960 |
| 720p | 3:4 | 832×1120 | 834×1112 |
| 720p | 9:16 | 704×1248 | 720×1280 |
| 720p | 21:9 | 1504×640 | 1470×630 |
| 1080p | 16:9 | 1920×1088 | 1920×1080 |
| 1080p | 4:3 | 1664×1248 | 1664×1248 |
| 1080p | 1:1 | 1440×1440 | 1440×1440 |
| 1080p | 3:4 | 1248×1664 | 1248×1664 |
| 1080p | 9:16 | 1088×1920 | 1080×1920 |
| 1080p | 21:9 | 2176×928 | 2206×946 |

1080p is **not** supported by Seedance 2.0 Fast. With `ratio:"adaptive"`, the model picks based on prompt or first uploaded media (video > image). Image-to-video crops uploads centered when ratios mismatch.

## 4. Image / video / audio input requirements

**Image** — formats: `jpeg, png, webp, bmp, tiff, gif`. Seedance 1.5 Pro and 2.0 series also accept `heic, heif`. Aspect ratio `(0.4, 2.5)`, dimensions `(300, 6000)px`, single file ≤30MB, request body ≤64MB. Counts: first-frame 1, first+last 2, multimodal-reference 1–9.

**Video** (Seedance 2.0 only) — `mp4` / `mov` (H.264/AVC or H.265/HEVC; AAC/MP3 audio). Resolution 480p/720p/1080p. Duration `[2, 15]s` per video, ≤3 videos, total ≤15s. Aspect ratio `[0.4, 2.5]`, dimensions `[300, 6000]px`, total pixels `[409600, 2086876]`. ≤50MB per video. FPS `[24, 60]`.

**Audio** (Seedance 2.0 only) — `wav` / `mp3`. `[2, 15]s` per clip, ≤3 clips, total ≤15s. ≤15MB per file.

## 5. Inline parameter syntax (legacy, still supported)

Append `--<param> <value>` flags inside the prompt text. Loose validation — bad params silently fall back to defaults (vs strict validation in body).

```json
{
  "model": "seedance-2-0-260128",
  "content": [{
    "type": "text",
    "text": "A kitten yawns at the camera --resolution 720p --ratio 16:9 --duration 5 --seed 11 --camerafixed false --watermark true"
  }]
}
```

Short forms: `--rs` (resolution), `--rt` (ratio), `--dur` (duration), `--cf` (camerafixed), `--wm` (watermark). Recommended: pass parameters in the request body instead.

## 6. Sample requests

### Text to video

```json
{
  "model": "seedance-2-0-260128",
  "content": [{"type": "text", "text": "A kitten yawns at the camera"}],
  "resolution": "720p",
  "ratio": "16:9",
  "duration": 5,
  "seed": 11,
  "watermark": true
}
```

### Image to video (first + last frames)

```json
{
  "model": "seedance-2-0-260128",
  "content": [
    {"type": "text", "text": "Camera dollies forward through the scene."},
    {"type": "image_url", "image_url": {"url": "https://example.com/start.jpg"}, "role": "first_frame"},
    {"type": "image_url", "image_url": {"url": "asset://abc123"}, "role": "last_frame"}
  ],
  "ratio": "adaptive",
  "duration": 5
}
```

### Multimodal reference (Seedance 2.0)

```bash
curl https://ark.ap-southeast.bytepluses.com/api/v3/contents/generations/tasks \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $ARK_API_KEY" \
  -d '{
    "model": "dreamina-seedance-2-0-260128",
    "content": [
      {"type": "text", "text": "First-person POV fruit tea ad; opening frame is [Image 1]; uses [Video 1] framing and [Audio 1] as bg music; final frame freezes on [Image 2]."},
      {"type": "image_url", "image_url": {"url": "https://.../r2v_tea_pic1.jpg"}, "role": "reference_image"},
      {"type": "image_url", "image_url": {"url": "https://.../r2v_tea_pic2.jpg"}, "role": "reference_image"},
      {"type": "video_url", "video_url": {"url": "https://.../r2v_tea_video1.mp4"}, "role": "reference_video"},
      {"type": "audio_url", "audio_url": {"url": "https://.../r2v_tea_audio1.mp3"}, "role": "reference_audio"}
    ],
    "generate_audio": true,
    "ratio": "16:9",
    "duration": 11,
    "watermark": false
  }'
```

## 7. Response shapes

### Create response

```json
{ "id": "cgt-2025xxxx-xxxx" }
```

Task IDs are kept for 7 days from `created_at`. Output `video_url` is signed and **deleted after 24 hours** — save it.

### Retrieve response

```json
{
  "id": "cgt-2025xxxx-xxxx",
  "model": "dreamina-seedance-2-0-260128",
  "status": "succeeded",
  "content": {
    "video_url": "https://ark-content-generation-ap-southeast-1.tos-ap-southeast-1.volces.com/...",
    "last_frame_url": "https://..."
  },
  "usage": {"completion_tokens": 108900, "total_tokens": 108900},
  "created_at": 1743414619,
  "updated_at": 1743414673,
  "seed": 10,
  "resolution": "720p",
  "ratio": "16:9",
  "duration": 5,
  "framespersecond": 24,
  "service_tier": "default",
  "execution_expires_after": 172800,
  "generate_audio": true,
  "draft": false,
  "priority": 0,
  "error": null
}
```

### Status enum

`queued` · `running` · `cancelled` (only from `queued`) · `succeeded` · `failed` · `expired`

`error` is `null` on success, otherwise `{code, message}` — see https://docs.byteplus.com/en/docs/ModelArk/1299023.

For video models input tokens are 0, so `total_tokens == completion_tokens`.

`content.last_frame_url` is only present when the create request set `return_last_frame: true`. Either `duration` or `frames` is returned, never both.

## 8. List tasks

`GET {base}/contents/generations/tasks` with query string params:

| Param | Type | Notes |
|---|---|---|
| `page_num` | int | `[1, 500]` |
| `page_size` | int | `[1, 500]` |
| `filter.status` | string | `queued` \| `running` \| `cancelled` \| `succeeded` \| `failed` |
| `filter.task_ids` | string[] | Repeat: `filter.task_ids=id1&filter.task_ids=id2` |
| `filter.model` | string | Model ID or endpoint ID. Required if API key permission is "Custom" |
| `filter.service_tier` | string | `default` \| `flex`. Default `default` |

Response: `{ "total": int, "items": [ ...same shape as Retrieve... ] }`.

Sample: `curl -X GET "https://ark.ap-southeast.bytepluses.com/api/v3/contents/generations/tasks?page_size=3&filter.status=succeeded" -H "Authorization: Bearer $ARK_API_KEY"`

## 9. Cancel / delete

`DELETE {base}/contents/generations/tasks/{id}`. Only `queued` tasks can be cancelled. Full spec: https://docs.byteplus.com/en/docs/ModelArk/1521720 (not scraped in this skill).

## 10. Common errors

- **Missing/invalid `model`** → 400. Use a current endpoint id like `seedance-2-0-260128`.
- **401 Unauthorized** → bad/missing `Authorization: Bearer ...` or wrong region key.
- **Moderation rejection on a direct human-face image/video URL** → Seedance 2.0 series will not accept face content via plain URL. Upload the asset to the virtual portrait library and pass `asset://<id>` instead. See `../SKILL.md`.
- **Body > 64MB** → don't base64-encode large files; use URLs or asset IDs.
- **`frames` with Seedance 2.0** → unsupported, will error or be ignored. Use `duration`.
- **1080p with Seedance 2.0 Fast** → unsupported.
- **Audio without an image or video reference** → invalid; audio cannot be the only reference.
- **First+last frame ratio mismatch** → first frame ratio wins, last frame is auto-cropped.
