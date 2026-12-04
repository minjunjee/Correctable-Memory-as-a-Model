"""Slides 12 to 18: several facts per sentence, the memorizing-only experiment, the reader and the memory, and what follows.
Three analysis slides (initial memory and updates, the ceiling of any chooser, what the question generator knows)
are registered at the end as backups.

Marks, the same on every figure: black dot = the starting point; blue dot = the method being shown; hollow blue = trained
on untargeted questions; black diamond = a reference with no memory or nothing memorized; gray dot = other methods and controls.

Rule of this version: on every slide the one thing the audience must take away is the largest thing in the body."""
from parts import *
from deck_a import CP, FACTS, NEWF, TESTQ, XL1, YL1, _mini, plane1

UNQ = ["What is the full name of the Croatian football player mentioned in the text?",
       "On what date was Luka Dumančić born?",
       "What nationality is Luka Dumančić?",
       "What profession does Luka Dumančić have?"]
TGQ2 = ["What is the name of the team Luka Dumančić represents?",
        "What is the current club affiliation of Luka Dumančić?"]
XL2, YL2 = XL1, YL1   # the same two axes as in the first testbed


def claim(lines, sub=(), x=0, y=70, size=36, step=None, until=None, lh=None, subsize=26, cls="b"):
    """The sentence a step makes: a few large lines and an optional gray line or two under them."""
    lh = lh or round(size * 1.28)
    o = "".join(T(x, y + i * lh, ln, size, cls, step=step, until=until) for i, ln in enumerate(lines))
    y2 = y + (len(lines) - 1) * lh + round(subsize * 1.9)
    o += "".join(T(x, y2 + i * round(subsize * 1.36), ln, subsize, "g", step=step, until=until) for i, ln in enumerate(sub))
    return o


# ---------------------------------------------------------------- 12 several facts per sentence
def _multi():
    s, pos = sentence(0, 20, FACTS, h=92, size=34, gap=12, pad=22)
    o = s
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 28, 124, s=56, label=str(i + 1), step=1)
    x5, w5 = pos[4]
    o += T(x5 + w5 / 2, 172, "no question", 48, "a b", anchor="middle", step=2, until=4)
    for j in range(5):
        o += qchip(x5 + w5 / 2 - 150 + j * 61, 124, s=56, cls="acc", step=4)
    o += T(0, 262, "Training questions a large LLM wrote for this sentence", 32, "g", step=1, until=3)
    o += T(0, 262, "Untargeted: the writer sees only the sentence", 40, "b", step=3)
    for i, q in enumerate(UNQ):
        o += T(0, 314 + i * 42, str(i + 1), 26, "m mono", step=1) + T(38, 314 + i * 42, q, 25, "g", step=1)
    o += T(0, 560, "The test asks", 34, "g", step=2) + big(0, 640, [TESTQ], 72, step=2)
    o += T(1010, 262, "Targeted: also told the answer", 40, "b a", step=4)
    for i, q in enumerate(TGQ2):
        o += T(1010, 314 + i * 42, q, 25, "a", step=4)
    o += T(1010, 314 + 2 * 42, "and three more about the club", 25, "a", step=4)
    o += T(1010, 470, "Impossible in practice: the best case only.", 30, "g", step=4)
    return svg(o, 680, "The sentence about Luka Dumančić states five facts; the generated questions ask about four of them and the test asks about the fifth")


S("multi", "Several facts in one sentence", _multi(), steps=4, cite=CP,
  fn="The questions actually generated for this sentence. Six are requested each time; some are filtered out.", css='''
.sl-multi .fc.f4 rect{transition:fill .5s ease,stroke .5s ease}
.sl-multi.ge2 .fc.f4 rect{fill:var(--acc-soft);stroke:var(--acc)}
.sl-multi.ge2 .fc.f4 text{fill:var(--acc-ink)}
''')

# ---------------------------------------------------------------- 13 the memorizing-only experiment
CURVES = {"0.8B": [9.0, 44.3, 63.3, 74.6, 78.2], "2B": [15.8, 56.8, 71.4, 79.0, 80.8], "4B": [23.5, 64.6, 74.9, 80.3, 82.3],
          "1.5B": [8.7, 48.1, 65.4, 76.8, 77.3], "7B": [20.0, 65.1, 74.9, 80.3, 82.8]}


