"""Slides 1 to 12: the question, looking up and memorizing, one changing fact, what we did,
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
<p class="qt">You changed your password last&nbsp;week.<br>Which one do your fingers type&nbsp;today?</p>
<p class="q2 rise" data-step="1">How do you change <b>one fact</b> a language model has memorized, <b>and nothing else</b>?</p></div>''' + _q1fig(), steps=1, h1=False, css='''
.sl-q1 .q{top:190px;width:1120px}
.sl-q1 .qn{font-size:36px}
.sl-q1 .q1a{opacity:1}
.sl-q1 .q1b{opacity:0;transition:opacity .5s ease}
.sl-q1.ge1 .q1b{opacity:1}
.sl-q1 .qt{font-size:96px;line-height:1.1;transition:font-size .5s ease,color .5s ease}
.sl-q1.ge1 .qt{font-size:40px;color:var(--mute)}
.sl-q1 .q2{font-size:98px;line-height:1.1;font-weight:600;letter-spacing:-.02em;color:var(--ink);margin-top:52px}
.sl-q1 .q2 b{color:var(--acc-ink);white-space:nowrap}
''')

# ---------------------------------------------------------------- 3 looking up and memorizing
def _card(x, y, hit=False, w=390):
    """The documents, reduced to the one sentence that matters."""
    o = f'<rect x="{x}" y="{y}" width="{w}" height="150" rx="16" class="box"/>'
    if hit:
        o += f'<rect x="{x + 12}" y="{y + 44}" width="{w - 24}" height="62" rx="10" class="note hit"/>'
    o += T(x + 28, y + 88, "… plays for Rudeš.", 36, "a md" if hit else "g")
    return o


def _ways():
    o = T(0, 56, TESTQ, 60, "b tq")
    # look it up
    o += '<g class="row">' + big(0, 236, ["Look it up"], 100, step=1) + T(0, 300, "read the documents every time", 42, "g", step=1)
    o += f'<g data-step="1">' + _card(640, 150, hit=True) + '</g>'
    o += arrow(1044, 225, 1172, 225, w=4, step=1)
    o += box(1186, 160, 250, 130, "model", size=58, step=1)
    o += arrow(1448, 225, 1494, 225, w=4, step=1)
    c, cw = fact(1508, 165, "Rudeš", size=54, h=120, pad=22, step=1)
    o += c + '</g>'
    # memorize it
    o += '<g class="row">' + big(0, 516, ["Memorize it"], 100, step=2) + T(0, 580, "training changes its weights", 42, "g", step=2)
    o += f'<g data-step="2" data-until="3">' + _card(640, 430) + '</g>'
    o += f'<rect x="640" y="430" width="390" height="150" rx="16" class="cov"/>' + T(835, 522, "put away", 48, "covt", anchor="middle")
    o += arrow(1044, 505, 1172, 505, cls="s-acc", w=5, mk="ah-acc", step=2, until=3) + T(1104, 478, "train", 40, "a b", anchor="middle", step=2, until=3)
    o += box(1186, 440, 250, 130, "model", size=58, step=2)
    o += arrow(1448, 505, 1494, 505, w=4, step=3)
    c, cw = fact(1508, 445, "Rudeš", size=54, h=120, pad=22, step=3)
    o += c + '</g>'
    o += big(0, 730, ["No documents at answer time."], 104, step=3, until=4)
    o += big(0, 730, ['That model is a <tspan class="a">memory</tspan>.'], 124, step=4)
    o += T(0, 812, "What it knows is in its weights.", 56, "b", step=4)
    return svg(o, 830, "Two ways to answer a question from documents: search and read them every time, or train a model on them once and answer from memory")


S("ways", "Looking up and memorizing", _ways(), steps=4, css='''
.note.hit{stroke:var(--acc);stroke-width:2.5;fill:var(--acc-soft)}
.sl-ways.ge3 .cov{transform:scaleY(1)}
.sl-ways.ge3 .covt{opacity:1}
.sl-ways .row{transition:opacity .5s ease}
.sl-ways.ge4 .row{opacity:.35}
.sl-ways .tq{font-size:76px;transition:font-size .5s ease}
.sl-ways.ge1 .tq{font-size:60px}
''')

# ---------------------------------------------------------------- 4 memory as a model
MAMQ = [("On what date was Luka Dumančić born?", "27 October 1998"), ("What nationality is Luka Dumančić?", "Croatian"),
        ("What profession does Luka Dumančić have?", "football player")]


def _mam():
    o = '<g class="dg">' + T(0, 34, "MeMo, 2026", 36, "g")
    o += f'<rect x="0" y="52" width="790" height="204" rx="16" class="box"/>'
    for i, ln in enumerate(("Luka Dumančić (born 27 October 1998)", "is a Croatian football player", "who plays for Rudeš.")):
        o += T(30, 112 + i * 54, ln, 40, "")
    o += arrow(804, 154, 866, 154, w=4, step=1)
    o += big(890, 96, ["training questions"], 72, step=1)
    o += T(890, 168, MAMQ[1][0], 46, "", step=1) + T(890, 240, "Croatian", 60, "b", step=1)
    o += poly([(1340, 266), (1340, 336)], w=4, step=2) + T(1364, 316, "fine-tune", 44, "g", step=2)
    o += poly([(395, 270), (395, 304), (1160, 304), (1160, 336)], w=4, step=2) + T(777, 294, "and the sentences themselves", 38, "g", anchor="middle", step=2)
    o += f'<g data-step="2"><rect x="980" y="350" width="720" height="214" rx="18" class="box"/>' + T(1340, 458, "memory", 92, "b", anchor="middle") + T(1340, 532, "a small language model", 40, "g", anchor="middle") + '</g>'
    o += box(0, 386, 400, 140, "large LLM", size=58, step=3)
    o += arrow(414, 424, 966, 424, w=4, step=3) + T(690, 404, MAMQ[1][0], 32, "", anchor="middle", step=3)
    o += arrow(966, 494, 414, 494, w=4, step=3) + T(690, 560, "Croatian", 64, "b", anchor="middle", step=3)
    o += '</g>' + big(0, 480, ["Thousands of sentences.", "This is one."], 100, step=0, until=1)
    o += big(0, 700, ["The large LLM asks.", "The memory answers."], 92, step=3, until=4, lh=104)
    o += big(0, 700, ["It studied the sentences", "and the training questions."], 92, step=4, lh=104)
    return svg(o, 830, "A sentence becomes generated questions and answers, a small language model is fine-tuned on them and on the sentences, and a large model queries it")


S("mam", "Memory as a model", _mam(), steps=4, css='''
.sl-mam .dg{transition:opacity .5s ease}
.sl-mam.ge4 .dg{opacity:.4}
''')

# ---------------------------------------------------------------- 5 a fact changes
def _fact():
    o = T(0, 38, "Wikipedia, June 2024", 40, "g")
    s, _ = sentence(0, 58, FACTS, h=92, size=36, gap=12, pad=20)
    o += s
    o += big(0, 330, ["Luka Dumančić (born 27 October 1998)", "is a Croatian football player", "who plays for Rudeš."], 80, "", step=0, until=1)
    o += T(0, 640, "One sentence, five facts.", 64, "b", step=0, until=1)
    o += T(0, 222, "July 2024: one fact changes", 44, "g", step=1)
    a, aw = fact(0, 244, "plays for Rudeš", cls="old", size=64, h=128, pad=28, step=1)
    b, bw = fact(aw + 96, 244, NEWF, cls="acc", size=64, h=128, pad=28, step=1)
    o += a + arrow(aw + 14, 308, aw + 82, 308, w=5, step=1) + b
    o += T(0, 492, TESTQ, 56, "b", step=2, until=3)
    o += T(0, 654, "The memory still says", 54, "g", step=2, until=3)
    w, _w = fact(610, 560, "Rudeš", cls="old wrong", size=116, h=160, pad=44, step=2, until=3)
    o += w
    o += big(0, 590, ["Goal: new value in,", "everything else kept."], 108, step=3)
    return svg(o, 760, "A Wikipedia sentence about Luka Dumančić changes its club between June and July 2024")


S("fact", "A fact changes", _fact(), steps=3, css='''
.sl-fact .wrong{transform-box:fill-box;transform-origin:center}
.sl-fact.ge2 .wrong{animation:wob .5s ease .6s}
''')

# ---------------------------------------------------------------- 6 what we did
def _did():
    """Four stages, one per click, each a line the back row can read. The last one names the two scores that every later
    figure plots."""
    Y = [112, 300, 488, 676]
    heads = ["Build a memory", "Change some facts", "Fix the memory", "Ask it again"]
    o = ""
    for i, (y, h) in enumerate(zip(Y, heads)):
        o += T(0, y, str(i + 1), 88, "m", step=(i or None)) + T(104, y, h, 88, "b", step=(i or None))
    px = 950
    o += f'<rect x="{px}" y="{Y[0] - 96}" width="440" height="136" rx="18" class="box"/>' + T(px + 220, Y[0] - 6, "memory", 68, "b", anchor="middle")
    a, aw = fact(px, Y[1] - 88, "Rudeš", cls="old", size=48, h=120, pad=28, step=1)
    b, bw = fact(px + aw + 84, Y[1] - 88, "NK Nafta Lendava", cls="acc", size=48, h=120, pad=26, step=1)
    o += a + arrow(px + aw + 14, Y[1] - 28, px + aw + 70, Y[1] - 28, w=4, step=1) + b
    o += f'<g data-step="2"><rect x="{px}" y="{Y[2] - 96}" width="440" height="136" rx="18" class="box upd"/>' + T(px + 220, Y[2] - 6, "memory", 68, "b", anchor="middle") + '</g>'
    o += T(px, Y[3] - 46, "New value?", 84, "a b", step=3) + T(px, Y[3] + 52, "The rest right?", 84, "a b", step=3)
    return svg(o, 760, "The experiment in four stages: build a memory, change some facts, fix the memory, ask it again for the new values and for the rest")


S("did", "What we did", _did(), steps=3, css='''
.box.upd{stroke:var(--acc);fill:var(--acc-soft)}
''')

# ---------------------------------------------------------------- 7 the two testbeds
def _tbs():
    """The two testbeds in the deck's own chips: a question box under every fact that has a training question."""
    o = T(0, 66, "Testbed 1", 72, "b") + T(372, 66, "one fact per sentence", 72, "")
    o += T(1700, 66, "three ways to fix", 44, "g", anchor="end")
    c, cw = fact(0, 96, "The author of The French Lieutenant's Woman is John Fowles", size=38, h=88, pad=24)
    o += c + qchip(cw / 2 - 40, 198, s=80) + T(cw / 2 + 60, 254, "every fact has a training question", 44, "g")
    o += T(0, 376, "Testbed 2", 72, "b", step=1) + T(372, 376, "several facts per sentence", 72, "", step=1)
    o += T(1700, 376, "real sentences", 44, "g", anchor="end", step=1)
    c, pos = sentence(0, 404, FACTS, h=88, size=36, gap=12, pad=22, classes={4: "acc"}, step=1)
    o += c
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 40, 504, s=80, step=1)
    x5, w5 = pos[4]
    o += T(1700, 578, "no question", 88, "a b", anchor="end", step=1)
    o += big(0, 706, ["Testbed 2 varies one thing:", "is the tested fact asked about?"], 88, step=2, lh=98)
    return svg(o, 830, "Testbed 1 has one fact per sentence and a training question for each; in testbed 2 a sentence states several facts and the tested one may have no training question")


