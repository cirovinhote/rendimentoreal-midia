import sys,base64,subprocess,os
from playwright.sync_api import sync_playwright
D=20.0
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--allow-file-access-from-files']);g=b.new_page(viewport={'width':1080,'height':1920});g.goto('file://'+os.path.abspath('video.html')+'');g.wait_for_function('document.getElementById("lg").complete')
    g.evaluate("Promise.all(['400 30px Montserrat','500 30px Montserrat','600 30px Montserrat','600 92px \"Crimson Text\"'].map(f=>document.fonts.load(f)))")
    fr=lambda t:base64.b64decode(g.evaluate(f"(draw({t}),c.toDataURL('image/jpeg',.94).split(',')[1])"))
    if len(sys.argv)>1:
        for i,t in enumerate([1.5,5.5,7.0,9.5,12.0,14.5,16.0,18.0,19.9]):open(f's{i}.jpg','wb').write(fr(t))
        subprocess.run('montage s?.jpg -tile 5x -geometry 400x+6+6 m.jpg',shell=True)
    else:
        f=subprocess.Popen('ffmpeg -y -loglevel error -f image2pipe -framerate 30 -c:v mjpeg -i - -f lavfi -i anullsrc=r=44100:cl=stereo -shortest -c:v libx264 -crf 17 -preset veryfast -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -movflags +faststart tmp.mp4',shell=True,stdin=subprocess.PIPE)
        for i in range(int(D*30)):f.stdin.write(fr(i/30))
        f.stdin.close()
        if f.wait()==0:os.rename('tmp.mp4','video.mp4')
