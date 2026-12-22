"""Draw docs/assets/before-after.png from REAL detector output (rules only). Needs Pillow with libraqm for Arabic.

    python demo/playground/make_image.py [out.png]
"""
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from demo.playground.app import EXAMPLES  # noqa: E402
from gateway.pii import redact  # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 1200, 630
INK, MUTED, RED, GREEN, LINE = (31, 35, 40), (87, 96, 106), (207, 34, 46), (26, 127, 55), (208, 215, 222)


def is_rtl(s: str) -> bool:
    return sum("\u0600" <= c <= "\u06ff" for c in s) > len(s) // 4


def draw_text(d, box, text, font, fill, width_chars):
    x0, y, x1 = box
    rtl = is_rtl(text)   # decided once per paragraph, so a wrapped Latin tail stays right-aligned
    for line in textwrap.wrap(text, width_chars):
        if rtl:
            d.text((x1, y), line, font=font, fill=fill, anchor="ra", direction="rtl", language="ar")
        else:
            d.text((x0, y), line, font=font, fill=fill)
        y += font.size + 8
    return y


def main(out):
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((48, 36), "DataMuzzle", font=ImageFont.truetype(BOLD, 44), fill=INK)
    d.text((48, 92), "Self-hosted privacy gateway for LLMs. Personal data is masked before any prompt leaves your server.",
           font=ImageFont.truetype(FONT, 19), fill=MUTED)
    head, body = ImageFont.truetype(BOLD, 20), ImageFont.truetype(FONT, 19)
    d.text((48, 150), "What the user typed", font=head, fill=RED)
    d.text((624, 150), "What the external LLM receives", font=head, fill=GREEN)
    y = 192
    for text in EXAMPLES[:3]:
        d.line((48, y - 10, W - 48, y - 10), fill=LINE, width=2)
        masked, _ = redact(text)
        y1 = draw_text(d, (48, y, 576), text, body, INK, 46)
        y2 = draw_text(d, (624, y, W - 48), masked, body, GREEN, 46)
        y = max(y1, y2) + 22
    d.line((48, y - 10, W - 48, y - 10), fill=LINE, width=2)
    d.text((48, y + 14), "Rules alone still miss about half the Arabic news sentences with a name; full honest numbers in BENCHMARK.md.",
           font=ImageFont.truetype(FONT, 17), fill=MUTED)
    d.text((48, H - 52), "Real output of the rules layer. Values are invented.  github.com/hakhak764/private-ai-lab",
           font=ImageFont.truetype(FONT, 17), fill=MUTED)
    img.save(out, optimize=True)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "docs/assets/before-after.png"))
