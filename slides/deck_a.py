"""Slides 1 to 11: the question, looking up and memorizing, one changing fact, what we did, and three obvious fixes on single-fact sentences."""
from parts import *

PRESENTER = "Minjun Jee"
CP = "A Memory Model Knows Only What It Was Asked, 2026"
FACTS = ["Luka Dumančić", "born 27 October 1998", "Croatian", "football player", "plays for Rudeš"]
NEWF = "plays for NK Nafta Lendava"
TESTQ = "Which team does Luka Dumančić play for?"
XL1, YL1 = "questions about what changed: % right", "questions about what did not change: % right"


def plane1():
    return Plane(1010, 600, 640, 520, XL1, YL1)


# ---------------------------------------------------------------- 1 title
def _mini(last="acc", note=None):
    """The running sentence, small: five facts, four training questions, none on the fifth."""
    o, x = [], 0
    for i, f in enumerate(FACTS):
        s, w = fact(x, 0, f, h=58, size=22, pad=18, cls=(last if i == 4 else ""))
        o.append(s)
        if i < 4:
            o.append(qchip(x + w / 2 - 20, 74, s=40, label=str(i + 1), extra=f' style="transition-delay:{0.5 + 0.35 * i:.2f}s"'))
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
    a, aw = fact(0, 60, "old password", cls="old", size=34, h=96)
    b, bw = fact(0, 300, "new password", cls="acc", size=34, h=96)
    o = f'<g class="q1a">{a}</g><g class="q1b">' + arrow(aw / 2, 170, aw / 2, 286) + b + '</g>'
    return f'<div class="qfig">{svg(o, 420, "An old value has to become a new value", w=420)}</div>'


S("q1", "Question 1", '''
<div class="q"><p class="qn">Question 1</p>
<p class="qt">You changed your password last week. Which one do your fingers type today?</p>
<p class="q2 rise" data-step="1">How do you change one fact a language model has memorized, and nothing else?</p></div>''' + _q1fig(), steps=1, h1=False, css='''
.sl-q1 .q1a{opacity:1}
.sl-q1 .q1b{opacity:0;transition:opacity .5s ease}
.sl-q1.ge1 .q1b{opacity:1}
''')

# ---------------------------------------------------------------- 3 looking up and memorizing
SENT = ["Luka Dumančić (born 27 October 1998) is a Croatian", "football player who plays for Rudeš."]


def _docs(x, y, hit=False, w=600, h=176):
    """A document collection: the running sentence among others."""
    o = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" class="box"/>'
    o += T(x + 26, y + 34, "…", 26, "m") + T(x + 26, y + h - 14, "…", 26, "m")
    if hit:
        o += f'<rect x="{x + 14}" y="{y + 50}" width="{w - 28}" height="76" rx="10" class="note hit"/>'
    for i, ln in enumerate(SENT):
        o += T(x + 28, y + 82 + i * 31, ln, 22, "a md" if hit else "g")
    return o


def _ways():
    o = T(0, 44, TESTQ, 42, "b")
    # look it up
    o += T(0, 140, "Look it up", 34, "b", step=1) + T(196, 140, "the documents are searched and read at every question", 26, "g", step=1)
    o += f'<g data-step="1">' + _docs(0, 166, hit=True) + '</g>'
    o += arrow(614, 254, 786, 254, step=1) + T(700, 234, "what it found", 24, "g", anchor="middle", step=1)
    o += box(800, 190, 360, 128, "language model", "reads it", size=34, step=1)
    o += arrow(1174, 254, 1250, 254, step=1)
    c, cw = fact(1264, 212, "Rudeš", size=32, step=1)
    o += c + T(1264 + cw + 24, 264, "open book", 26, "m", step=1)
    # memorize it
    o += T(0, 440, "Memorize it", 34, "b", step=2) + T(212, 440, "the model is trained once, before any question arrives", 26, "g", step=2)
    o += f'<g data-step="2" data-until="3">' + _docs(0, 466) + '</g>'
    o += f'<rect x="0" y="466" width="600" height="176" rx="16" class="cov"/>' + T(300, 562, "put away", 28, "covt", anchor="middle")
    o += f'<path d="M614,554 H778" class="s-acc f-none draw" stroke-width="3.5" pathLength="1" data-step="2" data-until="3"/>'
    o += f'<path d="M778,554 H780" class="s-acc f-none late" stroke-width="3.5" marker-end="url(#ah-acc)" data-step="2" data-until="3"/>'
    o += T(700, 506, "training changes", 24, "a", anchor="middle", step=2, until=3) + T(700, 534, "its weights", 24, "a", anchor="middle", step=2, until=3)
    o += arrow(614, 554, 786, 554, cls="s-m", mk="ah-m", step=3) + T(700, 534, "trained earlier", 24, "m", anchor="middle", step=3)
    o += box(800, 490, 360, 128, "language model", "has memorized them", size=34, step=2)
    o += arrow(1174, 554, 1250, 554, step=3)
    c, cw = fact(1264, 512, "Rudeš", size=32, step=3)
    o += c + T(1264 + cw + 24, 564, "closed book", 26, "m", step=3)
    o += T(0, 712, "A model used the second way is a memory.", 36, "b", step=4)
    o += T(0, 760, "What it knows is in its weights: the numbers inside it.", 36, "b", step=4)
    return svg(o, 780, "Two ways to answer a question from documents: search and read them every time, or train a model on them once and answer from memory")


