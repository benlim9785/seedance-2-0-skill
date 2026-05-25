# Seedance 2.0 Prompt Guide

Condensed reference for writing `--prompt` text for BytePlus ModelArk Seedance 2.0 / 2.0 Fast video generation. Source: https://docs.byteplus.com/en/docs/ModelArk/2222480

## 1. Prompt structure

Seedance 2.0 follows natural language logic. The BytePlus guide specifies three flexible elements (no rigid order required); combine as needed:

1. **Subject + Action** — "the logical foundation. Clearly define `who` is performing `what action`."
2. **Scene / Style** — "Define the overall tone by describing the spatial background, lighting details, or specific visual styles."
3. **Audio cues** — "Advanced instructions can include scene or ambient sound effects to achieve an immersive, synchronized audiovisual output."

Recommended writing order in practice: `subject -> action -> scene -> camera/shot -> lighting/style -> audio`. The model handles natural-language flow, so write in plain prose rather than tag lists.

For text-rendering scenes (slogans, subtitles, speech bubbles) the guide gives explicit templates:

- Slogan: `[Text Content] + [Timing] + [Positioning] + [Entrance/Appearance Style], [Visual Attributes (Color, Font Style)]`
- Subtitles: `Display subtitles at the bottom-center with the text. The subtitles must be perfectly synchronized with the audio rhythm and pacing.`
- Speech bubbles: `[Character] says, "[Dialogue]." Speech bubbles appear around the character containing the spoken text.`

## 2. Supported languages

- **Seedance 2.0 / 2.0 Fast**: English plus Japanese, Indonesian, Spanish, Portuguese (and Korean dialogue is shown working in the official examples).
- **Seedance 1.5 / 1.0 series**: English only.

The BytePlus prompt-guide page itself only states "The model performs best with standard English lexicon" for text-rendering. Multilingual support is documented on the model overview pages, not this prompt guide.

## 3. Inline parameter syntax

Both methods are supported by the ModelArk Seedance API and may be combined; inline flags in the prompt text override top-level body params.

```
--resolution 720p --ratio 16:9 --duration 5 --seed 11 --camerafixed false --watermark true
```

Inline form (appended to prompt):

```
A golden retriever running through a sunlit meadow, slow motion --resolution 1080p --ratio 16:9 --duration 5 --seed 42
```

See `api.md` for the full parameter list, allowed values per model variant, and which params can only be set at top-level.

## 4. Multimodal reference cues

When the request carries multiple reference images / videos / audio assets, **upload them in the desired sequence** and refer to them in the prompt text as:

- `Image 1`, `Image 2`, ... `Image N`
- `Video 1`, `Video 2`, ... `Video N`
- (audio follows the same `Audio N` convention)

Verbatim from the guide: *"If your creative process requires a specific order (for example for sequential motion), please upload your images in the desired sequence. You can then use specific identifiers in your prompt for precise control: Refer to Image 1, Image 2, ... Image N to accurately map each reference to your instructions."*

Reference templates the guide provides:

- Subject: `Refer to / Extract / Combine / Use the [Subject] from [Image N] to generate [Scene Description], maintaining consistent [Subject] features.`
- Multi-image: `Refer to / Extract / Combine / Follow the [Description of referenced elements] from [Image N] to generate [Scene Description], while maintaining the consistency of [Referenced Elements].`
- Motion: `Refer to the [Motion Description] from [Video N] to generate [Scene Description], keeping the motion details consistent.`
- Camera motion: `Refer to the [Camera Movement Description] from [Video N] to generate [Scene Description], keeping the scene consistent.`
- VFX: `Refer to the [VFX Effects Description] from [Video N] to generate [Scene Description], keeping the special effects consistent.`
- Edit (add/remove/modify): `At [Timestamp] and [Spatial Location] of [Video N], add [...]` / `Remove [...] from [Video N], keeping the rest unchanged.` / `Replace [...] in [Video N] with [...]`.
- Extend: `Extend [Video N] forward/backward + [Description]` or `Generate content before/after [Video N] + [Description]`.
- Track concat: `[Video 1] + [Transition Description] + followed by [Video 2] ...` (max 3 clips, total <= 15 s).

## 5. Camera vocabulary

The BytePlus guide does not enumerate a closed vocabulary — it expects natural language and demonstrates the following terms in its example prompts:

- Shot sizes: `close-up`, `medium close-up`, `medium shot`, `over-the-shoulder shot`
- Movements: `push in`, `pulls back`, `pans right`, `cut to`, `cuts back`, `360° rotate`, `tracking`, `first-person diving perspective`
- Composition cues: `frame composition`, `aerial corridor`, `the camera follows`, `the shot switches`

