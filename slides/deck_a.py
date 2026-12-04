"""Slides 1 to 11: the question, looking up and memorizing, one changing fact, what we did,
and three ways to fix a memory on single-fact sentences.

Rule of this version: at every click, the thing being said is the largest thing in the slide body, and it is sized for
the back row. Sources, exact values and side notes live in the script and the README, not on the slide."""
from parts import *

PRESENTER = "Minjun Jee"
CP = ""   # no running footer
FACTS = ["Luka Dumančić", "born 27 October 1998", "Croatian", "football player", "plays for Rudeš"]
NEWF = "plays for NK Nafta Lendava"
TESTQ = "Which team does Luka Dumančić play for?"
# one pair of axes for every map in the talk
XL1, YL1 = "what changed: % right", "what did not change: % right"


def plane1():
    """The map of the first testbed: a square, both axes 0 to 100."""
    return Plane(1030, 700, 620, 620, XL1, YL1)


# ---------------------------------------------------------------- 1 title
S("title", "Title", f'''
<div class="ts">
 <p class="ts-t">A Memory Model Knows<br>Only What It Was Asked</p>
 <p class="ts-s">Limits of updating question-trained language model memories</p>
 <p class="ts-b">Presented by {PRESENTER}</p>
</div>''', h1=False, css='''
.ts{position:absolute;left:110px;top:230px;width:1700px}
.ts-t{font-size:124px;line-height:1.05;font-weight:600;letter-spacing:-.028em;margin:0}
.ts-s{font-size:46px;color:var(--ink2);margin:48px 0 0}
.ts-b{font-size:34px;color:var(--ink2);margin:150px 0 0}
''')

# ---------------------------------------------------------------- 2 question 1
def _q1fig():
    a, aw = fact(0, 40, "old password", cls="old", size=44, h=120)
    b, bw = fact(0, 320, "new password", cls="acc", size=44, h=120)
    o = f'<g class="q1a">{a}</g><g class="q1b">' + arrow(aw / 2, 176, aw / 2, 304, w=4) + b + '</g>'
    return f'<div class="qfig">{svg(o, 460, "An old value has to become a new value", w=480)}</div>'


S("q1", "Question 1", '''
<div class="q"><p class="qn">Question 1</p>
<p class="qt">You changed your password last week.<br>Which one do your fingers type today?</p>
<p class="q2 rise" data-step="1">How do you change <b>one fact</b> a language model has memorized, <b>and nothing else</b>?</p></div>''' + _q1fig(), steps=1, h1=False, css='''
.sl-q1 .q{width:1130px}
.sl-q1 .q1a{opacity:1}
.sl-q1 .q1b{opacity:0;transition:opacity .5s ease}
.sl-q1.ge1 .q1b{opacity:1}
.sl-q1 .qt{font-size:60px;text-wrap:initial;transition:font-size .5s ease,color .5s ease}
.sl-q1.ge1 .qt{font-size:40px;color:var(--mute)}
.sl-q1 .q2{font-size:78px;line-height:1.14;font-weight:600;color:var(--ink);margin-top:56px}
.sl-q1 .q2 b{color:var(--acc-ink);white-space:nowrap}
''')

# ---------------------------------------------------------------- 3 looking up and memorizing
def _card(x, y, hit=False):
    """The documents, reduced to the one sentence that matters."""
    o = f'<rect x="{x}" y="{y}" width="430" height="150" rx="16" class="box"/>'
    if hit:
        o += f'<rect x="{x + 12}" y="{y + 44}" width="406" height="62" rx="10" class="note hit"/>'
    o += T(x + 30, y + 88, "… plays for Rudeš.", 36, "a md" if hit else "g")
    return o


