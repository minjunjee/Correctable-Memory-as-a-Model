"""Builds the deck from deck_a.py, deck_b.py and notes.py.

Writes index.html (one self-contained page) and script.md beside this file.
Fonts (IBM Plex) are read from FONT_DIR, subset to the characters used and inlined.
"""
import base64, html, io, os, re, sys

from fontTools import subset
from fontTools.ttLib import TTFont

import deck_a  # noqa: F401
import deck_b  # noqa: F401
import deck_c  # noqa: F401  (backup slides)
from notes import NOTES
from parts import DEFS, SLIDES, CSS

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.environ.get("DECK_FONTS", "/data/minjun_dev/sites/profile-site/slides/fonts")
OUT_HTML = os.path.join(HERE, "index.html")
OUT_MD = os.path.join(HERE, "script.md")
TITLE = "A Memory Model Knows Only What It Was Asked"
PAUSE_SEC = 15

# DECK_VARIANT=short builds a second deck of about 15 minutes from the same slides: four slides move behind the closing
# slide as backups, and the notes in NOTES_SHORT replace the long ones. Written to index_short.html and script_short.md.
VARIANT = os.environ.get("DECK_VARIANT", "")
MOVED = []
if VARIANT == "short":
    from notes import NOTES_SHORT
    MOVED = ["merge", "read", "cav"]
    talk = [s for s in SLIDES if not s["id"].startswith("b_") and s["id"] not in MOVED]
    SLIDES[:] = talk + [s for s in SLIDES if s["id"] in MOVED] + [s for s in SLIDES if s["id"].startswith("b_")]
    NOTES = {**NOTES, **NOTES_SHORT}
    for s in SLIDES:
        if s["id"] == "replay":
            s["title"] = "Fixing the memory: train again, with replay"
    OUT_HTML = os.path.join(HERE, "index_short.html")
    OUT_MD = os.path.join(HERE, "script_short.md")
elif VARIANT:
    sys.exit(f"unknown DECK_VARIANT {VARIANT!r}")


def is_backup(s):
    return s["id"].startswith("b_") or s["id"] in MOVED


def estimate(text, steps):
    t = re.sub(r"\[클릭\]|\[멈춤\]", "", text)
    syl = len(re.findall(r"[가-힣]", t)) + len(re.findall(r"\d", t)) + len(re.findall(r"[A-Za-z]", t)) / 2.0 + 3 * t.count("%")
    return syl, syl / 4.5 + 2.5 * steps + PAUSE_SEC * text.count("[멈춤]")


def fmt(sec):
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


# ---- checks and timing
cum, total_syl = 0.0, 0.0
for s in SLIDES:
    n = NOTES.get(s["id"])
    if n is None:
        sys.exit(f"no notes for slide {s['id']}")
    clicks = n.count("[클릭]")
    if clicks != s["steps"]:
        sys.exit(f"slide {s['id']}: {clicks} clicks in the script but {s['steps']} build steps")
    syl, sec = estimate(n, s["steps"])
    s["notes"], s["syl"], s["sec"], s["cum"] = n.strip(), syl, sec, cum
    cum += sec
    total_syl += syl

# ---- fonts: subset to the characters the slides use, inline as data URIs
text_src = " ".join(s["body"] + " " + s["title"] + " " + s["cite"] + " " + s["fn"] for s in SLIDES)
plain = html.unescape(re.sub(r"<[^>]+>", " ", text_src))
chars = set(plain) | set(map(chr, range(32, 127))) | set("…’“”·×−→αλΣ²")
chars = {c for c in chars if ord(c) >= 32 and not ("가" <= c <= "힣") and c != "​"}
FONTS = [("IBM Plex Sans", 400, "IBMPlexSans-Regular.woff2"),
         ("IBM Plex Sans", 500, "IBMPlexSans-Medium.woff2"),
         ("IBM Plex Sans", 600, "IBMPlexSans-SemiBold.woff2"),
         ("IBM Plex Mono", 500, "IBMPlexMono-Medium.woff2")]
