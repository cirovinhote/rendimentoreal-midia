#!/usr/bin/env python3
"""Gera stories (1080x1920, JPEG) do @nolana_wealth a partir de um spec.json do Rendimento Real.

Uso: python3 gerar_story_nolana.py posts/AAAA-MM-DD-HHMM/spec.json pasta_saida

Reaproveita kicker/title/big/body/note de cada tela. A ultima tela do spec (chamada para o
simulador do Rendimento Real) e substituida por uma tela de encerramento da Nolana.
Margens respeitam a area segura dos stories (topo e base cobertos pela interface).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
LOGO_TOPO = ROOT / "assets" / "nolana" / "logo_topo.png"
LOGO_COMPLETO = ROOT / "assets" / "nolana" / "logo_completo.png"

W, H = 1080, 1920
M = 110
TOP, BOTTOM = 250, 1660  # area segura
CREAM = (254, 249, 243)
GREEN = (24, 58, 38)
GOLD = (176, 138, 62)
TEXT = (60, 72, 64)
MUTED = (120, 124, 112)

FIM = {
    "kicker": "Nolana Wealth Management",
    "title": "Decisões de investimento com método e independência",
    "body": "Consultoria de investimentos independente.\nConheça: link na bio.",
}
AVISO = "Conteúdo educativo. Não é recomendação de investimento."


def serif(size, bold=True):
    return ImageFont.truetype(str(FONTS / ("CrimsonText-SemiBold.ttf" if bold else "CrimsonText-Regular.ttf")), size)


def sans(size, weight="Regular"):
    f = ImageFont.truetype(str(FONTS / "Montserrat.ttf"), size)
    f.set_variation_by_name(weight)
    return f


def wrap(draw, text, fnt, width):
    lines = []
    for para in text.split("\n"):
        words, line = [w for w in para.split(" ") if w], ""
        for w in words:
            test = (line + " " + w).strip()
            if draw.textlength(test, font=fnt) <= width:
                line = test
            else:
                if line:
                    lines.append(line)
                line = w
        lines.append(line)
    return lines


def block(draw, y, text, fnt, fill, gap=1.3, center=False):
    for line in wrap(draw, text, fnt, W - 2 * M):
        x = (W - draw.textlength(line, font=fnt)) / 2 if center else M
        draw.text((x, y), line, font=fnt, fill=fill)
        y += int(fnt.size * gap)
    return y


def paste_logo(img, path, width, y):
    logo = Image.open(path).convert("RGB")
    h = int(logo.height * width / logo.width)
    logo = logo.resize((width, h), Image.LANCZOS)
    img.paste(logo, ((W - width) // 2, y))
    return y + h


def fit(draw, text, maker, max_size, min_size, width):
    size = max_size
    while size > min_size and draw.textlength(text, font=maker(size)) > width:
        size -= 4
    return maker(size)


def render(slide, idx, total, capa=False, fim=False):
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    if capa or fim:
        y = paste_logo(img, LOGO_COMPLETO, 560, TOP) + 60
    else:
        y = paste_logo(img, LOGO_TOPO, 260, TOP) + 70
    center = capa or fim
    if slide.get("kicker"):
        y = block(d, y, slide["kicker"].upper(), sans(32, "SemiBold"), GOLD, center=center) + 18
    if slide.get("title"):
        y = block(d, y, slide["title"], serif(86 if not center else 78), GREEN, gap=1.12, center=center) + 30
    if slide.get("big"):
        f = fit(d, slide["big"], lambda s: serif(s), 240, 90, W - 2 * M)
        d.text((M, y - 10), slide["big"], font=f, fill=GREEN)
        bb = d.textbbox((M, y - 10), slide["big"], font=f)
        y = bb[3] + 50
    if slide.get("body"):
        y = block(d, y, slide["body"], sans(44), TEXT, gap=1.4, center=center) + 20
    if y > BOTTOM - 120:
        raise SystemExit(f"Tela {idx}: texto passou da area segura (y={y})")
    # rodape
    d.line([(M, BOTTOM - 95), (W - M, BOTTOM - 95)], fill=GOLD, width=2)
    if slide.get("note"):
        block(d, BOTTOM - 75, slide["note"], sans(26), MUTED, gap=1.25)
    else:
        block(d, BOTTOM - 75, AVISO, sans(26), MUTED, gap=1.25)
    d.text((W - M, BOTTOM - 140), f"{idx}/{total}", font=sans(26, "Medium"), fill=MUTED, anchor="ra")
    d.text((M, BOTTOM - 140), "@nolana_wealth", font=sans(26, "Medium"), fill=GREEN)
    return img


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    slides = spec["slides"][:-1] + [FIM]
    total = len(slides)
    for i, s in enumerate(slides, 1):
        s = dict(s)
        if i == total and s.get("note") is None:
            pass
        img = render(s, i, total, capa=(i == 1), fim=(i == total))
        p = out / f"s{i:02d}.jpg"
        img.save(p, "JPEG", quality=92)
        print(p)


if __name__ == "__main__":
    main()
