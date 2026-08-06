# Gaze portrait

The portrait in the homepage header turns to face the cursor. It runs in one of
two modes, chosen automatically:

| Mode | What it needs | How it looks |
| --- | --- | --- |
| `transform` | one still photo | the photo tilts in 3D toward the cursor, pupils track it |
| `atlas` | a sprite sheet of head-turn frames, filmed or synthesised | your head turns and your eyes move — both axes |

With no assets at all it draws an inline SVG placeholder so the interaction is
visible.

The site currently runs in **`atlas` mode on a synthesised atlas** — 33 frames
warped out of the single still by `scripts/synth-gaze-atlas.py`, so the face
turns and the eyes move without anyone filming anything. `me.jpg` stays as the
no-JS and pre-load fallback. Real footage (step 2) still beats it.

Credit: the sprite-atlas approach follows
[gazeportrait](https://github.com/agenticnotetaking/gazeportrait) (MIT), which
does the same trick with a canvas. This implementation uses a CSS sprite
instead, adds vertical tracking, and falls back to a single photo.

## Step 1 — a still photo (5 minutes)

Drop a square headshot in `public/portrait/` and point the component at it:

```astro
<GazePortrait src="/portrait/me.jpg" alt="Rehmanali Momin" />
```

That alone gives you the 3D tilt. To also track the pupils you have to tell it
where your eyes are, as percentages of the image:

```astro
<GazePortrait
  src="/portrait/me.jpg"
  eyes
  eyeLeft={[38, 43]}
  eyeRight={[62, 43]}
  pupilSize={5}
/>
```

Open the image, read off the eye centres as % of width/height, and nudge until
they sit right.

**Pupils are off by default for photos, and should usually stay off.** The
overlay draws opaque dots, which only works when the underlying eyes are blank
(as in the placeholder). Over a real photo the actual irises are still there, so
you get a doubled, slightly-wrong eye — worse than no tracking. Glasses make it
worse again. Real eye movement needs an atlas (step 1b or 2), not an overlay.

### Preparing the photo

`public/portrait/me.jpg` was cropped from a 1254x1254 source with:

```python
side, left, top = 1100, 70, 50          # 1100px box, offset into the original
crop = im.crop((left, top, left + side, top + side))
crop.resize((512, 512), Image.LANCZOS).save(
    "public/portrait/me.jpg", quality=88, optimize=True, progressive=True)
```

Two things drove those numbers. The frame is a **circle**, so the head has to
fit inside the inscribed circle or the hair clips at the edges — check that
every head landmark's distance from the crop centre is less than `side / 2`.
And the eyes want to land around 42% of the height; centred vertically reads as
too much forehead. 512px covers the 168px frame at 3x DPR; the source PNG was
2.1 MB, versus 42 KB out.

## Step 1b — synthesise the head turn from that one photo

This is what's live. It fakes the three cues the eye actually reads as a head
turn, from a single still:

```bash
pip install numpy pillow mediapipe
python3 scripts/synth-gaze-atlas.py --photo original.png
```

Writes `public/portrait/atlas.{webp,json}` (11 yaw x 3 pitch = 33 frames,
~260 KB) and the component switches to atlas mode on the next build.

**The head moves.** The head is segmented, the backdrop behind it is
reconstructed by pyramid normalised convolution, and the head is pivoted about
the neck over that reconstruction — full travel at the crown, none at the jaw,
which is how a real head moves. Without the reconstruction the head drags a
hole behind it.

**Feature slide.** Under rotation a point at depth `z` moves by `z·sin(θ)`, so
features are displaced by a depth profile peaking at the nose and falling to
zero at the face edge.

**Real iris movement.** The eye aperture is refilled with sclera and the actual
iris is composited back at an offset, clipped to the eyelid polygon. The eyes
that move are his own irises — which is why the opaque-dot overlay stays off.

Five things worth knowing if you re-tune it. Each was a visible defect first:

- Use a **parabolic** depth profile, not the cylinder's `sqrt(1-u²)`. The sqrt's
  gradient is infinite at the face edge, which stretches pixels there without
  bound and smears the ear and sideburn.
- The inpaint pyramid must run **down to 1×1**. Stop earlier and the coarse
  cells covering the head are entirely hole — zero valid weight, so they fill
  with black and that propagates back down as a dark blob.
- Reconstruct the backdrop from **true background pixels only**, eroded. Filling
  from "everything except the head" averages in the dark hair fringe and the
  backdrop comes out grey.
- The silhouette moves by the **pivot only**, not the pivot plus the feature
  slide. Displacing the mask by both drags the jaw ~18px off the static neck and
  opens a pale band under the chin. For the same reason the backdrop hole is
  gated by the pivot falloff — the head only ever vacates above the neck.
- Downscale frames with **BOX, not LANCZOS**. The composite puts near-black hair
  against a smooth reconstructed backdrop; LANCZOS overshoots that step below
  zero, clips to black, and rings a hard outline around the whole head.

Keep `--max-yaw` under ~25 — nothing here can invent the far side of a face. And
this only works over a plain, smooth backdrop; a busy one will not reconstruct.

The atlas frames carry the warp, and the component adds **half** of the normal
CSS tilt on top of them. The warp alone is legible but understated at 168px; the
perspective is what sells it as a turn rather than a slide. Full strength would
double-count the rotation.

Crop defaults match `me.jpg`, so the atlas and the still stay registered. Pass
the same `--crop-*` values if you change one.

## Step 2 — the real head turn (30 minutes)

This is the one worth doing. You need a short video of your head sweeping
left to right.

**Shooting it.** Phone on a tripod or propped up, camera still, head centred in
frame. Sweep once from looking hard left to looking hard right over about four
seconds, at an even pace, **keeping your eyes on the lens the whole way** —
that's what makes it feel like the portrait is watching you rather than looking
past you. Even, flat lighting matters more than resolution. Don't move closer or
further from the camera.

No footage? Feed a single portrait to an image-to-video model (Kling, Runway,
Veo) prompting a smooth left-to-right head turn, and use the result. Quality is
hit and miss, but it's a fast way to see the effect with your own face.

**Building the atlas.** Needs `ffmpeg` and Pillow:

```bash
brew install ffmpeg
pip install pillow
```

First, find the clean sweep:

```bash
python3 scripts/build-gaze-atlas.py sheet turn.mp4
open .gaze-work/contact-sheet.jpg
```

Every frame is numbered. Find where the sweep starts and ends — ignore the lead
in and out — and note the two frame numbers. Then:

```bash
python3 scripts/build-gaze-atlas.py atlas turn.mp4 --start 118 --end 264
```

That writes `public/portrait/atlas.webp` and `atlas.json`. Nothing to wire up:
the component detects the manifest at build time and switches to atlas mode.
Reload and your head follows the cursor.

### Framing

Phone footage is portrait, and a full-width square crop of it leaves your head
small with a lot of headroom. `--zoom` tightens the crop and `--crop-y` places
it vertically:

```bash
python3 scripts/build-gaze-atlas.py sheet turn.mp4 --zoom 1.5 --crop-y 0.18
```

Pass the same two flags to `sheet` and `atlas` — the contact sheet is your
preview of the crop, so tune them there first.

Don't over-zoom: your head *translates* across the frame as it turns, so a crop
tight enough to fill the cell at centre will clip the extremes of the sweep.
Leave margin on the left and right.

Useful flags:

- `--reverse` — the sweep runs right to left
- `--zoom 1.5 --crop-y 0.18` — tighten and place the crop
- `--grid 7 --count 49` — grid width and how many frames to sample
- `--size 256 --quality 78` — shrink the atlas if it's over ~400 KB
- `--out public/portrait` — where to write

Frames land in `.gaze-work/` (gitignored) and are reused between the two
commands, so re-running `atlas` with a different range is instant.

## Step 3 — vertical tracking (optional)

A single sweep is horizontal only: cursor height falls back to a couple of
pixels of parallax. For real up/down tracking, film **one sweep per head
height** — chin up, level, chin down — then assemble them into a 2D grid where
each row is a pitch and each column a yaw:

```bash
# get START/END for each clip from `sheet` first
python3 scripts/build-gaze-atlas.py atlas2d \
  --sweep up.mp4:41:160 \
  --sweep level.mp4:38:155 \
  --sweep down.mp4:44:158 \
  --cols 7 --zoom 1.25
```

Order the `--sweep` flags **top to bottom** — looking up first, looking down
last. That writes `"axis": "yaw-pitch"`, and the component maps cursor x to the
column and cursor y to the row.

Three rows is plenty; the spring smoothing hides the coarseness. Keep your
distance from the camera identical across the three clips, or the portrait will
visibly jump size as it crosses a row boundary.

## Component reference

`src/components/GazePortrait.astro`

| Prop | Default | Notes |
| --- | --- | --- |
| `src` | — | still portrait; omit for the SVG placeholder |
| `manifest` | auto | atlas manifest URL; auto-detected at build time |
| `size` | `168` | rendered px, square |
| `maxYaw` | `16` | degrees of turn at full horizontal deflection |
| `maxPitch` | `11` | degrees of tilt at full vertical deflection |
| `eyes` | on for placeholder | overlay tracking pupils |
| `eyeLeft` / `eyeRight` | `[37,44]` / `[63,44]` | eye centres, % of frame |
| `pupilSize` | `5.5` | pupil diameter, % of frame |

## Behaviour notes

- Gaze direction is normalised against the space available on each side, so it
  reaches full deflection at the viewport edges even though the portrait sits
  well off-centre. Normalising against half the viewport clips the range.
- The head leans in slightly as the cursor approaches (`gain` 0.8→1.0), but
  proximity deliberately doesn't dominate: how far the head turns should track
  *where* the cursor is.
- Movement is spring-smoothed, and the rAF loop stops once it settles rather
  than burning a frame budget while idle.
- After ~2.6s without pointer movement it drifts in a slow figure-eight, so the
  portrait never looks frozen. Touch devices get the drift immediately.
- Atlas frame selection has a 0.55-cell deadband so a cursor parked on a cell
  boundary can't strobe between two frames.
- `prefers-reduced-motion: reduce` disables all of it and holds the neutral
  middle frame.
- Without JS the plain `<img>` (or the SVG) still renders.
