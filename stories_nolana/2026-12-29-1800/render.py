import os
from PIL import Image
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch();g=b.new_page(viewport={'width':1080,'height':1920})
    g.goto('file://'+os.path.abspath('slides.html'));g.evaluate("document.fonts.ready");g.wait_for_timeout(600)
    for i in range(1,5):
        g.locator(f'#s{i}').screenshot(path=f's0{i}.png')
        Image.open(f's0{i}.png').convert('RGB').save(f's0{i}.jpg',quality=92);os.remove(f's0{i}.png')
    b.close()
