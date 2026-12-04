"""Slides 12 to 19: several facts per sentence, the controlled experiment, the reader and the memory, and what follows.
Two analysis slides (the ceiling of any chooser, what the question generator knows) are registered at the end as backups."""
from parts import *
from deck_a import CP, FACTS, NEWF, TESTQ, _mini

UNQ = ["What is the full name of the Croatian football player mentioned in the text?",
       "On what date was Luka Dumančić born?",
       "What nationality is Luka Dumančić?",
       "What profession does Luka Dumančić have?"]
TGQ2 = ["What is the name of the team Luka Dumančić represents?",
        "What is the current club affiliation of Luka Dumančić?"]
XL2, YL2 = "changed facts answered with the new value, %", "unchanged facts still answered right, %"


def claim(lines, sub=(), x=0, y=70, size=38, step=None, until=None, lh=None, subsize=26, cls="b"):
    """The sentence a step makes: a few large lines and an optional gray line or two under them."""
    lh = lh or round(size * 1.26)
    o = "".join(T(x, y + i * lh, ln, size, cls, step=step, until=until) for i, ln in enumerate(lines))
    y2 = y + (len(lines) - 1) * lh + round(subsize * 1.9)
    o += "".join(T(x, y2 + i * round(subsize * 1.36), ln, subsize, "g", step=step, until=until) for i, ln in enumerate(sub))
    return o


# ---------------------------------------------------------------- 10 several facts per sentence
def _multi():
    s, pos = sentence(0, 30, FACTS, h=92, size=33, gap=16)
    o = s
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 26, 142, s=52, label=str(i + 1), step=1)
    x5, w5 = pos[4]
    o += f'<rect x="{x5 - 10}" y="20" width="{w5 + 20}" height="112" rx="22" class="ring-ok ping" data-step="2"/>'
    o += T(x5 + w5 / 2, 180, "no question", 28, "a b", anchor="middle", step=2, until=3)
    for j in range(5):
        o += qchip(x5 + w5 / 2 - 146 + j * 60, 142, s=52, cls="acc", step=3)
    o += T(0, 286, "The questions a large LLM wrote for this sentence", 28, "g", step=1, until=3)
    o += T(0, 286, "Untargeted questions: written from the sentence alone", 28, "b", step=3)
    for i, q in enumerate(UNQ):
        o += T(0, 336 + i * 44, str(i + 1), 26, "m mono", step=1) + T(38, 336 + i * 44, q, 25, "g", step=1)
    o += T(0, 520, "Six were requested. Four passed the filters.", 24, "m", step=1)
    o += T(0, 600, "The test asks", 28, "g", step=2) + T(0, 656, TESTQ, 46, "b", step=2)
    o += T(1000, 286, "Targeted questions: written from the test's answer", 28, "b a", step=3)
    for i, q in enumerate(TGQ2):
        o += T(1000, 336 + i * 44, q, 25, "a", step=3)
    o += T(1000, 336 + 2 * 44, "and three more about the club", 25, "a", step=3)
    o += T(1000, 520, "Nobody knows the test's answer in advance.", 26, "g", step=3)
    o += T(1000, 556, "Targeted questions only show the best case.", 26, "g", step=3)
    o += T(1000, 628, "The tested fact: the one the test asks about.", 26, "g", step=3)
    o += T(1000, 664, "Here, the club.", 26, "g", step=3)
    return svg(o, 690, "The sentence about Luka Dumančić states five facts; the generated questions ask about four of them and the test asks about the fifth")


S("multi", "Several facts in one sentence", _multi(), steps=3, cite=CP,
  fn="The questions Qwen3.5-9B actually generated for this sentence. The filters drop a question whose answer is not copied from the sentence or that nearly repeats the test question.", css='''
.sl-multi .ping.on{animation:ping .7s ease}
''')

# ---------------------------------------------------------------- 11 the controlled experiment
CURVES = {"0.8B": [9.0, 44.3, 63.3, 74.6, 78.2], "2B": [15.8, 56.8, 71.4, 79.0, 80.8], "4B": [23.5, 64.6, 74.9, 80.3, 82.3],
          "1.5B": [8.7, 48.1, 65.4, 76.8, 77.3], "7B": [20.0, 65.1, 74.9, 80.3, 82.8]}