S("tbs", "Two testbeds", _tbs(), steps=2)

# ---------------------------------------------------------------- 8 testbed 1 and the map
def _tb1():
    o = T(0, 56, "The author of The French Lieutenant's Woman is", 54, "", step=0, until=3)
    a, aw = fact(0, 88, "John Fowles", size=68, h=136, pad=36, step=0, until=1)
    a2, _ = fact(0, 88, "John Fowles", size=68, h=136, pad=36, cls="old", step=1, until=3)
    b, bw = fact(aw + 100, 88, "William Gibson", size=68, h=136, pad=36, cls="acc", step=1, until=3)
    o += a + a2 + arrow(aw + 16, 156, aw + 84, 156, w=5, step=1, until=3) + b
    o += T(0, 400, "5,186 facts memorized.", 100, "b", step=0, until=2) + T(0, 524, "1,358 of them change.", 100, "b", step=1, until=2)
    o += T(0, 306, "5,186 facts memorized, 1,358 change.", 44, "g", step=2, until=3)
    o += big(0, 424, ["The test chains facts:", "the citizenship of the author?"], 92, step=2, until=3)
    c1, w1 = fact(0, 600, "William Gibson", size=56, h=116, pad=30, cls="acc", step=2, until=3)
    c2, w2 = fact(w1 + 100, 600, "United States", size=56, h=116, pad=30, step=2, until=3)
    o += c1 + arrow(w1 + 16, 658, w1 + 84, 658, w=5, step=2, until=3) + c2
    # click 3: the left gives way to how the picture is read
    o += big(0, 280, ["right = new values in", "up = the rest kept"], 78, step=3)
    o += T(0, 520, "goal = top right", 78, "a b", step=3)
    p = plane1()
    o += p.axes(step=3)
    o += p.corner("br", ["new values in,", "the rest lost"], step=3)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", step=3, dx=40, dy=78, size=60, sub="2% across, 98% up")
    return svg(o, 800, "A single-fact sentence changes its value; a test question chains several facts; the old memory sits in the top left of the map")


