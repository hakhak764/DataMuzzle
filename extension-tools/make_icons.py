"""Draw extension/icons/icon-*.png from the same shapes as ui/fox.js. Needs Pillow; run only when the fox changes."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "extension" / "icons"
INK, NAVY, BLUE, TEAL, MINT = "#0b1020", "#0b3a7a", "#0b5a86", "#12a39f", "#12e8b0"
BODY = [".kkkkkkkk.", "kkkkkkkkkk", "kkkkkknbbb", "kkkknttttt", "kkkbtttttm", "kknttttmmk", ".ntttmmmm."]
COLOR = {"k": INK, "n": NAVY, "b": BLUE, "t": TEAL, "m": MINT}


def draw(size: int) -> Image.Image:
    k = 32   # drawn 32 times larger, then reduced
    im = Image.new("RGBA", (32 * k, 32 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = 0 if size < 128 else 2
    d.rounded_rectangle([pad * k, pad * k, (32 - pad) * k - 1, (32 - pad) * k - 1], radius=7 * k, fill="#ffffff")   # readable on a dark toolbar too
    s = (32 - 2 * pad) / 32 * (1.02 if size >= 48 else 1.12)
    at = lambda x, y: ((16 + (x - 16) * s) * k, (16 + (y - 15.4) * s) * k)   # noqa: E731
    poly = lambda pts, c: d.polygon([at(*p) for p in pts], fill=c)   # noqa: E731
    poly([(7, 3), (14, 8.6), (7, 14)], TEAL); poly([(7, 7.4), (11.1, 10.7), (7, 14)], INK)
    poly([(25, 3), (18, 8.6), (25, 14)], TEAL); poly([(25, 7.4), (20.9, 10.7), (25, 14)], INK)
    for cx in (11.6, 20.4):
        r = 0.9 if size >= 48 else 1.2
        d.ellipse([*at(cx - r, 15 - r), *at(cx + r, 15 + r)], fill=INK)
    for x, y, w, h in [(13, 18, 1, 3), (14, 17, 1, 1), (15, 16, 2, 1), (17, 17, 1, 1), (18, 18, 1, 3)]:
        d.rectangle([*at(x, y), *at(x + w, y + h)], fill=INK)
    for y, row in enumerate(BODY):
        for x, c in enumerate(row):
            if c != ".":
                d.rectangle([*at(11 + x, 21 + y), *at(12 + x, 22 + y)], fill=COLOR[c])
    return im.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for n in (16, 32, 48, 128):
        draw(n).save(OUT / f"icon-{n}.png", optimize=True)
    print("icons written")
