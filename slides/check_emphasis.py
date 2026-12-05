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
    out.push({t: t.slice(0, 46), full: t.slice(0, 140), size: parseFloat(getComputedStyle(el).fontSize), isNew: now === 0 ? true : isNew(el)}); };
  for (const el of s.querySelectorAll('svg text')) push(el);
  const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT); const seen = new Set();
  while (w.nextNode()) { const el = w.currentNode.parentElement; if (el.closest('svg') || seen.has(el)) continue; seen.add(el); push(el); }
  return out;
}
"""

flags = 0
outline = ["# 클릭마다 화면에서 가장 크게 나오는 문구", "",
           "`check_emphasis.py`가 만든 목록이다. 줄 하나가 클릭 하나이고, 그 클릭이 새로 보여 주는 글 가운데 가장 큰 것을 적었다. 연습할 때 대본 옆에 두고 본다.", ""]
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
        outline += ["", f"## {i + 1}. " + pg.evaluate(f"document.querySelectorAll('.slide')[{i}].dataset.title"), ""]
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
            if nt is not None:
                same = list(dict.fromkeys(d["full"] for d in new if abs(d["size"] - nt["size"]) < 0.5))
                same = [t for t in same if not any(t != u and t in u for u in same)]   # a <b> inside a paragraph is listed once
                outline.append(f"- 클릭 {k}: " + " / ".join(same) + f"  ({nt['size']:.0f}px)")
            mark = "  " if ok else "!!"
            ns = f'{nt["size"]:.0f}px "{nt["t"]}"' if nt else "(nothing revealed by a data-step)"
            print(f'{mark} {i + 1:02d}-{k}  largest {top["size"]:.0f}px "{top["t"]}"   |   new at this click: {ns}')
    b.close()
outline.append("")
open(os.path.join(HERE, "outline.md"), "w", encoding="utf-8").write("\n".join(outline))
print("states where the click's own text is not the largest:", flags)
