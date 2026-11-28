"""Compose the intro/end card and YouTube thumbnail from the Gemini background."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "docs" / "media"
BG = MEDIA / "hero-bg.jpg"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
ACCENT = (56, 189, 248)


def cover(img: Image.Image, w: int, h: int) -> Image.Image:
    scale = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * scale) + 1, int(img.height * scale) + 1), Image.LANCZOS)
    x = (img.width - w) // 2
    y = (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def spaced(draw, xy, text, font, fill, spacing=2):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + spacing


def compose(w: int, h: int, out: Path, title_size: int, tag_size: int, sub_size: int):
    bg = cover(Image.open(BG).convert("RGB"), w, h)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    # left-to-right darkening
    for x in range(w):
        t = max(0.0, min(1.0, 1 - x / (w * 0.78)))
        d.line([(x, 0), (x, h)], fill=(4, 7, 12, int(235 * (t ** 1.5))))
    # bottom vignette
    for y in range(h):
        t = max(0.0, (y - h * 0.55) / (h * 0.45))
        d.line([(0, y), (w, y)], fill=(3, 5, 9, int(90 * t)))
    img = Image.alpha_composite(bg.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(img)

    left = int(w * 0.075)
    top = int(h * 0.30)
    title_font = ImageFont.truetype(BOLD, title_size)
    tag_font = ImageFont.truetype(REG, tag_size)
    sub_font = ImageFont.truetype(MONO, sub_size)

    draw.rectangle([left, top - int(h * 0.055), left + int(w * 0.052), top - int(h * 0.049)], fill=ACCENT)
    draw.text((left, top - int(h * 0.035)), "CLOUD9 x JETBRAINS  ·  SKY'S THE LIMIT 2026", font=sub_font, fill=(150, 175, 205))
    spaced(draw, (left, top + int(h * 0.02)), "SKYSCOUT", title_font, (238, 245, 255), spacing=max(2, title_size // 14))
    draw.text((left, top + int(h * 0.02) + title_size + int(h * 0.03)), "One page. Every tendency.",
              font=tag_font, fill=(190, 214, 238))
    draw.text((left, h - int(h * 0.12)), "VALORANT tactical dossier  ·  Category 1  ·  official esports data from GRID",
              font=sub_font, fill=(110, 135, 165))
    img.convert("RGB").save(out, quality=95)
    print(out, img.size)


def main() -> None:
    MEDIA.mkdir(parents=True, exist_ok=True)
    compose(1920, 1080, MEDIA / "endcard.png", 132, 40, 24)
    compose(1280, 720, MEDIA / "thumbnail.png", 104, 32, 18)


if __name__ == "__main__":
    main()
