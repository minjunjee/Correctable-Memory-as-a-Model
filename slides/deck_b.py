"""Slides 13 to 19: several facts per sentence, the memorizing-only experiment, the reader and the memory, and what follows.
Three analysis slides (initial memory and updates, the ceiling of any chooser, what the question generator knows)
are registered at the end as backups.

Marks, the same on every figure: black dot = the starting point; blue dot = the method being shown; hollow blue = trained
on untargeted questions; black diamond = a reference with no memory or nothing memorized; gray dot = other methods and controls.

Rule of this version: at every click, the thing being said is the largest thing in the slide body, sized for the back row."""
from parts import *
from deck_a import CP, FACTS, NEWF, TESTQ, XL1, YL1, plane1

XL2, YL2 = XL1, YL1   # the same two axes as in the first testbed


# ---------------------------------------------------------------- 13 several facts per sentence
def _multi():
    s, pos = sentence(0, 20, FACTS, h=92, size=34, gap=12, pad=22)
    o = s
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 36, 124, s=72, step=1)
    x5, w5 = pos[4]
    o += T(x5 + w5 / 2, 206, "no question", 96, "a b", anchor="middle", step=2)
    o += big(0, 470, ["One sentence,", "five facts."], 120, step=0, until=1)
    o += big(0, 470, ["Its training questions", "ask about four."], 120, step=1, until=2)
    o += T(0, 420, "The test asks", 56, "g", step=2, until=3)
    o += big(0, 560, ["Which team does", "Luka Dumančić play for?"], 116, step=2, until=3)
    o += T(0, 310, "The test asks: " + TESTQ, 40, "g", step=3)
    # the two kinds of training question, side by side
    o += big(0, 440, ["Untargeted"], 116, step=3) + T(0, 516, "from the sentence alone, one per fact", 46, "g", step=3)
    for j in range(4):
        o += qchip(j * 88, 540, s=76, step=3)
    o += T(0, 664, "the tested fact is asked", 44, "", step=3) + T(0, 728, "mostly once or never", 64, "b", step=3)
    o += T(0, 794, "never: 3 in 10 · once: 4 in 10", 52, "b", step=3)
    o += big(900, 440, ["Targeted"], 116, "b a", step=4) + T(900, 516, "written from the test\'s answer", 46, "a", step=4)
    for j in range(5):
        o += qchip(900 + j * 88, 540, s=76, cls="acc", step=4)
    o += T(900, 664, "the tested fact is asked", 44, "a", step=4) + T(900, 728, "every time", 64, "a b", step=4)
    o += T(900, 794, "Impossible in practice: the best case only.", 40, "b", step=4)
    return svg(o, 840, "The sentence about Luka Dumančić states five facts; the generated questions ask about four of them and the test asks about the fifth")


S("multi", "Several facts in one sentence", _multi(), steps=4, css='''
.sl-multi .fc.f4 rect{transition:fill .5s ease,stroke .5s ease}
.sl-multi.ge2 .fc.f4 rect{stroke:var(--ink);stroke-width:6}
.sl-multi.ge2 .fc.f4 text{font-weight:600}
''')

# ---------------------------------------------------------------- 14 the memorizing-only experiment
CURVES = {"0.8B": [9.0, 44.3, 63.3, 74.6, 78.2], "7B": [20.0, 65.1, 74.9, 80.3, 82.8]}


