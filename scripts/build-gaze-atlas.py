#!/usr/bin/env python3
"""Build the sprite atlas that GazePortrait uses for real head-turn tracking.

Two steps. First look at your footage:

    python3 scripts/build-gaze-atlas.py sheet turn.mp4

That extracts frames and writes `.gaze-work/contact-sheet.jpg` — a numbered
grid of every frame. Find the span where your head sweeps cleanly from one
side to the other and note the first and last frame numbers. Then:

    python3 scripts/build-gaze-atlas.py atlas turn.mp4 --start 118 --end 264

which writes `public/portrait/atlas.webp` + `atlas.json`. Nothing else to wire
up — the component picks the atlas up on next load.

For up/down tracking as well, film one sweep per head height and use `atlas2d`,
passing the sweeps top (looking up) to bottom (looking down):

    python3 scripts/build-gaze-atlas.py atlas2d \
        --sweep up.mp4:41:160 --sweep level.mp4:38:155 --sweep down.mp4:44:158

Shooting notes: hold the camera still, keep your head centred in frame, sweep
left→right once at an even pace over ~4 seconds, and keep your eyes on the
lens the whole way. Even lighting matters more than resolution.

Requires ffmpeg on PATH and Pillow (`pip install pillow`).

The sprite-atlas approach follows github.com/agenticnotetaking/gazeportrait.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("Pillow is required: pip install pillow")

WORK = Path(".gaze-work")
FRAMES = WORK / "frames"


def die(msg: str) -> None:
    sys.exit(f"error: {msg}")


def frames_dir(video: Path, fps: int) -> Path:
    """Cache location for one video's frames.

    Keyed on the video's identity *and* fps. A single shared directory keyed on
    fps alone silently serves one video's frames for another — you'd build an
    atlas of the wrong footage with no error to tell you.
    """
    try:
        st = video.stat()
        stamp = f"{video.resolve()}|{st.st_size}|{int(st.st_mtime)}|{fps}"
    except OSError:
        die(f"cannot read {video}")
    key = hashlib.md5(stamp.encode()).hexdigest()[:8]
    return WORK / "frames" / f"{video.stem}-{key}"


def extract(video: Path, fps: int) -> list[Path]:
    """Pull frames out of the video, reusing a previous extraction of the same
    video at the same fps — `sheet` and `atlas` must agree on frame numbering."""
    if not video.is_file():
        die(f"no such video: {video}")
    out = frames_dir(video, fps)
    if out.is_dir():
        frames = sorted(out.glob("*.png"))
        if frames:
            print(f"reusing {len(frames)} frames in {out}")
            return frames

    if not shutil.which("ffmpeg"):
        die("ffmpeg not found on PATH (brew install ffmpeg)")
    if out.is_dir():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps}",
         str(out / "%05d.png")],
    )
    if proc.returncode != 0:
        die("ffmpeg failed to extract frames")

    frames = sorted(out.glob("*.png"))
    if not frames:
        die("no frames extracted — is the input a video?")
    print(f"extracted {len(frames)} frames at {fps} fps")
    return frames


def square(
    img: Image.Image, size: int, zoom: float = 1.0, bias: float = 0.25
) -> Image.Image:
    """Centre-crop to a square and resize.

    `zoom` above 1 tightens the crop — phone footage framed head-and-shoulders
    leaves the head small in a full-width square, so it usually wants 1.3-1.8.
    `bias` places the crop vertically (0 = top, 0.5 = centre); the default
    leans upward so the head, not the torso, lands in the middle of the cell.
    """
    w, h = img.size
    side = int(min(w, h) / max(zoom, 0.01))
    side = max(8, min(side, w, h))
    left = int((w - side) / 2)
    top = int((h - side) * min(max(bias, 0.0), 1.0))
    return (
        img.crop((left, top, left + side, top + side))
        .convert("RGB")
        .resize((size, size), Image.LANCZOS)
    )


def cmd_sheet(args: argparse.Namespace) -> None:
    frames = extract(Path(args.video), args.fps)
    cell = 128
    cols = args.cols
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * cell), "black")
    draw = ImageDraw.Draw(sheet)

    for i, path in enumerate(frames):
        with Image.open(path) as im:
            thumb = square(im, cell, args.zoom, args.crop_y)
        x, y = (i % cols) * cell, (i // cols) * cell
        sheet.paste(thumb, (x, y))
        # Frame numbers are 1-based to match ffmpeg's output filenames.
        label = str(i + 1)
        draw.rectangle((x, y, x + 8 * len(label) + 4, y + 14), fill="black")
        draw.text((x + 3, y + 2), label, fill="#ffdd55")

    out = WORK / "contact-sheet.jpg"
    sheet.save(out, quality=88)
    print(f"wrote {out} ({len(frames)} frames, {cols} per row)")
    print("pick the first/last frame of the clean sweep, then run `atlas "
          "--start N --end M`")


def sample_sweep(
    frames: list[Path], start: int, end: int, count: int, reverse: bool
) -> list[Path]:
    """Pick `count` frames spread evenly across one left→right sweep.

    Evenly spaced rather than consecutive, so the selection spans the full range
    of head angles no matter how long the clip is.
    """
    if not (1 <= start < end <= len(frames)):
        die(f"--start/--end must be within 1..{len(frames)} and increasing")
    if count < 2:
        die("frame count must be at least 2")
    span = frames[start - 1 : end]
    picks = [span[round(i * (len(span) - 1) / (count - 1))] for i in range(count)]
    return list(reversed(picks)) if reverse else picks


def write_atlas(
    cells: list[Path], cols: int, rows: int, axis: str, args: argparse.Namespace
) -> None:
    """Compose the sprite sheet and its manifest."""
    size = args.size
    atlas = Image.new("RGB", (cols * size, rows * size), (0, 0, 0))
    for i, path in enumerate(cells):
        with Image.open(path) as im:
            atlas.paste(
                square(im, size, args.zoom, args.crop_y),
                ((i % cols) * size, (i // cols) * size),
            )

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    img_path = out_dir / f"atlas.{args.format}"
    save_kwargs = {"quality": args.quality}
    if args.format == "webp":
        save_kwargs["method"] = 6
    atlas.save(img_path, **save_kwargs)

    manifest = {
        "image": f"/{img_path.relative_to('public')}"
        if out_dir.parts and out_dir.parts[0] == "public"
        else f"/{img_path.name}",
        "cols": cols,
        "rows": rows,
        "count": len(cells),
        "axis": axis,
        "frameSize": size,
    }
    (out_dir / "atlas.json").write_text(json.dumps(manifest, indent=2) + "\n")

    kb = img_path.stat().st_size / 1024
    print(f"wrote {img_path} ({cols}x{rows} grid, {len(cells)} frames, {kb:.0f} KB)")
    print(f"wrote {out_dir / 'atlas.json'} (axis: {axis})")
    if kb > 400:
        print("note: over 400 KB — try --size 256 or --quality 78 to trim it")


def cmd_atlas2d(args: argparse.Namespace) -> None:
    """Assemble one row per pitch, so the portrait tracks up/down as well."""
    cols = args.cols
    if cols < 2:
        die("--cols must be at least 2")

    sweeps = []
    for spec in args.sweep:
        # video:start:end — rsplit so Windows-style paths with colons survive.
        parts = spec.rsplit(":", 2)
        if len(parts) != 3:
            die(f"--sweep wants VIDEO:START:END, got {spec!r}")
        video, s, e = parts
        try:
            sweeps.append((Path(video), int(s), int(e)))
        except ValueError:
            die(f"--sweep START/END must be integers, got {spec!r}")

    if len(sweeps) < 2:
        die("--sweep at least twice (one per pitch row, top to bottom)")

    cells: list[Path] = []
    for video, s, e in sweeps:
        frames = extract(video, args.fps)
        cells += sample_sweep(frames, s, e, cols, args.reverse)

    write_atlas(cells, cols, len(sweeps), "yaw-pitch", args)


def cmd_atlas(args: argparse.Namespace) -> None:
    frames = extract(Path(args.video), args.fps)
    grid = args.grid
    count = args.count or grid * grid
    picks = sample_sweep(frames, args.start, args.end, count, args.reverse)

    rows = (count + grid - 1) // grid
    write_atlas(picks, grid, rows, "yaw", args)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    # Framing flags belong on both subcommands, so the contact sheet shows the
    # same crop the atlas will use.
    def framing(p: argparse.ArgumentParser) -> None:
        p.add_argument("--zoom", type=float, default=1.0,
                       help="tighten the crop; phone footage often wants 1.3-1.8")
        p.add_argument("--crop-y", type=float, default=0.25,
                       help="vertical crop placement, 0=top 0.5=centre")

    sheet = sub.add_parser("sheet", help="numbered contact sheet of every frame")
    sheet.add_argument("video")
    sheet.add_argument("--fps", type=int, default=30)
    sheet.add_argument("--cols", type=int, default=12)
    framing(sheet)
    sheet.set_defaults(func=cmd_sheet)

    atlas = sub.add_parser("atlas", help="build atlas.webp + atlas.json")
    atlas.add_argument("video")
    atlas.add_argument("--start", type=int, required=True,
                       help="first frame of the clean sweep (from the sheet)")
    atlas.add_argument("--end", type=int, required=True,
                       help="last frame of the clean sweep")
    atlas.add_argument("--fps", type=int, default=30)
    atlas.add_argument("--grid", type=int, default=7, help="frames per row")
    atlas.add_argument("--count", type=int, default=0,
                       help="total frames to sample (default: grid squared)")
    atlas.add_argument("--size", type=int, default=320, help="cell size in px")
    atlas.add_argument("--reverse", action="store_true",
                       help="use if the sweep runs right→left")
    atlas.add_argument("--format", choices=["webp", "jpg"], default="webp")
    atlas.add_argument("--quality", type=int, default=82)
    atlas.add_argument("--out", default="public/portrait")
    framing(atlas)
    atlas.set_defaults(func=cmd_atlas)

    def output(p: argparse.ArgumentParser) -> None:
        p.add_argument("--size", type=int, default=320, help="cell size in px")
        p.add_argument("--reverse", action="store_true",
                       help="use if the sweeps run right→left")
        p.add_argument("--format", choices=["webp", "jpg"], default="webp")
        p.add_argument("--quality", type=int, default=82)
        p.add_argument("--out", default="public/portrait")
        framing(p)

    a2 = sub.add_parser(
        "atlas2d",
        help="two-axis atlas: one sweep per pitch, tracks up/down too",
        description="One --sweep per pitch row, ordered top (looking up) to "
                    "bottom (looking down). Get START/END for each from `sheet`.",
    )
    a2.add_argument("--sweep", action="append", required=True, metavar="VIDEO:START:END",
                    help="repeat once per pitch row, top to bottom")
    a2.add_argument("--cols", type=int, default=7, help="yaw steps per row")
    a2.add_argument("--fps", type=int, default=30)
    output(a2)
    a2.set_defaults(func=cmd_atlas2d)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
