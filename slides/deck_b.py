"""Slides 12 to 18: several facts per sentence, the memorizing-only experiment, the reader and the memory, and what follows.
Three analysis slides (initial memory and updates, the ceiling of any chooser, what the question generator knows)
are registered at the end as backups.

Marks, the same on every figure: black dot = the starting point; blue dot = the method being shown; hollow blue = trained
on untargeted questions; black diamond = a reference with no memory or nothing memorized; gray dot = other methods and controls."""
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
    s, pos = sentence(0, 30, FACTS, h=84, size=30, gap=14)
    o = s
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 24, 128, s=48, label=str(i + 1), step=1)
    x5, w5 = pos[4]
    o += T(x5 + w5 / 2, 162, "no question", 26, "a b", anchor="middle", step=2, until=4)
    for j in range(5):
        o += qchip(x5 + w5 / 2 - 133 + j * 54, 128, s=48, cls="acc", step=4)
    o += T(0, 262, "The training questions a large LLM wrote for this sentence", 28, "g", step=1, until=3)
    o += T(0, 262, "Untargeted questions: the writer sees only the sentence", 28, "b", step=3)
    for i, q in enumerate(UNQ):
        o += T(0, 312 + i * 44, str(i + 1), 26, "m mono", step=1) + T(38, 312 + i * 44, q, 25, "g", step=1)
    o += T(0, 574, "The test asks", 28, "g", step=2) + T(0, 626, TESTQ, 40, "b", step=2)
    o += T(1000, 262, "Targeted questions: the writer is also", 28, "b a", step=4)
    o += T(1000, 298, "told the test's answer, Rudeš", 28, "b a", step=4)
    for i, q in enumerate(TGQ2):
        o += T(1000, 348 + i * 44, q, 25, "a", step=4)
    o += T(1000, 348 + 2 * 44, "and three more about the club", 25, "a", step=4)
    o += T(1000, 530, "Nobody has the test's answer in practice,", 26, "g", step=4)
    o += T(1000, 566, "so targeted questions show the best case.", 26, "g", step=4)
    return svg(o, 660, "The sentence about Luka Dumančić states five facts; the generated questions ask about four of them and the test asks about the fifth")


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
    x0, x1, y0, y1 = 110, 1010, 590, 60
    px = lambda k: x0 + (x1 - x0) * k / 6
    py = lambda v: y0 - (y0 - y1) * v / 100
    ks = [0, 1, 2, 4, 6]
    tx = x1 + 64
    o = ""
    for v in (0, 25, 50, 75, 100):
        o += f'<path d="M{x0},{py(v):.1f} H{x1}" class="{"s-g" if v == 0 else "s-line"} f-none" stroke-width="{2.2 if v == 0 else 1.3}"/>'
        o += T(x0 - 16, py(v) + 8, str(v), 23, "m", anchor="end")
    o += T(x0 - 56, py(100) - 28, "a new question about the tested fact: % right", 25, "g")
    for k in ks:
        o += f'<path d="M{px(k):.1f},{y0} V{y0 + 10}" class="s-g f-none" stroke-width="2.2"/>'
        o += T(px(k), y0 + 44, str(k), 26, "b", anchor="middle")
    o += T(x1, y0 + 88, "k: of the six training questions, how many ask about the tested fact", 25, "g", anchor="end")
    # the same fact asked in the exact wording of a training question: a band, since it is a range, and only where
    # such a question exists (k of 1 or more)
    o += f'<rect x="{px(1):.1f}" y="{py(99.7):.1f}" width="{x1 - px(1):.1f}" height="{py(95.7) - py(99.7):.1f}" class="band" data-step="4"/>'
    o += T(x1, py(95.7) + 32, "asked in the exact wording of a training question: 95.7 to 99.7", 24, "b", anchor="end", step=4)
    bxk = x1 + 22
    o += (f'<path d="M{bxk},{py(97.7):.1f} V{py(78.2):.1f} M{bxk - 8},{py(97.7):.1f} H{bxk + 8} M{bxk - 8},{py(78.2):.1f} H{bxk + 8}" '
          f'class="s-ink f-none" stroke-width="2.2" data-step="4"/>')
    o += T(tx, py(90) + 2, "about 20 points lost", 26, "b", step=4) + T(tx, py(90) + 34, "to a new wording", 26, "b", step=4)
    # larger memories, drawn first so the main curve stays on top
    for nm in ("2B", "4B", "7B", "1.5B"):
        vs = CURVES[nm]
        d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
        o += f'<path d="{d}" class="s-m f-none" stroke-width="2.5" stroke-linejoin="round" data-step="3"/>'
    o += T(tx, 216, "gray: larger memories, up to", 24, "g", step=3) + T(tx, 246, "7 billion weights. Same shape.", 24, "g", step=3)
    o += T(px(1) - 10, py(80) - 2, "7 billion weights: 65.1", 24, "g num", step=3)
    o += f'<path d="M{px(1) - 2:.0f},{py(80) + 6:.0f} L{px(1):.0f},{py(65.1) - 8:.0f}" class="s-m f-none" stroke-width="1.5" data-step="3"/>'
    vs = CURVES["0.8B"]
    d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
    o += f'<path d="{d}" class="s-acc f-none draw" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" pathLength="1" data-step="1"/>'
    lab = {0: (30, 34, "start", None), 1: (22, 30, "start", None), 2: (0, -22, "middle", 3), 4: (0, -22, "middle", 3), 6: (0, -22, "middle", 3)}
    for i, (k, v) in enumerate(zip(ks, vs)):
        dl = f' style="transition-delay:{0.15 * i + 0.1:.2f}s"'
        o += f'<circle cx="{px(k):.1f}" cy="{py(v):.1f}" r="9" class="f-acc pt"{dl} data-step="1"/>'
        dx, dy, an, unt = lab[k]
        o += T(px(k) + dx, py(v) + dy, f"{v:.1f}", 28, "b num", anchor=an, step=1, until=unt, extra=dl)
    o += T(px(6) - 12, py(78.2) + 38, "78.2", 28, "b num", anchor="end", step=3)
    o += T(px(0) + 96, py(9.0) + 34, "though the sentence itself was in training", 24, "g", step=1)
    o += f'<circle cx="{px(6):.1f}" cy="{py(59.5):.1f}" r="10" class="pt gray" data-step="2"/>'
    o += T(px(6) - 24, py(59.5) + 9, "one question repeated six times: 59.5", 26, "b", anchor="end", step=2)
    # the setup, in the right column
    for j in range(6):
        o += qchip(tx + j * 52, 300, s=42, cls="acc" if j < 2 else "")
    o += T(tx + 6 * 52 + 14, 330, "k = 2", 26, "g")
    for i, s in enumerate(("no fact changes here: memorizing only", "each sentence: its text and six questions", "the other questions ask about its other facts")):
        o += T(tx, 394 + i * 40, s, 25, "g")
    o += T(tx, 566, "Question 2", 24, "a b", step=4) + T(tx, 604, "No question: 9%. One: 44%. Six: 78%.", 28, "b", step=4)
    o += T(tx, 668, "The fact is in the weights.", 34, "b", step=4)
    o += T(tx, 712, "A new wording often misses it.", 34, "b", step=4)
    return svg(o, 740, "Accuracy on a new question rises from 9.0 to 78.2 percent as the number of distinct training questions about the tested fact goes from zero to six")