def _k():
    x0, x1, y0, y1 = 100, 960, 610, 70
    px = lambda k: x0 + (x1 - x0) * k / 6
    py = lambda v: y0 - (y0 - y1) * v / 100
    ks = [0, 1, 2, 4, 6]
    tx = 1060
    o = ""
    for v in (0, 25, 50, 75, 100):
        o += f'<path d="M{x0},{py(v):.1f} H{x1}" class="{"s-g" if v == 0 else "s-line"} f-none" stroke-width="{2.2 if v == 0 else 1.3}"/>'
        o += T(x0 - 16, py(v) + 10, str(v), 28, "m", anchor="end")
    o += T(x0 - 50, py(100) - 30, "a new wording of the question: % right", 30, "g")
    for k in ks:
        o += f'<path d="M{px(k):.1f},{y0} V{y0 + 10}" class="s-g f-none" stroke-width="2.2"/>'
        o += T(px(k), y0 + 52, str(k), 36, "b", anchor="middle")
    o += T(x1, y0 + 104, "training questions about the tested fact, out of six", 30, "g", anchor="end")
    # asked in the exact wording of a training question: a band, since it is a range, and only where such a question exists
    o += f'<rect x="{px(1):.1f}" y="{py(99.7):.1f}" width="{x1 - px(1):.1f}" height="{py(95.7) - py(99.7):.1f}" class="band" data-step="4"/>'
    o += T(x1, py(95.7) + 40, "same wording as in training: 96 to 100%", 32, "b", anchor="end", step=4)
    for nm in ("2B", "4B", "7B", "1.5B"):
        vs = CURVES[nm]
        d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
        o += f'<path d="{d}" class="s-m f-none" stroke-width="2.5" stroke-linejoin="round" data-step="3"/>'
    o += T(x1 - 10, py(30), "gray: larger models, same shape", 30, "g", anchor="end", step=3)
    vs = CURVES["0.8B"]
    d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
    o += f'<path d="{d}" class="s-acc f-none draw" stroke-width="6" stroke-linejoin="round" stroke-linecap="round" pathLength="1" data-step="1"/>'
    for i, (k, v) in enumerate(zip(ks, vs)):
        dl = f' style="transition-delay:{0.15 * i + 0.1:.2f}s"'
        o += f'<circle cx="{px(k):.1f}" cy="{py(v):.1f}" r="12" class="f-acc pt"{dl} data-step="1"/>'
    o += f'<circle cx="{px(6):.1f}" cy="{py(59.5):.1f}" r="13" class="pt gray" data-step="2"/>'
    o += T(px(6) - 28, py(59.5) + 12, "one question, six times: 59.5", 34, "b", anchor="end", step=2)
    # the three numbers this slide is about, as large as the column allows
    o += T(tx, 60, "Question 2", 32, "a b", step=1)
    for i, (lab, v) in enumerate((("no question", 9.0), ("one question", 44.3), ("six questions", 78.2))):
        y = 190 + i * 150
        o += T(tx, y - 56, lab, 38, "g", step=1) + N(tx + 640, y + 30, v, 116, "b" if i < 2 else "b a", anchor="end", at=1, dec=0, step=1)
    o += big(tx, 628, ["The fact is in the weights.", "A new wording misses it."], 44, step=4)
    return svg(o, 740, "Accuracy on a new question rises from 9 to 78 percent as the number of distinct training questions about the tested fact goes from zero to six")


S("k", "Questions per tested fact", _k(), steps=4, cite=CP,
  fn="Fig. 1 and Table 6 of the paper: 2,000 sentences, no fact changes. Exact values 9.0, 44.3, 78.2; band 95.7 to 99.7.", css='''
.pt[data-step]{transition:opacity .3s ease}
.band{fill:var(--soft);stroke:var(--mute);stroke-width:1.2}
''')

