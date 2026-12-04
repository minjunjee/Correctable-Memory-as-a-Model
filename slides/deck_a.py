"""Slides 1 to 11: the question, looking up and memorizing, one changing fact, what we did,
and three ways to fix a memory on single-fact sentences.

Rule of this version: on every slide the one thing the audience must take away is the largest thing in the body.
Small labels, value pairs and side notes went to the script."""
from parts import *

PRESENTER = "Minjun Jee"
CP = ""   # no running footer: each slide's footnote names its source
FACTS = ["Luka Dumančić", "born 27 October 1998", "Croatian", "football player", "plays for Rudeš"]
NEWF = "plays for NK Nafta Lendava"
TESTQ = "Which team does Luka Dumančić play for?"
# one pair of axes for every map in the talk
XL1, YL1 = "what changed: % right", "what did not change: % right"


def plane1():
    """The map of the first testbed: a square, both axes 0 to 100."""
    return Plane(1100, 650, 550, 550, XL1, YL1)


# ---------------------------------------------------------------- 1 title
def _mini(last="acc", note=None):
    """The running sentence, small: five facts, a training question under four of them, none under the fifth."""
    o, x = [], 0
    for i, f in enumerate(FACTS):
        s, w = fact(x, 0, f, h=58, size=22, pad=18, cls=(last if i == 4 else ""))
        o.append(s)
        if i < 4:
            o.append(qchip(x + w / 2 - 20, 74, s=40, extra=f' style="transition-delay:{0.5 + 0.35 * i:.2f}s"'))
        elif note:
            o.append(T(x + w / 2, 102, note, 22, "a b", anchor="middle"))
        x += w + 10
    return "".join(o), x


_m, _mw = _mini()
S("title", "Title", f'''
<div class="ts">
 <p class="ts-t">A Memory Model Knows<br>Only What It Was Asked</p>
 <p class="ts-s">Limits of updating question-trained language model memories</p>
 <svg class="ts-m" width="{_mw * 1.3:.0f}" height="{124 * 1.3:.0f}" viewBox="-4 -4 {_mw:.0f} 124" aria-hidden="true">{_m}</svg>
 <p class="ts-b">Presented by {PRESENTER}</p>
</div>''', h1=False, css='''
.ts{position:absolute;left:110px;top:180px;width:1700px}
.ts-t{font-size:112px;line-height:1.05;font-weight:600;letter-spacing:-.028em;margin:0}
.ts-s{font-size:42px;color:var(--ink2);margin:40px 0 0}
.ts-m{display:block;margin:84px 0 0}
.ts-b{font-size:28px;color:var(--ink2);margin:64px 0 0}
.sl-title .qc{opacity:0;transform:translateY(-14px);transition:opacity .5s ease,transform .5s cubic-bezier(.2,.7,.2,1)}
.sl-title.active .qc{opacity:1;transform:none}
.sl-title .fc.acc rect{transition:fill .6s ease 2.1s,stroke .6s ease 2.1s;fill:var(--paper);stroke:var(--ink2)}
.sl-title .fc.acc text{transition:fill .6s ease 2.1s;fill:var(--ink)}
.sl-title.active .fc.acc rect{fill:var(--acc-soft);stroke:var(--acc)}
.sl-title.active .fc.acc text{fill:var(--acc-ink)}
''')

# ---------------------------------------------------------------- 2 question 1
def _q1fig():
    a, aw = fact(0, 40, "old password", cls="old", size=40, h=110)
    b, bw = fact(0, 300, "new password", cls="acc", size=40, h=110)
    o = f'<g class="q1a">{a}</g><g class="q1b">' + arrow(aw / 2, 164, aw / 2, 286) + b + '</g>'
    return f'<div class="qfig">{svg(o, 430, "An old value has to become a new value", w=440)}</div>'


S("q1", "Question 1", '''
<div class="q"><p class="qn">Question 1</p>
<p class="qt">You changed your password last week.<br>Which one do your fingers type today?</p>
<p class="q2 rise" data-step="1">How do you change <b>one fact</b> a language model has memorized, <b>and nothing else</b>?</p></div>''' + _q1fig(), steps=1, h1=False, css='''
.sl-q1 .q1a{opacity:1}
.sl-q1 .q1b{opacity:0;transition:opacity .5s ease}
.sl-q1.ge1 .q1b{opacity:1}
.sl-q1 .q{width:1130px}
.sl-q1 .qt{font-size:60px;text-wrap:initial}
.sl-q1 .q2{font-size:54px;color:var(--ink);margin-top:64px}
.sl-q1 .q2 b{font-weight:600;color:var(--acc-ink)}
''')