def _k():
    x0, x1, y0, y1 = 110, 1040, 590, 60
    px = lambda k: x0 + (x1 - x0) * k / 6
    py = lambda v: y0 - (y0 - y1) * v / 100
    ks = [0, 1, 2, 4, 6]
    o = ""
    for v in (0, 25, 50, 75, 100):
        o += f'<path d="M{x0},{py(v):.1f} H{x1}" class="{"s-g" if v == 0 else "s-line"} f-none" stroke-width="{2.2 if v == 0 else 1.3}"/>'
        o += T(x0 - 16, py(v) + 8, str(v), 22, "m", anchor="end")
    o += T(x0 - 56, py(100) - 28, "a new question about the tested fact: % right", 25, "g")
    for k in ks:
        o += f'<path d="M{px(k):.1f},{y0} V{y0 + 10}" class="s-g f-none" stroke-width="2.2"/>'
        o += T(px(k), y0 + 44, str(k), 26, "b", anchor="middle")
    o += T(x1, y0 + 88, "k: of the six training questions, how many ask about the tested fact", 25, "g", anchor="end")
    # other sizes, drawn first so the main curve stays on top
    slots = {"7B": 96, "4B": 130, "2B": 164, "0.8B": 198, "1.5B": 232}
    names = {"7B": "7B, standard Transformer", "4B": "4B", "2B": "2B", "0.8B": "0.8B", "1.5B": "1.5B, standard Transformer"}
    for nm in ("2B", "4B", "7B", "1.5B"):
        vs = CURVES[nm]
        d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
        o += f'<path d="{d}" class="s-m f-none" stroke-width="2.5" stroke-linejoin="round" data-step="3"/>'
        o += f'<path d="M{x1 + 8},{py(vs[-1]):.1f} L{x1 + 44},{slots[nm] - 8}" class="s-line f-none" stroke-width="1.5" data-step="3"/>'
        o += T(x1 + 52, slots[nm], f"{vs[-1]:.1f}", 24, "g num", step=3) + T(x1 + 122, slots[nm], names[nm], 24, "g", step=3)
    o += T(px(1) - 14, py(65.1) - 12, "7B: 65.1", 24, "g num", anchor="end", step=3)
    vs = CURVES["0.8B"]
    d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
    o += f'<path d="{d}" class="s-acc f-none draw" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" pathLength="1" data-step="1"/>'
    lab = {0: (30, 34, "start"), 1: (22, 30, "start"), 2: (0, -22, "middle"), 4: (0, -22, "middle"), 6: (0, -22, "middle")}
    for i, (k, v) in enumerate(zip(ks, vs)):
        dl = f' style="transition-delay:{0.15 * i + 0.1:.2f}s"'
        o += f'<circle cx="{px(k):.1f}" cy="{py(v):.1f}" r="9" class="f-acc pt"{dl} data-step="1"/>'
        dx, dy, an = lab[k]
        o += T(px(k) + dx, py(v) + dy, f"{v:.1f}", 28, "b num", anchor=an, step=1, until=(None if k in (0, 1) else 3), extra=dl)
    o += f'<path d="M{x1 + 8},{py(vs[-1]):.1f} L{x1 + 44},{slots["0.8B"] - 8}" class="s-line f-none" stroke-width="1.5" data-step="3"/>'
    o += T(x1 + 52, slots["0.8B"], "78.2", 24, "a b num", step=3) + T(x1 + 122, slots["0.8B"], names["0.8B"], 24, "a b", step=3)
    o += f'<circle cx="{px(6):.1f}" cy="{py(59.5):.1f}" r="11" class="rep" data-step="2"/>'
    o += T(px(6) - 26, py(59.5) + 9, "the same question six times: 59.5", 26, "b", anchor="end", step=2)
    tx = 1170
    for j in range(6):
        o += qchip(tx + j * 52, 280, s=42, cls="acc" if j < 2 else "")
    o += T(tx + 6 * 52 + 14, 310, "k = 2", 26, "g")
    for i, s in enumerate(("each sentence: its text and six questions", "k of the six ask about the tested fact", "the test is a new question about it")):
        o += T(tx, 380 + i * 44, s, 27, "b" if i == 1 else "g")
    o += T(tx, 566, "Its own training questions:", 28, "g", step=4)
    o += T(tx, 606, "95.7 to 99.7% right in every condition.", 28, "b", step=4)
    o += T(tx, 668, "The fact is stored. Retrieving it", 32, "b", step=4)
    o += T(tx, 710, "with a new wording is what fails.", 32, "b", step=4)
    return svg(o, 740, "Accuracy on a new question rises from 9.0 to 78.2 percent as the number of distinct training questions about the tested fact goes from zero to six")