# ---------------------------------------------------------------- 14 reader, store and memory
def _sys():
    o = f'<rect x="0" y="0" width="640" height="290" rx="18" class="box"/>' + T(30, 60, "store", 46, "b")
    o += f'<rect x="24" y="84" width="592" height="62" rx="10" class="note old"/>' + T(44, 126, "… plays for Rudeš.", 32, "g")
    o += f'<rect x="24" y="158" width="592" height="62" rx="10" class="note new"/>' + T(44, 200, "… plays for NK Nafta Lendava.", 32, "a md")
    o += T(44, 264, "+ 11,800 other sentences", 28, "m")
    o += T(0, 340, "Old sentences stay. No dates.", 38, "g")
    o += arrow(654, 150, 746, 150, w=3) + T(700, 126, "5 notes", 30, "g", anchor="middle")
    o += box(760, 86, 300, 128, "reader", size=58)
    o += arrow(1074, 150, 1126, 150, w=3)
    # one bar, the whole of the changed facts: new value, old value, neither
    bx, bw, by, bh = 1140, 560, 126, 64
    segs = [(47.1, "new value", "seg-new"), (31.1, "old value", "seg-old"), (21.8, "neither", "seg-rest")]
    o += '<g data-step="1">' + T(bx, 26, "reader alone, on changed facts", 30, "g")
    acc = 0.0
    for v, name, cls in segs:
        sx, sw = bx + bw * acc / 100, bw * v / 100
        o += f'<rect x="{sx + 2:.1f}" y="{by}" width="{sw - 4:.1f}" height="{bh}" class="{cls}"/>'
        o += T(sx + sw / 2, by - 16, f"{v:.0f}%", 72 if cls == "seg-new" else 52, "b num" if cls == "seg-new" else "num g", anchor="middle")
        o += T(sx + sw / 2, by + bh + 40, name, 30, "b" if cls == "seg-new" else "g", anchor="middle")
        acc += v
    o += '</g>'
    o += box(700, 400, 400, 140, "memory", "updated every month", size=58, step=2)
    o += arrow(1114, 470, 1176, 470, w=3, step=2)
    a, aw = fact(1190, 420, "NK Nafta Lendava", cls="acc ans", step=2, size=40, h=100, pad=24)
    o += a
    cx = 1190 + aw / 2
    o += poly([(cx, 412), (cx, 310), (700, 310), (700, 176)], cls="s-acc", w=4, mk="ah-acc", step=3)
    o += T((cx + 700) / 2, 294, "in the notes? then use it", 32, "a b", anchor="middle", step=3)
    o += big(0, 668, ["Evidence check: use the memory's answer", "if the notes contain it."], 56, step=3)
    return svg(o, 750, "A reader LLM answers from a store that keeps old and new sentences; a monthly updated memory answers on its own; an evidence check combines them")


S("sys", "Testbed 2: a reader, a store, a memory", _sys(), steps=3, cite=CP,
  fn="HoH (Ouyang et al., ACL 2025): Wikipedia changes from July to December 2024. Notes: the five sentences found for a question.", css='''
.note.new{stroke:var(--acc);fill:var(--acc-soft)}
.seg-new{fill:var(--ink)}
.seg-old{fill:none;stroke:var(--mute);stroke-width:3;stroke-dasharray:7 6}
.seg-rest{fill:none;stroke:var(--line);stroke-width:2.5}
''')

# ---------------------------------------------------------------- 15 main result
RD, TG, UN, DF = (47.1, 77.4), (72.7, 79.1), (44.7, 69.2), (76.6, 76.7)
REMEDIES = [(52.7, 76.9), (55.0, 76.1), (57.7, 75.2), (55.4, 67.5)]


def plane2():
    """The window of the second testbed's results, 19 pixels per point on both axes."""
    return Plane(820, 640, 855, 475, XL2, YL2, xr=(40, 85), yr=(60, 85), xt=(40, 60, 80), yt=(60, 70, 80))