# ---------------------------------------------------------------- 3 looking up and memorizing
def _card(x, y, hit=False):
    """The documents, reduced to the one sentence that matters."""
    o = f'<rect x="{x}" y="{y}" width="430" height="150" rx="16" class="box"/>'
    o += T(x + 24, y + 40, "…", 30, "m") + T(x + 24, y + 136, "…", 30, "m")
    if hit:
        o += f'<rect x="{x + 12}" y="{y + 52}" width="406" height="56" rx="10" class="note hit"/>'
    o += T(x + 26, y + 92, "… plays for Rudeš.", 34, "a md" if hit else "g")
    return o


def _ways():
    o = T(0, 50, TESTQ, 46, "b")
    # look it up
    o += big(0, 200, ["Look it up"], 88, step=1) + T(0, 256, "read the documents at every question", 34, "g", step=1)
    o += f'<g data-step="1">' + _card(640, 120, hit=True) + '</g>'
    o += arrow(1082, 195, 1136, 195, step=1)
    o += box(1148, 135, 250, 120, "model", size=48, step=1)
    o += arrow(1410, 195, 1464, 195, step=1)
    c, cw = fact(1476, 145, "Rudeš", size=44, h=100, pad=24, step=1)
    o += c
    # memorize it
    o += big(0, 500, ["Memorize it"], 88, step=2) + T(0, 556, "train on them once, put them away", 34, "g", step=2)
    o += f'<g data-step="2" data-until="3">' + _card(640, 420) + '</g>'
    o += f'<rect x="640" y="420" width="430" height="150" rx="16" class="cov"/>' + T(855, 507, "put away", 36, "covt", anchor="middle")
    o += arrow(1082, 495, 1136, 495, cls="s-acc", w=4, mk="ah-acc", step=2, until=3) + T(1109, 466, "train", 28, "a b", anchor="middle", step=2, until=3)
    o += box(1148, 435, 250, 120, "model", size=48, step=2)
    o += arrow(1410, 495, 1464, 495, step=3)
    c, cw = fact(1476, 445, "Rudeš", size=44, h=100, pad=24, step=3)
    o += c
    o += big(0, 706, ["A model that memorized is called a memory."], 60, step=4)
    o += T(0, 764, "What it knows is in its weights: the numbers inside it.", 38, "g", step=4)
    return svg(o, 780, "Two ways to answer a question from documents: search and read them every time, or train a model on them once and answer from memory")


S("ways", "Looking up and memorizing", _ways(), steps=4, css='''
.note.hit{stroke:var(--acc);stroke-width:2.5;fill:var(--acc-soft)}
.sl-ways .cov{fill:var(--soft)}
.sl-ways .covt{fill:var(--ink2)}
.sl-ways.ge3 .cov{transform:scaleY(1)}
.sl-ways.ge3 .covt{opacity:1}
''')

# ---------------------------------------------------------------- 4 memory as a model
MAMQ = [("On what date was Luka Dumančić born?", "27 October 1998"), ("What nationality is Luka Dumančić?", "Croatian"),
        ("What profession does Luka Dumančić have?", "football player")]