def _k():
    x0, x1, y0, y1 = 100, 880, 480, 70
    px = lambda k: x0 + (x1 - x0) * k / 6
    py = lambda v: y0 - (y0 - y1) * v / 100
    ks = [0, 1, 2, 4, 6]
    tx = 980
    o = ""
    for v in (0, 50, 100):
        o += f'<path d="M{x0},{py(v):.1f} H{x1}" class="{"s-g" if v == 0 else "s-line"} f-none" stroke-width="{3 if v == 0 else 1.6}"/>'
        o += T(x0 - 16, py(v) + 13, str(v), 38, "g", anchor="end")
    o += T(x0 - 56, py(100) - 34, "a new wording: % correct", 44, "")
    for k in ks:
        o += T(px(k), y0 + 52, str(k), 40, "b", anchor="middle")
    o += T(x1, y0 + 112, "training questions about the fact", 44, "", anchor="end")
    # asked in the exact wording of a training question: only where such a question exists
    o += f'<rect x="{px(1):.1f}" y="{py(99.7):.1f}" width="{x1 - px(1):.1f}" height="{py(95.7) - py(99.7):.1f}" class="f-ink" data-step="3"/>'
    o += T(px(1) + 10, py(95.7) + 52, "same wording", 44, "b hl", step=3)
    vs = CURVES["0.8B"]
    d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
    o += f'<path d="{d}" class="s-acc f-none draw" stroke-width="9" stroke-linejoin="round" stroke-linecap="round" pathLength="1" data-step="1"/>'
    for i, (k, v) in enumerate(zip(ks, vs)):
        dl = f' style="transition-delay:{0.15 * i + 0.1:.2f}s"'
        o += f'<circle cx="{px(k):.1f}" cy="{py(v):.1f}" r="16" class="f-acc pt"{dl} data-step="1"/>'
    o += f'<circle cx="{px(6):.1f}" cy="{py(59.5):.1f}" r="20" class="pt gray" data-step="2"/>'
    o += T(px(6) - 34, py(59.5) + 14, "same question ×6", 42, "b hl", anchor="end", step=2)
    # what is varied, then one number per click
    o += T(tx, 56, "Question 2", 36, "a b")
    o += big(tx, 150, ["Six training questions", "per sentence."], 60, step=0, until=1)
    for j in range(6):
        o += qchip(tx + j * 92, 252, s=80, cls="acc" if j < 2 else "", step=0, until=1)
    o += big(tx, 428, ["How many ask about", "the tested fact?"], 68, "a b", step=0, until=1)
    o += T(tx, 572, "The test uses a new wording.", 44, "g", step=0, until=1)
    heroes = [(1, 2, ["no question", "about the fact"], "b a", 9.0, 0, "%", ["one: 44%", "six: 78%"]),
              (2, 3, ["the same question,", "six times"], "b", 59.5, 1, "%", ["six different: 78%"]),
              (3, None, ["asked in the wording", "of a training question"], "b", 95.0, 0, "%+", [])]
    for stp, unt, lab, cls, v, dec, suf, subs in heroes:
        o += big(tx, 128, lab, 50, "b", step=stp, until=unt, lh=58)
        o += N(tx, 396, v, 210, cls, at=stp, dec=dec, suffix=suf, step=stp, until=unt)
        o += big(tx, 480, subs, 60, "b", step=stp, until=unt, lh=70)
    o += big(tx, 640, ["though the sentence itself", "was in training"], 50, "b", step=1, until=2, lh=58)
    o += big(tx, 486, ["It is in the weights.", "A new wording can miss it."], 48, "b", step=3, lh=58)
    o += big(0, 692, ["Never asked: 9%. Once: 44%.", "Asked six ways: 78%."], 84, step=3, lh=96)
    return svg(o, 830, "Accuracy on a new question rises from 9 to 78 percent as the number of distinct training questions about the tested fact goes from zero to six")


S("k", "Questions per tested fact", _k(), steps=3, css='''
.pt[data-step]{transition:opacity .3s ease}
''')