S("k", "Questions per tested fact", _k(), steps=4, cite=CP,
  fn="Fig. 1 and Table 6 of the paper: 2,000 sentences, two runs. The gray curves are memories of 1.5, 2, 4 and 7 billion weights.", css='''
.pt[data-step]{transition:opacity .3s ease}
.band{fill:var(--soft);stroke:var(--mute);stroke-width:1.2}
''')

# ---------------------------------------------------------------- 14 reader, store and memory
def _sys():
    o = f'<rect x="0" y="0" width="680" height="300" rx="18" class="box"/>' + T(30, 56, "store", 36, "b")
    o += f'<rect x="26" y="84" width="628" height="58" rx="10" class="note old"/>' + T(46, 123, "… who plays for Rudeš.", 28, "g")
    o += f'<rect x="26" y="154" width="628" height="58" rx="10" class="note new"/>' + T(46, 193, "… who plays for NK Nafta Lendava.", 28, "a")
    o += T(46, 264, "… and 11,800 other sentences", 26, "m")
    o += T(0, 350, "New sentences are added. Old ones stay,", 27, "g")
    o += T(0, 386, "and nothing says which sentence is newer.", 27, "g")
    o += arrow(694, 150, 806, 150) + T(750, 128, "5 notes", 26, "g", anchor="middle")
    o += box(820, 76, 340, 148, "reader", "a large LLM", size=40)
    o += arrow(1174, 150, 1240, 150)
    # one bar, the whole of the changed facts: new value, old value, neither
    bx, bw, by, bh = 1260, 420, 100, 38
    segs = [(47.1, "new value", "seg-new"), (31.1, "old value", "seg-old"), (21.8, "neither", "seg-rest")]
    o += '<g data-step="1">' + T(bx, 26, "asked about a changed fact,", 24, "g") + T(bx, 56, "the reader alone answers with", 24, "g")
    acc = 0.0
    for v, name, cls in segs:
        sx, sw = bx + bw * acc / 100, bw * v / 100
        o += f'<rect x="{sx + 1.5:.1f}" y="{by}" width="{sw - 3:.1f}" height="{bh}" class="{cls}"/>'
        o += T(sx + sw / 2, by + bh + 34, f"{v:.1f}%", 26, "b num" if cls == "seg-new" else "num", anchor="middle")
        o += T(sx + sw / 2, by + bh + 64, name, 24, "g", anchor="middle")
        acc += v
    o += '</g>'
    o += box(760, 400, 460, 148, "memory", "built in June, updated every month", size=38, step=2)
    o += arrow(1234, 474, 1300, 474, step=2)
    a, aw = fact(1314, 432, "NK Nafta Lendava", cls="acc ans", step=2, size=30)
    o += a + T(1314, 556, "its own answer, without notes", 26, "g", step=2)
    cx = 1314 + aw / 2
    o += poly([(cx, 424), (cx, 304), (750, 304), (750, 172)], cls="s-acc", w=3.5, mk="ah-acc", step=3)
    o += T((cx + 750) / 2, 290, "is it in the notes? then use it", 24, "a b", anchor="middle", step=3)
    o += T(0, 656, "Evidence check: if the five notes contain the memory's answer, use it.", 36, "b", step=3)
    o += T(0, 704, "Otherwise use the reader's.", 36, "b", step=3)
    return svg(o, 730, "A reader LLM answers from a store that keeps old and new sentences; a monthly updated memory answers on its own; an evidence check combines them")


