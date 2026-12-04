"""Draw the 1280 x 640 social preview image (needs Pillow: pip install pillow).

Run from the repository root:  python scripts/make_social_preview.py
Writes assets/social-preview.png and docs/social-preview.png.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
YELLOW, INK, SOFT = (244, 196, 48), (27, 27, 27), (92, 72, 0)
FONTS = Path("/usr/share/fonts/truetype/dejavu")


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def clock(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int) -> None:
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), outline=INK, width=14)
    for hour in range(12):
        angle = math.radians(hour * 30)
        outer, inner = radius - 22, radius - (52 if hour % 3 == 0 else 38)
        draw.line(
            (
                cx + inner * math.sin(angle),
                cy - inner * math.cos(angle),
                cx + outer * math.sin(angle),
                cy - outer * math.cos(angle),
            ),
            fill=INK,
            width=8 if hour % 3 == 0 else 5,
        )
    # Hands at ten past ten: hour hand at 305 degrees, minute hand at 60 degrees.
    for degrees, length, width in ((305, 0.5, 16), (60, 0.72, 10)):
        angle = math.radians(degrees)
        draw.line(
            (
                cx,
                cy,
                cx + radius * length * math.sin(angle),
                cy - radius * length * math.cos(angle),
            ),
            fill=INK,
            width=width,
        )
    draw.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=INK)


def main() -> None:
    image = Image.new("RGB", (1280, 640), YELLOW)
    draw = ImageDraw.Draw(image)
    clock(draw, 250, 300, 170)
    draw.text((480, 150), "invoice-clock", font=font("DejaVuSans-Bold.ttf", 92), fill=INK)
    draw.text((484, 268), "Every invoice has a clock.", font=font("DejaVuSans.ttf", 46), fill=INK)
    draw.text(
        (484, 348), "check  ·  measure  ·  price", font=font("DejaVuSans-Bold.ttf", 38), fill=SOFT
    )
    draw.line((484, 430, 1190, 430), fill=INK, width=3)
    small = font("DejaVuSans.ttf", 26)
    draw.text(
        (484, 450), "Open data contract · Python · calculator · Apache 2.0", font=small, fill=INK
    )
    draw.text((484, 492), "github.com/philipp-gandolfi/invoice-clock", font=small, fill=INK)
    draw.text((484, 560), "GANDOLFI INSIGHT", font=font("DejaVuSans-Bold.ttf", 22), fill=SOFT)
    for target in (ROOT / "assets" / "social-preview.png", ROOT / "docs" / "social-preview.png"):
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target, optimize=True)


if __name__ == "__main__":
    main()