S("tb1", "Testbed 1: one fact per sentence", _tb1(), steps=3, cite="MQuAKE-Remastered: Zhong et al., ICLR 2025")

# ---------------------------------------------------------------- 9 fix 1: merging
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
    o += big(0, 506, ["New values in,", "the rest lost."], 92, step=2, until=3)
    o += big(0, 506, ["Three other methods:", "no better."], 92, step=3)
    o += T(0, 690, "α = 0.7: new values in, the rest lost", 44, "g", step=3)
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

# ---------------------------------------------------------------- 10 fix 2: reading
def _read():
    o = big(0, 44, ["Which company is C-130J Super Hercules", "produced by?"], 44, lh=54)
    o += T(0, 210, "the note says", 44, "g")
    c, cw = fact(300, 140, "Rolls-Royce", cls="acc", size=60, h=116, pad=30)
    o += c
    o += big(0, 440, ["Give the memory a note", "with the new fact."], 76, step=0, until=1)
    o += T(0, 350, "the memory answers", 44, "g", step=3)
    w, _w = fact(440, 280, "Lockheed Martin", cls="old wrong", size=54, h=116, pad=24, step=3)
    o += w
    # the two numbers, as large as the column allows while they are the point; smaller once the example is
    o += T(0, 346, "nothing memorized", 40, "g", step=1, until=3) + N(0, 500, 93.4, 148, "b m", at=1, step=1, until=3)
    o += T(480, 346, "old facts memorized", 40, "g", step=2, until=3) + N(480, 500, 58.0, 148, "b", at=2, step=2, until=3)
    o += big(0, 630, ["Same note, same model:", "35 points lost."], 80, step=2, until=3)
    o += T(0, 478, "nothing memorized: 93.4%", 44, "g", step=3) + T(0, 536, "old facts memorized: 58.0%", 44, "b", step=3)
    o += big(0, 668, ["It answers with", "what it memorized."], 92, step=3)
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