S("ways", "Looking up and memorizing", _ways(), steps=4, css='''
.note.hit{stroke:var(--acc);stroke-width:2.5;fill:var(--acc-soft)}
.sl-ways.ge3 .cov{transform:scaleY(1)}
.sl-ways.ge3 .covt{opacity:1}
''')

# ---------------------------------------------------------------- 4 memory as a model
MAMQ = [("On what date was Luka Dumančić born?", "27 October 1998"), ("What nationality is Luka Dumančić?", "Croatian"),
        ("What profession does Luka Dumančić have?", "football player")]


def _mam():
    o = f'<rect x="0" y="40" width="430" height="150" rx="14" class="note"/>'
    for i, ln in enumerate(("Luka Dumančić (born 27 October", "1998) is a Croatian football player", "who plays for Rudeš.")):
        o += T(22, 84 + i * 36, ln, 24, "g")
    o += T(0, 232, "a document, among thousands", 28, "g")
    o += arrow(446, 116, 520, 116, step=1)
    for (q, a), y in zip(MAMQ, (72, 126, 180)):
        o += T(544, y, q, 30, "g", step=1) + T(1186, y, a, 30, "b", step=1)
    o += T(544, 232, "training questions and answers, written by a large LLM", 28, "g", step=1)
    o += poly([(1250, 252), (1250, 372)], step=2) + T(1268, 302, "fine-tune: train a little more", 26, "g", step=2)
    o += poly([(200, 252), (200, 326), (1100, 326), (1100, 372)], step=2) + T(650, 312, "in our work, the sentences themselves too", 24, "g", anchor="middle", step=2)
    o += box(1000, 384, 700, 190, "memory", "a small language model (0.8 billion weights here)", size=44, step=2)
    o += box(0, 404, 400, 150, "querying LLM", "a large model", size=38, step=3)
    o += arrow(414, 446, 986, 446, step=3) + T(700, 428, MAMQ[1][0], 28, "", anchor="middle", step=3)
    o += arrow(986, 512, 414, 512, step=3) + T(700, 552, "Croatian", 34, "b", anchor="middle", step=3)
    o += T(0, 676, "No document is read at question time.", 44, "b", step=4)
    o += T(0, 734, "The memory studied the sentences and the training questions.", 44, "b", step=4)
    return svg(o, 750, "A document becomes generated questions and answers, a small language model is fine-tuned on them and on the sentences, and a large model queries it")


S("mam", "Memory as a model", _mam(), steps=4, cite="MeMo: Quek et al., Memory as a Model, 2026")