def _mam():
    o = f'<rect x="0" y="20" width="560" height="160" rx="16" class="box"/>'
    for i, ln in enumerate(("Luka Dumančić (born 27 October 1998)", "is a Croatian football player", "who plays for Rudeš.")):
        o += T(24, 68 + i * 42, ln, 28, "g")
    o += T(0, 218, "one sentence, among thousands", 28, "g")
    o += arrow(574, 100, 640, 100, step=1)
    o += T(664, 40, "training questions, written by a large LLM", 28, "g", step=1)
    for (q, a), y in zip(MAMQ, (92, 142, 192)):
        o += T(664, y, q, 30, "", step=1) + T(1340, y, a, 32, "b", step=1)
    o += poly([(1340, 222), (1340, 318)], w=3, step=2) + T(1360, 282, "fine-tune", 32, "g", step=2)
    o += poly([(280, 232), (280, 286), (1180, 286), (1180, 318)], w=3, step=2) + T(730, 274, "and the sentences themselves", 28, "g", anchor="middle", step=2)
    o += f'<g data-step="2"><rect x="980" y="330" width="720" height="210" rx="18" class="box"/>' + T(1340, 440, "memory", 96, "b", anchor="middle") + T(1340, 500, "a small language model", 34, "g", anchor="middle") + '</g>'
    o += box(0, 366, 400, 140, "large LLM", size=52, step=3)
    o += arrow(414, 406, 966, 406, w=3, step=3) + T(690, 388, MAMQ[1][0], 30, "", anchor="middle", step=3)
    o += arrow(966, 476, 414, 476, w=3, step=3) + T(690, 530, "Croatian", 48, "b", anchor="middle", step=3)
    o += big(0, 660, ["The memory studied the sentences", "and the training questions."], 62, step=4)
    return svg(o, 750, "A sentence becomes generated questions and answers, a small language model is fine-tuned on them and on the sentences, and a large model queries it")


S("mam", "Memory as a model", _mam(), steps=4, cite="MeMo: Quek et al., Memory as a Model, 2026")

# ---------------------------------------------------------------- 5 a fact changes
def _fact():
    kw = dict(h=88, size=32, gap=12, pad=22)
    o = T(0, 34, "Wikipedia, June 2024", 30, "g")
    s, _ = sentence(0, 52, FACTS, **kw)
    o += s
    o += T(0, 204, "July 2024", 30, "g", step=1)
    s, _ = sentence(0, 222, FACTS[:4] + [NEWF], classes={0: "dim", 1: "dim", 2: "dim", 3: "dim", 4: "acc"}, step=1, **kw)
    o += s
    o += T(0, 410, TESTQ, 54, "b", step=2)
    o += T(0, 556, "The memory still says", 50, "g", step=2)
    w, _w = fact(560, 468, "Rudeš", cls="old wrong", size=104, h=150, pad=44, step=2)
    o += w
    o += big(0, 730, ["Goal: new value in, everything else kept."], 66, step=3)
    return svg(o, 750, "A Wikipedia sentence about Luka Dumančić changes its club between June and July 2024")


S("fact", "A fact changes", _fact(), steps=3, cite=CP,
  fn="The change comes from HoH (Ouyang et al., ACL 2025), which collects changes between monthly Wikipedia snapshots.", css='''
.sl-fact .wrong{transform-box:fill-box;transform-origin:center}
.sl-fact.ge2 .wrong{animation:wob .5s ease .6s}
.sl-fact .fc.old rect{stroke-width:4}
''')

# ---------------------------------------------------------------- 6 what we did
def _did():
    X = [0, 440, 880, 1320]
    heads = ["Build a memory", "Change facts", "Fix the memory", "Ask it again"]
    o = ""
    for i, (x, h) in enumerate(zip(X, heads)):
        o += T(x, 50, str(i + 1), 40, "m mono", step=(i or None)) + T(x + 44, 50, h, 44, "b", step=(i or None))
    o += f'<rect x="0" y="84" width="380" height="124" rx="16" class="box"/>' + T(190, 166, "memory", 56, "b", anchor="middle")
    a, aw = fact(440, 84, "plays for Rudeš", cls="old", size=26, h=56, pad=16, step=1)
    b, bw = fact(440, 152, NEWF, cls="acc", size=26, h=56, pad=16, step=1)
    o += a + b
    o += f'<g data-step="2"><rect x="880" y="84" width="380" height="124" rx="16" class="box upd"/>' + T(1070, 166, "memory", 56, "b", anchor="middle") + '</g>'
    o += T(1320, 138, "New value?", 52, "b", step=3) + T(1320, 204, "The rest right?", 52, "b", step=3)
    # the two testbeds, drawn with the deck's own chips: a question box under every fact that has a training question
    o += T(0, 318, "Testbed 1", 44, "b", step=4) + T(232, 318, "one fact per sentence", 40, "g", step=4)
    c, cw = fact(0, 342, "The author of The French Lieutenant's Woman is John Fowles", size=30, h=64, pad=20, step=4)
    o += c + qchip(cw / 2 - 24, 414, s=48, step=4) + T(cw / 2 + 44, 448, "a training question about it", 32, "g", step=4)
    o += T(0, 540, "Testbed 2", 44, "b", step=5) + T(232, 540, "real sentences, several facts", 40, "g", step=5)
    c, pos = sentence(0, 564, FACTS, h=64, size=30, gap=10, pad=18, classes={4: "acc"}, step=5)
    o += c
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 24, 636, s=48, step=5)
    x5, w5 = pos[4]
    o += T(x5 + w5 / 2, 672, "no question", 40, "a b", anchor="middle", step=6)
    o += big(0, 770, ["In testbed 2 we vary one thing: is the tested fact asked about?"], 46, step=6)
    return svg(o, 790, "The experiment in four stages: build a memory, change some facts, fix the memory, ask it again; done in two testbeds")


