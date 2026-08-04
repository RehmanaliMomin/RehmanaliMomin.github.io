#!/usr/bin/env python3
"""Synthesise a head-turn atlas from ONE still portrait — no video needed.

`build-gaze-atlas.py` needs footage of you actually turning your head. This
gets most of the way there from a single photo, by faking the two things the
eye reads as a head turn:

1. **Feature slide.** Under rotation a point at depth z moves by z*sin(theta),
   so the features are displaced by a depth profile that peaks at the nose and
   falls to zero at the face edge. The silhouette deliberately stays put —
   moving it would need the background inpainted behind the head, and a fixed
   outline with sliding features reads convincingly to about 20 degrees.

2. **Real iris movement.** The eye aperture is refilled with sclera and the
   actual iris is pasted back at an offset, clipped to the eyelid polygon. The
   moving eyes are the subject's own irises, not dots drawn on top.

Landmarks come from mediapipe's face landmarker (478 points, irises included).

    pip install numpy pillow mediapipe
    python3 scripts/synth-gaze-atlas.py --photo original.png

Writes public/portrait/atlas.{webp,json} with axis "yaw-pitch", which the
component picks up at build time. Crop defaults match public/portrait/me.jpg,
so the atlas and the still fallback stay registered with each other — pass the
same --crop-* values you used for the still if you change them.

Limits: it cannot invent the far side of a face, so keep --max-yaw under ~25.
Glasses stay rigid, which is correct, but heavy frames tolerate less yaw.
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

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/1/face_landmarker.task")

# Eyelid contours and the face oval, in mediapipe's canonical indexing.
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


def landmarks(photo: Path, model: Path):
    try:
        import mediapipe as mp
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision
    except ImportError:
        sys.exit("needs mediapipe: pip install mediapipe")

    if not model.is_file():
        print(f"downloading face landmarker model -> {model}")
        model.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(MODEL_URL, model)

    img = Image.open(photo).convert("RGB")
    W, H = img.size
    opts = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(model)), num_faces=1)
    with vision.FaceLandmarker.create_from_options(opts) as fl:
        res = fl.detect(mp.Image(image_format=mp.ImageFormat.SRGB,
                                 data=np.asarray(img)))
    if not res.face_landmarks:
        sys.exit("no face detected in the photo")
    pts = np.array([[p.x * W, p.y * H] for p in res.face_landmarks[0]])
    return pts, (W, H)


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--photo", required=True, help="full-resolution source portrait")
    ap.add_argument("--out", default="public/portrait")
    ap.add_argument("--model", default=".gaze-work/face_landmarker.task")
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
    ap.add_argument("--iris-x", type=float, default=7.0, help="iris travel px at --work")
    ap.add_argument("--iris-y", type=float, default=2.4)
    ap.add_argument("--quality", type=int, default=80)
    args = ap.parse_args()

    photo = Path(args.photo)
    pts, (SW, SH) = landmarks(photo, Path(args.model))

    side, left, top = args.crop_side, args.crop_left, args.crop_top
    if left + side > SW or top + side > SH:
        sys.exit(f"crop {side}px at ({left},{top}) falls outside the {SW}x{SH} photo")

    WORK = args.work
    S = WORK / side

    def tw(p):
        return ((p[0] - left) * S, (p[1] - top) * S)

    ov = np.array([tw(p) for p in pts[OVAL]])
    CX, CY = (ov[:, 0].min() + ov[:, 0].max()) / 2, (ov[:, 1].min() + ov[:, 1].max()) / 2
    RA, RB = (ov[:, 0].max() - ov[:, 0].min()) / 2, (ov[:, 1].max() - ov[:, 1].min()) / 2
    DEPTH, DEPTH_Y = RA * args.depth, RB * args.depth * 0.75

    base = (Image.open(photo).convert("RGB")
            .crop((left, top, left + side, top + side))
            .resize((WORK, WORK), Image.LANCZOS))
    BASE = np.asarray(base).astype(np.float32)

    yy, xx = np.mgrid[0:WORK, 0:WORK].astype(np.float32)
    # Fade the displacement out before the hair, so the outline holds.
    rho = np.sqrt(((xx - CX) / (RA * 1.18)) ** 2 + ((yy - CY) / (RB * 1.18)) ** 2)
    MASK = 1.0 - smoothstep((rho - 0.70) / (1.18 - 0.70))

    print(f"photo {SW}x{SH} | crop {side}@({left},{top}) | work {WORK}px")
    print(f"face centre ({CX:.1f},{CY:.1f}) half {RA:.1f}x{RB:.1f} | "
          f"nose slides {DEPTH * math.sin(math.radians(args.max_yaw)):.1f}px at full yaw")

    # Per eye: aperture mask, iris mask, and a plate with the iris erased.
    eyes = []
    for sidename in ("left", "right"):
        c = tw(pts[IRIS[sidename]])
        ring = np.array([tw(p) for p in pts[IRIS[sidename] + 1: IRIS[sidename] + 5]])
        r = float(np.mean(np.linalg.norm(ring - np.array(c), axis=1)))

        apim = Image.new("L", (WORK, WORK), 0)
        ImageDraw.Draw(apim).polygon([tuple(tw(p)) for p in pts[LID[sidename]]], fill=255)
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
        print(f"  {sidename} eye: iris r={r:.2f}px, aperture {int((ap > 0.5).sum())}px")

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
        # bound and smears the ear. A parabola peaks at the nose just the same
        # but keeps the edge clean.
        z = np.clip(1.0 - u * u - 0.30 * v * v, 0.0, 1.0)

        # Sampling the source, so the offset is the negative of the forward move.
        gx = np.clip(xx - DEPTH * math.sin(math.radians(nx * args.max_yaw)) * z * MASK,
                     0, WORK - 1.001)
        gy = np.clip(yy - DEPTH_Y * math.sin(math.radians(ny * args.max_pitch)) * z * MASK,
                     0, WORK - 1.001)
        x0, y0 = gx.astype(np.int32), gy.astype(np.int32)
        x1, y1 = np.minimum(x0 + 1, WORK - 1), np.minimum(y0 + 1, WORK - 1)
        fx, fy = (gx - x0)[..., None], (gy - y0)[..., None]
        out = (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x1] * fx * (1 - fy)
               + img[y1, x0] * (1 - fx) * fy + img[y1, x1] * fx * fy)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize(
            (args.cell, args.cell), Image.LANCZOS)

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