# ---------------------------------------------------------------- 5 a fact changes
def _fact():
    o = T(0, 40, "Wikipedia, June 2024", 26, "g")
    s, _ = sentence(0, 60, FACTS)
    o += s
    o += T(0, 224, "July 2024", 26, "g", step=1)
    s, _ = sentence(0, 244, FACTS[:4] + [NEWF], classes={0: "dim", 1: "dim", 2: "dim", 3: "dim", 4: "acc"}, step=1)
    o += s
    o += T(0, 456, TESTQ, 42, "b", step=2)
    o += box(0, 500, 260, 116, "memory", "trained in June", size=32, step=2)
    o += arrow(272, 558, 356, 558, step=2)
    w, _w = fact(368, 516, "Rudeš", cls="old wrong", step=2)
    o += w + T(368 + _w + 26, 568, "the value it memorized", 28, "g", step=2)
    o += T(940, 540, "Goal: answer with the new value,", 38, "b", step=3)
    o += T(940, 598, "and keep everything else.", 38, "b", step=3)
    return svg(o, 660, "A Wikipedia sentence about Luka Dumančić changes its club between June and July 2024")


S("fact", "A fact changes", _fact(), steps=3, cite=CP,
  fn="HoH (Ouyang et al., ACL 2025) collects such changes from monthly Wikipedia snapshots. The paper uses July to December 2024.", css='''
.sl-fact .wrong{transform-box:fill-box;transform-origin:center}
.sl-fact.ge2 .wrong{animation:wob .5s ease .6s}
''')

# ---------------------------------------------------------------- 6 what we did
def _did():
    X = [0, 440, 880, 1320]
    heads = ["Build a memory", "Change some facts", "Update the memory", "Ask it again"]
    o = ""
    for i, (x, h) in enumerate(zip(X, heads)):
        o += T(x, 44, str(i + 1), 28, "m mono", step=(i or None)) + T(x + 34, 44, h, 32, "b", step=(i or None))
        if i:
            o += arrow(x - 48, 160, x - 14, 160, step=i)
    o += box(0, 90, 380, 140, "memory", "a small model", size=38)
    o += T(0, 282, "It memorizes thousands of facts", 25, "g") + T(0, 316, "from training questions.", 25, "g")
    a, aw = fact(440, 80, "plays for Rudeš", cls="old", size=24, h=58, pad=16, step=1)
    b, bw = fact(440, 182, NEWF, cls="acc", size=24, h=58, pad=16, step=1)
    o += a + arrow(480, 146, 480, 174, step=1) + b
    o += T(440, 282, "Some facts get a new value.", 25, "g", step=1) + T(440, 316, "The memory still has the old one.", 25, "g", step=1)
    o += f'<g data-step="2"><rect x="880" y="90" width="380" height="140" rx="16" class="box upd"/>' + T(1070, 156, "memory", 38, "b", anchor="middle") + T(1070, 196, "updated", 25, "a", anchor="middle") + '</g>'
    o += T(880, 282, "We try to bring it up to date.", 25, "g", step=2)
    o += T(1320, 104, "about a fact that changed", 24, "g", step=3) + T(1320, 142, "Does it give the new value?", 28, "b", step=3)
    o += T(1320, 198, "about a fact that did not", 24, "g", step=3) + T(1320, 236, "Is it still right?", 28, "b", step=3)
    o += T(1320, 282, "Two scores, every time.", 25, "g", step=3)
    # the two rounds, drawn with the deck's own chips: a question tile under every fact that has a training question
    o += T(0, 400, "We did this twice.", 38, "b", step=4)
    o += T(0, 468, "First: one fact per sentence", 28, "", step=4) + T(0, 502, "every fact has a training question", 24, "g", step=4)
    c, cw = fact(460, 436, "The author of The French Lieutenant's Woman is John Fowles", size=24, h=56, pad=18, step=4)
    o += c + qchip(460 + cw / 2 - 18, 500, s=36, label="1", step=4)
    o += T(0, 598, "Then: real Wikipedia sentences", 28, "", step=5) + T(0, 632, "some facts have no training question", 24, "g", step=5)
    c, pos = sentence(460, 566, FACTS, h=56, size=24, gap=10, pad=16, classes={4: "acc"}, step=5)
    o += c
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 18, 630, s=36, label=str(i + 1), step=5)
    o += T(0, 730, "The second time, one thing varies: which facts the training questions ask about.", 30, "b", step=5)
    return svg(o, 750, "The experiment in four stages: build a memory, change some facts, update the memory, ask it again; done once with single-fact sentences and once with real sentences")


S("did", "What we did", _did(), steps=5, cite=CP, css='''
.box.upd{stroke:var(--acc);fill:var(--acc-soft)}
''')