Use these phrasings directly. Combine multiple beats with explicit transitions ("then", "cut to", "the camera then ...").

## 6. Lighting and style vocabulary

Again no closed list; example prompts use:

- Style tags: `Hand-drawn comic style`, `3D cyberpunk sci-fi animation style`, `time-lapse`, `warm colored tone`, `warm-toned home setting`, `neon-drenched futuristic metropolis`
- Lighting / mood: `vibrant dawn`, `vast starry night`, `friendly and joyful atmosphere`, `intense high-energy`

Place the style descriptor at the start (e.g. `Hand-drawn comic style: ...`) or as a closing clause (e.g. `The entire piece adopts a 3D cyberpunk sci-fi animation style.`).

## 7. Common pitfalls

From the guide's "Best Practices" section (text rendering, but applies generally):

- **Use common vocabulary** — high-frequency words render more reliably than obscure ones.
- **Avoid rare or obscure words** — "dictionary-deep" terms cause inconsistencies.
- **Minimize special symbols** — limit non-standard punctuation; it degrades font fidelity and can confuse the parser.
- **Identify reference objects clearly** — vague references ("that thing in the picture") fail; always say `Image 1`, `the girl from Image 2`, `the logo from Image 1`, etc.
- **Don't contradict your references** — if you say "use the composition of Image 1" then describe a different composition, the output drifts.
- **For video editing, be explicit about what stays unchanged** — e.g. `keeping the rest of the video content unchanged`, `with all original motions and camera work preserved`.

## 8. Example prompts (verbatim)

Text + image-to-video (slogan rendering):

```
Hand-drawn comic style: Three people are sitting around a table enjoying the fried chicken shown in Image 1, with a friendly and joyful atmosphere. The frame then gradually blurs, and the text "Bite""Laugh" Seedance" in order appears in the center of the screen.
```

Image-to-video with voiceover + subtitles:

```
I2V: A time-lapse of a mountain landscape transitioning from a vast, starry night to a vibrant dawn. Voiceover: A deep, serene male voice says: 'In the vast silence of the cosmos, our world is but a fleeting moment. Yet, within it, life defiantly thrives.' > Text Integration: Render the narration as subtitles at the bottom-center. Subtitles must be perfectly synchronized with audio timing.
```

Multi-image product reference:

```
Use the cameras featured in Image 1, Image 2 and Image 3. Replace the original background with a white one, and place the cameras on a white table. The shooting lens first focuses on the cameras in close-up, then slowly rotates 360° with the cameras as the main subject, clearly displaying the front, sides and back of each camera.
```

Multi-element scene composition:

```
The scene is set in the restaurant from image 4 with people coming and going. The girl from image 1, wearing the clothes from image 2, is organizing the items on the counter. The boy, a customer, from image 3 approaches her to ask for her contact information. The logo from image 5 remains in the bottom right corner throughout.
```

Video-reference (motion transfer):

```
Refer to the character movements and shot language in Video 1 to create a fight scene with the character from Image 2 on the left and the character from Image 1 on the right. Include intense background music.
```

## 9. Length recommendation

The BytePlus guide does not state a numeric length sweet spot. The provided examples cluster around **40-120 words** (one to three sentences for simple T2V; up to a short paragraph for multi-shot or multi-reference scenes). Stay within that range: long enough to specify subject, action, scene, and camera, short enough to avoid contradictions.

## 10. Patterns from in-house test runs

Distilled from a corpus of generated samples critiqued by VLM. These are *high-level* tendencies, not absolute rules — but they recur across most use cases.

### What renders reliably (don't waste prompt budget on these)
Camera moves (dolly-in, push-in, slow arc, tracking, drone push-in), shallow DOF / bokeh, golden-hour / rim / anamorphic lens flares, single-source ambient beds (rain, wind, birdsong, gulls, paw steps), warm/cool color grades, lens types (35mm, anamorphic widescreen). Specify these once and trust them.

### What drifts and needs explicit guarding

- **Reference labels override reference visuals.** If the prompt calls a Siberian Husky a "Shiba Inu", or a grey Mustang coupe a "red convertible", the model trusts the *text label* over the image and substitutes accordingly. Always describe the reference faithfully (breed, color, pattern, body type, eye color) before adding any creative variation.

