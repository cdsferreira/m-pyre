#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 cdsferreira (FEEDBACK 69)
"""FEEDBACK 69 boot screen artwork, drawn from code: wavy concentric bands (a feedback loop, as a late-sixties poster),
hot at the middle, cool at the edges; the wordmark in the OFL fonts in assets/mpyre/fonts.

  tools/gen_fb69_art.py [OUT.png]      (default: assets/feedback69/splash.png; tools/gen_mpyre_splash.py packs it)
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parents[1]
FONTS = R / "assets/mpyre/fonts"
VERSION = "1.0"
# the bands from the middle out: cream, amber, orange, red, magenta, plum, violet, indigo, and back (a poster's
# posterised gradient, every band a flat colour)
BANDS = ["#f7e3b0", "#f5b02a", "#f07a1e", "#d23c3c", "#a82a72", "#6b1f7a", "#3a1a6b", "#1c1240",
         "#3a1a6b", "#6b1f7a", "#a82a72", "#d23c3c", "#f07a1e"]
INK = "#120818"
CX, CY = 120, 96


def main(out=R / "assets/feedback69/splash.png"):
    im = Image.new("RGB", (240, 240), INK)
    px = im.load()
    for y in range(240):
        for x in range(240):
            dx, dy = x - CX, (y - CY) * 1.08
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            rr = r + 7.0 * math.sin(5 * a + r / 16.0) * min(1.0, r / 40.0)   # the wobble grows outwards
            k = int(rr // 12)
            if k < len(BANDS):
                px[x, y] = tuple(int(BANDS[k][i:i + 2], 16) for i in (1, 3, 5))
    d = ImageDraw.Draw(im)
    d.ellipse((CX - 46, CY - 46, CX + 46, CY + 46), fill=INK)            # the middle: a dark disc, "69" in it
    big = ImageFont.truetype(str(FONTS / "Pacifico-Regular.ttf"), 64)
    d.text((CX + 2, CY - 4), "69", font=big, fill="#f5b02a", anchor="mm")
    word = ImageFont.truetype(str(FONTS / "RussoOne-Regular.ttf"), 34)
    d.text((CX, 172), "FEEDBACK", font=word, fill="#f7e3b0", anchor="mm", stroke_width=4, stroke_fill=INK)
    d.rectangle((0, 200, 239, 239), fill=INK)                              # the foot: the version, the credits
    small = ImageFont.truetype(str(FONTS / "RussoOne-Regular.ttf"), 13)
    tiny = ImageFont.truetype(str(FONTS / "RussoOne-Regular.ttf"), 10)
    d.text((CX, 211), VERSION, font=small, fill="#f5b02a", anchor="mm")
    d.text((CX, 228), "based on M-PYRE · SLOOP · Felucca", font=tiny, fill="#8a7a90", anchor="mm")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    print(f"art: {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