S("did", "What we did", _did(), steps=6, css='''
.box.upd{stroke:var(--acc);fill:var(--acc-soft)}
''')

# ---------------------------------------------------------------- 7 testbed 1 and the map
def _tb1():
    o = '<g class="lft">' + T(0, 44, "The author of The French Lieutenant's Woman is", 36, "")
    a, aw = fact(0, 70, "John Fowles", size=48, h=104, pad=28, step=0, until=1)
    a2, _ = fact(0, 70, "John Fowles", size=48, h=104, pad=28, cls="old", step=1)
    b, bw = fact(aw + 80, 70, "William Gibson", size=48, h=104, pad=28, cls="acc", step=1)
    o += a + a2 + arrow(aw + 14, 122, aw + 66, 122, w=3, step=1) + b
    o += T(0, 262, "5,186 facts memorized.", 50, "b") + T(0, 326, "1,358 of them change.", 50, "b", step=1)
    o += T(0, 430, "A test question chains two to four facts:", 32, "g", step=2)
    o += T(0, 478, "What is the country of citizenship of the author", 34, "b", step=2)
    o += T(0, 522, "of The French Lieutenant's Woman?", 34, "b", step=2)
    c1, w1 = fact(132, 552, "William Gibson", size=30, h=72, pad=22, cls="acc", step=2)
    x2 = 132 + w1 + 24
    c2, w2 = fact(x2 + 222, 552, "United States", size=30, h=72, pad=22, step=2)
    o += T(0, 598, "author", 30, "g", step=2) + arrow(100, 588, 124, 588, step=2) + c1
    o += T(x2, 598, "citizenship", 30, "g", step=2) + arrow(x2 + 176, 588, x2 + 212, 588, step=2) + c2
    o += '</g>'
    p = plane1()
    o += p.axes(step=3)
    o += p.corner("tr", ["new values in,", "the rest kept"], step=3) + p.corner("br", ["new values in,", "the rest lost"], step=3)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", step=3, dx=28, dy=52, size=40, lcls="b", sub="2% and 98%")
    return svg(o, 760, "A single-fact sentence changes its value; a test question chains several facts; the old memory sits in the top left of the map")


S("tb1", "Testbed 1: one fact per sentence", _tb1(), steps=3, cite=CP,
  fn="MQuAKE-Remastered (Zhong et al., ICLR 2025). The changes are invented for the benchmark.", css='''
.sl-tb1 .lft{transition:opacity .5s ease}
.sl-tb1.ge3 .lft{opacity:.6}
''')

