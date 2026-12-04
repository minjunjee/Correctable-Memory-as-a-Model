"""The rule of this deck, checked by machine: at every click, the thing that the click brings in is the largest text
in the slide body. For every state of the main slides this lists the largest visible text and the largest text that the
click revealed, and flags the states where the second is smaller than the first.

A flag is a prompt to look, not always a defect: a click that only adds a mark to a figure, or a number that stays as the
point of the slide, is flagged too. Titles, the footer and footnotes are left out."""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))

JS = r"""
(now) => {
  const s = document.querySelector('.slide.active');
  const opacity = el => { let o = 1; for (let e = el; e && e !== document.body; e = e.parentElement) {
      const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') return 0; o *= parseFloat(cs.opacity); }
    return o; };
  const isNew = el => { for (let e = el; e && e !== s; e = e.parentElement) if (e.dataset && e.dataset.step !== undefined && +e.dataset.step === now) return true; return false; };
  const out = [];
  const push = el => { const t = el.textContent.trim().replace(/\s+/g, ' '); if (!t) return;
    if (el.closest('h1') || el.closest('.foot') || el.closest('.fn') || el.closest('aside') || el.closest('.qn')) return;
    const o = opacity(el); if (o < 0.6) return;
    out.push({t: t.slice(0, 46), size: parseFloat(getComputedStyle(el).fontSize), isNew: now === 0 ? true : isNew(el)}); };
  for (const el of s.querySelectorAll('svg text')) push(el);
  const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT); const seen = new Set();
  while (w.nextNode()) { const el = w.currentNode.parentElement; if (el.closest('svg') || seen.has(el)) continue; seen.add(el); push(el); }
  return out;
}
"""

flags = 0
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--force-device-scale-factor=1"])
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto("file://" + os.path.join(HERE, "index.html"))
    pg.wait_for_timeout(600)
    pg.evaluate("window.__instant = true")
    pg.add_style_tag(content="*,*::before,*::after{transition:none!important;animation-duration:0s!important;animation-delay:0s!important}")
    n = pg.evaluate("window.__deck.count")
    for i in range(n):
        sid = pg.evaluate(f"document.querySelectorAll('.slide')[{i}].className")
        if "sl-b_" in sid or "sl-title" in sid:
            continue
        steps = pg.evaluate(f"window.__deck.steps({i})")
        for k in range(steps + 1):
            pg.evaluate(f"window.__deck.go({i},{k})")
            pg.wait_for_timeout(60)
            items = pg.evaluate(JS, k)
            if not items:
                continue
            top = max(items, key=lambda d: d["size"])
            new = [d for d in items if d["isNew"]]
            nt = max(new, key=lambda d: d["size"]) if new else None
            ok = nt is not None and nt["size"] >= top["size"] - 0.5
            if not ok:
                flags += 1
            mark = "  " if ok else "!!"
            ns = f'{nt["size"]:.0f}px "{nt["t"]}"' if nt else "(nothing revealed by a data-step)"
            print(f'{mark} {i + 1:02d}-{k}  largest {top["size"]:.0f}px "{top["t"]}"   |   new at this click: {ns}')
    b.close()
print("states where the click's own text is not the largest:", flags)