S("sys", "Testbed 2: a reader, a store, a memory", _sys(), steps=3, cite=CP,
  fn="HoH (Ouyang et al., ACL 2025): Wikipedia changes from July to December 2024. Notes: the five sentences found for a question.", css='''
.note.new{stroke:var(--acc);fill:var(--acc-soft)}
.seg-new{fill:var(--ink)}
.seg-old{fill:none;stroke:var(--mute);stroke-width:2.5;stroke-dasharray:7 6}
.seg-rest{fill:none;stroke:var(--line);stroke-width:2}
''')

# ---------------------------------------------------------------- 15 main result
RD, TG, UN, DF = (47.1, 77.4), (72.7, 79.1), (44.7, 69.2), (76.6, 76.7)
REMEDIES = [(52.7, 76.9), (55.0, 76.1), (57.7, 75.2), (55.4, 67.5)]


def plane2():
    """The window of the second testbed's results, 19 pixels per point on both axes."""
    return Plane(760, 600, 855, 475, XL2, YL2, xr=(40, 85), yr=(60, 85), xt=(40, 50, 60, 70, 80), yt=(60, 70, 80))


def _res():
    pf, p = plane1(), plane2()
    # first the familiar full square, with the window that the later views enlarge
    o = pf.axes(step=0, until=1)
    o += pf.window(p, step=0, until=1)
    wx, wy = pf.px(85), pf.py(60)
    o += T(wx, wy + 34, "what follows happens inside this window", 24, "m", anchor="end", step=0, until=1)
    fx, fy = pf.px(RD[0]), pf.py(RD[1])
    o += f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="11" class="pt f-ink" data-step="0" data-until="1"/>'
    o += T(fx + 22, fy + 9, "reader alone", 26, "", step=0, until=1)
    # then the window, enlarged
    o += p.axes(step=1)
    story = [(0, ["Reader alone: the new value for", "47% of changed facts."]),
             (2, ["A memory trained on targeted questions", "adds 25.6 points. It needs the test's answer."]),
             (3, ["Trained on untargeted questions, it adds", "nothing and loses 8 points of the rest."]),
             (4, ["Four more attempts without the test's", "answer reach 57.7 at best."]),
             (5, ["If the documents carry dates: filter the", "store, no memory. 76.6."])]
    for k, (stp, lines) in enumerate(story):
        o += f'<g class="blk k{k}"{st(stp if stp else None)}>' + "".join(T(0, 150 + k * 104 + i * 36, ln, 28, "b") for i, ln in enumerate(lines)) + '</g>'
    o += p.move(RD, TG, step=2)
    o += p.move(RD, UN, cls="s-g", head="ah", step=3)
    ux, uy = p.px(UN[0]), p.py(UN[1])
    lx = p.px(52.7) + 8
    o += '<g data-step="4">'
    for xv, yv in REMEDIES[:3]:
        o += f'<path d="M{lx + 50:.0f},{p.py(75.2) + 28:.0f} L{p.px(xv):.0f},{p.py(yv) + 11:.0f}" class="s-m f-none" stroke-width="1.3"/>'
    o += f'<path d="M{p.px(55.4):.0f},{p.py(75.2) + 118:.0f} V{p.py(67.5) - 11:.0f}" class="s-m f-none" stroke-width="1.3"/>'
    o += '</g>'
    for xv, yv in REMEDIES:
        o += p.point(xv, yv, cls="gray", step=4, r=8)
    o += T(lx, p.py(75.2) + 52, "four more attempts,", 24, "g", step=4) + T(lx, p.py(75.2) + 80, "none sees the test", 24, "g", step=4)
    o += T(lx, p.py(75.2) + 108, "changed 52.7 to 57.7", 22, "m num", step=4)
    o += p.point(*RD, "reader alone", cls="f-ink", dx=0, dy=-52, anchor="middle", step=1)
    o += p.point(*TG, "+ memory, targeted questions", cls="f-acc", step=2, dx=14, dy=-52, anchor="end", lcls="a b")
    o += p.point(*UN, cls="hollow acc", step=3)
    o += T(p.x0 + 14, uy + 70, "+ memory, untargeted questions", 26, "", step=3) + T(p.x0 + 14, uy + 99, "changed 44.7 · rest 69.2", 22, "m num", step=3)
    o += p.diamond(*DF, step=5)
    dx_, dy_ = p.x0 + p.w, p.py(DF[1])
    o += T(dx_, dy_ + 54, "date filtering, no memory", 26, "", anchor="end", step=5) + T(dx_, dy_ + 83, "changed 76.6 · rest 76.7", 22, "m num", anchor="end", step=5)
    return svg(o, 720, "On the map, a memory trained on targeted questions moves the system far to the right, an untargeted one moves it down, and date filtering without a memory is furthest right")