# ---------------------------------------------------------------- 8 fix 1: merging
def _merge():
    o = box(0, 10, 360, 100, "old memory", size=44)
    o += box(0, 150, 360, 100, "second model", size=44)
    o += poly([(372, 60), (430, 60), (430, 130)], mk=None, w=3) + poly([(372, 200), (430, 200), (430, 130)], mk=None, w=3)
    o += arrow(430, 130, 486, 130, w=3)
    o += box(500, 80, 280, 100, "merged", size=44)
    for k, a in enumerate(("α = 0", "α = 0.5", "α = 0.7, 0.8")):
        o += T(640, 240, a, 44, "b" if k else "b m", anchor="middle", step=k, until=(k + 1 if k < 2 else None))
    o += T(0, 302, "second model: trained on the 1,358 changes only", 28, "g")
    o += T(0, 340, "α: its share of the mix", 28, "g")
    o += big(0, 470, ["MeMo adds new", "documents this way."], 64, "b m", step=0, until=1)
    o += big(0, 470, ["Half and half:", "nothing moves."], 84, step=1, until=2)
    o += big(0, 470, ["New values in,", "the rest lost."], 84, step=2)
    o += T(0, 668, "Three other merging methods: no better.", 38, "g", step=3)
    p = plane1()
    o += p.axes()
    o += p.corner("br", ["new values in,", "the rest lost"])
    # the mixes that were measured are the dots; nothing was measured between them, so the joins are thin and dotted
    o += p.path([(2.4, 98.1), (5.3, 95.7)], cls="s-acc thin", w=3, draw=False, step=1)
    o += p.path([(5.3, 95.7), (72.5, 37.0), (73.3, 18.6)], cls="s-acc thin", w=3, draw=False, step=2)
    ox, oy = p.px(2.4), p.py(98.1)
    o += p.point(2.4, 98.1, cls="f-ink")
    o += T(ox + 38, oy + 14, "old memory", 34, "b") + T(ox + 240, oy + 14, "and α = 0.5", 34, "a b", step=1)
    o += p.point(5.3, 95.7, cls="f-acc", step=1)
    o += p.point(72.5, 37.0, "α = 0.7", cls="f-acc", step=2, dx=-26, dy=4, anchor="end", size=38, lcls="b")
    o += p.point(73.3, 18.6, "α = 0.8", cls="f-acc", step=2, dx=-26, dy=-18, anchor="end", size=38, lcls="b")
    for xv, yv in ((5.0, 88.5), (3.7, 96.8), (7.3, 39.2)):
        o += p.point(xv, yv, cls="gray", step=3, r=10)
    lx = ox + 6
    o += (f'<path d="M{p.px(5.0):.0f},{p.py(88.5) + 14:.0f} L{lx + 10:.0f},236 M{p.px(7.3):.0f},{p.py(39.2) - 14:.0f} L{lx + 14:.0f},316" '
          f'class="s-m f-none" stroke-width="1.5" data-step="3"/>')
    o += T(lx, 268, "three other", 28, "g", step=3) + T(lx, 302, "methods", 28, "g", step=3)
    return svg(o, 760, "Merging at an increasing share of the second model moves the memory from the top left to the bottom right of the map, never to the goal")


S("merge", "Fix 1: merge in the changes", _merge(), steps=3, cite=CP,
  fn="Table 1 of the paper. Dots are the measured mixes. Other methods: task arithmetic, TIES, DARE.")

# ---------------------------------------------------------------- 9 fix 2: reading
def _read():
    o = T(0, 34, "Which company is C-130J Super Hercules produced by?", 32, "b")
    o += f'<rect x="0" y="54" width="960" height="52" rx="10" class="note hit"/>'
    o += T(18, 90, "note: The company that produced C-130J Super Hercules is Rolls-Royce.", 27, "a md")
    o += poly([(120, 118), (120, 168)], w=3)
    o += box(0, 180, 240, 96, "memory", size=44)
    o += arrow(252, 228, 310, 228, w=3)
    o += T(326, 242, "reads the note, answers", 32, "g", step=0, until=3)
    w, _w = fact(326, 176, "Lockheed Martin", cls="old wrong", step=3, size=44, h=104, pad=26)
    o += w
    # the two numbers this slide is about
    o += T(0, 372, "nothing memorized", 38, "g", step=1) + N(0, 520, 93.4, 150, "b m", at=1, step=1)
    o += T(520, 372, "old facts memorized", 38, "g", step=2) + N(520, 520, 58.0, 150, "b", at=2, step=2)
    o += big(0, 640, ["Same note, same model."], 56, step=2)
    o += T(0, 700, "It answers with what it memorized.", 40, "g", step=3)
    p = plane1()
    o += p.axes()
    o += p.move((2.4, 98.1), (58.0, 98.8), step=2)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", dx=26, dy=58, lcls="b")
    ax, ay = p.px(93.4), p.py(97.4)
    o += p.diamond(93.4, 97.4, step=1)
    o += T(p.px(100), ay + 150, "nothing", 34, "b", anchor="end", step=1) + T(p.px(100), ay + 190, "memorized", 34, "b", anchor="end", step=1)
    o += f'<path d="M{ax + 6:.0f},{ay + 20:.0f} L{p.px(100) - 40:.0f},{ay + 114:.0f}" class="s-m f-none" stroke-width="1.8" data-step="1"/>'
    bx, by = p.px(58.0), p.py(98.8)
    o += p.point(58.0, 98.8, cls="f-acc", step=2)
    o += T(bx, by + 58, "+ notes", 34, "a b", anchor="middle", step=2)
    return svg(o, 760, "Reading the new fact moves the old memory only partway to the right; the same model without memorization gets almost to the goal")


