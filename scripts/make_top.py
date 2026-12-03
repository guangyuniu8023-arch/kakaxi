"""Crop the source photograph once, before creating either panel."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

PANEL = (1536, 1024)


def make_top(source, out, y0=0, bias=0.5):
    if not 0 <= bias <= 1:
        raise ValueError("--bias must be between 0 and 1")
    with Image.open(source) as original:
        photo = ImageOps.exif_transpose(original).convert("RGB")
    width, height = photo.size
    crop_width = min(width, max(1, round(height * 1.5)))
    crop_height = min(height, max(1, round(width / 1.5)))
    if not 0 <= y0 <= height - crop_height:
        raise ValueError(f"--y0 must be between 0 and {height - crop_height} for this image")
    left = round((width - crop_width) * bias)
    box = (left, y0, left + crop_width, y0 + crop_height)
    panel = photo.crop(box).resize(PANEL, Image.Resampling.LANCZOS)
    if crop_width < PANEL[0]:
        panel = panel.filter(ImageFilter.UnsharpMask(radius=2.2, percent=50, threshold=3))
    out.mkdir(parents=True, exist_ok=True)
    panel.save(out / "top.png")
    return {"source_size": photo.size, "crop_box": box, "panel_size": PANEL}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=Path("."))
    parser.add_argument("--y0", type=int, default=0)
    parser.add_argument("--bias", type=float, default=0.5)
    args = parser.parse_args()
    try:
        print(json.dumps(make_top(args.image, args.out, args.y0, args.bias)))
    except (OSError, ValueError) as error:
        parser.exit(2, f"make_top: {error}\n")


if __name__ == "__main__":
    main()