# ---------------------------------------------------------------- 15 reader, store and memory
def _sys():
    # the store: it keeps the old sentence beside the new one
    o = f'<rect x="0" y="0" width="840" height="252" rx="18" class="box"/>' + T(32, 68, "store", 60, "b")
    o += f'<rect x="26" y="88" width="788" height="66" rx="10" class="note old"/>' + T(48, 134, "… plays for Rudeš.", 42, "g")
    o += f'<rect x="26" y="166" width="788" height="66" rx="10" class="note new"/>' + T(48, 212, "… plays for NK Nafta Lendava.", 42, "a md")
    o += big(0, 440, ["Old sentences stay.", "No dates."], 116, step=0, until=1, lh=132)
    # click 1: a reader LLM gets five notes from the store and answers
    o += arrow(854, 126, 1016, 126, w=4, step=1) + T(935, 100, "5 notes", 44, "", anchor="middle", step=1)
    o += box(1030, 40, 400, 172, "reader", size=88, step=1)
    bx, bw, by, bh = 0, 1700, 500, 96
    segs = [(47.1, "new value", "seg-new", 170), (31.1, "old value", "seg-old", 116), (21.8, "neither", "seg-rest", 76)]
    o += '<g data-step="1" data-until="2">' + T(0, 330, "reader alone, on changed facts", 48, "")
    acc = 0.0
    for v, name, cls, sz in segs:
        sx, sw = bx + bw * acc / 100, bw * v / 100
        o += f'<rect x="{sx + 2:.1f}" y="{by}" width="{sw - 4:.1f}" height="{bh}" class="{cls}"/>'
        o += T(sx, by - 22, f"{v:.0f}%", sz, "b num" if cls == "seg-new" else "num", step=1, until=2)
        o += T(sx, by + bh + 62, name, 54, "b" if cls == "seg-new" else "", step=1, until=2)
        acc += v
    o += '</g>'
    # click 2: a memory that is retrained every month answers on its own
    o += T(0, 330, "reader alone: 47% new, 31% old", 48, "g", step=2)
    o += f'<g data-step="2"><rect x="0" y="392" width="560" height="190" rx="18" class="box"/>' + T(280, 482, "memory", 88, "b", anchor="middle") + T(280, 546, "updated every month", 44, "", anchor="middle") + '</g>'
    o += arrow(574, 487, 646, 487, w=4, step=2)
    a, aw = fact(660, 420, "NK Nafta Lendava", cls="acc ans", step=2, size=68, h=134, pad=30)
    o += a
    o += T(0, 690, "Add a memory to help the reader.", 88, "b", step=2, until=3)
    o += T(0, 762, "new sentences only, no replay · it answers without notes", 44, "g", step=2, until=3)
    # click 3: its answer is used only when a note backs it
    cx = 660 + aw / 2
    o += poly([(cx, 412), (cx, 270), (935, 270), (935, 142)], cls="s-acc", w=5, mk="ah-acc", step=3)
    o += T(cx + 22, 366, "in the notes?", 48, "a b hl", step=3)
    o += big(0, 686, ["Trust the memory", "only if a note agrees."], 88, step=3, lh=98)
    return svg(o, 830, "A reader LLM answers from a store that keeps old and new sentences; a monthly retrained memory answers on its own; the memory is trusted only when a note contains its answer")


S("sys", "Testbed 2: a reader, a store, a memory", _sys(), steps=3, cite="HoH: Ouyang et al., ACL 2025", css='''
.note.new{stroke:var(--acc);fill:var(--acc-soft)}
.sl-sys .box rect,.sl-sys rect.box{stroke-width:3}
.seg-new{fill:var(--ink)}
.seg-old{fill:#b9bfc7;stroke:var(--mute);stroke-width:3;stroke-dasharray:8 6}
.seg-rest{fill:none;stroke:var(--mute);stroke-width:2.5}
''')

# ---------------------------------------------------------------- 16 main result
RD, TG, UN, DF = (47.1, 77.4), (72.7, 79.1), (44.7, 69.2), (76.6, 76.7)
REMEDIES = [(52.7, 76.9), (55.0, 76.1), (57.7, 75.2), (55.4, 67.5)]


def plane2():
    """The window of the second testbed's results, 21 pixels per point on both axes."""
    return Plane(720, 690, 945, 525, XL2, YL2, xr=(40, 85), yr=(60, 85), xt=(40, 60, 80), yt=(60, 70, 80))