S("k", "Questions per tested fact", _k(), steps=4, cite=CP,
  fn="Fig. 1 and Table 6: 2,000 sentences, two seeds. 0.8B, 2B, 4B: Qwen3.5 (hybrid). 1.5B, 7B: Qwen2.5 (standard Transformer). Test questions come from the HoH benchmark.", css='''
.pt[data-step]{transition:opacity .3s ease}
.rep{fill:var(--paper);stroke:var(--acc);stroke-width:4.5}
''')

# ---------------------------------------------------------------- 12 reader, store and memory
def _sys():
    o = f'<rect x="0" y="0" width="680" height="300" rx="18" class="box"/>' + T(30, 56, "store", 36, "b")
    o += f'<rect x="26" y="84" width="628" height="58" rx="10" class="note"/>' + T(46, 123, "… who plays for Rudeš.", 28, "g")
    o += f'<rect x="26" y="154" width="628" height="58" rx="10" class="note new"/>' + T(46, 193, "… who plays for NK Nafta Lendava.", 28, "a")
    o += f'<rect x="26" y="232" width="470" height="18" rx="7" class="doc"/><rect x="26" y="262" width="560" height="18" rx="7" class="doc"/>'
    o += T(0, 350, "New sentences are added. Old ones stay,", 27, "g")
    o += T(0, 386, "and nothing says which sentence is newer.", 27, "g")
    o += arrow(694, 150, 806, 150) + T(750, 128, "5 notes", 26, "g", anchor="middle")
    o += box(820, 76, 340, 148, "reader", "a 9B LLM", size=40)
    o += arrow(1174, 150, 1262, 150)
    o += N(1284, 110, 47.1, 72, "b", at=1, step=1) + T(1524, 106, "new value", 30, "g", step=1)
    o += N(1284, 232, 31.1, 72, "b m", at=1, step=1) + T(1524, 228, "old value", 30, "g", step=1)
    o += box(820, 400, 340, 148, "memory", "0.8B, updated monthly", size=40, step=2)
    o += arrow(1174, 474, 1262, 474, step=2)
    a, aw = fact(1276, 432, "NK Nafta Lendava", cls="acc ans", step=2, size=30)
    o += a + T(1276, 556, "its own answer, without notes", 28, "g", step=2)
    o += f'<path d="M{1276 + aw / 2:.0f},424 C{1276 + aw / 2:.0f},330 760,330 664,222" class="s-acc f-none draw" stroke-width="3.5" pathLength="1" data-step="3"/>'
    o += f'<rect x="18" y="146" width="644" height="74" rx="14" class="ring-ok ping" data-step="3"/>'
    o += T(0, 652, "Evidence check: if the five notes contain the memory's answer, use it.", 40, "b", step=3)
    o += T(0, 708, "Otherwise use the reader's.", 40, "b", step=3)
    return svg(o, 730, "A reader LLM answers from a store that keeps old and new sentences; a monthly updated memory answers on its own; an evidence check combines them")


S("sys", "Testbed 2: a reader, a store, a memory", _sys(), steps=3, cite=CP,
  fn="HoH-QA: 11,800 sentences valid in June 2024, then 300 changes a month for six months (150 of them in the test). Notes: the five sentences BM25 finds for a question. Reader: Qwen3.5-9B. Table 3.", css='''
.note.new{stroke:var(--acc);fill:var(--acc-soft)}
.sl-sys .ping.on{animation:ping .7s ease .6s both}
''')

# ---------------------------------------------------------------- 13 main result
RD, TG, UN, DF = (47.1, 77.4), (72.7, 79.1), (44.7, 69.2), (76.6, 76.7)
REMEDIES = [(52.7, 76.9), (55.0, 76.1), (57.7, 75.2), (55.4, 67.5)]


