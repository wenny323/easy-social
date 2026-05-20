"""Server-side image CAPTCHA for registration (no third-party CAPTCHA service)."""

from __future__ import annotations

import random
import secrets
from io import BytesIO
from typing import Final

from PIL import Image, ImageDraw, ImageFont

SESSION_CAPTCHA_KEY: Final[str] = "captcha_text"
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # skip I, O, 0, 1


def generate_captcha_text(length: int = 5) -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(length))


def render_captcha_png(code: str) -> bytes:
    width, height = 220, 80
    image = Image.new("RGB", (width, height), (245, 246, 250))
    draw = ImageDraw.Draw(image)
    rng = random.Random(secrets.randbits(128))

    for _ in range(10):
        draw.line(
            [
                (rng.randint(0, width), rng.randint(0, height)),
                (rng.randint(0, width), rng.randint(0, height)),
            ],
            fill=(rng.randint(170, 220), rng.randint(170, 220), rng.randint(190, 230)),
            width=1,
        )

    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 36)
    except OSError:
        font = ImageFont.load_default()

    text = code.upper()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = max(10, (width - tw) // 2)
    y = max(8, (height - th) // 2)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        draw.text((x + dx, y + dy), text, font=font, fill=(200, 210, 230))
    draw.text((x, y), text, font=font, fill=(rng.randint(15, 45), rng.randint(40, 90), rng.randint(90, 140)))

    for _ in range(500):
        draw.point(
            (rng.randint(0, width - 1), rng.randint(0, height - 1)),
            fill=(rng.randint(130, 200), rng.randint(130, 200), rng.randint(150, 210)),
        )

    buffer = BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
