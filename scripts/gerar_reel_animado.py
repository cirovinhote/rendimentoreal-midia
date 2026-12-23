#!/usr/bin/env python3
"""Reel animado (1080x1920, 30 fps, sem som) do @_rendimentoreal.

Uso: python3 scripts/gerar_reel_animado.py posts/AAAA-MM-DD-HHMM/reel.json
Gera reel.mp4 e reel_previa.jpg (uma imagem por cena) na mesma pasta. Precisa de playwright, Chrome e ffmpeg.

reel.json: {"cenas": [{"dark": true, "kicker": "...", "title": "...", "big": "-25%", "body": "...", "note": "...",
                       "barras": [["Inicio", 10000, "R$ 10.000"], ["Ano 1", 15000, "R$ 15.000"]], "seg": 3.5}]}
Todos os campos sao opcionais. "big" com numero conta a partir de zero. "seg" e calculado pelo tamanho do texto.
A 1a cena ja nasce legivel (e a capa e o gancho). Use 4 a 6 cenas, 15 a 24 s no total, no maximo 14 palavras por cena.
"""
import json, re, subprocess, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

FPS, F = 30, "/usr/share/fonts/opentype/inter"
CSS = "".join(f"@font-face{{font-family:I;font-weight:{w};src:local('Inter {n}'),url(file://{F}/Inter-{n.replace(' ','')}.otf)}}"
              for w, n in ((400,"Regular"),(500,"Medium"),(600,"SemiBold"),(700,"Bold"),(800,"ExtraBold"),(900,"Black"))) + """
*{box-sizing:border-box;margin:0}body{width:1080px;height:1920px;overflow:hidden;font-family:I;position:relative}
.c{position:absolute;inset:0;padding:470px 96px 0;background:#F1F4F6;color:#0B1929;--a:#0C6047;--s:#475569}
.c.dark{background:#0B1929;color:#fff;--a:#34D399;--s:#E2E8F0}
.k{font:700 38px I;letter-spacing:1px;color:var(--a);text-transform:uppercase;margin-bottom:30px}
.t{font:800 104px/1.12 I;letter-spacing:-2px;margin-bottom:52px;text-wrap:balance}.t span{display:inline-block}
.b{font:900 270px/1.08 I;letter-spacing:-9px;color:var(--a);white-space:nowrap;margin-bottom:26px;transform-origin:left center;font-variant-numeric:tabular-nums}
.p{font:400 56px/1.4 I;color:var(--s);white-space:pre-line}.n{position:absolute;left:96px;bottom:380px;font:400 32px I;color:var(--s)}
.g{display:flex;align-items:flex-end;gap:44px;height:600px;margin-top:10px}.g>div{flex:1;text-align:center}
.g i{display:block;background:var(--s);opacity:.38;border-radius:14px 14px 0 0}.g .u i{background:var(--a);opacity:1}
.g b{display:block;font:800 42px I;margin-bottom:12px;white-space:nowrap}.g em{display:block;font:500 34px I;color:var(--s);margin-top:14px}
#m{position:absolute;left:96px;top:236px;font:800 38px I}#m u{text-decoration:none}#w{position:absolute;right:96px;top:238px;font:600 34px I}
#bar{position:absolute;left:96px;right:96px;top:310px;height:7px;border-radius:4px;background:#94A3B855}#bar i{display:block;height:100%;border-radius:4px;width:0}"""

JS = """
const E=x=>{x=Math.max(0,Math.min(1,x));return 1-Math.pow(1-x,3)};
window.draw=(t)=>{let k=C.length-1;for(let i=0;i<C.length;i++)if(t<C[i].ini+C[i].seg){k=i;break}
 document.querySelectorAll('.c').forEach((el,i)=>{const u=t-C[i].ini,first=i==0;
  const on=i==k||(i==k-1&&t-C[k].ini<.35);el.style.display=on?'block':'none';if(!on)return;
  el.style.zIndex=i;el.style.clipPath=(i==k&&!first)?`inset(${(1-E(u/.35))*100}% 0 0 0)`:'none';
  const up=(q,d,dy=46)=>{if(!q)return;const p=first?1:E((u-d)/.4);q.style.opacity=p;q.style.transform=`translateY(${(1-p)*dy}px)`};
  up(el.querySelector('.k'),.15);let ws=[...el.querySelectorAll('.t span')];ws.forEach((w,j)=>up(w,.22+j*.055));
  let d=first?.5:.3+ws.length*.055;const b=el.querySelector('.b');
  if(b){const p=E((u-d)/.9);b.style.opacity=E((u-d)/.2);const v=C[i].num;if(v)b.textContent=v.pre+(v.val*p).toLocaleString('pt-BR',{minimumFractionDigits:v.dec,maximumFractionDigits:v.dec})+v.pos;b.style.transform=`scale(${.86+.14*p})`;d+=.75}
  const gs=[...el.querySelectorAll('.g>div')];gs.forEach((g,j)=>{const p=E((u-d-j*.55)/.55);g.querySelector('i').style.height=(g.dataset.h*p)+'px';g.querySelector('b').style.opacity=p;g.querySelector('em').style.opacity=E((u-d+.1)/.3)});d+=gs.length*.55;
  const p=el.querySelector('.p');if(p){const q=E((u-d)/.45);p.style.opacity=q;p.style.transform=`translateY(${(1-q)*30}px)`}
  const n=el.querySelector('.n');if(n)n.style.opacity=E((u-.4)/.4)});
 const dk=C[k].dark;m.style.color=w.style.color=dk?'#fff':'#0B1929';m.querySelector('u').style.color=dk?'#34D399':'#0C6047';
 const f=bar.querySelector('i');f.style.background=dk?'#34D399':'#0C6047';f.style.width=(100*t/T)+'%'}"""