def plane2():
    return Plane(770, 590, 900, 500, XL2, YL2, xr=(40, 85), yr=(60, 85), xt=(40, 50, 60, 70, 80), yt=(60, 70, 80))


def _res():
    p = plane2()
    o = p.axes()
    o += p.inset(1556, 478)
    story = [("Reader alone", "47% of changed facts get the new value"),
             ("Add a memory trained on targeted questions", "25.6 points more. Written from the test's answer."),
             ("Train it on untargeted questions instead", "no gain, and 8 points of unchanged facts lost"),
             ("Remedies that do not use the test's answer", "57.7 at best"),
             ("Filter the store by date, with no memory", "76.6. It needs dated documents.")]
    for k, (h, sub) in enumerate(story):
        o += f'<g class="blk k{k}"{st(k if k else None)}>' + T(0, 78 + k * 108, h, 30, "b") + T(0, 78 + k * 108 + 38, sub, 25, "g") + '</g>'
    o += p.move(RD, TG, step=1)
    o += p.move(RD, UN, cls="s-g", head="ah", step=2, dash=True)
    for xv, yv in REMEDIES:
        o += p.point(xv, yv, cls="gray", step=3, r=9)
    o += T(p.px(52.7) - 26, p.py(75.2) + 62, "four remedies that never see the test", 24, "g", step=3)
    o += T(p.px(52.7) - 26, p.py(75.2) + 88, "new value: 52.7 to 57.7", 21, "m num", step=3)
    o += p.point(*RD, "reader alone", cls="f-ink", dx=0, dy=-50, anchor="middle")
    o += p.point(*TG, "+ memory, targeted questions", cls="f-acc", step=1, dx=14, dy=-50, anchor="end", lcls="a b")
    o += p.point(*UN, "+ memory, untargeted questions", cls="f-ink", step=2, dx=24, dy=12)
    o += p.point(*DF, "date filtering, no memory", cls="hollow", step=4, dx=140, dy=56, anchor="end")
    return svg(o, 700, "On the map of new values against unchanged facts, a memory trained on targeted questions moves the system far to the right, an untargeted one moves it down, and date filtering without a memory is furthest right")


S("res", "Main result", _res(), steps=4, cite=CP,
  fn="Tables 3 and 4, HoH-QA test, three update seeds. Each point is the reader, the memory and the evidence check together, except the reader alone and date filtering.", css='''
.sl-res .blk text{transition:fill .45s ease}
.sl-res.ge1 .blk.k0 text.b,.sl-res.ge2 .blk.k1 text.b,.sl-res.ge3 .blk.k2 text.b,.sl-res.ge4 .blk.k3 text.b{fill:var(--ink2)}
.sl-res.ge1 .blk.k0 text.g,.sl-res.ge2 .blk.k1 text.g,.sl-res.ge3 .blk.k2 text.g,.sl-res.ge4 .blk.k3 text.g{fill:var(--mute)}
''')

# ---------------------------------------------------------------- 15 initial memory and updates
def _strong():
    x0, x1 = 600, 1660
    la, lb = Line(x0, x1, 215), Line(x0, x1, 480)
    xr = la.px(47.1)
    o = f'<path d="M{xr:.1f},70 V560" class="s-m f-none dash" stroke-width="2"/>'
    o += T(xr + 12, 62, "reader alone 47.1", 24, "g num")
    o += la.axis([], minor=[0, 25, 50, 75, 100]) + lb.axis([0, 25, 50, 75, 100], label=XL2)
    for ln, name, ret in ((la, "targeted questions", "unchanged facts right: 78 to 79%"), (lb, "untargeted questions", "unchanged facts right: 69 to 70%")):
        o += T(0, ln.y - 34, "initial memory trained on", 26, "g") + T(0, ln.y + 8, name, 36, "b") + T(0, ln.y + 46, ret, 24, "m num")
    o += la.mark(72.7, "targeted updates", cls="f-acc", vcls="a", lcls="g", size=24, stem=46)
    o += lb.mark(44.7, "untargeted updates", cls="hollow", lcls="g", size=24, stem=46, anchor="end", dxl=12)
    o += lb.mark(76.0, "targeted updates", cls="f-acc", vcls="a", lcls="g", size=24, stem=46, step=1)
    o += arrow(lb.px(44.7) + 18, lb.y, lb.px(76.0) - 22, lb.y, cls="s-acc", w=3.5, mk="ah-acc", step=1)
    o += la.mark(28.7, "untargeted updates", cls="hollow", lcls="g", size=24, stem=46, step=2)
    o += arrow(la.px(72.7) - 18, la.y, la.px(28.7) + 22, la.y, cls="s-g", w=3.5, mk="ah", step=2)
    o += T(la.px(28.7), la.y + 50, "old value instead: 46.5%", 24, "b", anchor="middle", step=2)
    o += T(0, 640, "It knows the old value well, and no update question asks it to change.", 36, "b", step=3)
    o += T(0, 690, "The check then accepts the old value, because the store still holds the old sentence.", 28, "g", step=3)
    return svg(o, 720, "Two number lines of new-value accuracy, one per initial memory: with targeted updates both are above 72 percent, with untargeted updates the targeted initial memory falls to 28.7, below the reader alone")


