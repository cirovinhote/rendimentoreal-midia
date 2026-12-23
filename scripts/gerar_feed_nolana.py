#!/usr/bin/env python3
"""Carrossel de FEED do @nolana_wealth (6 telas, 1080x1440), no layout do post de 21/12/2026 (indice de Sharpe).

Uso: python3 scripts/gerar_feed_nolana.py feed_nolana/AAAA-MM-DD-1200/spec.json
Gera f01.jpg ... f06.jpg na pasta do spec e tira.jpg (previa). Precisa de playwright + Chrome.

Sequencia fixa: 1 capa creme · 2 texto creme (ilustracao continua da capa) · 3 comparacao verde ·
4 leitura dourada · 5 resumo creme · 6 encerramento. Textos aceitam <b>, <br> e <mark> (marca-texto dourado).
"ilustracao": SVG viewBox 700x640, traco fino em #1F3A2C e #B78F3E, centro em x=350 (fica na emenda das telas 1 e 2).
"""
import base64, json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image

R = Path(__file__).resolve().parent.parent
b64 = lambda p, m: f"data:{m};base64," + base64.b64encode(Path(p).read_bytes()).decode()

def logo(big=False, sub=False):
    s = f'<div class="logo {"big" if big else ""}"><img src="{b64(R/"assets/nolana/emblema.png","image/png")}"><div><div class="ln">NOLANA</div><div class="lw">WEALTH MANAGEMENT</div>'
    return s + ('<div class="ls">Consultoria de Investimentos Independente</div>' if sub else '') + '</div></div>'

SETA = '<svg viewBox="0 0 60 60" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"><path d="M14 14 L30 30 L14 46 M31 14 L47 30 L31 46"/></svg>'
CHECK = '<svg viewBox="0 0 60 50" fill="none" stroke="url(#g)" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"><defs><linearGradient id="g"><stop stop-color="#B78F3E"/><stop offset="1" stop-color="#3F6B4F"/></linearGradient></defs><path d="M8 27 L22 41 L52 9"/></svg>'
AVISO = '<svg viewBox="0 0 120 110" fill="none" stroke="#C9A24D" stroke-width="8" stroke-linejoin="round" stroke-linecap="round"><path d="M60 8 L112 100 H8 Z M60 40 V68 M60 84 V85"/></svg>'

CSS = f"""
@font-face{{font-family:Tit;src:url({b64(R/'scripts/fonts/OldStandardTT-Regular.woff2','font/woff2')})}}
@font-face{{font-family:Mon;font-weight:100 900;src:url({b64(R/'scripts/fonts/Montserrat.ttf','font/ttf')})}}
*{{box-sizing:border-box;margin:0}} body{{width:1080px}}
.s{{width:1080px;height:1440px;position:relative;overflow:hidden;font-family:Mon;font-weight:300;color:#1F3A2C;background:#FDFCF6}}
.s>*{{position:absolute}} b{{font-weight:700}}
.kick{{font-size:31px;letter-spacing:4.5px;font-weight:400}}
h1{{font:400 99px/104px Tit;-webkit-text-stroke:1.6px #1F3A2C;left:82px;top:322px;width:980px}}
h1 mark{{background:#D8BC78;color:inherit;border-radius:9px;padding:0 14px 4px;margin-left:-13px;display:inline-block;line-height:88px;margin-bottom:8px}}
p mark,.fecho mark{{color:inherit;background:linear-gradient(transparent 52%,#D8BC78 52%,#D8BC78 88%,transparent 88%);font-weight:700}}
.ill{{width:700px;top:705px;height:640px}} .halo{{width:660px;height:660px;border-radius:50%;top:690px;border:2.5px solid #E2CFA0;background:radial-gradient(circle,#F6EEE6 0,#FAF5EE 60%,#FDFCF6 100%)}}
.base{{height:3px;background:#C9A65A;top:1360px;width:230px}} .los{{width:17px;height:17px;background:#C9A65A;transform:rotate(45deg);top:1353px}}
.logo{{display:flex;align-items:center;gap:14px}} .logo img{{width:126px;mix-blend-mode:multiply}} .ln{{font:400 56px/50px Tit;letter-spacing:2px;-webkit-text-stroke:1px #1F3A2C}}
.lw{{font:400 18.5px/26px Tit;letter-spacing:.8px;-webkit-text-stroke:.5px #1F3A2C}} .big img{{width:200px}} .big .ln{{font-size:92px;line-height:80px}} .big .lw{{font-size:31px;line-height:42px}}
.ls{{font:400 18px/30px Tit;color:#B78F3E;border-top:2px solid #C9A65A;letter-spacing:.8px;margin-top:4px}}
.btn{{right:105px;top:1012px;width:370px;height:110px;border-radius:60px;background:#D8BC78;font:500 29px/36px Mon;display:flex;align-items:center;padding-left:62px}}
.bola{{border-radius:50%;background:#1F3A2C;display:flex;align-items:center;justify-content:center}} .bola svg{{width:56%}}
.verde{{background:radial-gradient(ellipse at 50% 112%,#6F6B3D 0,#2B4532 34%,#203A2B 62%);color:#fff}}
.cx{{left:113px;width:868px;height:584px;border:3px solid #C9A65A88;border-radius:58px;text-align:center;padding:38px 42px 0}}
.cx h3{{font:500 45px/60px Mon;color:#D8BC78}} .cx h3 small{{font:500 34px Mon;color:#fff}}
.par{{display:flex;gap:14px;margin-top:26px}} .par div{{flex:1;background:#2D553F;border-radius:34px;height:180px;font:400 36px/50px Mon;padding-top:22px}} .par div span{{display:block;font:500 70px/82px Mon}}
.dest{{font:700 88px/104px Mon;color:#D8BC78;margin-top:24px}} .conta{{font:400 35px/48px Mon;margin-top:8px}}
.nota{{left:60px;width:960px;top:1352px;text-align:center;font:400 28px/38px Mon}}
.ouro{{background:#D8BC78}} h2{{font:700 72px/86px Mon;left:92px;top:204px;width:900px}}
.br{{left:98px;width:882px;background:#FDFCF6;border-radius:28px;padding:26px 50px;font:400 38px/48px Mon}}
.vd{{left:98px;width:882px;background:#1F3A2C;border-radius:28px;padding:30px 40px;display:flex;gap:36px;align-items:center;color:#D8BC78;font:400 42px/54px Mon}} .vd svg{{width:150px;flex:none}} .vd b{{color:#fff;font-size:50px;line-height:60px}}
.pil{{left:98px;width:884px;height:98px;border:2.5px solid #C9A65A;border-radius:50px;display:flex;align-items:center;gap:22px;padding-left:36px;font:400 32px Mon;background:#fff}} .pil svg{{width:48px}}
.fecho{{left:90px;top:938px;width:760px;font:300 49px/62px Mon}} .fecho b{{font-weight:600}}
"""