def _ways():
    o = T(0, 50, TESTQ, 46, "b")
    # look it up
    o += '<g class="row">' + big(0, 204, ["Look it up"], 96, step=1) + T(0, 266, "read the documents every time", 40, "g", step=1)
    o += f'<g data-step="1">' + _card(640, 120, hit=True) + '</g>'
    o += arrow(1082, 195, 1136, 195, w=4, step=1)
    o += box(1148, 135, 250, 120, "model", size=52, step=1)
    o += arrow(1410, 195, 1464, 195, w=4, step=1)
    c, cw = fact(1476, 140, "Rudeš", size=48, h=110, pad=24, step=1)
    o += c + '</g>'
    # memorize it
    o += '<g class="row">' + big(0, 504, ["Memorize it"], 96, step=2) + T(0, 566, "training changes its weights", 40, "g", step=2)
    o += f'<g data-step="2" data-until="3">' + _card(640, 420) + '</g>'
    o += f'<rect x="640" y="420" width="430" height="150" rx="16" class="cov"/>' + T(855, 512, "put away", 48, "covt", anchor="middle")
    o += arrow(1082, 495, 1136, 495, cls="s-acc", w=5, mk="ah-acc", step=2, until=3) + T(1109, 462, "train", 40, "a b", anchor="middle", step=2, until=3)
    o += box(1148, 435, 250, 120, "model", size=52, step=2)
    o += arrow(1410, 495, 1464, 495, w=4, step=3)
    c, cw = fact(1476, 440, "Rudeš", size=48, h=110, pad=24, step=3)
    o += c + '</g>'
    o += big(0, 694, ['That model is a <tspan class="a">memory</tspan>.'], 92, step=4)
    o += T(0, 772, "What it knows is in its weights.", 52, "b", step=4)
    return svg(o, 790, "Two ways to answer a question from documents: search and read them every time, or train a model on them once and answer from memory")


S("ways", "Looking up and memorizing", _ways(), steps=4, css='''
.note.hit{stroke:var(--acc);stroke-width:2.5;fill:var(--acc-soft)}
.sl-ways.ge3 .cov{transform:scaleY(1)}
.sl-ways.ge3 .covt{opacity:1}
.sl-ways .row{transition:opacity .5s ease}
.sl-ways.ge4 .row{opacity:.35}
''')

# ---------------------------------------------------------------- 4 memory as a model
MAMQ = [("On what date was Luka Dumančić born?", "27 October 1998"), ("What nationality is Luka Dumančić?", "Croatian"),
        ("What profession does Luka Dumančić have?", "football player")]


def _mam():
    o = T(0, 34, "MeMo, 2026", 36, "g")
    o += f'<rect x="0" y="52" width="640" height="170" rx="16" class="box"/>'
    for i, ln in enumerate(("Luka Dumančić (born 27 October 1998)", "is a Croatian football player", "who plays for Rudeš.")):
        o += T(26, 102 + i * 44, ln, 30, "g")
    o += arrow(654, 137, 716, 137, w=4, step=1)
    o += big(740, 86, ["training questions"], 68, step=1)
    o += T(740, 152, MAMQ[1][0], 40, "", step=1) + T(740, 212, "Croatian", 52, "b", step=1)
    o += poly([(1340, 238), (1340, 316)], w=4, step=2) + T(1364, 292, "fine-tune", 44, "g", step=2)
    o += poly([(320, 236), (320, 282), (1160, 282), (1160, 316)], w=4, step=2) + T(740, 270, "and the sentences themselves", 40, "g", anchor="middle", step=2)
    o += f'<g data-step="2"><rect x="980" y="330" width="720" height="210" rx="18" class="box"/>' + T(1340, 448, "memory", 116, "b", anchor="middle") + T(1340, 510, "a small language model", 38, "g", anchor="middle") + '</g>'
    o += box(0, 366, 400, 140, "large LLM", size=56, step=3)
    o += arrow(414, 406, 966, 406, w=4, step=3) + T(690, 386, MAMQ[1][0], 32, "", anchor="middle", step=3)
    o += arrow(966, 476, 414, 476, w=4, step=3) + T(690, 538, "Croatian", 60, "b", anchor="middle", step=3)
    o += big(0, 668, ["It studied the sentences", "and the training questions."], 72, step=4)
    return svg(o, 780, "A sentence becomes generated questions and answers, a small language model is fine-tuned on them and on the sentences, and a large model queries it")


S("mam", "Memory as a model", _mam(), steps=4)