def main():
    sp = Path(sys.argv[1]); cenas = json.loads(sp.read_text())["cenas"]; out = sp.parent; t, html, meta = 0, "", []
    for i, c in enumerate(cenas):
        n = sum(len(str(c.get(k, "")).split()) for k in ("title", "body", "kicker"))
        seg = c.get("seg") or min(5.6, max(2.7, 1.5 + n * .2 + .8 * bool(c.get("big")) + .55 * len(c.get("barras", []))))
        num = None
        g = re.fullmatch(r"(.*?)(\d[\d.]*(?:,\d+)?)(.*)", c.get("big", ""))
        if g:
            dec = len(g[2].split(",")[1]) if "," in g[2] else 0
            num = {"pre": g[1], "val": float(g[2].replace(".", "").replace(",", ".")), "dec": dec, "pos": g[3]}
        meta.append({"ini": t, "seg": seg, "dark": bool(c.get("dark")), "num": num}); t += seg
        h = f'<div class="c {"dark" if c.get("dark") else ""}">'
        if c.get("kicker"): h += f'<div class="k">{c["kicker"]}</div>'
        if c.get("title"): h += '<div class="t">' + " ".join(f"<span>{w}</span>" for w in c["title"].split()) + "</div>"
        if c.get("big"): h += f'<div class="b" style="font-size:{min(270, int(1560 / max(1, len(c["big"]))))}px">{c["big"]}</div>'
        if c.get("barras"):
            mx = max(b[1] for b in c["barras"])
            h += '<div class="g">' + "".join(f'<div data-h="{b[1]/mx*470:.0f}" class="{"u" if j == len(c["barras"])-1 else ""}"><b>{b[2]}</b><i></i><em>{b[0]}</em></div>' for j, b in enumerate(c["barras"])) + "</div>"
        if c.get("body"): h += f'<div class="p">{c["body"]}</div>'
        if c.get("note"): h += f'<div class="n">{c["note"]}</div>'
        html += h + "</div>"
    page = (f'<!doctype html><meta charset="utf-8"><style>{CSS}</style>{html}<div style="position:absolute;inset:0;z-index:99"><div id="m">RENDIMENTO <u>REAL</u></div>'
            f'<div id="w">rendimentoreal.com.br</div><div id="bar"><i></i></div></div><script>const C={json.dumps(meta)},T={t};{JS}</script>')
    tmp = out / "_reel.html"; tmp.write_text(page)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                           "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out / "reel.mp4")], stdin=subprocess.PIPE)
    chrome = "/usr/bin/google-chrome"
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome if Path(chrome).exists() else None)
        g = b.new_page(viewport={"width": 1080, "height": 1920}); g.goto(tmp.resolve().as_uri()); g.evaluate("document.fonts.ready")
        prev = Image.new("RGB", (len(cenas) * 370, 640), "#888")
        for f in range(int(t * FPS)):
            g.evaluate(f"draw({f / FPS})"); ff.stdin.write(g.screenshot(type="jpeg", quality=92))
        for i, c in enumerate(meta):
            g.evaluate(f"draw({c['ini'] + c['seg'] - .05})"); g.screenshot(path=str(out / "_p.png")); prev.paste(Image.open(out / "_p.png").resize((360, 640)), (i * 370, 0))
        b.close()
    ff.stdin.close(); ff.wait(); prev.save(out / "reel_previa.jpg", quality=88); tmp.unlink(); (out / "_p.png").unlink()
    print(f"ok {out/'reel.mp4'} {t:.1f}s")

if __name__ == "__main__": main()