S("res", "Main result", _res(), steps=5, cite=CP,
  fn="Tables 3 and 4 of the paper. From the second view on, the plot is the window marked in the first, enlarged.", css='''
.sl-res .blk text{transition:fill .45s ease}
.sl-res.ge2 .blk.k0 text,.sl-res.ge3 .blk.k1 text,.sl-res.ge4 .blk.k2 text,.sl-res.ge5 .blk.k3 text{fill:var(--mute)}
''')

# ---------------------------------------------------------------- 16 when to use such a memory
def _when():
    qs = ["Do the documents carry dates?", "Do you know what will be asked?"]
    outs = [("Filter the store by date. No memory is needed.", ["76.6% of changed facts get the new value (reader alone: 47.1%)."]),
            ("A memory, with several different questions per fact.", ["Memory alone, asked in a new wording:", "one question about the fact 44% right, six different ones 78%."])]
    o = ""
    for i, (q, (h, subs)) in enumerate(zip(qs, outs)):
        y, stp = 30 + i * 210, (i or None)
        o += box(0, y, 600, 104, q, size=32, step=stp, tcls="md")
        o += arrow(614, y + 52, 742, y + 52, step=stp) + T(678, y + 38, "yes", 24, "g", anchor="middle", step=stp)
        o += T(770, y + 44, h, 32, "b", step=stp)
        for j, sub in enumerate(subs):
            o += T(770, y + 84 + j * 32, sub, 24, "g", step=stp)
        o += arrow(300, y + 114, 300, y + (200 if i < 1 else 190), step=i + 1) + T(318, y + 164, "no", 24, "g", step=i + 1)
    o += T(0, 484, "Any question, over text with several facts: not reliable yet.", 36, "b", step=2)
    o += T(0, 528, "Reader and memory, six untargeted questions per sentence: 44.7%, against 47.1% for the reader alone.", 24, "g", step=2)
    return svg(o, 560, "Two questions decide where a question-trained memory fits: dated documents, and questions known in advance")