def _res():
    pf, p = plane1(), plane2()
    # first the familiar full square, with the window that the later views enlarge
    o = pf.axes(step=0, until=1)
    o += pf.window(p, step=0, until=1)
    o += T(pf.px(85), pf.py(60) + 44, "everything below happens in this window", 28, "g", anchor="end", step=0, until=1)
    fx, fy = pf.px(RD[0]), pf.py(RD[1])
    o += f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="15" class="pt f-ink" data-step="0" data-until="1"/>'
    # then the window, enlarged
    o += p.axes(step=1)
    # the number of each step, as large as the column allows; the sentence under it says what it is
    o += T(0, 60, "changed facts answered with the new value", 30, "g")
    hero = [(0, 2, "reader alone", 47.1, "b", "no memory yet"),
            (2, 3, "+ memory, targeted questions", 72.7, "b a", "but it needs the test's answer"),
            (3, 4, "+ memory, untargeted questions", 44.7, "b", "no gain, and the rest drops 8 points"),
            (4, 5, "four more attempts, no test answer", 57.7, "b", "at best"),
            (5, None, "no memory, store filtered by date", 76.6, "b", "needs dated documents")]
    for stp, unt, lab, v, cls, sub in hero:
        o += T(0, 190, lab, 40, "b", step=stp, until=unt)
        o += N(0, 400, v, 200, cls, at=stp, step=stp, until=unt)
        o += T(0, 478, sub, 38, "g", step=stp, until=unt)
    o += p.move(RD, TG, step=2)
    o += p.move(RD, UN, cls="s-g", head="ah", step=3)
    ux, uy = p.px(UN[0]), p.py(UN[1])
    for xv, yv in REMEDIES:
        o += p.point(xv, yv, cls="gray", step=4, r=10)
    o += T(p.px(53.5), p.py(75.2) + 66, "four more attempts", 30, "g", step=4)
    o += p.point(*RD, "reader alone", cls="f-ink", dx=0, dy=-34, anchor="middle", step=1, lcls="b")
    o += p.point(*TG, "targeted", cls="f-acc", step=2, dx=0, dy=-34, anchor="middle", lcls="a b", size=38)
    o += p.point(*UN, cls="hollow acc", step=3)
    o += T(p.x0 + 16, uy + 62, "untargeted", 38, "b", step=3)
    o += p.diamond(*DF, step=5)
    o += T(p.x0 + p.w - 4, p.py(DF[1]) + 62, "date filtering", 38, "b", anchor="end", step=5)
    return svg(o, 760, "On the map, a memory trained on targeted questions moves the system far to the right, an untargeted one moves it down, and date filtering without a memory is furthest right")


S("res", "Main result", _res(), steps=5, cite=CP,
  fn="Tables 3 and 4 of the paper. From the second view on, the plot is the window marked in the first, enlarged.")

# ---------------------------------------------------------------- 16 when to use such a memory
def _when():
    o = box(0, 10, 620, 140, "Dated documents?", size=54)
    o += arrow(634, 80, 750, 80, w=3) + T(692, 62, "yes", 30, "g", anchor="middle")
    o += big(780, 78, ["Filter by date."], 72) + T(780, 136, "76.6%, with no memory", 38, "g")
    o += arrow(310, 162, 310, 262, w=3, step=1) + T(332, 224, "no", 30, "g", step=1)
    o += box(0, 274, 620, 140, "Know what will be asked?", size=46, step=1)
    o += arrow(634, 344, 750, 344, w=3, step=1) + T(692, 326, "yes", 30, "g", anchor="middle", step=1)
    o += big(780, 330, ["A memory, with several", "questions per fact."], 60, step=1)
    o += arrow(310, 426, 310, 526, w=3, step=2) + T(332, 488, "no", 30, "g", step=2)
    o += big(0, 624, ["Otherwise: not reliable yet."], 84, step=2)
    o += T(0, 690, "44.7%, against 47.1% for the reader alone", 38, "g", step=2)
    return svg(o, 710, "Two questions decide where a question-trained memory fits: dated documents, and questions known in advance")


S("when", "When to use such a memory", _when(), steps=2, cite=CP, fn="Sec. 6 of the paper.")

