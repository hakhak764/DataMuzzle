"""Draw docs/assets/datamuzzle-examples.png from REAL detector output (rules only). Needs Pillow with libraqm for Arabic.

    python demo/playground/make_image.py [out.png]
"""
import re
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from demo.playground.examples import IMAGE_IDS, SCENARIOS  # noqa: E402
from gateway.pii import redact  # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 1200, 1400   # cropped to the content at the end
INK, MUTED, RED, GREEN, LINE = (31, 35, 40), (87, 96, 106), (207, 34, 46), (26, 127, 55), (208, 215, 222)


def is_rtl(s: str) -> bool:
    return sum("\u0600" <= c <= "\u06ff" for c in s) > len(s) // 4


_NUMRUN = re.compile(r"[A-Z]{2}\d{2}[A-Z0-9 ]*[A-Z0-9]|\+?\d[\d \-]*\d")
_LTR_RUN = re.compile(r"[A-Za-z0-9+\[(][A-Za-z0-9+\-_.:/@\[\]() \u00a0]*[A-Za-z0-9\])]|[A-Za-z0-9]")


def _keep_numbers_whole(text: str) -> str:
    """No line break inside a number: its spaces become no-break spaces."""
    return _NUMRUN.sub(lambda m: m.group().replace(" ", "\u00a0"), text)


def _draw_rtl_line(d, x1, y, line, font, fill):
    """Lay out one Arabic line ourselves: Arabic runs right to left, each Latin or number run left to right as one block,
    so 784-1987-1234567-1 and +971 50 123 4567 are never drawn with their groups reversed."""
    runs, pos = [], 0
    for m in _LTR_RUN.finditer(line):
        if m.start() > pos:
            runs.append((line[pos:m.start()], "rtl"))
        runs.append((m.group(), "ltr"))
        pos = m.end()
    if pos < len(line):
        runs.append((line[pos:], "rtl"))
    x = x1
    for text, direction in runs:
        kw = {"direction": "rtl", "language": "ar"} if direction == "rtl" else {"direction": "ltr"}
        w = d.textlength(text, font=font, **kw)
        d.text((x - w, y), text, font=font, fill=fill, **kw)
        x -= w


def draw_text(d, box, text, font, fill, width_chars):
    x0, y, x1 = box
    rtl = is_rtl(text)   # decided once per paragraph, so a wrapped Latin tail stays right-aligned
    text = _keep_numbers_whole(text)
    for line in textwrap.wrap(text, width_chars, break_on_hyphens=False, break_long_words=False):
        if rtl:
            _draw_rtl_line(d, x1, y, line, font, fill)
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
    y = 196
    tag = ImageFont.truetype(BOLD, 15)
    by_id = {x["id"]: x for x in SCENARIOS}
    for sid in IMAGE_IDS:
        sc = by_id[sid]
        d.line((48, y - 14, W - 48, y - 14), fill=LINE, width=2)
        d.text((48, y - 4), f"{sc['sector'].upper()}  ·  {sc['lang']}", font=tag, fill=MUTED)
        y += 22
        masked, _ = redact(sc["text"])
        y1 = draw_text(d, (48, y, 576), sc["text"], body, INK, 46)
        y2 = draw_text(d, (624, y, W - 48), masked, body, GREEN, 46)
        y = max(y1, y2) + 26
    d.line((48, y - 14, W - 48, y - 14), fill=LINE, width=2)
    small = ImageFont.truetype(FONT, 17)
    for line in ("Left visible on purpose: amounts, diagnoses, case numbers. 20 scenarios, misses included, in docs/EXAMPLES.md.",
                 "Rules alone still miss about half the Arabic news sentences with a name: full honest numbers in BENCHMARK.md."):
        d.text((48, y + 8), line, font=small, fill=MUTED)
        y += 28
    d.text((48, y + 34), "Real output of the rules layer. Values are invented.  github.com/hakhak764/DataMuzzle", font=small, fill=MUTED)
    img = img.crop((0, 0, W, y + 84))
    img.save(out, optimize=True)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "docs/assets/datamuzzle-examples.png"))
