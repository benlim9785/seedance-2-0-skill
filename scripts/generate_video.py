#!/usr/bin/env python3
"""Generate a Seedance 2.0 video via the BytePlus ModelArk content-gen API.

Reads credentials and runtime defaults from ``config.json`` next to ``SKILL.md``
(``../config.json`` from this script). Submits a task, polls until
succeeded/failed, downloads the resulting mp4.

References can be passed as either a public https URL or an asset:// URI
(produced by scripts/upload_asset.py). For Seedance 2.0, any reference
input containing a real human face MUST be uploaded to the virtual portrait
library first — the model rejects direct URLs in that case.

Reference flags:
  --image <url|asset://...>      reference_image  (repeatable, 1–9 for Seedance 2.0)
  --first-frame <url|asset://>   first_frame
  --last-frame <url|asset://>    last_frame
  --video <url|asset://>         reference_video  (Seedance 2.0 only)
  --audio-ref <url|asset://>     reference_audio  (Seedance 2.0 only)

Other flags:
  --prompt <text>                prompt text
  --ratio 16:9|9:16|1:1|...      aspect ratio (default from config.json)
  --duration <sec>               4–15 for Seedance 2.0 (default from config.json)
  --resolution 480p|720p|1080p   default from config.json
  --audio / --no-audio           force generate_audio on/off (default from config: on)
  --no-watermark                 set watermark=false
  --model <endpoint id>          override model (default from config.json)
  --out <path>                   output mp4 path
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://ark.ap-southeast.bytepluses.com/api/v3"
TASKS_URL = f"{BASE_URL}/contents/generations/tasks"


def load_config() -> dict:
    skill_root = Path(__file__).resolve().parent.parent
    config_path = skill_root / "config.json"
    if not config_path.exists():
        print(
            f"missing {config_path}\n"
            f"copy {skill_root / 'config.example.json'} to {config_path} and fill in the values",
            file=sys.stderr,
        )
        sys.exit(1)
    try:
        return json.loads(config_path.read_text())
    except json.JSONDecodeError as e:
        print(f"{config_path} is not valid JSON: {e}", file=sys.stderr)
        sys.exit(1)


def request(method: str, url: str, api_key: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Authorization": f"Bearer {api_key}"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            status = resp.status
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        status = e.code

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        print(f"[{method} {url}] HTTP {status} non-JSON:\n{raw}", file=sys.stderr)
        sys.exit(1)

    if status >= 400 or "error" in parsed:
        print(f"[{method} {url}] FAIL HTTP {status}", file=sys.stderr)
        print(json.dumps(parsed, indent=2), file=sys.stderr)
        sys.exit(1)
    return parsed


def add_image(content: list[dict], url: str, role: str) -> None:
    content.append({"type": "image_url", "role": role, "image_url": {"url": url}})


def add_video(content: list[dict], url: str, role: str) -> None:
    content.append({"type": "video_url", "role": role, "video_url": {"url": url}})


def add_audio(content: list[dict], url: str, role: str) -> None:
    content.append({"type": "audio_url", "role": role, "audio_url": {"url": url}})


def build_content(args: argparse.Namespace) -> list[dict]:
    content: list[dict] = [{"type": "text", "text": args.prompt}]
    for img in args.image or []:
        add_image(content, img, "reference_image")
    if args.first_frame:
        add_image(content, args.first_frame, "first_frame")
    if args.last_frame:
        add_image(content, args.last_frame, "last_frame")
    if args.video:
        add_video(content, args.video, "reference_video")
    if args.audio_ref:
        add_audio(content, args.audio_ref, "reference_audio")
    return content


def main() -> int:
    config = load_config()
    creds = config.get("credentials", {})
    model_cfg = config.get("model", {})
    defaults = config.get("defaults", {})
    polling = config.get("polling", {})

    api_key = creds.get("api_key")
    if not api_key:
        print("credentials.api_key missing from config.json", file=sys.stderr)
        return 1

    default_model = model_cfg.get("endpoint_id") or model_cfg.get("fallback_name") or "seedance-2-0-260128"
    poll_interval = polling.get("interval_sec", 10)
    poll_max = polling.get("max_attempts", 90)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prompt",
        required=True,
        help="prompt text (English / Japanese / Indonesian / Spanish / Portuguese on Seedance 2.0)",
    )
    parser.add_argument(
        "--image",
        action="append",
        default=None,
        help="reference_image: https URL or asset://<id> (repeat for 1–9 references)",
    )
    parser.add_argument("--first-frame", default=None, help="first_frame: https URL or asset://")
    parser.add_argument("--last-frame", default=None, help="last_frame: https URL or asset://")
    parser.add_argument("--video", default=None, help="reference_video: https URL or asset:// (Seedance 2.0 only)")
    parser.add_argument(
        "--audio-ref",
        dest="audio_ref",
        default=None,
        help="reference_audio: https URL or asset:// (Seedance 2.0 only)",
    )
    parser.add_argument("--ratio", default=defaults.get("ratio", "16:9"))
    parser.add_argument("--duration", type=int, default=defaults.get("duration", 5))
    parser.add_argument("--resolution", default=defaults.get("resolution", "720p"))
    audio_group = parser.add_mutually_exclusive_group()
    audio_group.add_argument("--audio", dest="audio", action="store_true", default=None, help="force generate_audio=true (overrides config default)")
    audio_group.add_argument("--no-audio", dest="audio", action="store_false", help="force generate_audio=false (overrides config default)")
    parser.add_argument("--no-watermark", action="store_true")
    parser.add_argument("--model", default=None, help="override model / endpoint id")
    parser.add_argument("--out", default=None, help="output mp4 path")
    args = parser.parse_args()

    model = args.model or default_model
    generate_audio = args.audio if args.audio is not None else defaults.get("generate_audio", True)
    watermark = (not args.no_watermark) and defaults.get("watermark", True)

    body = {
        "model": model,
        "content": build_content(args),
        "ratio": args.ratio,
        "duration": args.duration,
        "resolution": args.resolution,
        "generate_audio": generate_audio,
        "watermark": watermark,
    }

    print(f"[Create]  model={model}")
    print(f"          prompt={args.prompt!r}")
    refs = []
    for img in args.image or []:
        refs.append(f"image={img}")
    if args.first_frame:
        refs.append(f"first_frame={args.first_frame}")
    if args.last_frame:
        refs.append(f"last_frame={args.last_frame}")
    if args.video:
        refs.append(f"video={args.video}")
    if args.audio_ref:
        refs.append(f"audio_ref={args.audio_ref}")
    for r in refs:
        print(f"          {r}")
    resp = request("POST", TASKS_URL, api_key, body)
    task_id = resp["id"]
    print(f"[Create]  OK   task_id={task_id}")

    video_url = ""
    final_status = ""
    started = time.time()
    for attempt in range(1, poll_max + 1):
        time.sleep(poll_interval)
        resp = request("GET", f"{TASKS_URL}/{task_id}", api_key)
        final_status = resp.get("status", "")
        elapsed = int(time.time() - started)
        print(f"[Poll]    {elapsed:>4}s  status={final_status}  ({attempt}/{poll_max})")
        if final_status == "succeeded":
            video_url = resp.get("content", {}).get("video_url", "")
            usage = resp.get("usage", {})
            if usage:
                print(f"          usage={usage}")
            break
        if final_status in ("failed", "cancelled", "expired"):
            print(json.dumps(resp, indent=2), file=sys.stderr)
            return 2

    if final_status != "succeeded" or not video_url:
        print(f"\ntask did not succeed (status={final_status or 'timeout'})", file=sys.stderr)
        return 2

    out = Path(args.out) if args.out else (
        Path.cwd()
        / f"seedance-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}.mp4"
    )
    print(f"\n[Download] {video_url[:80]}...")
    urllib.request.urlretrieve(video_url, out)
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"\nvideo saved: {out}  ({size_mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