def _res():
    pf, p = plane1(), plane2()
    # first the familiar full square, with the box that the later views enlarge
    o = pf.axes(step=0, until=1)
    o += pf.window(p, step=0, until=1)
    o += T(pf.px(40), pf.py(60) + 76, "all later results", 44, "b hl", step=0, until=1) + T(pf.px(40), pf.py(60) + 128, "land in this box", 44, "b hl", step=0, until=1)
    fx, fy = pf.px(RD[0]), pf.py(RD[1])
    o += f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="24" class="pt f-ink" data-step="0" data-until="1"/>'
    # then the box, enlarged; the goal is outside it, up and to the right. The whole map steps aside for the click that says why
    o += '<g class="mapz">' + p.axes(step=1, goal=False)
    gx, gy = p.x0 + p.w, p.yb - p.h
    o += T(gx - 52, gy - 14, "goal", 44, "b", anchor="end", step=1) + arrow(gx - 42, gy - 20, gx - 4, gy - 58, cls="s-ink", w=5, mk="ah-ink", step=1)
    o += '<g class="arr-tg">' + p.move(RD, TG, step=2) + '</g>'
    ax, ay = (p.px(RD[0]) + p.px(TG[0])) / 2, (p.py(RD[1]) + p.py(TG[1])) / 2
    o += T(ax, ay + 70, "+26", 60, "a b hl", anchor="middle", step=2, until=5)
    o += p.move(RD, UN, cls="s-g", head="ahb", step=3)
    mx, my = (p.px(RD[0]) + p.px(UN[0])) / 2, (p.py(RD[1]) + p.py(UN[1])) / 2
    o += T(mx + 40, my + 24, "−8", 60, "b hl", step=3)
    for xv, yv in REMEDIES:
        o += p.point(xv, yv, cls="gray", step=5, r=18)
    o += T(p.px(57.7) + 32, p.py(75.2) + 18, "57.7", 48, "b hl", step=5)
    rx, ry = p.px(RD[0]), p.py(RD[1])
    o += f'<circle cx="{rx:.1f}" cy="{ry:.1f}" r="24" class="pt f-ink" data-step="1"/>' + T(rx - 26, ry - 70, "reader alone", 48, "b hl", step=1)
    o += p.point(*TG, "targeted", cls="f-acc", step=2, dx=0, dy=-42, anchor="middle", lcls="a b", size=54)
    o += p.point(*UN, cls="hollow acc", step=3)
    o += T(p.x0 + 20, p.py(UN[1]) + 104, "untargeted", 54, "b hl", step=3)
    o += p.diamond(*DF, step=6)
    o += T(p.x0 + p.w - 24, p.py(DF[1]) + 92, "date filtering", 50, "b hl", anchor="end", step=6)
    o += '</g>'
    # what the large number counts
    o += T(0, 56, "changed facts answered with the new value", 40, "")
    # one number per click, as large as the column allows, and what it means in a few words
    o += T(0, 118, "reader alone 47.1%", 44, "g", step=1, until=2)
    o += big(0, 250, ["Zoomed in.", "Axes start", "at 40 and 60."], 100, step=1, until=2, lh=112)
    hero = [(0, 1, "reader alone", "b", 47.1, []),
            (2, 3, "+ memory, targeted", "b a", 72.7, ["but it needs", "the test's answer"]),
            (5, 6, "four more attempts", "b", 57.7, ["the best of four.", "Targeted: 72.7%"]),
            (6, None, "no memory, filter by date", "b", 76.6, ["needs dated", "documents"])]
    for stp, unt, lab, cls, v, subs in hero:
        o += T(0, 186, lab, 50, cls, step=stp, until=unt)
        o += N(0, 400, v, 208, cls, at=stp, step=stp, until=unt)
        o += big(0, 500, subs, 56, step=stp, until=unt)
    # click 3: the two memories on one screen, since their difference is the point of the talk
    o += T(0, 152, "+ memory, targeted", 44, "a b", step=3, until=4) + N(0, 296, 72.7, 156, "b a", at=3, step=3, until=4)
    o += T(0, 372, "+ memory, untargeted", 44, "b", step=3, until=4) + N(0, 516, 44.7, 156, "b", at=3, step=3, until=4)
    o += T(0, 600, "reader alone: 47.1%", 56, "", step=3, until=4)
    o += T(0, 680, "no gain, the rest −8", 60, "b", step=3, until=4)
    # click 4: why, on the whole width. Alone, the untargeted memory does not know the new values,
    # because its training questions asked about the tested fact once or never
    o += T(0, 150, "the memory alone", 56, "b", step=4, until=5)
    o += T(0, 250, "targeted", 54, "a b", step=4, until=5) + N(0, 448, 65.8, 210, "b a", at=4, step=4, until=5)
    o += T(0, 520, "the tested fact is asked every time", 46, "a", step=4, until=5)
    o += T(900, 250, "untargeted", 54, "b", step=4, until=5) + N(900, 448, 20.0, 210, "b", at=4, step=4, until=5)
    o += T(900, 520, "mostly asked once or never", 46, "b", step=4, until=5)
    o += T(0, 668, "Rarely asked, so rarely known.", 100, "b", step=4, until=5)
    o += T(0, 756, "Question 2: never asked 9%, once 44%, six ways 78%", 56, "", step=4, until=5)
    return svg(o, 800, "On the map, a memory trained on targeted questions moves the system far to the right, an untargeted one moves it down, and date filtering without a memory is furthest right")


