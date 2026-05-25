# Installing the seedance-2-0 skill

This skill orchestrates BytePlus ModelArk's Seedance 2.0 video generation. To use it on a new machine you need (a) the skill files copied in, (b) a BytePlus account with the right product enabled, (c) a `config.json` with three credentials and the endpoint id.

The skill itself is stdlib-only Python — no `pip install`, no Node, no deps.

---

## 1. Copy the skill folder

The whole skill is self-contained at `.claude/skills/seedance-2-0/`. Copy that directory into the project where you want to use it:

```bash
cp -r /path/to/source/.claude/skills/seedance-2-0 \
      /path/to/your-project/.claude/skills/seedance-2-0
```

If `.claude/skills/` doesn't exist yet in your project, create it. Claude Code auto-discovers skills in this location.

For a global install (every Claude Code session, not just one project), copy to `~/.claude/skills/seedance-2-0/` instead.

---

## 2. Create a BytePlus account & enable ModelArk

1. Sign up at https://console.byteplus.com (region **ap-southeast-1** — Singapore).
2. In the console, search for **ModelArk** and open it.
3. Top up your account or activate a free trial — Seedance generation consumes tokens.
4. **Enable Advanced Creation Rights** (one-time, required for the asset library):
   - Console → ModelArk → **My assets** → **Virtual Portrait** → **Manage assets**
   - Sign the authorization letter when prompted
   - Without this step, every `CreateAssetGroup` call returns "must sign authorization letter"

---

## 3. Get the four values

### Access Key + Secret Key (for the asset library)

Used by `upload_asset.py` to sign requests to the asset library.

1. Console → top-right user menu → **Access keys** (or visit https://console.byteplus.com/iam/keymanage)
2. Click **Create access key**
3. Copy the **Access Key ID** (starts with `AKAP...`) — this is `credentials.access_key`
4. Copy the **Secret Access Key** — this is `credentials.secret_key`
5. The secret is shown **once** — save it now or you'll have to rotate.

### API Key (Bearer token for generation)

Used by `generate_video.py` to call the model-invocation API.

1. Console → ModelArk → **API key management** (sidebar)
2. Click **Create API key**
3. Copy the value (UUID format, e.g. `807ac131-57a8-4722-b508-9e1534b63bee`) — this is `credentials.api_key`

### Endpoint ID

The deployment ID of your Seedance 2.0 model.

1. Console → ModelArk → **Online inference**
2. Click **Create endpoint**
3. Select model: **`seedance-2-0-260128`** (or `seedance-2-0-fast-...` for the cheaper/faster variant)
4. Region: **ap-southeast-1**
5. After creation, copy the endpoint ID — looks like `ep-20260521175618-57j98` — this is `model.endpoint_id`

---

## 4. Create `config.json`

Inside the skill folder:

```bash
cd /path/to/your-project/.claude/skills/seedance-2-0
cp config.example.json config.json
```

Then edit `config.json` and fill in the four values from step 3:

```json
{
  "credentials": {
    "api_key": "807ac131-57a8-4722-b508-9e1534b63bee",
    "access_key": "AKAP...your-ak...",
    "secret_key": "...your-sk..."
  },
  "model": {
    "endpoint_id": "ep-20260521xxxxxx-xxxxx",
    "fallback_name": "seedance-2-0-260128"
  },
  "defaults": { ... },
  "polling": { ... },
  "asset_library": { ... }
}
```

`config.json` is read by `scripts/upload_asset.py` and `scripts/generate_video.py` directly from the skill root — no env vars, no walk-up search.

**`config.json` contains live secrets** — make sure it stays gitignored:

```bash
echo ".claude/skills/*/config.json" >> .gitignore
```

(The repo's root `.gitignore` already does this; add it to your project if missing.)

---

## 5. Verify

Run a quick upload test against the BytePlus public sample image:

```bash
python3 .claude/skills/seedance-2-0/scripts/upload_asset.py \
  --url https://ark-doc.tos-ap-southeast-1.bytepluses.com/doc_image/r2v_ref_image.png \
  --quiet
```

Expected output (one line, ~10s):

```
asset://asset-XXXXXXXXXXXXXX-XXXXX
```

If you get this, all credentials are wired correctly. Then run a generation:

```bash
python3 .claude/skills/seedance-2-0/scripts/generate_video.py \
  --prompt "a calm tabby kitten yawns at the camera in soft morning light" \
  --duration 4
```

A ~720p mp4 lands in your CWD after 1–3 minutes.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `missing .../config.json` | You haven't copied `config.example.json` to `config.json`, or you copied the skill into a different path |
| `credentials.api_key missing from config.json` | The `api_key` field is empty in `config.json` |
| `[CreateAssetGroup] FAIL HTTP 403 SignatureDoesNotMatch` | `access_key` or `secret_key` is wrong, or copied with whitespace |
| `must sign authorization letter` | Skipped step 2.4 — enable Advanced Creation Rights in the console |
| `[Create] FAIL HTTP 401` on generate | API key is wrong, or expired |
| `[Create] FAIL` mentioning model | Endpoint ID wrong, or endpoint is in a different region |
| Generation `failed` with moderation message on a human-face URL | This is the rule the skill enforces — upload to virtual portrait library first, retry with `asset://` |

---

## What other people see

When someone with this skill installed asks Claude in a new session:

> "Generate a Seedance video of a kitten yawning"

Claude auto-loads `SKILL.md`, follows the rules, runs the scripts. They never need to remember CLI flags — they just describe what they want.

When the input contains a real human face:

> "Animate this photo of my friend"

Claude uploads to the virtual portrait library first (because `SKILL.md` says so), waits for `Active`, then generates with the `asset://` URI. No moderation rejection.
