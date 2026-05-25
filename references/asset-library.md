# Asset Library Reference (Virtual + Real-Human)

Reference for the BytePlus ModelArk private asset libraries used by Seedance 2.0.
There are two libraries — **Virtual Portrait** (AIGC, fictional people) and
**Real-Human Portrait** (likeness of an actual person). Both share auth and
most APIs; they differ in how an asset *group* gets created and what content is
allowed.

Cross-references:

- Working implementation: `../scripts/upload_asset.py` — covers the Virtual
  library end to end (CreateAssetGroup → CreateAsset → poll GetAsset).
- Skill rules and the upload-first contract: `../SKILL.md`.
- Where the resulting `asset://` URI is consumed: `./api.md`
  (`image_url.url`, `video_url.url`, `audio_url.url`).

Source docs (mirrored locally as Playwright dumps):

- Virtual library guide: <https://docs.byteplus.com/en/docs/ModelArk/2333565>
- Real-human library guide: <https://docs.byteplus.com/en/docs/ModelArk/2333589>
- CreateAsset API: <https://docs.byteplus.com/en/docs/ModelArk/2318271>

## 1. Why two libraries?

Seedance 2.0 series **does not accept reference images or videos containing
real human faces uploaded directly** as `image_url`/`video_url`. Quoting the
tutorial verbatim:

> "Seedance 2.0 series models do not support direct upload of reference images
> or videos containing real human faces. A series of solutions are provided to
> make it easier for creatives to use portraits."

The two private libraries are the supported workaround:

| Library | `GroupType` | Contents | Verification |
|---|---|---|---|
| Private Virtual Portrait | `AIGC` (default, only value) | AIGC-generated, fictional likenesses | Content moderation only |
| Private Real-Human Portrait | `LivenessFace` | Likeness of a specific real person you have rights to | One-time real-person H5 liveness check before group creation |

Virtual library content rule (from the guide): "The asset must not resemble
any real human person's portrait, must not be plagiarized or misappropriated,
and must not infringe upon any third party's personality rights, intellectual
property rights, or other legal interests." If the asset is a real face, it
belongs in the real-human library, not the virtual one.

There is also a separate "Trusted Outputs" path: face-containing videos / last
frames generated **by your own account** with Seedance 2.0 (or Dola Seedream
5.0 Lite text-to-image) are auto-trusted as inputs for **30 days** after
generation, with no upload step. Cross-account use is not supported. Modified
or expired outputs are not trusted.

## 2. Shared auth scheme (Signature V4, BytePlus variant)

Both libraries use Signature V4 (HMAC-SHA256). All requests target:

```
POST https://ark.ap-southeast-1.byteplusapi.com/?Action=<Action>&Version=2024-01-01
Host:               ark.ap-southeast-1.byteplusapi.com
Content-Type:       application/json
X-Date:             <YYYYMMDD'T'HHMMSS'Z'>
X-Content-Sha256:   <hex(SHA256(body))>
Authorization:      HMAC-SHA256 Credential=<AK>/<YYYYMMDD>/ap-southeast-1/ark/request, SignedHeaders=content-type;host;x-content-sha256;x-date, Signature=<hex>
```

Signing constants:

- Region: `ap-southeast-1`
- Service: `ark`
- Algorithm: `HMAC-SHA256`
- Signed headers (lowercase, sorted): `content-type;host;x-content-sha256;x-date`

**Critical BytePlus-vs-AWS difference**: the signing-key derivation seeds with
the **raw secret key bytes**, not `"BYTEPLUS" + sk` and not `"AWS4" + sk`. If
your code is copied from an AWS sigv4 helper and prefixes `AWS4`, every request
will return `403 SignatureDoesNotMatch`. The reference implementation in
`scripts/upload_asset.py` (`signing_key()` / `sign()`) does this correctly —
copy from there.

Auth method is AK/SK only (no STS / temp credentials documented for these APIs).
The account's AK must hold `ArkFullAccess` on the project that owns the asset.

## 3. Virtual portrait library — workflow

Three calls. All POST, JSON body, signed as above.