S("when", "When to use such a memory", _when(), steps=2, cite=CP, fn="Sec. 6 of the paper.")

# ---------------------------------------------------------------- 17 limitations
S("cav", "Limitations", '''
<ol class="nl">
<li><b>The test asks about the fact that changed.</b><span class="ev">Real users may ask about anything in the sentence.</span></li>
<li><b>Old and new sentences differ by a few words.</b><span class="ev">Date filtering relies on that. Changes that are reworded across documents were not tested.</span></li>
<li><b>One kind of memory.</b><span class="ev">A whole small model trained again, from 0.8 to 7 billion weights. Other kinds of memory were not tested.</span></li>
</ol>''', cite=CP, fn="From the paper's Limitations section.", css='''
.sl-cav ol.nl li{margin-bottom:44px;font-size:38px}
.sl-cav ol.nl li .ev{font-size:28px}
''')

# ---------------------------------------------------------------- 18 back to question 1
_bm, _bmw = _mini(note="never asked")
S("back", "Back to question 1", f'''
<div class="q wide"><p class="qn">Question 1, again</p>
<p class="qt">How do you change one fact a language model has memorized, and nothing else?</p>
<p class="q2 rise" data-step="1">One fact per sentence: <b>train on the change, with replay.</b></p>
<p class="q2 rise" data-step="2">Several facts per sentence:<br><b>only what a training question asked for can be updated, or found.</b></p>
<p class="q3 rise" data-step="3">A memory model knows only what it was asked.</p></div>
<svg class="bk-m" width="{_bmw * 1.2:.0f}" height="{124 * 1.2:.0f}" viewBox="-4 -4 {_bmw:.0f} 124" aria-hidden="true">{_bm}</svg>''', steps=3, h1=False, css='''
.q.wide{width:1640px;top:130px}
.sl-back .qt{font-size:64px}
.sl-back .q2{margin-top:36px;font-size:38px}
.sl-back .q2 b{color:var(--ink);font-weight:600}
.sl-back .q3{margin:40px 0 0;font-size:44px;font-weight:600;color:var(--acc-ink)}
.bk-m{position:absolute;left:110px;top:836px}
.sl-back .qc{opacity:1}
''')

