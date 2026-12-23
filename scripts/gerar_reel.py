#!/usr/bin/env python3
"""Gera a versao vertical (1080x1920) de um post do @_rendimentoreal.

Uso: python3 gerar_reel.py posts/AAAA-MM-DD-HHMM [segundos_por_tela]

Le as telas 01.jpg, 02.jpg... ja geradas por gerar_post.py e escreve na mesma pasta:
  v01.jpg, v02.jpg...  telas verticais (servem para Stories)
  reel.mp4             video sem som para Reels (H.264, 30 fps, transicao deslizante)
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image

W, H = 1080, 1920
FADE = 0.4


def main():
    pasta = Path(sys.argv[1])
    seg = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
    telas = sorted(pasta.glob("[0-9][0-9].jpg"))
    if len(telas) < 2:
        raise SystemExit("Gere antes as telas com gerar_post.py")
    verticais = []
    for t in telas:
        img = Image.open(t).convert("RGB")
        fundo = Image.new("RGB", (W, H), img.getpixel((6, 6)))
        fundo.paste(img, (0, (H - img.height) // 2))
        p = pasta / f"v{t.name}"
        fundo.save(p, "JPEG", quality=92)
        verticais.append(p)
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for p in verticais:
        cmd += ["-loop", "1", "-framerate", "30", "-t", str(seg + FADE), "-i", str(p)]
    filtro, ant = [], "0:v"
    for i in range(1, len(verticais)):
        filtro.append(f"[{ant}][{i}:v]xfade=transition=slideleft:duration={FADE}:offset={i * seg:.2f}[x{i}]")
        ant = f"x{i}"
    filtro.append(f"[{ant}]format=yuv420p[v]")
    cmd += ["-filter_complex", ";".join(filtro), "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-r", "30", "-movflags", "+faststart", str(pasta / "reel.mp4")]
    subprocess.run(cmd, check=True)
    print(pasta / "reel.mp4")


if __name__ == "__main__":
    main()