S("read", "Fix 2: let it read the new fact", _read(), steps=3, cite=CP,
  fn="Table 1 of the paper. Notes: five sentences found for the question, all up to date. The Rolls-Royce change is the benchmark's invention.", css='''
.note.hit{stroke:var(--acc);stroke-width:2.5;fill:var(--acc-soft)}
.sl-read .wrong{transform-box:fill-box;transform-origin:center}
.sl-read.ge3 .wrong{animation:wob .5s ease .5s}
''')

# ---------------------------------------------------------------- 10 fix 3: replay
def _replay():
    o = ""
    for i in range(6):
        o += qchip(i * 62, 4, s=54, cls="acc" if i % 2 == 0 else "")
    o += T(396, 44, "new + replayed questions", 38, "b")
    o += T(0, 104, "replayed: a question about a fact that did not change", 30, "g")
    o += T(0, 214, "what changed", 38, "g", step=1) + N(0, 362, 97.4, 150, "b", at=1, step=1)
    o += T(520, 214, "the rest", 38, "g", step=1) + N(520, 362, 97.4, 150, "b", at=1, step=1)
    o += big(0, 470, ["at 28.5% of the cost of retraining"], 50, step=2)
    o += big(0, 624, ["The catch: one fact per sentence."], 60, "b a", step=3)
    o += T(0, 684, "So every training question asks about the tested fact.", 36, "g", step=3)
    p = plane1()
    o += p.axes()
    o += p.corner("br", ["new values in,", "the rest lost"])
    o += p.point(78.0, 36.0, "no replay", cls="gray", dx=-24, dy=12, anchor="end", r=12)
    o += p.move((2.4, 98.1), (97.4, 97.4), step=1)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", dx=26, dy=58, lcls="b")
    o += p.point(97.4, 97.4, "with replay", cls="f-acc", step=1, dx=14, dy=72, anchor="end", size=40, lcls="a b")
    return svg(o, 760, "Training on the changes alone lands in the bottom right; adding replayed unchanged facts moves the memory to the goal corner")


S("replay", "Fix 3: train again, with replay", _replay(), steps=3, cite=CP,
  fn="Table 1 of the paper, one run. Over three runs: 96.7 to 97.4% and 97.4 to 97.9%.")

# ---------------------------------------------------------------- 11 question 2
def _q2fig():
    o = ""
    for j in range(6):
        o += qchip(j * 74, 0, s=62)
    o += T(0, 108, "six practice questions", 30, "g")
    o += '<g class="exam">' + qchip(0, 190, s=62, cls="acc") + T(84, 234, "the exam question", 36, "a b") + T(0, 298, "about something they did not cover", 28, "g") + '</g>'
    return f'<div class="qfig">{svg(o, 320, "Six practice questions, and one exam question about something they did not cover", w=470)}</div>'


S("q2", "Question 2", '''
<div class="q"><p class="qn">Question 2</p>
<p class="qt">You studied one textbook page<br>with six practice questions.<br>The exam asks about a detail<br>none of them covered.<br>Can you answer it?</p>
<p class="q2 rise" data-step="1">How many practice questions does <b>one detail</b> need?</p></div>''' + _q2fig(), steps=1, h1=False, css='''
.sl-q2 .qt{font-size:60px;text-wrap:initial}
.sl-q2 .q{top:170px}
.sl-q2 .q2{margin-top:44px;font-size:54px;color:var(--ink)}
.sl-q2 .q2 b{font-weight:600;color:var(--acc-ink)}
.sl-q2 .exam{opacity:0;transition:opacity .5s ease}
.sl-q2.active .exam{opacity:1;transition-delay:.9s}
''')