# ---------------------------------------------------------------- backup: initial memory and updates
def _strong():
    x0, x1 = 540, 1660
    la, lb = Line(x0, x1, 215), Line(x0, x1, 480)
    xr = la.px(47.1)
    o = f'<path d="M{xr:.1f},70 V560" class="s-m f-none dash" stroke-width="2"/>'
    o += T(xr + 12, 62, "reader alone 47.1", 24, "g num")
    o += lb.axis([0, 25, 50, 75, 100], label=XL2)
    o += f'<g data-step="2">' + la.axis([0, 25, 50, 75, 100]) + '</g>'
    for ln, name, ret, stp in ((la, "targeted questions", "unchanged facts right: 78 to 79%", 2), (lb, "untargeted questions", "unchanged facts right: 69 to 70%", None)):
        o += T(0, ln.y - 34, "memory first built with", 26, "g", step=stp) + T(0, ln.y + 8, name, 36, "b", step=stp) + T(0, ln.y + 46, ret, 24, "m num", step=stp)
    o += lb.mark(44.7, "untargeted updates", cls="hollow acc", lcls="g", size=24, stem=46, anchor="end", dxl=12)
    o += lb.mark(76.0, "targeted updates", cls="f-acc", vcls="a", lcls="g", size=24, stem=46, step=1)
    o += arrow(lb.px(44.7) + 18, lb.y, lb.px(76.0) - 22, lb.y, cls="s-acc", w=3.5, mk="ah-acc", step=1)
    o += T(xr + 14, lb.y - 14, "only the updates changed", 24, "g", step=1)
    o += la.mark(72.7, "targeted updates", cls="f-acc", vcls="a", lcls="g", size=24, stem=46, step=2)
    o += la.mark(28.7, "untargeted updates", cls="hollow acc", lcls="g", size=24, stem=46, step=3)
    o += arrow(la.px(72.7) - 18, la.y, la.px(28.7) + 22, la.y, cls="s-g", w=3.5, mk="ah", step=3)
    o += T(xr + 14, la.y - 14, "only the updates changed", 24, "g", step=3)
    o += T(0, la.y + 80, "then the old value 46.5% of the time", 24, "b", step=3)
    o += T(0, 640, "It knows the old value well, and no update question asks it to change.", 36, "b", step=4)
    o += T(0, 690, "The check then accepts the old value, because the store still holds the old sentence.", 28, "g", step=4)
    return svg(o, 720, "Two number lines of new-value accuracy, one per initial memory: with targeted updates both are above 72 percent, with untargeted updates the memory first built with targeted questions falls to 28.7, below the reader alone")


S("b_strong", "Backup: initial memory and updates", _strong(), steps=4, cite=CP, fn="Table 5 of the paper.")