# ---------------------------------------------------------------- 7 testbed 1 and the map
def _tb1():
    o = '<g class="lft">' + T(0, 40, "One fact per sentence", 26, "g")
    o += T(0, 96, "The author of The French Lieutenant's Woman is", 32, "")
    a, aw = fact(0, 122, "John Fowles", size=32, step=0, until=1)
    a2, _ = fact(0, 122, "John Fowles", size=32, cls="old", step=1)
    b, bw = fact(aw + 84, 122, "William Gibson", size=32, cls="acc", step=1)
    o += a + a2 + arrow(aw + 14, 164, aw + 70, 164, step=1) + b
    o += T(0, 262, "The memory memorizes 5,186 such facts.", 28, "g") + T(0, 302, "Then 1,358 of them change.", 28, "g", step=1)
    o += T(0, 392, "A test question chains two to four facts", 26, "g", step=2)
    o += T(0, 438, "What is the country of citizenship of the author", 30, "b", step=2)
    o += T(0, 478, "of The French Lieutenant's Woman?", 30, "b", step=2)
    c1, w1 = fact(136, 504, "William Gibson", size=26, h=70, pad=24, cls="acc", step=2)
    x2 = 136 + w1 + 24
    c2, w2 = fact(x2 + 216, 504, "United States", size=26, h=70, pad=24, step=2)
    o += T(0, 548, "author", 26, "g", step=2) + arrow(90, 539, 126, 539, step=2) + c1
    o += T(x2, 548, "citizenship", 26, "g", step=2) + arrow(x2 + 156, 539, x2 + 206, 539, step=2) + c2
    o += T(0, 632, "One old value anywhere in the chain makes the answer wrong.", 26, "g", step=2) + '</g>'
    p = plane1()
    o += p.axes(step=3)
    o += p.corner("tr", ["new values in,", "the rest kept"], step=3) + p.corner("br", ["new values in,", "the rest lost"], step=3)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", step=3, dx=24, dy=42, sub="2.4% of what changed, 98.1% of the rest")
    return svg(o, 700, "A single-fact sentence changes its value; a test question chains several facts; the old memory sits in the top left of the map")


S("tb1", "Testbed 1: one fact per sentence", _tb1(), steps=3, cite=CP,
  fn="MQuAKE-Remastered (Zhong et al., ICLR 2025). The changes are invented for the benchmark, and the answers shown are the benchmark's.", css='''
.sl-tb1 .lft{transition:opacity .5s ease}
.sl-tb1.ge3 .lft{opacity:.55}
''')

# ---------------------------------------------------------------- 8 fix 1: merging
def _merge():
    o = box(0, 10, 430, 116, "old memory", "memorized the 5,186 old facts", size=34)
    o += box(0, 176, 430, 116, "second model", "trained on the 1,358 changes only", size=34)
    o += poly([(442, 68), (500, 68), (500, 130), (556, 130)], mk=None) + poly([(442, 234), (500, 234), (500, 172), (556, 172)], mk=None)
    o += arrow(500, 151, 556, 151)
    o += T(470, 52, "1 − α", 24, "g", anchor="middle") + T(470, 268, "α", 24, "g", anchor="middle")
    o += box(570, 93, 310, 116, "merged memory", "weights mixed", size=34)
    for k, a in enumerate(("α = 0", "α = 0.5", "α = 0.7 and 0.8")):
        o += T(725, 268, a, 38, "b" if k else "b m", anchor="middle", step=k, until=(k + 1 if k < 2 else None))
    o += T(0, 400, "This is how MeMo adds a new collection.", 30, "g", step=0, until=1)
    o += T(0, 400, "Equal weights: almost nothing moves.", 36, "b", step=1, until=2)
    o += T(0, 448, "It still answers with the old values.", 28, "g", step=1, until=2)
    o += T(0, 400, "More weight on the changes:", 36, "b", step=2)
    o += T(0, 448, "new values come in, unchanged facts are lost.", 36, "b", step=2)
    o += T(0, 548, "Three other merging methods stay on the left edge too.", 28, "g", step=3)
    p = plane1()
    o += p.axes()
    o += p.corner("tr", ["new values in,", "the rest kept"]) + p.corner("br", ["new values in,", "the rest lost"])
    o += p.path([(2.4, 98.1), (5.3, 95.7)], cls="s-acc", step=1)
    o += p.path([(5.3, 95.7), (72.5, 37.0), (73.3, 18.6)], cls="s-acc", step=2)
    for xv, yv in ((5.0, 88.5), (3.7, 96.8), (7.3, 39.2)):
        o += p.point(xv, yv, cls="gray", step=3, r=9)
    o += f'<path d="M{p.px(5.0) + 2:.0f},{p.py(88.5) + 13:.0f} L1052,246 M{p.px(7.3):.0f},{p.py(39.2) - 13:.0f} L1054,318" class="s-line f-none" stroke-width="1.5" data-step="3"/>'
    o += T(1040, 276, "three other", 24, "g", step=3) + T(1040, 306, "merging methods", 24, "g", step=3)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", dx=24, dy=42, step=0, until=1)
    o += p.point(2.4, 98.1, cls="f-ink", step=1)
    o += p.point(5.3, 95.7, cls="f-acc", step=1)
    o += T(p.px(5.3) + 26, p.py(95.7) - 3, "α = 0.5", 26, "", step=1) + T(p.px(5.3) + 124, p.py(95.7) - 3, "5.3, 95.7", 21, "m num", step=1)
    o += p.point(72.5, 37.0, "α = 0.7", cls="f-acc", step=2, dx=-20, dy=4, anchor="end")
    o += p.point(73.3, 18.6, "α = 0.8", cls="f-acc", step=2, dx=-20, dy=4, anchor="end")
    return svg(o, 700, "Merging at increasing weight on the changes moves the memory from the top left to the bottom right of the map, never to the goal")