S("strong", "Initial memory and updates", _strong(), steps=3, cite=CP,
  fn="Table 5: HoH-QA test with the evidence check, three update seeds. Filled: monthly updates trained on targeted questions. Hollow: on untargeted questions.")

# ---------------------------------------------------------------- 17 when to use such a memory
def _when():
    qs = ["Do the documents carry dates?", "Is it a fixed set of fields?", "Do you know what will be asked?"]
    outs = [("Filter the store by date.", "76.6% of changed facts get the new value, with no memory at all."),
            ("Keep a table.", None),
            ("A memory, with several different questions per fact.", "One question about a fact: 44% right on a new wording. Six different questions: 78%.")]
    o = ""
    for i, (q, (h, sub)) in enumerate(zip(qs, outs)):
        y, stp = 10 + i * 190, (i or None)
        o += box(0, y, 600, 96, q, size=30, step=stp, tcls="md")
        o += arrow(614, y + 48, 742, y + 48, step=stp) + T(678, y + 34, "yes", 24, "g", anchor="middle", step=stp)
        o += T(770, y + (44 if sub else 60), h, 32, "b", step=stp)
        if sub:
            o += T(770, y + 84, sub, 24, "g", step=stp)
        nstep = i + 1
        o += arrow(300, y + 106, 300, y + (180 if i < 2 else 166), step=nstep) + T(318, y + 150, "no", 24, "g", step=nstep)
    o += T(0, 618, "Any question, over text with several facts: not reliable yet.", 34, "b", step=3)
    o += T(0, 660, "Six untargeted questions per sentence: 44.7%, below the reader alone at 47.1%.", 24, "g", step=3)
    return svg(o, 680, "Three questions decide where a question-trained memory fits: dated documents, fixed fields, known questions")


S("when", "When to use such a memory", _when(), steps=3, cite=CP, fn="Sec. 6 of the paper.")

# ---------------------------------------------------------------- 18 limitations
S("cav", "Limitations", '''
<ol class="nl">
<li><b>The test asks about the value that changed.</b><span class="ev">Real users may ask about anything in the sentence.</span></li>
<li><b>The edits are in place.</b><span class="ev">Old and new sentences are near-duplicates, which is what date filtering exploits. Updates reworded across documents were not tested.</span></li>
<li><b>One kind of memory.</b><span class="ev">Fully fine-tuned language models from 0.8B to 7B. LoRA memories, key-value caches and weight editors were not run.</span></li>
</ol>''', cite=CP, fn="From the paper's Limitations section.", css='''
.sl-cav ol.nl li{margin-bottom:44px;font-size:38px}
.sl-cav ol.nl li .ev{font-size:28px}
''')