S("res", "Main result", _res(), steps=6, css='''
.sl-res .mapz{transition:opacity .4s ease}
.sl-res[data-now="4"] .mapz{opacity:0}
.sl-res .arr-tg{transition:opacity .4s ease}
.sl-res.ge5 .arr-tg{opacity:.35}
''')

# ---------------------------------------------------------------- 17 when to use such a memory
def _when():
    o = box(0, 10, 600, 140, "Dated documents?", size=52)
    o += arrow(614, 80, 720, 80, w=4) + T(667, 58, "yes", 44, "b", anchor="middle")
    o += big(750, 90, ["Filter by date."], 76) + T(750, 154, "76.6%, with no memory", 50, "")
    o += arrow(300, 162, 300, 262, w=4, step=1) + T(324, 230, "no", 44, "b", step=1)
    o += box(0, 274, 600, 140, "Know what gets asked?", size=48, step=1)
    o += arrow(614, 344, 720, 344, w=4, step=1) + T(667, 322, "yes", 44, "b", anchor="middle", step=1)
    o += big(750, 326, ["A memory, with several", "wordings per fact."], 76, step=1)
    o += T(750, 482, "new values +19 points, the rest −3.7", 48, "", step=1)
    o += arrow(300, 426, 300, 526, w=4, step=2) + T(324, 494, "no", 44, "b", step=2)
    o += big(0, 650, ["Otherwise: not reliable yet."], 100, step=2)
    o += T(0, 716, "44.7% to 57.7%, against 47.1% for the reader alone", 44, "g", step=2)
    return svg(o, 740, "Two questions decide where a question-trained memory fits: dated documents, and question types known in advance")


S("when", "When to use such a memory", _when(), steps=2)

# ---------------------------------------------------------------- 18 limitations
S("cav", "Limitations", '''
<ol class="nl">
<li><b>The test asks one fixed fact per sentence.</b><span class="ev">Real users may ask about anything in the sentence.</span></li>
<li><b>Old and new sentences differ only slightly.</b><span class="ev">Date filtering relies on that.</span></li>
<li><b>One kind of memory.</b><span class="ev">A whole small model, trained again.</span></li>
</ol>''', css='''
.sl-cav ol.nl li{margin-bottom:68px;font-size:70px}
.sl-cav ol.nl li .ev{font-size:46px;margin-top:16px}
''')

# ---------------------------------------------------------------- 19 back to question 1
S("back", "Back to question 1", '''
<div class="q wide"><p class="qn">Question 1, again</p>
<p class="qt">How do you change <b>one fact</b> a language model has memorized, <b>and nothing else</b>?</p>
<p class="q2 a1 rise" data-step="1"><span class="lb">One fact per sentence</span>Retrain, with replay.</p>
<p class="q2 a2 rise" data-step="2"><span class="lb">Several facts per sentence</span>Only what was asked <br class="two">is reliably fixed, or found.</p>
<p class="q3 rise" data-step="3">A memory model knows<br>only what it was asked.</p>
<p class="q4 rise" data-step="3">First check: did the question writer know the test?</p></div>''', steps=3, h1=False, css='''
.q.wide{width:1700px;top:70px}
.sl-back .qn{margin-bottom:22px}
.sl-back .qt{font-size:92px;line-height:1.1;transition:font-size .5s ease,color .5s ease}
.sl-back.ge1 .qt{font-size:38px;color:var(--mute);font-weight:500}
.sl-back .qt b{color:var(--acc-ink);font-weight:inherit;transition:color .5s ease}
.sl-back.ge1 .qt b{color:inherit}
.sl-back .q2{margin-top:34px;font-size:70px;line-height:1.14;font-weight:600;color:var(--ink);text-wrap:initial;white-space:nowrap;transition:font-size .5s ease,opacity .5s ease}
.sl-back .a1{font-size:130px;letter-spacing:-.02em}
.sl-back.ge2 .a1{font-size:70px;letter-spacing:0}
.sl-back .a2{font-size:108px;letter-spacing:-.02em;white-space:nowrap}
.sl-back.ge3 .a2 br.two{display:none}
.sl-back.ge3 .a2{font-size:70px;letter-spacing:0;white-space:nowrap}
.sl-back .q2 .lb{display:block;font-size:42px;font-weight:400;letter-spacing:0;color:var(--ink2);margin-bottom:2px}
.sl-back .q3{margin:40px 0 0;font-size:146px;line-height:1.04;font-weight:600;letter-spacing:-.025em;color:var(--acc-ink)}
.sl-back .q4{margin:26px 0 0;font-size:56px;line-height:1.2;color:var(--ink);font-weight:600}
''')