S("merge", "Fix 1: merge in the changes", _merge(), steps=3, cite=CP,
  fn="Table 1 of the paper. The line joins the measured mixes: α = 0, 0.5, 0.7 and 0.8. Other methods: task arithmetic, TIES, DARE.")

# ---------------------------------------------------------------- 9 fix 2: reading
def _read():
    o = T(0, 34, "Which company is C-130J Super Hercules produced by?", 30, "b")
    o += f'<rect x="0" y="58" width="880" height="44" rx="10" class="note hit"/>'
    o += T(18, 88, "The company that produced C-130J Super Hercules is Rolls-Royce.", 24, "a md")
    o += T(18, 138, "+ four other notes", 24, "m")
    o += T(0, 196, "notes: five sentences found for the question, all true now", 24, "g")
    o += poly([(140, 216), (140, 290)])
    o += box(0, 302, 280, 110, "memory", "reads the notes", size=34)
    o += arrow(292, 357, 360, 357)
    o += T(374, 368, "answer", 32, "g", step=0, until=3)
    w, _w = fact(374, 315, "Lockheed Martin", cls="old wrong", step=3, size=30)
    o += w + T(374, 446, "the value it memorized, not the one in the note", 26, "g", step=3)
    o += T(0, 520, "Same notes, same model.", 34, "b", step=2)
    o += T(0, 566, "Nothing memorized: 93% right.", 34, "b", step=2)
    o += T(0, 612, "Old facts memorized: 58%.", 34, "b", step=2)
    p = plane1()
    o += p.axes()
    o += p.path([(2.4, 98.8), (58.0, 98.8)], cls="s-acc", step=2)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", dx=18, dy=46, val=False)
    ax, ay = p.px(93.4), p.py(97.4)
    o += f'<path d="M{ax:.0f},{ay + 16:.0f} V{ay + 136:.0f}" class="s-line f-none" stroke-width="1.5" data-step="1"/>'
    o += p.diamond(93.4, 97.4, step=1)
    for i, t in enumerate(("nothing memorized,", "reads the notes")):
        o += T(p.px(100), ay + 170 + i * 32, t, 26, "", anchor="end", step=1)
    o += T(p.px(100), ay + 170 + 60, "93.4, 97.4", 21, "m num", anchor="end", step=1)
    bx, by = p.px(58.0), p.py(98.8)
    o += p.point(58.0, 98.8, cls="f-acc", step=2)
    for i, t in enumerate(("old memory,", "reads the notes")):
        o += T(bx - 14, by + 52 + i * 32, t, 26, "", anchor="end", step=2)
    o += T(bx - 14, by + 52 + 60, "58.0, 98.8", 21, "m num", anchor="end", step=2)
    g0, g1, gy = bx + 16, ax - 16, by + 30
    o += f'<path d="M{g0:.0f},{gy:.0f} H{g1:.0f} M{g0:.0f},{gy - 8:.0f} V{gy + 8:.0f} M{g1:.0f},{gy - 8:.0f} V{gy + 8:.0f}" class="s-g f-none" stroke-width="2" data-step="2"/>'
    o += T((g0 + g1) / 2, gy + 34, "35 points lost", 24, "b", anchor="middle", step=2) + T((g0 + g1) / 2, gy + 62, "to memorization", 24, "b", anchor="middle", step=2)
    return svg(o, 700, "Reading the new fact moves the old memory only partway to the right; the same model without memorization gets almost to the goal")