1. **`CreateAssetGroup`** → returns `Result.Id` like `group-20260318033332-7vw4m`.
   Persist this; you can reuse it for any number of `CreateAsset` calls.
2. **`CreateAsset`** with `GroupId`, `URL`, `AssetType` → returns
   `Result.Id` like `asset-20260318071009-abcde`. **Asynchronous** — the asset
   is `Processing` at this point, not yet usable.
3. **`GetAsset`** in a poll loop until `Status == "Active"` (success) or
   `Status == "Failed"` (moderation rejected, URL unreachable, or codec
   failure). `Active` only then is the asset valid for `asset://<id>` lookups.

Status flow: `Processing → Active` (good) or `Processing → Failed` (terminal).
The `URL` you pass must be HTTPS and **fetchable from BytePlus servers** — TOS
pre-signed URLs, S3 presigns, or any public CDN URL are fine; localhost,
private VPC, or expired presigns will land in `Failed`.

## 4. Virtual portrait library — full API list

All take an AK/SK signed POST to
`https://ark.ap-southeast-1.byteplusapi.com/?Action=<Action>&Version=2024-01-01`.
Per-action QPS limits are taken from the guide.

- **`CreateAssetGroup`** (10 QPS)
  - Body: `Name` (req), `Description`, `GroupType` (default & only value
    `AIGC`), `ProjectName` (default `default`).
  - Returns: `{ "Id": "group-..." }`.
  - First-ever call requires the console authorization letter (see §8).