faces, missing_all = [], {}
for fam, wt, path in FONTS:
    # recalcTimestamp=False keeps the font bytes, and so the page, identical from one build to the next
    font = TTFont(os.path.join(FONT_DIR, path), recalcTimestamp=False)
    cmap = font.getBestCmap()
    missing = sorted(c for c in chars if ord(c) not in cmap)
    if missing:
        missing_all[f"{fam} {wt}"] = missing
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=[ord(c) for c in chars if ord(c) in cmap])
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    faces.append(f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:normal;font-display:block;"
                 f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")

# ---- assemble
def notes_html(n):
    ps = []
    for line in n.split("\n"):
        line = line.strip()
        if not line:
            continue
        line = html.escape(line).replace("[클릭]", '<span class="k">[클릭]</span>').replace("[멈춤]", '<span class="p">[멈춤]</span>')
        ps.append(f"<p>{line}</p>")
    return "".join(ps)


sections = []
for i, s in enumerate(SLIDES, 1):
    inner = (f'<h1>{s["title"]}</h1><div class="body">{s["body"]}</div>' if s["h1"] else s["body"])
    fn = f'<p class="fn">{s["fn"]}</p>' if s["fn"] else ""
    foot = "" if s["id"] == "title" else f'<div class="foot"><span>{s["cite"]}</span><span>{i}</span></div>'
    sections.append(
        f'<section class="slide sl-{s["id"]}" data-steps="{s["steps"]}" data-title="{html.escape(s["title"])}" '
        f'data-sec="{s["sec"]:.0f}" data-cum="{s["cum"]:.0f}">{inner}{fn}{foot}'
        f'<aside class="notes">{notes_html(s["notes"])}</aside></section>')

css = open(os.path.join(HERE, "engine.css"), encoding="utf-8").read() + "\n" + CSS + "\n" + "\n".join(s["css"] for s in SLIDES)
js = open(os.path.join(HERE, "engine.js"), encoding="utf-8").read()
page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<style>{"".join(faces)}</style>
<style>{css}</style>
</head>
<body>
{DEFS}
<div id="viewport"><div id="stage">
{"".join(sections)}
</div></div>
<div id="notes"><div id="notes-meta"></div><div id="notes-body"></div></div>
<div id="ctl"><span id="pos"></span><button id="b-prev" type="button" aria-label="Previous step">Prev</button><button id="b-next" type="button" aria-label="Next step">Next</button><button id="b-notes" type="button">Notes<span class="kh"> (N)</span></button><button id="b-pres" type="button">Presenter<span class="kh"> (P)</span></button><button id="b-full" type="button">Full<span class="kh"> screen (F)</span></button></div>
<script>{js}</script>
</body>
</html>
'''
open(OUT_HTML, "w", encoding="utf-8").write(page)

# ---- script document
md = [f"# {TITLE}: 발표 스크립트" + (" (짧은 판)" if VARIANT == "short" else ""), "",
      f"슬라이드 {len(SLIDES)}장(예비 {sum(1 for s in SLIDES if is_backup(s))}장 포함), 클릭 {sum(s['steps'] for s in SLIDES)}번. "
      f"본 발표 말하는 시간 추정 {fmt(sum(s['sec'] for s in SLIDES if not is_backup(s)))} "
      f"(한국어 분당 270음절, 클릭 한 번에 2.5초, 청중에게 묻는 멈춤 한 번에 {PAUSE_SEC}초로 계산). "
      "[클릭]은 화면을 한 단계 넘기는 자리, [멈춤]은 청중의 답을 기다리는 자리입니다.", ""]
for i, s in enumerate(SLIDES, 1):
    lines = [ln.strip() for ln in s["notes"].split("\n") if ln.strip()]
    if any("[클릭]" in ln[1:] for ln in lines):
        sys.exit(f"slide {s['id']}: a [클릭] in the middle of a line; every [클릭] starts its own line")
    # a blank line between the lines: in rendered Markdown every [클릭] then starts a new paragraph
    md += [f"## {i}. {s['title']}", "", f"이 슬라이드 {fmt(s['sec'])}, 시작 시점 {fmt(s['cum'])}", "", "\n\n".join(lines), ""]
open(OUT_MD, "w", encoding="utf-8").write("\n".join(md))

main = sum(s["sec"] for s in SLIDES if not is_backup(s))
print(f"slides {len(SLIDES)}  clicks {sum(s['steps'] for s in SLIDES)}  syllables {total_syl:.0f}  talk {fmt(main)} (with backup {fmt(cum)})")
for i, s in enumerate(SLIDES, 1):
    print(f"{i:2d} {s['id']:7s} steps {s['steps']}  {fmt(s['sec'])}  start {fmt(s['cum'])}")
print("html bytes", len(page.encode()))
if missing_all:
    print("MISSING GLYPHS:", {k: "".join(v) for k, v in missing_all.items()})