# ---------------------------------------------------------------- 11 fix 3: replay
def _replay():
    o = big(0, 74, ["Replay: one old question", "for each new one"], 68)
    for j in range(6):
        o += qchip(j * 116, 250, s=100, cls="acc" if j % 2 == 0 else "", step=0, until=1)
    o += T(50, 404, "new", 44, "a b", anchor="middle", step=0, until=1) + T(166, 404, "old", 44, "b", anchor="middle", step=0, until=1)
    o += big(0, 540, ["No replay:", "the rest is forgotten."], 64, "g", step=0, until=1)
    o += T(0, 262, "what changed", 40, "g", step=1, until=2) + N(0, 416, 97.4, 148, "b", at=1, step=1, until=2)
    o += T(480, 262, "the rest", 40, "g", step=1, until=2) + N(480, 416, 97.4, 148, "b", at=1, step=1, until=2)
    o += T(0, 262, "97.4% and 97.4%", 44, "g", step=2, until=3)
    o += N(0, 470, 28.5, 190, "b", at=2, step=2, until=3)
    o += big(0, 580, ["of the cost of", "retraining from scratch"], 64, step=2, until=3)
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

# ---------------------------------------------------------------- 12 question 2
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
.sl-q2 .q{top:180px;width:1120px}
.sl-q2 .qn{font-size:36px}
.sl-q2 .qt{font-size:74px;line-height:1.14;text-wrap:initial;transition:font-size .5s ease,color .5s ease}
.sl-q2.ge1 .qt{font-size:38px;color:var(--mute)}
.sl-q2 .q2{margin-top:48px;font-size:98px;line-height:1.1;font-weight:600;letter-spacing:-.02em;color:var(--ink)}
.sl-q2 .q2 b{color:var(--acc-ink);white-space:nowrap}
.sl-q2 .exam{opacity:0;transition:opacity .5s ease}
.sl-q2.active .exam{opacity:1;transition-delay:.9s}
''')
