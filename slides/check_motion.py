"""Plays every click in real time (transitions on) and compares the settled frame with the instant render from check.py.
Reports steps whose settled frame differs, i.e. an animation that does not end where the instant state says it should."""
import os
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get("DECK_SHOTS") or os.path.join(HERE, "shots")
bad = 0
with sync_playwright() as p:
    eng = os.environ.get("DECK_BROWSER", "chromium")   # compare against instant renders made with the same engine
    b = getattr(p, eng).launch(args=["--no-sandbox", "--force-device-scale-factor=1"] if eng == "chromium" else [])
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto("file://" + os.path.join(HERE, os.environ.get("DECK_HTML", "index.html")))
    pg.wait_for_timeout(500)
    pg.add_style_tag(content="#ctl{display:none!important}")
    n = pg.evaluate("window.__deck.count")
    for i in range(n):
        steps = pg.evaluate(f"window.__deck.steps({i})")
        pg.evaluate(f"window.__deck.go({i},0)")
        pg.wait_for_timeout(700)
        for k in range(steps + 1):
            if k:
                pg.keyboard.press("ArrowRight")
            pg.wait_for_timeout(2300)
            path = os.path.join(SHOTS, f"rt-{i+1:02d}-{k}.png")
            pg.screenshot(path=path)
            ref = os.path.join(SHOTS, f"{i+1:02d}-{k}.png")
            d = ImageChops.difference(Image.open(path).convert("RGB"), Image.open(ref).convert("RGB")).convert("L")
            big = sum(1 for v in d.getdata() if v > 40)
            if big > 300:
                bad += 1
                print(f"s{i+1}-{k}: {big} pixels differ from the instant render")
            else:
                os.remove(path)
    b.close()
print("motion mismatches", bad)
