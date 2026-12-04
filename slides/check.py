"""Renders index.html at every build step, saves screenshots to shots/ beside this file (not committed),
and reports text overlaps and out-of-bounds text."""
import json, os, sys
from playwright.sync_api import sync_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get("DECK_SHOTS") or os.path.join(HERE, "shots")
os.makedirs(SHOTS, exist_ok=True)
for f in os.listdir(SHOTS):
    os.remove(os.path.join(SHOTS, f))

JS = r"""
() => {
  const s = document.querySelector('.slide.active');
  const vis = el => { let o = 1; for (let e = el; e && e !== document.body; e = e.parentElement) {
      const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') return false; o *= parseFloat(cs.opacity); }
    return o > 0.3; };
  const items = [];
  for (const el of s.querySelectorAll('svg text')) { if (!vis(el) || !el.textContent.trim()) continue;
    const q = el.getBoundingClientRect();
    // the line box of a glyph run is taller than its ink (about 0.2 em above, 0.18 em below); compare ink, or stacked large lines read as overlapping
    const r = {left: q.left, right: q.right, top: q.top + 0.2 * q.height, bottom: q.bottom - 0.18 * q.height, width: q.width, height: 0.62 * q.height};
    items.push({el, t: el.textContent.trim().slice(0, 40), r}); }
  const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (w.nextNode()) { const n = w.currentNode; if (!n.textContent.trim()) continue; const el = n.parentElement;
    if (el.closest('svg') || el.closest('aside') || seen.has(el) || !vis(el)) continue; seen.add(el);
    const rg = document.createRange(); rg.selectNodeContents(el); const r = rg.getBoundingClientRect();
    items.push({el, t: el.textContent.trim().slice(0, 40), r}); }
  const out = [];
  for (const a of items) { const r = a.r;
    if (r.left < 60 || r.right > 1860 || r.top < 20 || r.bottom > 1066) out.push('OUT   ' + a.t + '  [' + [r.left, r.top, r.right, r.bottom].map(Math.round) + ']'); }
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    const a = items[i], b = items[j]; if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
    if (!a.el.closest('svg') && a.el.parentElement === b.el.parentElement) continue;   // inline runs of one wrapped paragraph
    const x = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left), y = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
    if (x > 4 && y > 4) { const m = Math.min(a.r.width * a.r.height, b.r.width * b.r.height); if (x * y > 0.05 * m) { out.push('OVER  ' + a.t + '  <>  ' + b.t); continue; } }
    const hmin = Math.min(a.r.height, b.r.height);
    if (y > 0.5 * hmin && x > -14 && x < 6) out.push('TIGHT ' + a.t + '  ||  ' + b.t); }
  return out;
}
"""

issues = 0
with sync_playwright() as p:
    # DECK_BROWSER=firefox renders with another engine (its screenshots go wherever DECK_SHOTS points)
    eng = os.environ.get("DECK_BROWSER", "chromium")
    b = getattr(p, eng).launch(args=["--no-sandbox", "--force-device-scale-factor=1"] if eng == "chromium" else [])
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto("file://" + os.path.join(HERE, os.environ.get("DECK_HTML", "index.html")))
    pg.wait_for_timeout(600)
    pg.evaluate("window.__instant = true")
    pg.add_style_tag(content="*,*::before,*::after{transition:none!important;animation-duration:0s!important;animation-delay:0s!important}#ctl{display:none!important}")
    n = pg.evaluate("window.__deck.count")
    fonts = pg.evaluate("document.fonts.check('600 40px \"IBM Plex Sans\"') && document.fonts.check('500 20px \"IBM Plex Mono\"')")
    print("slides", n, "fonts loaded", fonts)
    for i in range(n):
        steps = pg.evaluate(f"window.__deck.steps({i})")
        for k in range(steps + 1):
            pg.evaluate(f"window.__deck.go({i},{k})")
            pg.wait_for_timeout(90)
            pg.screenshot(path=os.path.join(SHOTS, f"{i+1:02d}-{k}.png"))
            for line in pg.evaluate(JS):
                issues += 1
                print(f"s{i+1}-{k}: {line}")
    if errs:
        print("PAGE ERRORS:", errs[:8])
    b.close()
print("issues", issues)

# contact sheets of the final state of each slide, 2 x 2 per sheet
finals = {}
for f in sorted(os.listdir(SHOTS)):
    finals[f[:2]] = f
names = [finals[k] for k in sorted(finals)]
for si in range(0, len(names), 4):
    sheet = Image.new("RGB", (1920, 1080), "#888888")
    for j, nm in enumerate(names[si:si + 4]):
        im = Image.open(os.path.join(SHOTS, nm)).resize((956, 538), Image.LANCZOS)
        sheet.paste(im, ((j % 2) * 964, (j // 2) * 542))
    sheet.save(os.path.join(SHOTS, f"sheet-{si//4+1}.png"))
print("sheets", (len(names) + 3) // 4)