# ---------------------------------------------------------------- 5 a fact changes
def _fact():
    o = T(0, 38, "Wikipedia, June 2024", 40, "g")
    s, _ = sentence(0, 58, FACTS, h=88, size=32, gap=12, pad=22)
    o += s
    o += T(0, 216, "July 2024: one fact changes", 40, "g", step=1)
    a, aw = fact(0, 238, "plays for Rudeš", cls="old", size=56, h=116, pad=30, step=1)
    b, bw = fact(aw + 96, 238, NEWF, cls="acc", size=56, h=116, pad=30, step=1)
    o += a + arrow(aw + 14, 296, aw + 82, 296, w=4, step=1) + b
    o += T(0, 470, TESTQ, 54, "b", step=2, until=3)
    o += T(0, 626, "The memory still says", 52, "g", step=2, until=3)
    w, _w = fact(590, 534, "Rudeš", cls="old wrong", size=110, h=156, pad=44, step=2, until=3)
    o += w
    o += big(0, 560, ["Goal: new value in,", "everything else kept."], 104, step=3)
    return svg(o, 760, "A Wikipedia sentence about Luka Dumančić changes its club between June and July 2024")


S("fact", "A fact changes", _fact(), steps=3, css='''
.sl-fact .wrong{transform-box:fill-box;transform-origin:center}
.sl-fact.ge2 .wrong{animation:wob .5s ease .6s}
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
    o += T(0, 296, "Testbed 1", 44, "b", step=4) + T(232, 296, "one fact per sentence · three ways to fix", 40, "g", step=4)
    c, cw = fact(0, 316, "The author of The French Lieutenant's Woman is John Fowles", size=30, h=64, pad=20, step=4)
    o += c + qchip(cw / 2 - 34, 388, s=68, step=4) + T(cw / 2 + 54, 434, "one training question", 40, "g", step=4)
    o += T(0, 524, "Testbed 2", 44, "b", step=5) + T(232, 524, "real sentences, several facts", 40, "g", step=5)
    c, pos = sentence(0, 544, FACTS, h=64, size=30, gap=10, pad=18, classes={4: "acc"}, step=5)
    o += c
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 34, 616, s=68, step=5)
    x5, w5 = pos[4]
    o += T(x5 + w5 / 2, 674, "no question", 68, "a b", anchor="middle", step=5)
    o += big(0, 760, ["Testbed 2 varies one thing:", "is the tested fact asked about?"], 56, step=6)
    return svg(o, 840, "The experiment in four stages: build a memory, change some facts, fix the memory, ask it again; done in two testbeds")


S("did", "What we did", _did(), steps=6, css='''
.box.upd{stroke:var(--acc);fill:var(--acc-soft)}
''')

# ---------------------------------------------------------------- 7 testbed 1 and the map
def _tb1():
    o = T(0, 44, "The author of The French Lieutenant's Woman is", 36, "", step=0, until=3)
    a, aw = fact(0, 70, "John Fowles", size=48, h=104, pad=28, step=0, until=1)
    a2, _ = fact(0, 70, "John Fowles", size=48, h=104, pad=28, cls="old", step=1, until=3)
    b, bw = fact(aw + 80, 70, "William Gibson", size=48, h=104, pad=28, cls="acc", step=1, until=3)
    o += a + a2 + arrow(aw + 14, 122, aw + 66, 122, w=4, step=1, until=3) + b
    o += T(0, 280, "5,186 facts memorized.", 64, "b", step=0, until=2) + T(0, 360, "1,358 of them change.", 64, "b", step=1, until=2)
    o += T(0, 250, "5,186 facts memorized, 1,358 change.", 40, "g", step=2, until=3)
    o += big(0, 370, ["The test chains facts:", "the citizenship of", "the author of this book?"], 64, step=2, until=3)
    c1, w1 = fact(0, 620, "William Gibson", size=40, h=84, pad=24, cls="acc", step=2, until=3)
    c2, w2 = fact(w1 + 86, 620, "United States", size=40, h=84, pad=24, step=2, until=3)
    o += c1 + arrow(w1 + 14, 662, w1 + 72, 662, w=4, step=2, until=3) + c2
    # click 3: the left gives way to how the picture is read
    o += big(0, 300, ["right = new values in", "up = the rest kept"], 76, step=3)
    p = plane1()
    o += p.axes(step=3)
    o += p.corner("br", ["new values in,", "the rest lost"], step=3)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", step=3, dx=40, dy=78, size=60, sub="2% across, 98% up")
    return svg(o, 800, "A single-fact sentence changes its value; a test question chains several facts; the old memory sits in the top left of the map")


S("tb1", "Testbed 1: one fact per sentence", _tb1(), steps=3, cite="MQuAKE-Remastered: Zhong et al., ICLR 2025")

# ---------------------------------------------------------------- 8 fix 1: merging
def _merge():
    o = box(0, 10, 360, 100, "old memory", size=44)
    o += box(0, 150, 360, 100, "second model", size=44)
    o += poly([(372, 60), (430, 60), (430, 130)], mk=None, w=4) + poly([(372, 200), (430, 200), (430, 130)], mk=None, w=4)
    o += arrow(430, 130, 486, 130, w=4)
    o += box(500, 80, 280, 100, "merged", size=44)
    for k, a in enumerate(("α = 0", "α = 0.5", "α = 0.7, 0.8")):
        o += T(640, 244, a, 48, "b" if k else "b m", anchor="middle", step=k, until=(k + 1 if k < 2 else None))
    o += T(0, 312, "second model: trained on the changes only", 36, "g")
    o += T(0, 364, "α: its share of the mix", 44, "g")
    o += big(0, 506, ["Mix the weights", "of two models."], 92, step=0, until=1)
    o += T(0, 690, "MeMo adds documents this way.", 44, "g", step=0, until=1)
    o += big(0, 506, ["Half and half:", "nothing moves."], 92, step=1, until=2)
    o += big(0, 506, ["New values in,", "the rest lost."], 92, step=2)
    o += T(0, 690, "Three other methods: no better.", 48, "g", step=3)
    p = plane1()
    o += p.axes()
    o += p.path([(2.4, 98.1), (5.3, 95.7)], cls="trail", w=8, draw=False, step=1)
    o += p.path([(5.3, 95.7), (72.5, 37.0), (73.3, 18.6)], cls="trail", w=8, draw=False, step=2)
    ox, oy = p.px(2.4), p.py(98.1)
    o += p.point(2.4, 98.1, cls="f-ink")
    o += T(ox + 44, oy + 16, "old memory", 44, "b") + T(ox + 300, oy + 16, "and α = 0.5", 44, "a b", step=1)
    o += p.point(5.3, 95.7, cls="f-acc", step=1)
    o += p.point(72.5, 37.0, "α = 0.7", cls="f-acc", step=2, dx=-40, dy=-10, anchor="end", sub="rest 37%")
    o += p.point(73.3, 18.6, "α = 0.8", cls="f-acc", step=2, dx=-40, dy=30, anchor="end", sub="rest 19%")
    for xv, yv in ((5.0, 88.5), (3.7, 96.8), (7.3, 39.2)):
        o += p.point(xv, yv, cls="gray", step=3, r=16)
    lx = p.px(7.3) - 20
    o += T(lx, p.py(39.2) + 62, "3 other", 38, "g", step=3) + T(lx, p.py(39.2) + 104, "methods", 38, "g", step=3)
    return svg(o, 800, "Merging at an increasing share of the second model moves the memory from the top left to the bottom right of the map, never to the goal")


S("merge", "Fix 1: merge in the changes", _merge(), steps=3, css='''
.trail{stroke:var(--acc-mid)}
''')

# ---------------------------------------------------------------- 9 fix 2: reading
def _read():
    o = T(0, 36, "Which company is C-130J Super Hercules produced by?", 34, "b")
    o += T(0, 134, "the note says", 42, "g")
    c, cw = fact(290, 64, "Rolls-Royce", cls="acc", size=60, h=116, pad=30)
    o += c
    o += T(0, 280, "the memory answers", 42, "g", step=3)
    w, _w = fact(420, 210, "Lockheed Martin", cls="old wrong", size=60, h=116, pad=28, step=3)
    o += w
    # the two numbers, as large as the column allows while they are the point; smaller once the example is
    o += T(0, 290, "nothing memorized", 40, "g", step=1, until=3) + N(0, 446, 93.4, 148, "b m", at=1, step=1, until=3)
    o += T(480, 290, "old facts memorized", 40, "g", step=2, until=3) + N(480, 446, 58.0, 148, "b", at=2, step=2, until=3)
    o += big(0, 580, ["Same note, same model:", "35 points lost."], 76, step=2, until=3)
    o += T(0, 430, "nothing memorized: 93.4%", 44, "g", step=3) + T(0, 490, "old facts memorized: 58.0%", 44, "b", step=3)
    o += big(0, 620, ["It answers with", "what it memorized."], 84, step=3)
    p = plane1()
    o += p.axes()
    o += p.move((2.4, 98.1), (58.0, 98.8), step=2)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", dx=30, dy=84, size=44)
    ax, ay = p.px(93.4), p.py(97.4)
    o += p.diamond(93.4, 97.4, step=1)
    o += T(p.px(100), ay + 190, "nothing", 42, "b", anchor="end", step=1) + T(p.px(100), ay + 236, "memorized", 42, "b", anchor="end", step=1)
    bx, by = p.px(58.0), p.py(98.8)
    o += p.point(58.0, 98.8, cls="f-acc", step=2)
    o += T(bx, by + 150, "+ note", 44, "a b", anchor="middle", step=2)
    return svg(o, 800, "Reading the new fact moves the old memory only partway to the right; the same model without memorization gets almost to the goal")


S("read", "Fix 2: let it read the new fact", _read(), steps=3, css='''
.sl-read .wrong{transform-box:fill-box;transform-origin:center}
.sl-read.ge3 .wrong{animation:wob .5s ease .5s}
''')

# ---------------------------------------------------------------- 10 fix 3: replay
def _replay():
    o = big(0, 74, ["Replay: one old question", "for each new one"], 64)
    o += T(0, 262, "what changed", 40, "g", step=1, until=3) + N(0, 416, 97.4, 148, "b", at=1, step=1, until=3)
    o += T(480, 262, "the rest", 40, "g", step=1, until=3) + N(480, 416, 97.4, 148, "b", at=1, step=1, until=3)
    o += big(0, 540, ["at 28.5% of the cost", "of retraining"], 60, step=2, until=3)
    o += T(0, 262, "97.4% and 97.4%, at 28.5% of the cost", 40, "g", step=3)
    o += big(0, 410, ["The catch: one fact", "per sentence."], 92, "b a", step=3)
    o += big(0, 640, ["Every training question", "asks about the tested fact."], 56, step=3)
    p = plane1()
    o += p.axes()
    o += p.corner("br", ["new values in,", "the rest lost"])
    o += p.point(78.0, 36.0, "no replay", cls="gray", dx=-36, dy=16, anchor="end", r=18, size=44)
    o += p.move((2.4, 98.1), (97.4, 97.4), step=1)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", dx=30, dy=84, size=44)
    o += p.point(97.4, 97.4, "with replay", cls="f-acc", step=1, dx=16, dy=96, anchor="end", size=52, lcls="a b")
    return svg(o, 800, "Training on the changes alone lands in the bottom right; adding replayed unchanged facts moves the memory to the goal corner")


S("replay", "Fix 3: train again, with replay", _replay(), steps=3)

# ---------------------------------------------------------------- 11 question 2
def _q2fig():
    o = ""
    for j in range(6):
        o += qchip((j % 3) * 110, (j // 3) * 110, s=96)
    o += '<g class="exam">' + qchip(0, 280, s=96, cls="acc") + T(116, 346, "the exam", 48, "a b") + '</g>'
    return f'<div class="qfig">{svg(o, 400, "Six practice questions, and one exam question about something they did not cover", w=440)}</div>'


S("q2", "Question 2", '''
<div class="q"><p class="qn">Question 2</p>
<p class="qt">You studied one textbook page<br>with six practice questions.<br>The exam asks about a detail<br>none of them covered.<br>Can you answer it?</p>
<p class="q2 rise" data-step="1">How many practice questions does <b>one detail</b> need?</p></div>''' + _q2fig(), steps=1, h1=False, css='''
.sl-q2 .q{top:170px;width:1130px}
.sl-q2 .qt{font-size:60px;text-wrap:initial;transition:font-size .5s ease,color .5s ease}
.sl-q2.ge1 .qt{font-size:38px;color:var(--mute)}
.sl-q2 .q2{margin-top:48px;font-size:78px;line-height:1.14;font-weight:600;color:var(--ink)}
.sl-q2 .q2 b{color:var(--acc-ink);white-space:nowrap}
.sl-q2 .exam{opacity:0;transition:opacity .5s ease}
.sl-q2.active .exam{opacity:1;transition-delay:.9s}
''')
