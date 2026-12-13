#!/usr/bin/env python3
"""Gera as telas (1080x1350, JPEG) de um post do @_rendimentoreal a partir de um JSON.

Uso: python3 gerar_post.py spec.json pasta_saida

spec.json:
{
  "slides": [
    {"kicker": "GANHO REAL", "title": "Titulo grande", "big": "6,73%",
     "body": "Texto curto.", "note": "Fonte: IBGE, nov/2026", "dark": false}
  ]
}
Todos os campos sao opcionais. "dark": true usa fundo azul-marinho (bom para a capa).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
M = 96  # margem
NAVY = (11, 25, 41)
EMERALD = (12, 96, 71)
EMERALD_LIGHT = (52, 211, 153)
ICE = (241, 244, 246)
GRAY = (71, 85, 105)
LIGHT = (226, 232, 240)
FONTS = Path("/usr/share/fonts/opentype/inter")


def font(weight, size):
    return ImageFont.truetype(str(FONTS / f"Inter-{weight}.otf"), size)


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


def block(draw, y, text, fnt, fill, gap=1.25):
    for line in wrap(draw, text, fnt, W - 2 * M):
        draw.text((M, y), line, font=fnt, fill=fill)
        y += int(fnt.size * gap)
    return y


def fit_big(draw, text, max_size=260):
    size = max_size
    while size > 80 and draw.textlength(text, font=font("Black", size)) > W - 2 * M:
        size -= 10
    return font("Black", size)


def slide(s, idx, total):
    dark = s.get("dark", False)
    bg, fg, sub = (NAVY, (255, 255, 255), LIGHT) if dark else (ICE, NAVY, GRAY)
    accent = EMERALD_LIGHT if dark else EMERALD
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)

    # marca
    d.text((M, 80), "RENDIMENTO", font=font("ExtraBold", 30), fill=fg)
    x = M + d.textlength("RENDIMENTO ", font=font("ExtraBold", 30))
    d.text((x, 80), "REAL", font=font("ExtraBold", 30), fill=accent)
    if total > 1:
        t = f"{idx}/{total}"
        d.text((W - M - d.textlength(t, font=font("Medium", 28)), 82), t, font=font("Medium", 28), fill=sub)

    y = 260
    if s.get("kicker"):
        d.text((M, y), s["kicker"].upper(), font=font("Bold", 32), fill=accent)
        y += 70
    if s.get("title"):
        y = block(d, y, s["title"], font("ExtraBold", 72), fg, 1.15) + 40
    if s.get("big"):
        f = fit_big(d, s["big"])
        d.text((M, y), s["big"], font=f, fill=accent)
        y += int(f.size * 1.15) + 20
    if s.get("body"):
        y = block(d, y, s["body"], font("Regular", 42), sub, 1.4)

    # rodape
    d.line((M, H - 170, W - M, H - 170), fill=accent, width=3)
    if s.get("note"):
        block(d, H - 145, s["note"], font("Regular", 26), sub, 1.3)
    foot = "rendimentoreal.com.br"
    d.text((W - M - d.textlength(foot, font=font("SemiBold", 30)), H - 80), foot,
           font=font("SemiBold", 30), fill=fg)
    return img


def main():
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    slides = spec["slides"]
    for i, s in enumerate(slides, 1):
        p = out / f"{i:02d}.jpg"
        slide(s, i, len(slides)).save(p, "JPEG", quality=92)
        print(p)


if __name__ == "__main__":
    main()