# ---------------------------------------------------------------- backup: initial memory and updates
def _strong():
    x0, x1 = 540, 1660
    la, lb = Line(x0, x1, 230), Line(x0, x1, 500)
    xr = la.px(47.1)
    o = f'<path d="M{xr:.1f},34 V580" class="s-m f-none dash" stroke-width="2"/>'
    o += T(xr + 12, 26, "reader alone 47.1", 32, "g num")
    o += lb.axis([0, 25, 50, 75, 100], label="changed facts answered with the new value, %")
    o += f'<g data-step="2">' + la.axis([0, 25, 50, 75, 100]) + '</g>'
    for ln, name, stp in ((la, "targeted questions", 2), (lb, "untargeted questions", None)):
        o += T(0, ln.y - 30, "memory first built with", 32, "g", step=stp) + T(0, ln.y + 20, name, 46, "b", step=stp)
    kw = dict(lcls="g", size=34, stem=46, vsize=84, r=16)
    o += lb.mark(44.7, "untargeted updates", cls="hollow acc", anchor="end", dxl=12, **kw)
    o += lb.mark(76.0, "targeted updates", cls="f-acc", vcls="a", step=1, **kw)
    o += arrow(lb.px(44.7) + 22, lb.y, lb.px(76.0) - 26, lb.y, cls="s-acc", w=5, mk="ah-acc", step=1)
    o += la.mark(72.7, "targeted updates", cls="f-acc", vcls="a", step=2, **kw)
    o += la.mark(28.7, "untargeted updates", cls="hollow acc", step=3, **kw)
    o += arrow(la.px(72.7) - 22, la.y, la.px(28.7) + 26, la.y, cls="s-g", w=5, mk="ah", step=3)
    o += T(0, la.y + 74, "old value instead: 46.5%", 38, "b", step=3)
    o += big(0, 672, ["A well-built memory, updated off target:", "worse than no memory."], 64, step=4)
    return svg(o, 770, "Two number lines of new-value accuracy, one per initial memory: with targeted updates both are above 72 percent, with untargeted updates the memory first built with targeted questions falls to 28.7, below the reader alone")


S("b_strong", "Backup: initial memory and updates", _strong(), steps=4, fn="Table 5 of the paper. Filled: updates on targeted questions. Hollow: on untargeted questions.", css='''
.sl-b_strong .pt.hollow{stroke-width:5}
''')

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
    o += big(0, 620, ["A perfect chooser of the two answers: 56.1."], 60, step=1, until=2)
    o += big(0, 620, ["Date filtering is 20.5 points beyond any chooser."], 60, step=2, until=3)
    o += big(0, 620, ["The limit is what the memory knows."], 60, step=3)
    o += T(0, 680, "With each remedy, a perfect chooser reaches 64.3 to 69.6.", 34, "g", step=3)
    return svg(o, 700, "On a number line of new-value accuracy the reader alone is at 47.1, a perfect chooser at 56.1, and date filtering without a memory at 76.6")


S("b_ceil", "Backup: combining the two answers", _ceil(), steps=3,
  fn="Table 4 of the paper. Perfect chooser: a question counts as right if either the reader's or the memory's answer is right.")

# ---------------------------------------------------------------- backup: what the question generator knows
def _gen():
    ln = Line(40, 1660, 350)
    o = T(0, 36, "Memory alone, on 2,000 sentences. What the question writer is given:", 30, "g")
    o += ln.axis([0, 25, 50, 75, 100], label="a new wording of the question: % correct", label_at="start")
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


S("b_gen", "Backup: what the question generator knows", _gen(), steps=3,
  fn="Tables 4 and 7 of the paper (attribute list, per-fact, attribute name, oracle). Same 2,000 sentences as the k experiment.", css='''
.sl-b_gen .pt.hollow,.sl-b_ceil .pt.hollow{stroke-width:5}
''')