S("read", "Fix 2: let it read the new fact", _read(), steps=3, cite=CP,
  fn="Table 1 of the paper. Asked one fact at a time, the old memory still gives its old value 19.8% of the time; chained questions fall further. The Rolls-Royce change is the benchmark's invention.", css='''
.note.hit{stroke:var(--acc);stroke-width:2.5;fill:var(--acc-soft)}
.sl-read .wrong{transform-box:fill-box;transform-origin:center}
.sl-read.ge3 .wrong{animation:wob .5s ease .5s}
''')

# ---------------------------------------------------------------- 10 fix 3: replay
def _replay():
    o = qchip(0, 6, s=48, cls="acc") + T(66, 40, "a question about a changed fact", 28, "")
    o += qchip(0, 72, s=48) + T(66, 106, "a replayed question about a fact that did not change", 28, "")
    o += T(0, 166, "Train on both, mixed one to one.", 28, "g")
    o += T(0, 300, "New values learned, unchanged facts kept.", 36, "b", step=1)
    o += N(0, 430, 28.5, 76, "b", at=2, step=2) + T(246, 422, "of the compute of retraining from scratch", 28, "g", step=2)
    o += T(0, 568, "The catch: every sentence here states one fact,", 30, "b", step=3)
    o += T(0, 610, "so every training question asks about the tested fact.", 30, "b", step=3)
    p = plane1()
    o += p.axes()
    o += p.path([(2.4, 98.1), (97.4, 97.4)], cls="s-acc", step=1)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", dx=18, dy=46, val=False)
    o += p.point(97.4, 97.4, "trained with replay", cls="f-acc", step=1, dx=16.6, dy=58, anchor="end", sub="97.4, 97.4")
    return svg(o, 700, "Training on the changes with replayed unchanged facts moves the memory to the goal corner")


S("replay", "Fix 3: train again, with replay", _replay(), steps=3, cite=CP,
  fn="Table 1 of the paper. Over three runs: 96.7 to 97.4% and 97.4 to 97.9%.")

# ---------------------------------------------------------------- 11 question 2
def _q2fig():
    o = '<rect x="0" y="0" width="470" height="470" rx="18" class="sheet"/>'
    counts = [2, 1, 2, 1, 0]
    for i, n in enumerate(counts):
        y = 50 + i * 82
        cls = "pbar last" if i == 4 else "pbar"
        o += f'<rect x="40" y="{y}" width="{[230, 200, 240, 190, 220][i]}" height="30" rx="8" class="{cls}"/>'
        for j in range(n):
            o += qchip(300 + j * 56, y - 8, s=46)
    o += T(235, 520, "one page, six practice questions", 26, "g", anchor="middle")
    return f'<div class="qfig">{svg(o, 540, "A page with five details and six practice questions; one detail has none", w=470)}</div>'


S("q2", "Question 2", '''
<div class="q"><p class="qn">Question 2</p>
<p class="qt">You studied one textbook page with six practice questions. The exam asks about a detail none of them covered. Can you answer it?</p>
<p class="q2 rise" data-step="1">How many practice questions does one detail need?</p></div>''' + _q2fig(), steps=1, h1=False, css='''
.sheet{fill:var(--paper);stroke:var(--ink2);stroke-width:2.5}
.pbar{fill:var(--cell);transition:fill .5s ease}
.sl-q2.ge1 .pbar.last{fill:var(--acc)}
.sl-q2 .qt{font-size:66px}
''')
