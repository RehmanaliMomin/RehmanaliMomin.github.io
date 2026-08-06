#!/usr/bin/env python3
"""Synthesise a head-turn atlas from ONE still portrait — no video needed.

`build-gaze-atlas.py` needs footage of you actually turning your head. This
gets most of the way there from a single photo, by faking the three things the
eye reads as a head turn:

1. **The head moves.** The head is segmented, the backdrop behind it is
   reconstructed, and the head is then pivoted about the neck over that
   reconstruction — full travel at the crown, none at the jaw, which is how a
   real head moves. Without the reconstruction the head would drag a hole
   behind it.

2. **The features slide.** Under rotation a point at depth z moves by
   z*sin(theta), so features are displaced by a depth profile peaking at the
   nose and falling to zero at the face edge.

3. **The eyes move.** The eye aperture is refilled with sclera and the actual
   iris is pasted back at an offset, clipped to the eyelid polygon. The moving
   eyes are the subject's own irises, not dots drawn on top.

Needs mediapipe's face landmarker (478 points, irises included) and its
multiclass selfie segmenter; both download on first run.

    pip install numpy pillow mediapipe
    python3 scripts/synth-gaze-atlas.py --photo original.png

Writes public/portrait/atlas.{webp,json} with axis "yaw-pitch", which the
component picks up at build time. Crop defaults match public/portrait/me.jpg,
so the atlas and the still fallback stay registered with each other — pass the
same --crop-* values you used for the still if you change them.

Limits: it cannot invent the far side of a face, so keep --max-yaw under ~25.
A plain, smooth backdrop reconstructs convincingly; a busy one will not.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.request
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    sys.exit("needs numpy + pillow: pip install numpy pillow")

MODELS = {
    "face": ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/1/face_landmarker.task"),
    "seg": ("https://storage.googleapis.com/mediapipe-models/image_segmenter/"
            "selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite"),
}
# Segmenter categories.
BACKGROUND, HAIR, BODY_SKIN, FACE_SKIN, CLOTHES, ACCESSORY = range(6)

LID = {
    "left": [33, 246, 161, 160, 159, 158, 157, 173, 133, 155, 154, 153, 145, 144, 163, 7],
    "right": [362, 398, 384, 385, 386, 387, 388, 466, 263, 249, 390, 373, 374, 380, 381, 382],
}
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379,
        378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127,
        162, 21, 54, 103, 67, 109]
IRIS = {"left": 468, "right": 473}


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fetch(kind: str, path: Path) -> Path:
    if not path.is_file():
        print(f"downloading {kind} model -> {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(MODELS[kind], path)
    return path


def analyse(photo: Path, work_img: "Image.Image", cache: Path):
    """Face landmarks on the original, category mask on the cropped working image."""
    try:
        import mediapipe as mp
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision
    except ImportError:
        sys.exit("needs mediapipe: pip install mediapipe")

    img = Image.open(photo).convert("RGB")
    W, H = img.size
    fopts = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(
            model_asset_path=str(fetch("face", cache / "face_landmarker.task"))),
        num_faces=1)
    with vision.FaceLandmarker.create_from_options(fopts) as fl:
        res = fl.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(img)))
    if not res.face_landmarks:
        sys.exit("no face detected in the photo")
    pts = np.array([[p.x * W, p.y * H] for p in res.face_landmarks[0]])

    sopts = vision.ImageSegmenterOptions(
        base_options=mp_python.BaseOptions(
            model_asset_path=str(fetch("seg", cache / "selfie_multiclass.tflite"))),
        output_category_mask=True)
    with vision.ImageSegmenter.create_from_options(sopts) as sg:
        sres = sg.segment(mp.Image(image_format=mp.ImageFormat.SRGB,
                                   data=np.asarray(work_img)))
    # The category mask carries a trailing singleton axis.
    cat = np.squeeze(np.asarray(sres.category_mask.numpy_view()))
    return pts, cat, (W, H)


def pool(a):
    h, w = a.shape[:2]
    h, w = h // 2 * 2, w // 2 * 2
    a = a[:h, :w]
    if a.ndim == 3:
        return a.reshape(h // 2, 2, w // 2, 2, a.shape[2]).mean((1, 3))
    return a.reshape(h // 2, 2, w // 2, 2).mean((1, 3))


def upscale(a, shape):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return np.asarray(im.resize((shape[1], shape[0]), Image.BILINEAR)).astype(np.float32)


def inpaint(img, hole):
    """Pyramid normalised convolution: fill `hole` from the valid pixels.

    The pyramid must run all the way down to 1x1. Stopping early leaves coarse
    cells that are entirely hole — they have zero valid weight, fill with black,
    and that propagates back down as a dark blob over the whole region.
    """
    valid = 1.0 - np.clip(hole, 0, 1)
    pyr = [(img * valid[..., None], valid)]
    while min(pyr[-1][1].shape) > 1:
        im, w = pyr[-1]
        pyr.append((pool(im), pool(w)))

    filled = None
    for im, w in reversed(pyr):
        cur = im / np.maximum(w, 1e-6)[..., None]
        if filled is not None:
            cur = np.where(w[..., None] > 1e-3, cur, upscale(filled, w.shape))
        filled = cur
    v = valid[..., None]
    return img * v + filled * (1 - v)


def grow(mask_u8: "Image.Image", reps: int, size: int, blur: float):
    out = mask_u8
    for _ in range(reps):
        out = out.filter(ImageFilter.MaxFilter(size))
    return np.asarray(out.filter(ImageFilter.GaussianBlur(blur))).astype(np.float32) / 255


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--photo", required=True, help="full-resolution source portrait")
    ap.add_argument("--out", default="public/portrait")
    ap.add_argument("--cache", default=".gaze-work", help="where models are kept")
    ap.add_argument("--crop-side", type=int, default=1100)
    ap.add_argument("--crop-left", type=int, default=70)
    ap.add_argument("--crop-top", type=int, default=50)
    ap.add_argument("--cols", type=int, default=11, help="yaw steps")
    ap.add_argument("--rows", type=int, default=3, help="pitch steps")
    ap.add_argument("--cell", type=int, default=320)
    ap.add_argument("--work", type=int, default=600, help="warp resolution")
    ap.add_argument("--max-yaw", type=float, default=22.0)
    ap.add_argument("--max-pitch", type=float, default=13.0)
    ap.add_argument("--depth", type=float, default=0.95,
                    help="nose protrusion as a fraction of face half-width")
    ap.add_argument("--head-shift", type=float, default=16.0,
                    help="px the crown travels at full yaw, at --work scale")
    ap.add_argument("--head-lift", type=float, default=5.0,
                    help="px the crown travels vertically at full pitch")
    ap.add_argument("--iris-x", type=float, default=7.0, help="iris travel px at --work")
    ap.add_argument("--iris-y", type=float, default=2.4)
    ap.add_argument("--quality", type=int, default=80)
    ap.add_argument("--debug", action="store_true", help="also write the backdrop fill")
    args = ap.parse_args()

    photo, cache = Path(args.photo), Path(args.cache)
    side, left, top = args.crop_side, args.crop_left, args.crop_top
    WORK = args.work

    src = Image.open(photo).convert("RGB")
    SW, SH = src.size
    if left + side > SW or top + side > SH:
        sys.exit(f"crop {side}px at ({left},{top}) falls outside the {SW}x{SH} photo")
    base_img = src.crop((left, top, left + side, top + side)).resize(
        (WORK, WORK), Image.LANCZOS)
    BASE = np.asarray(base_img).astype(np.float32)

    pts, cat, _ = analyse(photo, base_img, cache)
    S = WORK / side

    def tw(p):
        return ((p[0] - left) * S, (p[1] - top) * S)

    ov = np.array([tw(p) for p in pts[OVAL]])
    CX, CY = (ov[:, 0].min() + ov[:, 0].max()) / 2, (ov[:, 1].min() + ov[:, 1].max()) / 2
    RA, RB = (ov[:, 0].max() - ov[:, 0].min()) / 2, (ov[:, 1].max() - ov[:, 1].min()) / 2
    CHIN = ov[:, 1].max()
    DEPTH, DEPTH_Y = RA * args.depth, RB * args.depth * 0.75

    print(f"photo {SW}x{SH} | crop {side}@({left},{top}) | work {WORK}px")
    print(f"face centre ({CX:.1f},{CY:.1f}) half {RA:.1f}x{RB:.1f} chin y={CHIN:.1f}")
    for c, n in ((BACKGROUND, "background"), (HAIR, "hair"), (FACE_SKIN, "face"),
                 (CLOTHES, "clothes")):
        print(f"  segment {n:10s} {(cat == c).mean() * 100:5.1f}%")

    yy, xx = np.mgrid[0:WORK, 0:WORK].astype(np.float32)
    # Head pivots about the neck: full travel at the crown, none at the jaw.
    NECK_Y, PIVOT = CHIN + 0.03 * WORK, 0.25 * WORK
    VFALL = smoothstep(np.clip((NECK_Y - yy) / PIVOT, 0.0, 1.0))

    # --- head layer + reconstructed backdrop -----------------------------
    head_raw = np.isin(cat, [HAIR, FACE_SKIN, ACCESSORY])  # accessory = glasses
    head_im = Image.fromarray((head_raw * 255).astype(np.uint8))
    # Moving layer, grown slightly past the hair so it covers the ring the
    # backdrop substitution leaves behind — otherwise a light rim haloes the head.
    HEAD = grow(head_im, 1, 7, 2.0)
    # The hole to replace with backdrop is dilated well past the hair; filling
    # against a feathered edge averages in dark hair and greys the backdrop.
    # Gated by VFALL, because the head only ever vacates ABOVE the neck. Without
    # the gate the hole replaces the neck too, and the head's feathered edge and
    # the body restore don't sum to 1 there — leaving a pale band under the chin.
    HOLE = grow(head_im, 4, 11, 1.0) * VFALL

    # Reconstruct from TRUE backdrop pixels only, eroded so no subject edge leaks.
    bgm = Image.fromarray(((cat == BACKGROUND) * 255).astype(np.uint8))
    for _ in range(2):
        bgm = bgm.filter(ImageFilter.MinFilter(9))
    BACKDROP = inpaint(BASE, 1.0 - np.asarray(bgm).astype(np.float32) / 255.0)

    BG = BASE * (1 - HOLE[..., None]) + BACKDROP * HOLE[..., None]
    # The dilated hole eats into the neck, which then shows as a pale crescent
    # under the jaw once the head moves off it. Put body and clothes back.
    lower = Image.fromarray((np.isin(cat, [BODY_SKIN, CLOTHES]) * 255).astype(np.uint8))
    LOWER = np.asarray(lower.filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) / 255
    BG = BG * (1 - LOWER[..., None]) + BASE * LOWER[..., None]
    if args.debug:
        Image.fromarray(np.clip(BG, 0, 255).astype(np.uint8)).save("gaze-backdrop.png")
        print("wrote gaze-backdrop.png")

    # Feature slide fades out before the hair, so it deforms the face, not the head.
    rho = np.sqrt(((xx - CX) / (RA * 1.18)) ** 2 + ((yy - CY) / (RB * 1.18)) ** 2)
    MASK = 1.0 - smoothstep((rho - 0.70) / (1.18 - 0.70))

    # --- eyes -------------------------------------------------------------
    eyes = []
    for name in ("left", "right"):
        c = tw(pts[IRIS[name]])
        ring = np.array([tw(p) for p in pts[IRIS[name] + 1: IRIS[name] + 5]])
        r = float(np.mean(np.linalg.norm(ring - np.array(c), axis=1)))
        apim = Image.new("L", (WORK, WORK), 0)
        ImageDraw.Draw(apim).polygon([tuple(tw(p)) for p in pts[LID[name]]], fill=255)
        ap = np.asarray(apim.filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32) / 255
        irim = Image.new("L", (WORK, WORK), 0)
        ImageDraw.Draw(irim).ellipse((c[0] - r * 1.06, c[1] - r * 1.06,
                                      c[0] + r * 1.06, c[1] + r * 1.06), fill=255)
        ir = np.asarray(irim.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
        sel = (ap > 0.6) & (ir < 0.15)
        sclera = (np.median(BASE[sel], axis=0) if sel.sum() > 30
                  else np.array([225.0, 220.0, 215.0], np.float32))
        fill = (ir * ap)[..., None]
        eyes.append({"ap": ap, "ir": ir,
                     "plate": BASE * (1 - fill) + sclera[None, None, :] * fill})
        print(f"  {name} eye: iris r={r:.2f}px, aperture {int((ap > 0.5).sum())}px")

    def sample(a, gx, gy):
        x0, y0 = gx.astype(np.int32), gy.astype(np.int32)
        x1, y1 = np.minimum(x0 + 1, WORK - 1), np.minimum(y0 + 1, WORK - 1)
        fx, fy = gx - x0, gy - y0
        if a.ndim == 3:
            fx, fy = fx[..., None], fy[..., None]
        return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x1] * fx * (1 - fy)
                + a[y1, x0] * (1 - fx) * fy + a[y1, x1] * fx * fy)

    def frame(nx: float, ny: float) -> Image.Image:
        img = BASE.copy()
        sx, sy = int(round(nx * args.iris_x)), int(round(ny * args.iris_y))
        for e in eyes:
            a = e["ap"][..., None]
            img = img * (1 - a) + e["plate"] * a
            moved = np.roll(np.roll(BASE, sy, axis=0), sx, axis=1)
            w = (np.roll(np.roll(e["ir"], sy, axis=0), sx, axis=1) * e["ap"])[..., None]
            img = img * (1 - w) + moved * w

        u = np.clip((xx - CX) / RA, -1.0, 1.0)
        v = np.clip((yy - CY) / RB, -1.0, 1.0)
        # Parabolic depth, NOT the cylinder's sqrt(1-u^2): the sqrt's gradient is
        # infinite at u=+-1, which stretches pixels at the face edge without
        # bound and smears the ear. A parabola peaks at the nose just the same.
        z = np.clip(1.0 - u * u - 0.30 * v * v, 0.0, 1.0)

        slide_x = DEPTH * math.sin(math.radians(nx * args.max_yaw)) * z * MASK
        slide_y = DEPTH_Y * math.sin(math.radians(ny * args.max_pitch)) * z * MASK
        pivot_x = nx * args.head_shift * VFALL
        pivot_y = ny * args.head_lift * VFALL

        # The silhouette moves by the PIVOT ONLY; the features slide inside it.
        # Displacing the mask by the slide as well drags the jaw ~18px off the
        # static neck and opens a pale band of backdrop under the chin.
        mx = np.clip(xx - pivot_x, 0, WORK - 1.001)
        my = np.clip(yy - pivot_y, 0, WORK - 1.001)
        gx = np.clip(xx - (slide_x + pivot_x), 0, WORK - 1.001)
        gy = np.clip(yy - (slide_y + pivot_y), 0, WORK - 1.001)

        m = sample(HEAD, mx, my)[..., None]
        out = BG * (1 - m) + sample(img, gx, gy) * m
        # BOX (area average), not LANCZOS. The composite puts near-black hair
        # against a smooth reconstructed backdrop, and LANCZOS overshoots that
        # step below zero — it clips to black and rings a hard outline around
        # the whole head. Area averaging cannot overshoot.
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize(
            (args.cell, args.cell), Image.BOX)

    cols, rows, cell = args.cols, args.rows, args.cell
    atlas = Image.new("RGB", (cols * cell, rows * cell))
    for r in range(rows):
        ny = -1 + 2 * r / (rows - 1) if rows > 1 else 0.0
        for c in range(cols):
            nx = -1 + 2 * c / (cols - 1) if cols > 1 else 0.0
            atlas.paste(frame(nx, ny), (c * cell, r * cell))
        print(f"  row {r + 1}/{rows}")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    img_path = out_dir / "atlas.webp"
    atlas.save(img_path, quality=args.quality, method=6)
    manifest = {
        "image": f"/{img_path.relative_to('public')}"
        if out_dir.parts and out_dir.parts[0] == "public" else f"/{img_path.name}",
        "cols": cols, "rows": rows, "count": cols * rows,
        "axis": "yaw-pitch", "frameSize": cell,
    }
    (out_dir / "atlas.json").write_text(json.dumps(manifest, indent=2) + "\n")
    kb = img_path.stat().st_size / 1024
    print(f"wrote {img_path} ({cols}x{rows}, {cols * rows} frames, {kb:.0f} KB)")
    print(f"wrote {out_dir / 'atlas.json'} (axis: yaw-pitch)")


if __name__ == "__main__":
    main()
