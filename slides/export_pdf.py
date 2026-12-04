"""Writes slides.pdf: one page per slide in its final state (a static fallback for the HTML deck).
With --steps, writes slides_steps.pdf instead: one page per click state, so the talk can be given from a PDF viewer
if the HTML cannot be opened. That file is large and is not committed."""
import io, os, sys
from playwright.sync_api import sync_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = "--steps" in sys.argv
pages = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--force-device-scale-factor=1"])
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto("file://" + os.path.join(HERE, os.environ.get("DECK_HTML", "index.html")))
    pg.wait_for_timeout(500)
    pg.evaluate("window.__instant = true")
    pg.add_style_tag(content="*,*::before,*::after{transition:none!important;animation-duration:0s!important;animation-delay:0s!important}#ctl{display:none!important}")
    for i in range(pg.evaluate("window.__deck.count")):
        n = pg.evaluate(f"window.__deck.steps({i})")
        for k in (range(n + 1) if STEPS else [99]):
            pg.evaluate(f"window.__deck.go({i},{k})")
            pg.wait_for_timeout(90)
            im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
            pages.append(im.resize((1280, 720), Image.LANCZOS) if STEPS else im)
    b.close()
tag = "_short" if "short" in os.environ.get("DECK_HTML", "") else ""
out = os.path.join(HERE, f"slides_steps{tag}.pdf" if STEPS else f"slides{tag}.pdf")
pages[0].save(out, save_all=True, append_images=pages[1:], resolution=96.0 if STEPS else 144.0)
print("pages", len(pages), "bytes", os.path.getsize(out))