# ---------------------------------------------------------------- 17 limitations
S("cav", "Limitations", '''
<ol class="nl">
<li><b>The test asks only about the fact that changed.</b><span class="ev">Real users may ask about anything in the sentence.</span></li>
<li><b>Old and new sentences differ by a few words.</b><span class="ev">Date filtering relies on that.</span></li>
<li><b>One kind of memory.</b><span class="ev">A whole small model, trained again.</span></li>
</ol>''', cite=CP, fn="From the paper's Limitations section.", css='''
.sl-cav ol.nl li{margin-bottom:56px;font-size:54px}
.sl-cav ol.nl li .ev{font-size:36px;margin-top:14px}
''')

# ---------------------------------------------------------------- 18 back to question 1
_bm, _bmw = _mini(note="never asked")
S("back", "Back to question 1", f'''
<div class="q wide"><p class="qn">Question 1, again</p>
<p class="qt">How do you change one fact a language model has memorized, and nothing else?</p>
<p class="q2 rise" data-step="1">One fact per sentence: <b>retrain, with replay.</b></p>
<p class="q2 rise" data-step="2">Several facts per sentence: <b>only what was asked can be fixed, or found.</b></p>
<p class="q3 rise" data-step="3">A memory model knows<br>only what it was asked.</p></div>
<svg class="bk-m" width="{_bmw * 1.2:.0f}" height="{124 * 1.2:.0f}" viewBox="-4 -4 {_bmw:.0f} 124" aria-hidden="true">{_bm}</svg>''', steps=3, h1=False, css='''
.q.wide{width:1700px;top:110px}
.sl-back .qt{font-size:52px;color:var(--ink2);font-weight:500}
.sl-back .q2{margin-top:44px;font-size:46px}
.sl-back .q2 b{color:var(--ink);font-weight:600}
.sl-back .q3{margin:56px 0 0;font-size:92px;line-height:1.08;font-weight:600;letter-spacing:-.02em;color:var(--acc-ink)}
.bk-m{position:absolute;left:110px;top:856px}
.sl-back .qc{opacity:1}
''')

# ---------------------------------------------------------------- backup: initial memory and updates
def _strong():
    x0, x1 = 540, 1660
    la, lb = Line(x0, x1, 215), Line(x0, x1, 480)
    xr = la.px(47.1)
    o = f'<path d="M{xr:.1f},70 V560" class="s-m f-none dash" stroke-width="2"/>'
    o += T(xr + 12, 62, "reader alone 47.1", 28, "g num")
    o += lb.axis([0, 25, 50, 75, 100], label="changed facts answered with the new value, %")
    o += f'<g data-step="2">' + la.axis([0, 25, 50, 75, 100]) + '</g>'
    for ln, name, stp in ((la, "targeted questions", 2), (lb, "untargeted questions", None)):
        o += T(0, ln.y - 30, "memory first built with", 28, "g", step=stp) + T(0, ln.y + 16, name, 40, "b", step=stp)
    o += lb.mark(44.7, "untargeted updates", cls="hollow acc", lcls="g", size=28, stem=46, vsize=56, anchor="end", dxl=12)
    o += lb.mark(76.0, "targeted updates", cls="f-acc", vcls="a", lcls="g", size=28, stem=46, vsize=56, step=1)
    o += arrow(lb.px(44.7) + 18, lb.y, lb.px(76.0) - 22, lb.y, cls="s-acc", w=4, mk="ah-acc", step=1)
    o += la.mark(72.7, "targeted updates", cls="f-acc", vcls="a", lcls="g", size=28, stem=46, vsize=56, step=2)
    o += la.mark(28.7, "untargeted updates", cls="hollow acc", lcls="g", size=28, stem=46, vsize=56, step=3)
    o += arrow(la.px(72.7) - 18, la.y, la.px(28.7) + 22, la.y, cls="s-g", w=4, mk="ah", step=3)
    o += T(0, la.y + 64, "old value instead: 46.5%", 30, "b", step=3)
    o += big(0, 660, ["A well-built memory, updated off target:", "worse than no memory."], 52, step=4)
    return svg(o, 740, "Two number lines of new-value accuracy, one per initial memory: with targeted updates both are above 72 percent, with untargeted updates the memory first built with targeted questions falls to 28.7, below the reader alone")