- **Anatomy and repeated geometry.** Limbs, paws, fingers, handlebars, hammers, lanterns, seagull wings — anything with countable parts — duplicates, merges, melts, or stretches during motion. Counter with explicit counts and negatives ("exactly four legs, no extra hind-leg segments"; "five distinct fingers per hand, no fused digits"; "single clean handlebar"). Tracking shots are the worst offenders — fur and limbs warble more under camera motion than in static frames.

- **Material identity on close-ups.** "Ceramic mug" can render as a glass-ceramic hybrid with floating ice. Plain objects pick up unprompted attributes. Spell out material ("100% solid opaque glazed ceramic, no glass body, no ice") and forbid the most likely substitution.

- **Audio layers drop unless enumerated, AND unprompted music appears.** Prose lists deliver one or two of N sounds. Format audio as a numbered list with timing cues in its own paragraph at the end. *Also forbid music explicitly* — the model frequently injects orchestral score over diegetic-only scenes ("Audio: diegetic only, no orchestral music, no score"). Any non-ambient sound needs an on-screen anchor: a bellows whoosh without a visible bellows just floats.

- **Text rendering hallucinates.** Signage, book spines, license plates, typewriter pages, equipment labels render as plausible-looking gibberish ("OOOPIE", warped "Panamera turbo"). Either follow §1's slogan/subtitle template with explicit English text, or blanket-forbid: "all signage / plates / book spines blurred or blank, no rendered text". Reference plate text (e.g. "preserve plate CVC-911") rarely survives intact.

- **first_last_frame requires the SAME scene.** Two stills of different mountains, valleys, or vantages produce a hard cut at midpoint with a flash, not a tween. The two refs must depict identical geography from an identical camera position, varying only in lighting / time of day. If you don't have a true day-night pair of one scene, don't use first_last_frame.

- **Long durations swap composition.** At 8s+, the model can change vantage or insert a hard cut mid-clip. Lock continuity: "same geometry across all N seconds, only lighting and camera change; no cuts, no morphs". Replace soft camera language ("subtle parallax push-in") with measurable directives ("continuous slow forward dolly t=0 → t=N at constant speed", "fully locked tripod, zero pan/tilt/zoom").

- **Multi-shot continuity collapses into hard cuts and prop swaps.** Three-shot sequences shift sun position, palette, wardrobe, and even props (ice axe → trekking poles, printed bandana → paisley) between cuts. Add explicit "smooth interpolated transitions, no hard jump cuts; sun position fixed; identical mountain skyline / vegetation; identical wardrobe pattern across all shots." Crossfade audio: "no abrupt volume jumps between shots."

- **Multi-reference scenes leak unrelated geometry.** When a coastal-road reference happens to contain desert rock in the corner, that desert bleeds into the output. Counter with explicit exclusion: "pure ocean cliffside only — no desert rock, no sandstone formations". And: invented props appear (extra books, fountain pens, papers); close with "only the listed objects are present on the desk, no other items".

- **Background motion does not propagate from foreground motion.** Hair lifts in wind while leaves and cloth stay frozen. State the propagation: "trees and foliage behind sway in the same breeze that lifts her hair".

- **Expression and gesture onset bunches at the end.** "A soft smile forming as …" delivers a rest pose for 80% of the clip and the smile in the last second. Pin timing windows ("begins at ~1s, fully visible by ~3s") instead of "gradually" / "subtle" / "forming".

- **Tools mid-action drop their continuity.** Hammers stop swinging, smiths switch hands holding tongs, drivers vanish from convertibles. Anchor: "tongs remain in the same hand throughout, no hand-switching"; "driver remains visible in the convertible throughout the aerial pullback"; "hammer in continuous swinging motion from t=0 to t=3, then sets down hammer and lifts horseshoe with tongs".

### Three principles that pay off

1. **Numbers are sticky.** "Exactly one", "exactly four" hold better than qualitative descriptions.
2. **Negative clauses help.** Forbidding the most likely failure mode is more effective than only describing success — "no orchestral music", "no glass body", "no jump cuts", "no rendered text".
3. **Timing windows beat soft adverbs.** "Between 0:02 and 0:04" beats "slowly" or "gradually".

### Reference-driven use cases: the ground rule

Before writing the creative prompt, *describe the reference image factually*. If the image shows a husky, your prompt must say "the reddish-brown husky from Image 1" — not "the Shiba" or "the dog" or "the same animal". The model will obediently substitute whatever the text says, so the text and the visual must agree.

## 11. See also

- `./api.md` — full parameter reference (resolution, ratio, duration, seed, camerafixed, watermark, model variants, top-level vs inline).
- `./asset-library.md` — how uploaded image / video / audio assets map to the `Image 1`, `Video 1`, `Audio 1` identifiers used in prompts.