# ---------------------------------------------------------------- 19 back to question 1
_bm, _bmw = _mini()
S("back", "Back to question 1", f'''
<div class="q wide"><p class="qn">Question 1, again</p>
<p class="qt">How do you change one fact a language model has memorized, and nothing else?</p>
<p class="q2 rise" data-step="1">One fact per sentence: <b>train on the change, with replay.</b></p>
<p class="q2 rise" data-step="2">Several facts per sentence: <b>only what a training question asked for can be updated, or found.</b></p>
<p class="q3 rise" data-step="3">So report how such a memory does when its training questions were written without the test.</p></div>
<svg class="bk-m" width="{_bmw:.0f}" height="124" viewBox="-4 -4 {_bmw:.0f} 124" aria-hidden="true">{_bm}</svg>''', steps=3, h1=False, css='''
.q.wide{width:1560px;top:170px}
.sl-back .qt{font-size:66px}
.sl-back .q2{margin-top:40px;font-size:38px}
.sl-back .q2 b{color:var(--ink);font-weight:600}
.sl-back .q3{margin:40px 0 0;font-size:30px;color:var(--ink2)}
.bk-m{position:absolute;left:110px;top:900px}
.sl-back .qc{opacity:1}
''')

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
    o += ln.mark(76.6, "date filtering, no memory", cls="hollow", anchor="start", dxl=-10, step=2)
    o += T((ln.px(56.1) + ln.px(76.6)) / 2, ln.y - 14, "20.5 out of reach", 24, "g", anchor="middle", step=2)
    o += ln.seg(64.3, 69.6, cls="s-m", w=8, step=3, dy=30, draw=False)
    o += T(ln.px(67), ln.y + 136, "perfect chooser with each remedy", 26, "", anchor="middle", step=3)
    o += T(ln.px(67), ln.y + 168, "64.3 to 69.6", 24, "g num", anchor="middle", step=3)
    o += f'<path d="M{ln.px(67):.1f},{ln.y + 40} V{ln.y + 106}" class="s-m f-none" stroke-width="2" data-step="3"/>'
    o += claim(["A perfect chooser takes the right one of the two answers on every question."],
               ["It adds only the 9.0% of changed facts where the memory has the new value and the reader does not."], y=610, size=36, step=1, until=2)
    o += claim(["Date filtering is 20.5 points beyond what any chooser can reach."],
               ["Changing the rule that combines the two answers cannot close this gap."], y=610, size=36, step=2, until=3)
    o += claim(["Letting the reader see the memory's answer does not help either."],
               ["The limit is what the memory knows, not how the two answers are combined."], y=610, size=36, step=3)
    return svg(o, 700, "On a number line of new-value accuracy the reader alone is at 47.1, a perfect chooser at 56.1, and date filtering without a memory at 76.6")


S("b_ceil", "Backup: combining the two answers", _ceil(), steps=3, cite=CP,
  fn="Table 4, means of three update seeds. Perfect chooser: counts a question as right if either the reader's or the memory's answer is right.")

# ---------------------------------------------------------------- backup: what the question generator knows
def _gen():
    ln = Line(40, 1660, 320, lo=40, hi=85)
    o = T(0, 36, "Memory alone, on 2,000 sentences. What the question generator is given:", 26, "g")
    o += ln.axis([40, 50, 60, 70, 80], label="a new question about the tested fact: % right")
    o += ln.mark(46.8, "only the sentence", detail="six untargeted questions")
    o += ln.mark(78.2, "the test's answer", detail="six targeted questions", cls="hollow acc", vcls="a")
    o += ln.mark(52.4, "a list of the 50 things asked most", detail="built from questions about other sentences", up=False, step=1)
    o += ln.mark(63.7, "every fact, four wordings each", detail="18.8 questions per sentence", step=2)
    o += ln.mark(67.8, "what kind of fact will be asked", detail="for example “current football club”", up=False, cls="hollow acc", vcls="a", step=3)
    o += claim(["Six questions written from the test's answer against six written without it: 31 points apart."], y=610, size=34, step=0, until=1)
    o += claim(["A list of the things people ask about most adds 5.6 points."], y=610, size=34, step=1, until=2)
    o += claim(["Asking about every fact reaches 63.7, with three times the questions."], y=610, size=34, step=2, until=3)
    o += claim(["Being told what will be asked is still inside information, only weaker."],
               ["With the reader it gives the new value for 66.1% of changed facts, against 47.1% for the reader alone."], y=610, size=34, step=3)
    return svg(o, 700, "On a number line of held-out accuracy: only the sentence 46.8, list of common questions 52.4, every fact 63.7, kind of fact 67.8, the test's answer 78.2")


S("b_gen", "Backup: what the question generator knows", _gen(), steps=3, cite=CP,
  fn="Tables 4 and 7 (attribute list, per-fact, attribute name, oracle). Filled: the generator sees nothing of the test. Hollow: it is told something about it. Same 2,000 sentences as the k experiment.")
