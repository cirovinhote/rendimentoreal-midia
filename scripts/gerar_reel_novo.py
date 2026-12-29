"""Reel no layout novo do Rendimento Real (aprovado pelo Ciro em 29/12/2026).
Uso: python3 scripts/gerar_reel_novo.py posts/<pasta>/reel.json          -> reel.mp4 + reel_previa.jpg
     python3 scripts/gerar_reel_novo.py posts/<pasta>/reel.json previa   -> so reel_previa.jpg
JSON: {"cenas":[...]}; cada cena tem tipo, seg, fundo (violeta|coral|claro|escuro|verde|amarelo) e, se quiser,
titulo (lista de 1-2 linhas), legenda (palavra por palavra, ate 6 palavras) e nota (aviso pequeno).
 numero : numero, sub, conta (true anima a contagem), cor
 cartoes: cartoes (1 a 3 textos curtos)
 barras : barras [[rotulo, valor, texto, cor opcional]] (2 a 4)
 item   : numero, texto (lista de linhas), para listas rapidas
 tela   : tela real do simulador (assets/rendimentoreal/site_simulador.png), fundo escuro
 fim    : chamada, botao
"""
import sys,json,os,base64,subprocess
from playwright.sync_api import sync_playwright
A=os.path.dirname(os.path.abspath(__file__));J=os.path.abspath(sys.argv[1]);D=os.path.dirname(J);R=json.load(open(J))
img=base64.b64encode(open(os.path.join(A,'../assets/rendimentoreal/site_simulador.png'),'rb').read()).decode()
with sync_playwright() as pw:
    b=pw.chromium.launch();g=b.new_page(viewport={'width':1080,'height':1920});g.goto('file://'+A+'/reel_novo.html')
    g.evaluate("async([r,i])=>{R=r;s.src='data:image/png;base64,'+i;await s.decode();await Promise.all([500,700,800,900].map(w=>document.fonts.load(w+' 40px Inter')))}",[R,img])
    q=lambda t:base64.b64decode(g.evaluate(f"(draw({t}),c.toDataURL('image/jpeg',.93).split(',')[1])"))
    a=0;fs=[]
    for i,z in enumerate(R['cenas']):
        fn=f'{D}/_p{i:02d}.jpg';open(fn,'wb').write(q(a+z['seg']*.88));fs.append(fn);a+=z['seg']
    subprocess.run(['montage',*fs,'-tile','5x','-geometry','380x+6+6',D+'/reel_previa.jpg'],check=True);[os.remove(i) for i in fs]
    print('duracao',round(a,1),'s')
    if len(sys.argv)<3:
        tmp=D+'/_tmp.mp4'
        f=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-shortest','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-crf','18','-preset','veryfast','-c:a','aac','-movflags','+faststart',tmp],stdin=subprocess.PIPE)
        for i in range(int(a*30)):f.stdin.write(q(i/30))
        f.stdin.close()
        if f.wait()==0:os.replace(tmp,D+'/reel.mp4')
        else:sys.exit('ffmpeg falhou')