S("b_strong", "Backup: initial memory and updates", _strong(), steps=4, cite=CP, fn="Table 5 of the paper. Filled: updates on targeted questions. Hollow: on untargeted questions.")

# ---------------------------------------------------------------- backup: the ceiling of any chooser
def _ceil():
    ln = Line(40, 1660, 330)
    o = T(0, 36, "Memory trained on six untargeted questions per sentence", 30, "g")
    o += ln.axis([0, 25, 50, 75, 100], label="changed facts answered with the new value, %", label_at="start")
    o += ln.seg(47.1, 56.1, step=1)
    o += ln.seg(56.1, 76.6, cls="s-m", w=4, step=2, dash=True)
    o += ln.mark(45.7, "reader shown the memory's answer", up=False, cls="gray", lcls="", anchor="end", dxl=10, step=3, stem=84, vsize=44, r=10, size=30)
    o += ln.mark(47.1, "reader alone", anchor="end", dxl=10, vsize=56, size=30)
    o += ln.mark(56.1, "perfect chooser", cls="f-acc", vcls="a", lcls="b a", anchor="start", dxl=-10, step=1, vsize=56, size=30)
    o += ln.mark(76.6, "date filtering, no memory", cls="f-ink", shape="diamond", anchor="start", dxl=-10, step=2, vsize=56, size=30)
    o += big(0, 620, ["A perfect chooser of the two answers: 56.1."], 52, step=1, until=2)
    o += big(0, 620, ["Date filtering is 20.5 points beyond any chooser."], 52, step=2, until=3)
    o += big(0, 620, ["The limit is what the memory knows."], 52, step=3)
    o += T(0, 680, "With each remedy, a perfect chooser reaches 64.3 to 69.6.", 34, "g", step=3)
    return svg(o, 700, "On a number line of new-value accuracy the reader alone is at 47.1, a perfect chooser at 56.1, and date filtering without a memory at 76.6")


S("b_ceil", "Backup: combining the two answers", _ceil(), steps=3, cite=CP,
  fn="Table 4 of the paper. Perfect chooser: a question counts as right if either the reader's or the memory's answer is right.")

# ---------------------------------------------------------------- backup: what the question generator knows
def _gen():
    ln = Line(40, 1660, 350)
    o = T(0, 36, "Memory alone, on 2,000 sentences. What the question writer is given:", 30, "g")
    o += ln.axis([0, 25, 50, 75, 100], label="a new wording of the question: % right", label_at="start")
    o += ln.mark(46.8, "only the sentence", cls="hollow acc", anchor="end", dxl=10, vsize=56, size=30)
    o += ln.mark(78.2, "the test's answer", cls="f-acc", vcls="a", anchor="start", dxl=-10, vsize=56, size=30)
    o += ln.mark(52.4, "a list of the 50 things asked most", up=False, cls="gray", anchor="end", dxl=10, step=1, vsize=48, size=30)
    o += ln.mark(63.7, "every fact, four wordings each", cls="gray", stem=170, step=2, vsize=48, size=30)
    o += ln.mark(67.8, "what kind of fact will be asked", up=False, cls="gray", anchor="start", dxl=-10, step=3, vsize=48, size=30)
    o += big(0, 640, ["With or without the test's answer: 31 points apart."], 50, step=0, until=1)
    o += big(0, 640, ["A list of common questions: +5.6."], 50, step=1, until=2)
    o += big(0, 640, ["Every fact, 3 times the questions: 63.7."], 50, step=2, until=3)
    o += big(0, 640, ["Told the kind of fact: 67.8. Still inside information."], 50, step=3)
    return svg(o, 700, "On a number line of held-out accuracy: only the sentence 46.8, list of common questions 52.4, every fact 63.7, kind of fact 67.8, the test's answer 78.2")


S("b_gen", "Backup: what the question generator knows", _gen(), steps=3, cite=CP,
  fn="Tables 4 and 7 of the paper (attribute list, per-fact, attribute name, oracle). Same 2,000 sentences as the k experiment.")
