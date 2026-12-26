#!/usr/bin/env python3
"""Make every MiguStudio icon from one picture.

    python3 tools/migu/icons.py                      from assets/migu/icon.svg
    python3 tools/migu/icons.py --source mine.png    from your own square picture
                                                     (1024 px or more)

Needs Pillow; an SVG source also needs `rsvg-convert`, ImageMagick or Inkscape.
Writes:
  assets/icons/migustudio-*.png, migustudio.ico, migustudio.svg   desktop, web
  assets/migu/android/res/            launcher icons and adaptive layers
  assets/migu/ios/AppIcon.appiconset/ one opaque 1024 px picture
"""
import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
ICONS = ROOT / "assets/icons"
MIGU = ROOT / "assets/migu"
SIZES = (16, 24, 32, 48, 64, 128, 256, 512, 1024)
DENSITIES = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}


def render_svg(svg_text):
    with tempfile.TemporaryDirectory() as d:
        src, out = pathlib.Path(d, "in.svg"), pathlib.Path(d, "out.png")
        src.write_text(svg_text)
        for cmd in (
            ["rsvg-convert", "-w", "1024", "-h", "1024", str(src), "-o", str(out)],
            ["inkscape", str(src), "-w", "1024", "-h", "1024", "-o", str(out)],
            ["magick", "-background", "none", str(src), "-resize", "1024x1024", str(out)],
        ):
            if shutil.which(cmd[0]):
                subprocess.run(cmd, check=True, capture_output=True)
                return Image.open(out).convert("RGBA")
    sys.exit("an SVG source needs rsvg-convert, Inkscape or ImageMagick 7")


def on(colour, picture, size, scale):
    """`picture` centred on a square, `scale` of its width."""
    tile = Image.new("RGBA", (size, size), colour)
    inner = round(size * scale)
    small = picture.resize((inner, inner), Image.LANCZOS)
    tile.alpha_composite(small, ((size - inner) // 2,) * 2)
    return tile


def main():
    ap = argparse.ArgumentParser(description="Make every MiguStudio icon from one picture.")
    ap.add_argument("--source", type=pathlib.Path, default=MIGU / "icon.svg")
    ap.add_argument("--background", help="tile colour behind the picture on phones (default: its own, or #17203d)")
    a = ap.parse_args()

    svg = a.source.read_text() if a.source.suffix.lower() == ".svg" else None
    if svg:
        full = render_svg(svg)
        tile = re.search(r'<rect id="tile"[^>]*fill="(#[0-9a-fA-F]{6})"[^>]*/>', svg)
        mark = render_svg(svg.replace(tile.group(0), "")) if tile else full
        background = a.background or (tile.group(1) if tile else "#17203d")
    else:
        full = Image.open(a.source).convert("RGBA")
        if full.width != full.height or full.width < 1024:
            sys.exit(f"{a.source}: needs a square picture of at least 1024 px, got {full.width}x{full.height}")
        full = full.resize((1024, 1024), Image.LANCZOS)
        mark, background = full, a.background or "#17203d"

    for s in SIZES:
        full.resize((s, s), Image.LANCZOS).save(ICONS / f"migustudio-{s}.png", optimize=True)
    full.save(ICONS / "migustudio.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    if svg:
        (ICONS / "migustudio.svg").write_text(svg)
    else:
        # A PNG source has no vector form; an old SVG would show the wrong icon.
        (ICONS / "migustudio.svg").unlink(missing_ok=True)

    # Android: 108 dp layers, of which launchers may crop all but the middle 66.
    res = MIGU / "android/res"
    for name, k in DENSITIES.items():
        d = res / f"mipmap-{name}"
        d.mkdir(parents=True, exist_ok=True)
        full.resize((round(48 * k),) * 2, Image.LANCZOS).save(d / "ic_launcher.png", optimize=True)
        on((0, 0, 0, 0), mark, round(108 * k), 0.72 if svg else 0.61).save(d / "ic_launcher_foreground.png", optimize=True)
    (res / "mipmap-anydpi-v26").mkdir(exist_ok=True)
    (res / "mipmap-anydpi-v26/ic_launcher.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@color/ic_launcher_background" />\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
        "</adaptive-icon>\n"
    )
    (res / "values").mkdir(exist_ok=True)
    (res / "values/ic_launcher_background.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        f'    <color name="ic_launcher_background">{background}</color>\n</resources>\n'
    )

    # iOS: one square picture without transparency; the system rounds it.
    ios = MIGU / "ios/AppIcon.appiconset"
    ios.mkdir(parents=True, exist_ok=True)
    on(background, mark if svg else full, 1024, 1.0).convert("RGB").save(ios / "AppIcon-1024.png", optimize=True)
    (ios / "Contents.json").write_text(json.dumps({
        "images": [{"filename": "AppIcon-1024.png", "idiom": "universal", "platform": "ios", "size": "1024x1024"}],
        "info": {"author": "xcode", "version": 1},
    }, indent=2) + "\n")
    print(f"icons written from {a.source}")


if __name__ == "__main__":
    main()