def telas(d):
    il = b64(Path(d["ilustracao"]) if Path(d["ilustracao"]).exists() else R/d["ilustracao"], "image/svg+xml")
    c, t, k, l, r, f = (d[x] for x in ("capa","texto","comparacao","leitura","resumo","fim"))
    def cx(o, top): 
        return (f'<div class="cx" style="top:{top}px"><h3>{o["titulo"]} <small>(HIPOTÉTICA)</small></h3><div class="par">' +
                "".join(f'<div>{a}<span>{b}</span></div>' for a,b in o["pares"]) + f'</div><div class="dest">{o["destaque"]}</div><div class="conta">{o["conta"]}</div></div>')
    return [
     f'<div class="s"><div class="halo" style="left:750px"></div><img class="ill" style="left:730px" src="{il}"><div class="base" style="left:815px;width:240px"></div><div class="los" style="left:1071.5px"></div><div class="kick" style="left:70px;top:68px;font-weight:300">NOLANA.COM.BR</div><h1>{c["titulo"]}</h1><p style="left:82px;top:{c.get("sub_top",690)}px;width:640px;font-size:55px;line-height:66px">{c["sub"]}</p><div style="left:84px;top:1204px">{logo()}</div></div>',
     f'<div class="s"><div class="halo" style="left:-330px"></div><img class="ill" style="left:-350px" src="{il}"><div class="base" style="left:24px;width:236px"></div><div class="los" style="left:-8.5px"></div><p style="left:91px;top:102px;width:{t.get("largura",800)}px;font-size:60px;line-height:71px">{t["corpo"]}</p><div class="btn">ARRASTA<br>PRO LADO<div class="bola" style="position:absolute;right:0;width:110px;height:110px">{SETA.format(c="#fff")}</div></div></div>',
     f'<div class="s verde">{cx(k["a"],112)}{cx(k["b"],746)}<div class="nota">{k["nota"]}</div></div>',
     f'<div class="s ouro"><div class="kick" style="left:92px;top:106px;font-size:38px;letter-spacing:7px">COMO FAZER A LEITURA:</div><h2>{l["titulo"]}</h2><div class="br" style="top:758px">{l["frase"]}</div><div class="vd" style="top:945px">{AVISO}<div>{l["alerta"]}</div></div></div>',
     f'<div class="s"><div class="kick" style="left:94px;top:106px;font-size:38px;letter-spacing:7px">EM RESUMO,</div><h2 style="left:90px">{r["titulo"]}</h2>' + "".join(f'<div class="pil" style="top:{362+i*127}px">{CHECK}<span>{x}</span></div>' for i,x in enumerate(r["itens"])) + f'<div class="fecho">{r["fecho"]}</div><div class="bola" style="right:62px;top:1238px;width:142px;height:142px">{SETA.format(c="#D8BC78")}</div></div>',
     f'<div class="s" style="background:linear-gradient(#D8BC78 51.3%,#FDFCF6 51.3%)"><p style="left:110px;width:860px;top:250px;text-align:center;font-size:58px;line-height:74px;font-weight:400">{f["texto"]}</p><div style="left:200px;width:680px;top:560px;height:78px;border-radius:40px;background:#1F3A2C;color:#fff;text-align:center;font:400 38px/76px Mon">{f["link"]}</div><div style="left:0;width:1080px;top:1010px;display:flex;justify-content:center">{logo(True,True)}</div></div>',
    ]

def main():
    sp = Path(sys.argv[1]); d = json.loads(sp.read_text()); out = sp.parent
    html = f'<meta charset="utf-8"><style>{CSS}</style>' + "".join(telas(d))
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome") if Path("/usr/bin/google-chrome").exists() else p.chromium.launch()
        g = b.new_page(viewport={"width":1080,"height":1440}); g.set_content(html); g.evaluate("document.fonts.ready"); g.wait_for_timeout(600)
        for i, e in enumerate(g.query_selector_all(".s"), 1): e.screenshot(path=str(out/f"f{i:02d}.jpg"), type="jpeg", quality=93)
        b.close()
    tira = Image.new("RGB", (6*360+50, 480), "#888")
    for i in range(6): tira.paste(Image.open(out/f"f{i+1:02d}.jpg").resize((360,480)), (i*370, 0))
    tira.save(out/"tira.jpg", quality=90); print("ok", out)

if __name__ == "__main__": main()