- **`CreateAsset`** (rate limit varies by Advanced Creation Rights tier)
  - Body: `GroupId` (req), `URL` (req, HTTPS), `AssetType` (req,
    `Image`|`Video`|`Audio`), `Name` (≤64 chars, fuzzy-search only — *not*
    used for inference), `ProjectName` (must match the group's project),
    `Moderation.Strategy` (`Default` or `Skip` — `Skip` requires Secure Mode
    off in console; setting `Skip` without that returns an error).
  - Returns: `{ "Id": "asset-..." }`. Asynchronous.
  - Per-asset constraints (single asset):
    - Image: jpeg/png/webp/bmp/tiff/gif/heic/heif; W/H aspect (0.4, 2.5);
      300–6000 px; ≤30 MB.
    - Video: mp4/mov; 480p/720p/1080p; 2–15 s; aspect [0.4, 2.5];
      300–6000 px; total pixels [409600, 2086876]; ≤50 MB; FPS [24, 60].
    - Audio: wav/mp3; 2–15 s; ≤15 MB.
  - Base64 is NOT supported — URL only.
- **`GetAsset`** (100 QPS)
  - Body: `Id`, `ProjectName` (must match the project the asset was created
    in — mismatched `ProjectName` is the most common reason GetAsset 404s on
    a successful CreateAsset).
  - Returns the full asset record including `Status`, `URL` (ModelArk-internal
    TOS link), `AssetType`, timestamps.
- **`GetAssetGroup`** (10 QPS) — by `Id` + `ProjectName`. Returns group meta.
- **`ListAssets`** (10 QPS)
  - Filters: `GroupIds[]`, `Statuses[]`, `Name` (fuzzy), `GroupType`,
    `SortBy` (e.g. `GroupId`), `ProjectName`, plus pagination.
  - Returns paged list of `{Id, GroupId, Status, AssetType, ...}`.
- **`ListAssetGroups`** (10 QPS) — fuzzy `Name` and/or explicit `GroupIds[]`,
  filter by `GroupType`, `ProjectName`, pagination.
- **`UpdateAsset`** (10 QPS) — patch `Name` (and Moderation flags) by `Id`.
- **`UpdateAssetGroup`** (10 QPS) — patch `Name`, `Description` by `Id`.
- **`DeleteAsset`** (10 QPS) — by `Id`.
- **`DeleteAssetGroup`** (5 QPS) — by `Id`. Group must be empty, or you must
  delete its assets first.

Example `CreateAsset` request body:

```json
{
  "GroupId": "group-20260318033332-7vw4m",
  "URL": "https://example.com/image.jpg",
  "AssetType": "Image",
  "Name": "alice-headshot-v1",
  "ProjectName": "default",
  "Moderation": { "Strategy": "Default" }
}
```

Response:

```json
{
  "ResponseMetadata": {
    "RequestId": "20260328000000000000000000000000",
    "Action": "CreateAsset",
    "Version": "2024-01-01",
    "Service": "ark",
    "Region": "ap-southeast-1"
  },
  "Result": { "Id": "asset-20260318071009-abcde" }
}
```

## 5. Real-human portrait library — workflow

The data-plane APIs (`CreateAsset`, `GetAsset`, `ListAssets`, etc.) are
**identical** to the virtual library — same `Action=` names, same endpoint,
same auth. The only difference is **how the group is created**: real-human
groups are minted by a verification flow, not by `CreateAssetGroup`.

Steps:

1. **One-time per account**: in the console (Model Playground → My assets →
   Real Portrait → Manage assets), purchase Advanced Creation Rights and sign
   the authorization letter. Without this, the first call returns "must sign
   authorization letter".
2. **`CreateVisualValidateSession`** (3 QPS) — body `CallbackURL` (req),
   `ProjectName`. Returns `{ BytedToken, H5Link, CallbackURL }`. The H5 link
   is valid for **120 seconds**.
3. End user opens `H5Link`, completes liveness/face verification, gets
   redirected to `CallbackURL?resultCode=10000&...`. `resultCode = 10000`
   means success; any other value means failure (re-call
   `CreateVisualValidateSession` because the H5 link is now invalid).
4. **`GetVisualValidateResult`** (3 QPS) — body `BytedToken`. Returns the
   asset group ID `{ "Result": { "GroupId": "group-..." } }`. This group is
   bound to the verified person.
5. **`CreateAsset`** with `GroupId` (req), `URL`, `AssetType` (`Image` or
   `Video` — same constraints as virtual library). The system compares the
   uploaded image's facial features against the reference image captured
   during liveness; **mismatched faces fail to ingest** with `Status: Failed`.
   You can keep adding new appearances/styles of the *same* verified person to
   the same group without redoing verification.
6. **`GetAsset`** poll until `Status == "Active"`.
7. Use `asset://<asset_id>` as input for Seedance 2.0 generation.

Real-human-only restrictions / notes from the guide:

- "Each asset group can only be associated with one real person."
- Each upload must pass facial-feature comparison against the verification
  reference image. Different person → reject.
- `GroupType` for these groups is `LivenessFace` (visible when filtering via
  `ListAssetGroups`/`ListAssets`).
- Real-person verification confers portrait-rights ownership "at the source"
  — you (or the verified subject) must have rights to upload. The H5 flow is
  the legal consent step.
- API list (real-human):
  `CreateVisualValidateSession`, `GetVisualValidateResult`, `CreateAsset`,
  `GetAsset`, `GetAssetGroup`, `ListAssets`, `ListAssetGroups`,
  `UpdateAsset`, `UpdateAssetGroup`, `DeleteAsset`, `DeleteAssetGroup`.
  Note: there is **no** `CreateAssetGroup` action for real-human — the group
  is created by `GetVisualValidateResult` after a successful H5 session.

## 6. Asset URI scheme

Once `Status == "Active"`, reference the asset in any Seedance generation
request body as:

```
asset://<asset-id>
```

The exact same URI form works for both libraries — the platform resolves
based on the asset's group type. Pass it in the same field a URL would go:

```json
{ "type": "image_url", "image_url": { "url": "asset://asset-20260225023032-gnzwk" } }
{ "type": "video_url", "video_url": { "url": "asset://asset-20260318071009-abcde" } }
{ "type": "audio_url", "audio_url": { "url": "asset://asset-20260410114236-8cdfz" } }
```

For multi-asset prompts, the docs explicitly say: do not refer to assets by
their `Name` — refer to them positionally as `Image N` / `Video N` where N is
the order in the request body.

## 7. Quotas & rate limits

- **Capacity** (storage / asset count) is **shared** between Virtual and
  Real-Human libraries on a single account. You purchase capacity via
  Advanced Creation Rights; specific numbers are tier-dependent and live in
  the Dreamina Seedance 2.0 Advanced Creation Rights purchase guide
  (<https://docs.byteplus.com/en/docs/ModelArk/2377608>).
- **Per-action QPS** (both libraries):
  `CreateAssetGroup` 10, `CreateAsset` (varies by tier),
  `ListAssets`/`ListAssetGroups`/`GetAssetGroup`/`UpdateAsset`/`UpdateAssetGroup`/`DeleteAsset`
  10, `GetAsset` 100, `DeleteAssetGroup` 5,
  `CreateVisualValidateSession` 3, `GetVisualValidateResult` 3.
- **`CreateAsset` per-tier daily/burst limits** are not in the public guide —
  check the Advanced Creation Rights page for your specific tier.
- Trusted-output 30-day window: Seedance 2.0 face videos / last-frame stills
  generated under the same account in the last 30 days are usable as input
  without a library upload (no separate quota — purely a moderation bypass).

## 8. One-time console setup

Before any `CreateAssetGroup` (virtual) or `CreateVisualValidateSession`
(real-human) call works:

1. Go to <https://console.byteplus.com/ark> → Model Playground → My assets.
2. Purchase / activate **Advanced Creation Rights**. The activation page is
   reachable at
   `https://console.byteplus.com/ark/region:ark+ap-southeast-1/openManagement?LLM={}&advancedActiveKey=model`.
3. **Sign the authorization letter** (the consent banner on first visit).
   The virtual-library guide states: "When creating an asset group for the
   first time, you must sign an authorization letter in the console."
4. If you intend to use `Moderation: { Strategy: "Skip" }` you must
   *additionally* turn off Secure Mode under My assets → Manage assets.
   Important caveats from the doc:
   > "Console asset management will be permanently disabled… You will no
   > longer be able to authorize real-human portrait assets to other users…
   > This operation is irreversible."
   Do not flip Secure Mode off unless you've read those caveats.

## 9. Common errors

- **`403 SignatureDoesNotMatch`** — signing bug. Check, in order:
  1. Signing-key derivation uses raw `sk` bytes, **not** `"BYTEPLUS"+sk` or
     `"AWS4"+sk`.
  2. `X-Date` is `YYYYMMDD'T'HHMMSS'Z'` (basic ISO 8601, with the literal
     `T` and `Z`); `Credential` date is the matching `YYYYMMDD`.
  3. `X-Content-Sha256` is hex-lowercase SHA-256 of the *exact* JSON body
     bytes you send (no trailing newline, no re-encoding).
  4. `SignedHeaders` is exactly `content-type;host;x-content-sha256;x-date`,
     all lowercase, sorted. Canonical headers must use the same lowercase
     names with values trimmed.
- **"must sign authorization letter"** — console step §8.3 is pending. No
  retry will fix this; sign in the console first.
- **`AccessDenied` / `NoPermission`** — the AK either lacks `ArkFullAccess`
  on the project, or Advanced Creation Rights aren't activated for the
  project you're targeting. Check the AK's IAM policy and the
  `ProjectName` you're sending.
- **`CreateAsset` succeeds but `GetAsset` 404s** — `ProjectName` mismatch
  between Create and Get. Both must match the `ProjectName` of the parent
  group (defaulting to `default` everywhere is the simplest fix).
- **`GetAsset` stays `Processing` forever / lands `Failed`** — most common
  causes: (a) `URL` not HTTPS-reachable from BytePlus (private network,
  expired presign, 4xx/5xx, redirect loops); (b) content moderation rejected
  the asset (NSFW, real face in a virtual group, IP infringement);
  (c) face-mismatch in a real-human group (not the verified person).
  Re-upload with a fresh URL after fixing the cause. The `Failed` state is
  terminal — `GetAsset` won't change back.
- **Real-human `CreateAsset` rejects an image** — facial-feature
  comparison failed. Either the image is of a different person from the
  verification, or the face is too occluded/low-quality for the comparator.
  Re-shoot or re-verify with a fresh `CreateVisualValidateSession`.
- **`CreateVisualValidateSession` H5 link expired** — 120-second TTL. Mint a
  new session, don't try to reuse a stale `BytedToken`.
