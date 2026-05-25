#!/usr/bin/env python3
"""Upload an image/video/audio to the BytePlus ModelArk Private Virtual Portrait
Asset Library and print its asset:// URI.

Reads credentials and runtime defaults from ``config.json`` next to ``SKILL.md``
(``../config.json`` from this script). Uses Signature V4 (HMAC-SHA256), region
ap-southeast-1, service ark.

The resulting asset:// URI can be passed to scripts/generate_video.py via
--image / --video / --audio-ref.

Required:  --url <https url BytePlus can fetch>
Optional:  --type Image|Video|Audio  (default Image)
           --group <existing group id>  (default: create a new group)
           --name <asset name>
           --project <project name>     (default from config.json)
           --quiet                       print only the asset:// URI on success
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import hmac
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def load_config() -> dict:
    """Load ``config.json`` from the skill root (parent of this script's dir)."""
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


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def sign(action: str, body: dict, ak: str, sk: str, asset_lib: dict) -> tuple[bytes, dict[str, str]]:
    host = asset_lib["host"]
    region = asset_lib["region"]
    service = asset_lib["service"]
    version = asset_lib["version"]

    body_bytes = json.dumps(body, separators=(",", ":")).encode("utf-8")
    payload_hash = sha256_hex(body_bytes)

    now = datetime.datetime.now(datetime.timezone.utc)
    x_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")

    canonical_query = f"Action={action}&Version={version}"
    canonical_headers = (
        f"content-type:application/json\n"
        f"host:{host}\n"
        f"x-content-sha256:{payload_hash}\n"
        f"x-date:{x_date}\n"
    )
    signed_headers = "content-type;host;x-content-sha256;x-date"
    canonical_request = (
        f"POST\n/\n{canonical_query}\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
    )

    credential_scope = f"{date_stamp}/{region}/{service}/request"
    string_to_sign = (
        f"HMAC-SHA256\n{x_date}\n{credential_scope}\n{sha256_hex(canonical_request.encode())}"
    )

    # NB: BytePlus / Volcengine variant — k_date uses the raw secret key (NOT "BYTEPLUS"+sk).
    k_date = hmac_sha256(sk.encode("utf-8"), date_stamp)
    k_region = hmac_sha256(k_date, region)
    k_service = hmac_sha256(k_region, service)
    k_signing = hmac_sha256(k_service, "request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    authorization = (
        f"HMAC-SHA256 Credential={ak}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )

    headers = {
        "Host": host,
        "Content-Type": "application/json",
        "X-Date": x_date,
        "X-Content-Sha256": payload_hash,
        "Authorization": authorization,
    }
    return body_bytes, headers


def call(action: str, body: dict, ak: str, sk: str, asset_lib: dict) -> dict:
    body_bytes, headers = sign(action, body, ak, sk, asset_lib)
    host = asset_lib["host"]
    version = asset_lib["version"]
    url = f"https://{host}/?Action={action}&Version={version}"
    req = urllib.request.Request(url, data=body_bytes, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            status = resp.status
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        status = e.code

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        print(f"[{action}] HTTP {status} non-JSON response:\n{raw}", file=sys.stderr)
        sys.exit(1)

    meta = parsed.get("ResponseMetadata", {})
    if "Error" in meta or status >= 400:
        print(f"[{action}] FAIL  HTTP {status}", file=sys.stderr)
        print(json.dumps(parsed, indent=2), file=sys.stderr)
        sys.exit(1)

    return parsed


def main() -> int:
    config = load_config()
    asset_lib = config.get("asset_library", {})
    default_project = asset_lib.get("default_project", "default")
    poll_interval = asset_lib.get("asset_poll_interval_sec", 5)
    poll_max = asset_lib.get("asset_poll_max_attempts", 36)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="public HTTPS URL BytePlus can fetch")
    parser.add_argument("--type", default="Image", choices=("Image", "Video", "Audio"))
    parser.add_argument("--group", default=None, help="existing GroupId; default: create new group")
    parser.add_argument("--name", default=None, help="asset name (default: seedance-skill-<ts>)")
    parser.add_argument("--project", default=default_project, help=f"ProjectName (default: {default_project})")
    parser.add_argument("--quiet", action="store_true", help="print only the asset:// URI")
    args = parser.parse_args()

    log = (lambda *a, **k: None) if args.quiet else (lambda *a, **k: print(*a, **k))

    creds = config.get("credentials", {})
    ak = creds.get("access_key")
    sk = creds.get("secret_key")
    if not ak or not sk:
        print("credentials.access_key / credentials.secret_key missing from config.json", file=sys.stderr)
        return 1

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    asset_name = args.name or f"seedance-skill-{stamp}"

    if args.group:
        group_id = args.group
        log(f"[Group]      reuse {group_id}")
    else:
        group_name = f"seedance-skill-{stamp}"
        log(f"[CreateAssetGroup]  name={group_name}")
        resp = call(
            "CreateAssetGroup",
            {
                "Name": group_name,
                "Description": "seedance-2-0 skill upload",
                "ProjectName": args.project,
            },
            ak,
            sk,
            asset_lib,
        )
        group_id = resp["Result"]["Id"]
        log(f"[CreateAssetGroup]  OK   {group_id}")

    log(f"[CreateAsset]       url={args.url}")
    resp = call(
        "CreateAsset",
        {
            "GroupId": group_id,
            "URL": args.url,
            "AssetType": args.type,
            "Name": asset_name,
            "ProjectName": args.project,
        },
        ak,
        sk,
        asset_lib,
    )
    asset_id = resp["Result"]["Id"]
    log(f"[CreateAsset]       OK   {asset_id}")

    final_status = ""
    for attempt in range(1, poll_max + 1):
        resp = call(
            "GetAsset",
            {"Id": asset_id, "ProjectName": args.project},
            ak,
            sk,
            asset_lib,
        )
        result = resp["Result"]
        final_status = result.get("Status", "")
        log(f"[GetAsset]   status={final_status}  ({attempt}/{poll_max})")
        if final_status in ("Active", "Failed"):
            break
        time.sleep(poll_interval)

    if final_status != "Active":
        print(f"\nasset did not become Active (final status: {final_status or 'timeout'})", file=sys.stderr)
        return 2

    asset_uri = f"asset://{asset_id}"
    if args.quiet:
        print(asset_uri)
    else:
        print(f"\nasset URI:  {asset_uri}")
        print(f"  group:      {group_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