# ---------------------------------------------------------------- backup: the ceiling of any chooser
def _ceil():
    ln = Line(40, 1660, 330)
    o = T(0, 36, "Memory trained on six untargeted questions per sentence", 26, "g")
    o += ln.axis([0, 25, 50, 75, 100], label=XL2, label_at="start")
    o += ln.seg(47.1, 56.1, step=1)
    o += ln.seg(56.1, 76.6, cls="s-m", w=4, step=2, dash=True)
    o += ln.mark(45.7, "reader shown the memory's answer", up=False, cls="gray", lcls="", anchor="end", dxl=10, step=3, stem=74, vsize=32, r=9)
    o += ln.mark(47.1, "reader alone", anchor="end", dxl=10)
    o += ln.mark(56.1, "perfect chooser", cls="f-acc", vcls="a", lcls="b a", anchor="start", dxl=-10, step=1)
    o += ln.mark(76.6, "date filtering, no memory", cls="f-ink", shape="diamond", anchor="start", dxl=-10, step=2)
    o += T((ln.px(56.1) + ln.px(76.6)) / 2, ln.y - 14, "20.5 out of reach", 24, "g", anchor="middle", step=2)
    o += ln.seg(64.3, 69.6, cls="s-m", w=8, step=3, dy=30, draw=False)
    o += T(ln.px(67), ln.y + 136, "perfect chooser with each remedy", 26, "", anchor="middle", step=3)
    o += T(ln.px(67), ln.y + 168, "64.3 to 69.6", 24, "g num", anchor="middle", step=3)
    o += f'<path d="M{ln.px(67):.1f},{ln.y + 40} V{ln.y + 106}" class="s-m f-none" stroke-width="2" data-step="3"/>'
    o += claim(["A perfect chooser takes the right one of the two answers on every question."],
               ["It adds only the 9.0% of changed facts where the memory has the new value and the reader does not."], y=610, step=1, until=2)
    o += claim(["Date filtering is 20.5 points beyond what any chooser can reach."],
               ["Changing the rule that combines the two answers cannot close this gap."], y=610, step=2, until=3)
    o += claim(["Letting the reader see the memory's answer does not help either."],
               ["The limit is what the memory knows, not how the two answers are combined."], y=610, step=3)
    return svg(o, 700, "On a number line of new-value accuracy the reader alone is at 47.1, a perfect chooser at 56.1, and date filtering without a memory at 76.6")


S("b_ceil", "Backup: combining the two answers", _ceil(), steps=3, cite=CP,
  fn="Table 4 of the paper. Perfect chooser: a question counts as right if either the reader's or the memory's answer is right.")

# ---------------------------------------------------------------- backup: what the question generator knows
def _gen():
    ln = Line(40, 1660, 340)
    o = T(0, 36, "Memory alone, on 2,000 sentences. What the question generator is given:", 26, "g")
    o += ln.axis([0, 25, 50, 75, 100], label="a new question about the tested fact: % right", label_at="start")
    o += ln.mark(46.8, "only the sentence", detail="six untargeted questions", cls="hollow acc", anchor="end", dxl=10)
    o += ln.mark(78.2, "the test's answer", detail="six targeted questions", cls="f-acc", vcls="a", anchor="start", dxl=-10)
    o += ln.mark(52.4, "a list of the 50 things asked most", detail="built from questions about other sentences", up=False, cls="gray", anchor="end", dxl=10, step=1)
    o += ln.mark(63.7, "every fact, four wordings each", detail="18.8 questions per sentence", cls="gray", stem=170, step=2)
    o += ln.mark(67.8, "what kind of fact will be asked", detail="for example “current football club”", up=False, cls="gray", anchor="start", dxl=-10, step=3)
    o += claim(["Six questions written from the test's answer against six written without it: 31 points apart."], y=620, size=34, step=0, until=1)
    o += claim(["A list of the things people ask about most adds 5.6 points."], y=620, size=34, step=1, until=2)
    o += claim(["Asking about every fact reaches 63.7, with three times the questions."], y=620, size=34, step=2, until=3)
    o += claim(["Being told what will be asked is still inside information, only weaker."],
               ["With the reader it gives the new value for 66.1% of changed facts, against 47.1% for the reader alone."], y=620, size=34, step=3)
    return svg(o, 710, "On a number line of held-out accuracy: only the sentence 46.8, list of common questions 52.4, every fact 63.7, kind of fact 67.8, the test's answer 78.2")


S("b_gen", "Backup: what the question generator knows", _gen(), steps=3, cite=CP,
  fn="Tables 4 and 7 of the paper (attribute list, per-fact, attribute name, oracle). Same 2,000 sentences as the k experiment.")
