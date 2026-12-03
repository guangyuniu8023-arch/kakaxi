"""Assemble a photographic split poster and a full-resolution seam preview."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import gaussian_filter, uniform_filter1d

from make_top import PANEL

WIDTH, HEIGHT = PANEL


def read_panel(path):
    with Image.open(path) as image:
        panel = ImageOps.exif_transpose(image).convert("RGB")
    if panel.size != PANEL:
        raise ValueError(f"{path}: expected {WIDTH}x{HEIGHT}, got {panel.width}x{panel.height}")
    return panel


def motion_layer(top):
    # Both exposures integrate along x only, so the subject keeps its height.
    rgb = np.asarray(top, dtype=np.float32)
    short = uniform_filter1d(rgb, size=45, axis=1, mode="mirror")
    long = uniform_filter1d(rgb, size=231, axis=1, mode="mirror")
    return 0.38 * short + 0.62 * long


def clean_corner(rgb):
    x0, y0 = 1260, 890
    patch = rgb[y0:, x0:]
    h, w = patch.shape[:2]
    y, x = np.ogrid[:h, :w]
    alpha = np.clip(np.minimum(x, y) / 40.0, 0, 1)[..., None]
    reflected = rgb[y0:, x0-w:x0][:, ::-1]
    patch[:] = patch * (1 - alpha) + reflected * alpha


def reflected_indices(length, shift):
    cycle = 2 * (length - 1)
    pos = (np.arange(length) - shift % cycle) % cycle
    return np.minimum(pos, cycle - pos)


def grade(rgb, seed):
    rng = np.random.default_rng(seed)
    y, x = np.ogrid[-1:1:HEIGHT*1j, -1:1:WIDTH*1j]
    radius = x*x + (y*0.68)**2
    rgb = rgb / 255.0
    luma = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    warmth = np.maximum(rgb[..., 0] - rgb[..., 2], 0) * luma
    toned = 0.30 * rgb + 0.70 * luma[..., None]
    toned = 0.06 + 0.88 * (0.65 * toned + 0.35 * toned**2 * (3 - 2 * toned))
    toned += np.array([-0.023, 0.002, 0.032], dtype=np.float32)
    toned += warmth[..., None] * [0.24, 0.06, -0.05]
    cloud = gaussian_filter(rng.normal(size=(32, 48)), sigma=2)
    cloud = Image.fromarray(cloud.astype("float32")).resize(PANEL, Image.Resampling.BILINEAR)
    fog = np.clip((radius - 0.23) * 0.71 + np.asarray(cloud)*0.12, 0, 0.78)[..., None]
    toned = toned * (1 - fog) + np.array([0.52, 0.55, 0.58]) * fog
    glow = gaussian_filter(luma, sigma=12)
    toned += 0.10 * np.maximum(glow - 0.40, 0)[..., None]
    toned *= (1 - 0.14 * np.minimum(radius, 1.4))[..., None]
    for center in rng.uniform(-0.8, 0.9, 4):
        toned += (0.016 * np.exp(-((y - center) / 0.018)**2))[..., None]
    toned += rng.normal(0, 0.009, PANEL[::-1])[..., None]
    return Image.fromarray(np.rint(255 * np.clip(toned, 0, 1)).astype("uint8"))


def serif_path(requested):
    if requested:
        return requested
    candidates = [
        "C:/Windows/Fonts/times.ttf", "C:/Windows/Fonts/georgia.ttf",
        "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        "DejaVuSerif.ttf",
    ]
    for name in candidates:
        try:
            ImageFont.truetype(name, 24)
            return name
        except OSError:
            continue
    raise ValueError("no serif font found; pass --font /path/to/font.ttf")


def draw_line(draw, label, fontfile, size, bounds, y, align, tracking):
    if not label:
        return
    left, right = bounds
    if right <= left:
        raise ValueError("text area is too narrow; reduce --margin")
    for points in range(min(size, HEIGHT), 0, -1):
        font = ImageFont.truetype(str(fontfile), points)
        gap = tracking * points / size
        advances = [font.getlength(char) for char in label]
        width = sum(advances) + (len(label) - 1) * gap
        if width <= right - left:
            break
    else:
        raise ValueError("label too long to fit")
    if y + points > HEIGHT:
        raise ValueError("text falls below the panel; reduce its vertical offset")
    x = {"left": left, "center": (left + right - width)/2, "right": right - width}[align]
    baseline = y - font.getbbox("H", anchor="ls")[1]
    for char, advance in zip(label, advances):
        draw.text((round(x), baseline), char, font=font, anchor="ls",
                  fill=(249, 247, 242))
        x += advance + gap


def add_type(panel, args):
    if not any([args.title, args.caption, args.side]):
        return
    font = serif_path(args.font)
    draw = ImageDraw.Draw(panel)
    margin = args.margin
    usable = WIDTH - 2 * margin
    side_width = usable // 4
    left_end = margin + side_width
    right_start = WIDTH - left_end
    left = left_end + 16 if args.caption else margin
    right = right_start - 16 if args.side else WIDTH - margin
    draw_line(draw, args.title, font, args.title_size, (left, right), args.title_y, "center", 14)
    if args.title:
        draw.line((WIDTH//2-42, args.title_y-18, WIDTH//2+42, args.title_y-18), fill="white")
    for text, bounds, align in [(args.caption, (margin, left_end), "left"),
                                (args.side, (right_start, WIDTH-margin), "right")]:
        if text and align == "left":
            draw.line((margin, args.cap_y-18, margin+58, args.cap_y-18), fill="white")
        for idx, line in enumerate(text.split("|")):
            draw_line(draw, line, font, 24, bounds, args.cap_y+idx*36, align, 3)


def compose(args):
    if args.out.suffix.lower() != ".png":
        raise ValueError("--out must name a PNG file")
    if not (0 <= args.margin < WIDTH//2 and 0 <= args.title_y < HEIGHT
            and 0 <= args.cap_y < HEIGHT and args.title_size > 0 and args.seed >= 0):
        raise ValueError("invalid text layout or seed")
    top = read_panel(args.top)
    if args.bottom:
        layer = np.array(read_panel(args.bottom), dtype=np.float32)
        if not args.no_clean:
            clean_corner(layer)
    else:
        layer = motion_layer(top)
    layer = layer[np.ix_(reflected_indices(HEIGHT, args.dy), reflected_indices(WIDTH, args.dx))]
    lower = grade(layer, args.seed)
    add_type(lower, args)
    poster = Image.new("RGB", (WIDTH, 2 * HEIGHT))
    poster.paste(top)
    poster.paste(lower, (0, HEIGHT))
    seam_path = args.out.with_name(args.out.stem + "_seam.png")
    inputs = {p.resolve() for p in [args.top, args.bottom] if p}
    if inputs.intersection({args.out.resolve(), seam_path.resolve()}):
        raise ValueError("output paths must differ from input paths")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    poster.save(args.out)
    poster.crop((0, HEIGHT-64, WIDTH, HEIGHT+64)).save(seam_path)
    print(f"{args.out}\n{seam_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top", required=True, type=Path)
    parser.add_argument("--bottom", type=Path, help="Optional aligned 1536x1024 image-to-image layer")
    parser.add_argument("--out", type=Path, default=Path("poster.png"))
    parser.add_argument("--dx", type=int, default=0)
    parser.add_argument("--dy", type=int, default=0)
    parser.add_argument("--title", default="ALMOST STILL")
    parser.add_argument("--caption", default="IN THE HUSH|OF MOVING|LIGHT")
    parser.add_argument("--side", default="A QUIETER|SUN")
    parser.add_argument("--title-size", type=int, default=64)
    parser.add_argument("--title-y", type=int, default=730)
    parser.add_argument("--cap-y", type=int, default=744)
    parser.add_argument("--margin", type=int, default=128)
    parser.add_argument("--font")
    parser.add_argument("--no-clean", action="store_true")
    parser.add_argument("--seed", type=int, default=21)
    args = parser.parse_args()
    try:
        compose(args)
    except (ValueError, OSError) as error:
        parser.exit(2, f"compose: {error}\n")


if __name__ == "__main__":
    main()
