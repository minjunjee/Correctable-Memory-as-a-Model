"""Writes slides.pdf: one page per slide in its final state (a static fallback for the HTML deck)."""
import io, os
from playwright.sync_api import sync_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
pages = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--force-device-scale-factor=1"])
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto("file://" + os.path.join(HERE, "index.html"))
    pg.wait_for_timeout(500)
    pg.evaluate("window.__instant = true")
    pg.add_style_tag(content="*,*::before,*::after{transition:none!important;animation-duration:0s!important;animation-delay:0s!important}#ctl{display:none!important}")
    for i in range(pg.evaluate("window.__deck.count")):
        pg.evaluate(f"window.__deck.go({i},99)")
        pg.wait_for_timeout(90)
        pages.append(Image.open(io.BytesIO(pg.screenshot())).convert("RGB"))
    b.close()
out = os.path.join(HERE, "slides.pdf")
pages[0].save(out, save_all=True, append_images=pages[1:], resolution=144.0)
print("pages", len(pages), "bytes", os.path.getsize(out))
