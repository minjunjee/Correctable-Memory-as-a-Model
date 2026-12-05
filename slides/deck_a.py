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
XL1, YL1 = "changed facts: % correct", "the rest: % correct"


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
<p class="qt"><span class="ln">You changed your </span><span class="ln">password last week.</span><br class="mid"><span class="ln">Which one do your </span><span class="ln">fingers type today?</span></p>
<p class="q2 rise" data-step="1">How do you change<br><b>one fact</b> a language<br>model has memorized,<br><b>and nothing else</b>?</p></div>''' + _q1fig(), steps=1, h1=False, css='''
.sl-q1 .q{top:190px;width:1120px}
.sl-q1 .qn{font-size:36px}
.sl-q1 .q1a{opacity:1}
.sl-q1 .q1b{opacity:0;transition:opacity .5s ease}
.sl-q1.ge1 .q1b{opacity:1}
.sl-q1 .qt{font-size:96px;line-height:1.1;text-wrap:initial;transition:font-size .5s ease,color .5s ease}
.sl-q1 .qt .ln{display:block}
.sl-q1 .qt br.mid{display:none}
.sl-q1.ge1 .qt .ln{display:inline}
.sl-q1.ge1 .qt br.mid{display:inline}
.sl-q1.ge1 .qt{font-size:40px;color:var(--mute)}
.sl-q1 .q2{font-size:98px;line-height:1.1;font-weight:600;letter-spacing:-.02em;color:var(--ink);margin-top:52px;text-wrap:initial;white-space:nowrap}
.sl-q1 .q2 b{color:var(--acc-ink);white-space:nowrap}
''')

# ---------------------------------------------------------------- 3 looking up and memorizing
def _card(x, y, hit=False, w=390):
    """The documents, reduced to the one sentence that matters."""
    o = f'<rect x="{x}" y="{y}" width="{w}" height="150" rx="16" class="box"/>'
    if hit:
        o += f'<rect x="{x + 12}" y="{y + 44}" width="{w - 24}" height="62" rx="10" class="note hit"/>'
    o += T(x + 28, y + 88, "… plays for Rudeš.", 36, "b" if hit else "g")
    return o


def _ways():
    o = T(0, 56, TESTQ, 60, "b tq")
    # look it up
    o += '<g class="row">' + big(0, 236, ["Look it up"], 100, step=1) + T(0, 300, "read the documents every time", 44, "", step=1)
    o += f'<g data-step="1">' + _card(640, 150, hit=True) + '</g>'
    o += arrow(1044, 225, 1172, 225, w=4, step=1)
    o += box(1186, 160, 250, 130, "model", size=58, step=1)
    o += arrow(1448, 225, 1494, 225, w=4, step=1)
    c, cw = fact(1508, 165, "Rudeš", size=54, h=120, pad=22, step=1)
    o += c + '</g>'
    # memorize it
    o += '<g class="row">' + big(0, 516, ["Memorize it"], 100, step=2) + T(0, 580, "training changes its weights", 44, "", step=2)
    o += f'<g data-step="2" data-until="3">' + _card(640, 430) + '</g>'
    o += f'<rect x="640" y="430" width="390" height="150" rx="16" class="cov"/>' + T(835, 522, "put away", 48, "covt", anchor="middle")
    o += arrow(1044, 505, 1172, 505, cls="s-acc", w=5, mk="ah-acc", step=2, until=3) + T(1104, 478, "train", 40, "a b", anchor="middle", step=2, until=3)
    o += box(1186, 440, 250, 130, "model", size=58, step=2)
    o += arrow(1448, 505, 1494, 505, w=4, step=3)
    c, cw = fact(1508, 445, "Rudeš", size=54, h=120, pad=22, step=3)
    o += c + '</g>'
    o += big(0, 716, ["No documents at answer time."], 104, step=3, until=4)
    o += big(0, 716, ['That model is a <tspan class="a">memory</tspan>.'], 124, step=4)
    o += T(0, 796, "What it knows is in its weights.", 56, "b", step=4)
    return svg(o, 830, "Two ways to answer a question from documents: search and read them every time, or train a model on them once and answer from memory")


S("ways", "Looking up and memorizing", _ways(), steps=4, css='''
.note.hit{stroke:var(--ink);stroke-width:4;fill:none}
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
    q = MAMQ[1][0]
    o = '<g class="dg">' + T(0, 34, "MeMo, 2026", 36, "g")
    o += f'<rect x="0" y="52" width="790" height="204" rx="16" class="box"/>'
    for i, ln in enumerate(("Luka Dumančić (born 27 October 1998)", "is a Croatian football player", "who plays for Rudeš.")):
        o += T(30, 112 + i * 54, ln, 40, "")
    # click 1: a large LLM writes questions and answers from the sentence
    o += arrow(804, 154, 866, 154, w=4, step=1)
    o += big(890, 96, ["training questions"], 72, step=1)
    o += T(890, 150, "written by a large LLM", 44, "g", step=1)
    o += T(890, 206, q, 44, "", step=1) + T(890, 266, "Croatian", 56, "b", step=1)
    # click 2: a small model is trained on both
    o += arrow(700, 264, 700, 384, w=4, step=2) + T(676, 340, "the sentences too", 46, "", anchor="end", step=2)
    o += arrow(1000, 286, 1000, 384, w=4, step=2) + T(1024, 348, "train on these", 46, "", step=2)
    o += f'<g data-step="2"><rect x="590" y="398" width="520" height="178" rx="18" class="box"/>' + T(850, 500, "memory", 92, "b", anchor="middle") + T(850, 552, "a small language model", 42, "", anchor="middle") + '</g>'
    # click 3: a question comes in, and no document is read
    o += qchip(404, 430, s=112, cls="acc", step=3) + arrow(530, 486, 576, 486, w=4, step=3)
    o += arrow(1124, 486, 1186, 486, w=4, step=3)
    c, cw = fact(1200, 426, "Croatian", size=64, h=120, pad=28, step=3)
    o += c + T(384, 474, "What nationality", 36, "", anchor="end", step=3) + T(384, 520, "is Luka Dumančić?", 36, "", anchor="end", step=3)
    o += '</g>' + big(0, 480, ["11,800 sentences.", "This is one."], 100, step=0, until=1)
    o += big(0, 686, ["No documents.", "It answers from memory."], 92, step=3, until=4, lh=98)
    o += big(0, 686, ["It studied the sentences", "and the training questions."], 92, step=4, lh=98)
    return svg(o, 830, "A large LLM writes questions and answers from a sentence; a small language model is fine-tuned on them and on the sentence; it then answers a question with no document")


S("mam", "Memory as a model", _mam(), steps=4, css='''
.sl-mam .dg{transition:opacity .5s ease}
.sl-mam.ge4 .dg{opacity:.4}
''')

# ---------------------------------------------------------------- 5 a fact changes
def _fact():
    o = T(0, 38, "Wikipedia, June 2024", 44, "g")
    s, _ = sentence(0, 58, FACTS, h=92, size=36, gap=12, pad=20)
    o += s
    o += big(0, 250, ["Luka Dumančić (born 27 October 1998)", "is a Croatian football player", "who plays for Rudeš."], 58, "", step=0, until=1, lh=70)
    o += big(0, 560, ["One sentence,", "five facts."], 120, step=0, until=1)
    o += T(0, 222, "July 2024: one fact changes", 44, "g", step=1)
    a, aw = fact(0, 244, "plays for Rudeš", cls="old", size=64, h=128, pad=28, step=1)
    b, bw = fact(aw + 96, 244, NEWF, cls="acc", size=64, h=128, pad=28, step=1)
    o += a + arrow(aw + 14, 308, aw + 82, 308, w=5, step=1) + b
    o += big(0, 560, ["One fact changes.", "The rest stays."], 108, step=1, until=2, lh=124)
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
    """Four stages, one per click. The last one is named the test, and its two scores are the two axes of every later
    figure, so they come in as large as the slide allows while the first three stages step back."""
    Y = [92, 240, 388, 536]
    heads = ["Build a memory", "Change some facts", "Fix the memory", "Test it"]
    px = 950

    def row(i):
        return T(0, Y[i], str(i + 1), 82, "m", step=(i or None)) + T(98, Y[i], heads[i], 82, "b", step=(i or None))

    o = '<g class="r13">' + row(0) + row(1) + row(2)
    o += f'<rect x="{px}" y="{Y[0] - 84}" width="400" height="116" rx="18" class="box"/>' + T(px + 200, Y[0] - 6, "memory", 62, "b", anchor="middle")
    a, aw = fact(px, Y[1] - 80, "Rudeš", cls="old", size=46, h=108, pad=26, step=1)
    b, bw = fact(px + aw + 84, Y[1] - 80, "NK Nafta Lendava", cls="acc", size=46, h=108, pad=26, step=1)
    o += a + arrow(px + aw + 14, Y[1] - 26, px + aw + 70, Y[1] - 26, w=4, step=1) + b
    o += f'<g data-step="2"><rect x="{px}" y="{Y[2] - 84}" width="400" height="116" rx="18" class="box upd"/>' + T(px + 200, Y[2] - 6, "memory", 62, "b", anchor="middle") + '</g>'
    o += '</g>' + row(3) + T(px, Y[3] - 4, "ask the memory again", 52, "g", step=3)
    o += T(0, 720, "New value in?", 104, "a b", step=3) + T(850, 720, "The rest kept?", 104, "a b", step=3)
    return svg(o, 760, "The experiment in four stages: build a memory, change some facts, fix the memory, test it for the new values and for the rest")


S("did", "What we did", _did(), steps=3, css='''
.box.upd{stroke:var(--acc);fill:var(--acc-soft)}
.sl-did .r13{transition:opacity .5s ease}
.sl-did.ge3 .r13{opacity:.45}
''')

# ---------------------------------------------------------------- 7 the two testbeds
def _tbs():
    """The two testbeds in the deck's own chips: a question box under a fact for each training question about it.
    Testbed 1: six for every fact (the generator is asked for six wordings). Testbed 2: with questions written from
    the sentence alone, the tested fact gets none in 29% of sentences and one in 44% (appendix of the paper).
    The fact the test asks about has a dark frame (blue stays for new values)."""
    o = T(0, 62, "Testbed 1", 64, "b") + T(352, 62, "one fact per sentence", 64, "")
    o += T(1700, 62, "three fixes compared", 44, "g", anchor="end")
    c, cw = fact(0, 90, "The author of The French Lieutenant\'s Woman is John Fowles", size=38, h=88, pad=24)
    o += c
    for j in range(6):
        o += qchip(j * 92, 190, s=80)
    o += T(580, 248, "about six training questions per fact", 48, "")
    o += big(0, 560, ["One fact per sentence,", "about six questions for it."], 100, step=0, until=1, lh=116)
    o += T(0, 372, "Testbed 2", 64, "b", step=1) + T(352, 372, "several facts per sentence", 64, "", step=1)
    c, pos = sentence(0, 400, FACTS, h=88, size=36, gap=12, pad=22, classes={4: "tested"}, step=1)
    o += c
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 40, 500, s=80, step=1)
    x5, w5 = pos[4]
    o += T(x5 + w5 / 2, 372, "the test asks this", 42, "b", anchor="middle", step=1)
    o += T(1700, 562, "mostly 0 or 1", 64, "a b", anchor="end", step=1)
    o += T(0, 760, "Several facts: the tested one, rarely asked.", 84, "b", step=1, until=2)
    o += T(0, 690, "Testbed 2 varies how the training questions are written.", 56, "", step=2)
    o += T(0, 790, "Rarely asked, rarely fixed.", 88, "a b", step=2)
    return svg(o, 830, "Testbed 1 has one fact per sentence and six training questions for each; in testbed 2 a sentence states several facts and the tested one gets one question or none")


S("tbs", "Two testbeds", _tbs(), steps=2, css='''
.qc.maybe rect{stroke:var(--acc);stroke-width:4;stroke-dasharray:9 7}
.qc.maybe text{fill:var(--acc-ink)}
''')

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
    o += big(0, 280, ["→  new values in", "↑  the rest kept"], 84, step=3, until=4, lh=104)
    o += T(0, 540, "goal: top right", 84, "a b", step=3, until=4)
    o += big(0, 300, ["Old memory:", "2% new,", "98% kept."], 104, step=4, lh=120)
    p = plane1()
    o += p.axes(step=3)
    o += p.corner("br", ["new values in,", "the rest lost"], step=3)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", step=4, dx=40, dy=78, size=60)
    return svg(o, 800, "A single-fact sentence changes its value; a test question chains several facts; the old memory sits in the top left of the map")


S("tb1", "Testbed 1: one fact per sentence", _tb1(), steps=4, cite="MQuAKE-Remastered: Zhong et al., ICLR 2025")

# ---------------------------------------------------------------- 9 fix 1: merging
def _merge():
    o = box(0, 10, 360, 100, "old memory", size=44)
    o += box(0, 150, 360, 100, "second model", size=44)
    o += poly([(372, 60), (430, 60), (430, 130)], mk=None, w=4) + poly([(372, 200), (430, 200), (430, 130)], mk=None, w=4)
    o += arrow(430, 130, 486, 130, w=4)
    o += box(500, 80, 280, 100, "merged", size=44)
    for k, a in enumerate(("α = 0", "α = 0.5", "α = 0.7, 0.8")):
        o += T(640, 244, a, 48, "b" if k else "b m", anchor="middle", step=k, until=(k + 1 if k < 2 else None))
    o += T(0, 312, "second model: the changes only", 44, "g")
    o += T(0, 364, "α: its share of the mix", 44, "g")
    o += big(0, 506, ["Mix the weights", "of two models."], 92, step=0, until=1)
    o += T(0, 690, "MeMo adds documents this way.", 44, "g", step=0, until=1)
    o += big(0, 506, ["Half and half:", "it barely moves."], 92, step=1, until=2)
    o += big(0, 506, ["New values in,", "the rest lost."], 92, step=2)
    p = plane1()
    o += p.axes()
    o += p.path([(2.4, 98.1), (5.3, 95.7)], cls="trail", w=8, draw=False, step=1)
    o += p.path([(5.3, 95.7), (72.5, 37.0), (73.3, 18.6)], cls="trail", w=8, draw=False, step=2)
    ox, oy = p.px(2.4), p.py(98.1)
    o += p.point(2.4, 98.1, cls="f-ink")
    o += f'<rect x="{ox + 50:.1f}" y="{oy - 24:.1f}" width="500" height="52" style="fill:var(--paper)"/>'   # the grid line would cut the label in two
    o += T(ox + 58, oy + 14, "old memory", 40, "b") + T(ox + 308, oy + 14, "and α = 0.5", 40, "a b", step=1)
    o += p.point(5.3, 95.7, cls="f-acc", step=1)
    o += p.point(72.5, 37.0, "α = 0.7", cls="f-acc", step=2, dx=-44, dy=34, anchor="end", sub="rest 37%", subsize=48, subcls="b num")
    o += p.point(73.3, 18.6, "α = 0.8", cls="f-acc", step=2, dx=-44, dy=38, anchor="end", sub="rest 19%", subsize=48, subcls="b num")
    return svg(o, 800, "Merging at an increasing share of the second model moves the memory from the top left to the bottom right of the map, never to the goal")


S("merge", "Fix 1: merge in the changes", _merge(), steps=2, css='''
.trail{stroke:var(--acc-mid)}
''')

# ---------------------------------------------------------------- 10 fix 2: reading
def _read():
    o = big(0, 44, ["Which company is C-130J Super Hercules", "produced by?"], 44, lh=54)
    o += T(0, 210, "a note says", 44, "")
    c, cw = fact(270, 140, "Rolls-Royce", cls="acc", size=60, h=116, pad=30)
    o += c
    o += big(0, 440, ["Give the memory a note", "with the new fact."], 76, step=0, until=1)
    o += T(0, 350, "the memory answers", 44, "", step=3)
    w, _w = fact(440, 280, "Lockheed Martin", cls="old wrong", size=54, h=116, pad=24, step=3)
    o += w
    # the two numbers, as large as the column allows while they are the point; smaller once the example is
    o += T(0, 346, "nothing memorized", 40, "g", step=1, until=3) + N(0, 500, 93.4, 148, "b m", at=1, step=1, until=3)
    o += T(480, 346, "old facts memorized", 40, "b", step=2, until=3) + N(480, 500, 58.0, 148, "b", at=2, step=2, until=3)
    o += big(0, 630, ["Same note, same model:", "35 points lost."], 80, step=2, until=3)
    o += T(0, 456, "nothing memorized: 93.4%", 40, "g", step=3) + T(0, 506, "old facts memorized: 58.0%", 40, "b", step=3)
    o += big(0, 614, ["One time in five,", "it still answers", "what it memorized."], 80, step=3, lh=88)
    p = plane1()
    o += p.axes(goal_r=16)   # the reference mark sits right next to the goal on this slide
    o += p.move((2.4, 98.1), (58.0, 98.8), step=2)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", dx=24, dy=80, size=40)
    ax, ay = p.px(93.4), p.py(97.4)
    o += p.diamond(93.4, 97.4, step=1, r=15)
    o += T(p.px(100), ay + 84, "nothing", 42, "b hl", anchor="end", step=1) + T(p.px(100), ay + 130, "memorized", 42, "b hl", anchor="end", step=1)
    bx, by = p.px(58.0), p.py(98.8)
    o += p.point(58.0, 98.8, cls="f-acc", step=2)
    o += T(bx, by + 78, "+ note", 44, "a b hl", anchor="middle", step=2)
    return svg(o, 800, "Reading the new fact moves the old memory only partway to the right; the same model without memorization gets almost to the goal")


S("read", "Fix 2: let it read the new fact", _read(), steps=3, css='''
.sl-read .wrong{transform-box:fill-box;transform-origin:center}
.sl-read.ge3 .wrong{animation:wob .5s ease .5s}
''')

# ---------------------------------------------------------------- 11 fix 3: replay
def _replay():
    o = T(0, 74, "Replay", 92, "b") + big(0, 144, ["one unchanged question", "for each changed one"], 54, "", lh=62)
    for j in range(6):
        o += qchip(j * 116, 250, s=100, cls="acc" if j % 2 == 0 else "", step=0, until=1)
    o += T(0, 410, "blue: changed", 44, "a b", step=0, until=1) + T(380, 410, "white: unchanged", 44, "b", step=0, until=1)
    o += big(0, 546, ["No replay:", "the rest is forgotten."], 64, "g", step=0, until=1)
    o += T(0, 300, "what changed", 50, "b", step=1, until=2) + N(0, 456, 97.4, 148, "b", at=1, step=1, until=2)
    o += T(480, 300, "the rest", 50, "b", step=1, until=2) + N(480, 456, 97.4, 148, "b", at=1, step=1, until=2)
    o += big(0, 560, ["at 28.5% of the cost", "of training from scratch"], 56, "b", step=1, until=2, lh=66)
    o += T(0, 300, "97.4% and 97.4%, at 28.5% of the cost", 40, "g", step=2)
    o += big(0, 440, ["The catch: one fact", "per sentence."], 92, "b a", step=2)
    o += big(0, 660, ["Every tested fact had", "about six training questions."], 56, step=2)
    p = plane1()
    o += p.axes()
    o += p.corner("br", ["new values in,", "the rest lost"])
    o += p.point(78.0, 36.0, "no replay", cls="gray", dx=-36, dy=16, anchor="end", r=18, size=44)
    o += p.move((2.4, 98.1), (97.4, 97.4), step=1)
    o += p.point(2.4, 98.1, "old memory", cls="f-ink", dx=30, dy=84, size=44)
    o += p.point(97.4, 97.4, "with replay", cls="f-acc", step=1, dx=16, dy=96, anchor="end", size=52, lcls="a b")
    return svg(o, 800, "Training on the changes alone lands in the bottom right; adding replayed unchanged facts moves the memory to the goal corner")


S("replay", "Fix 3: train again, with replay", _replay(), steps=2, css='''
.sl-replay .plane .goal,.sl-replay .plane .f-g{transition:opacity .4s ease .5s}
.sl-replay.ge1 .plane .goal,.sl-replay.ge1 .plane .f-g{opacity:0}
''')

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
<p class="q2 rise" data-step="1">How many practice<br>questions does<br><b>one detail</b> need?</p></div>''' + _q2fig(), steps=1, h1=False, css='''
.sl-q2 .q{top:180px;width:1120px}
.sl-q2 .qn{font-size:36px}
.sl-q2 .qt{font-size:74px;line-height:1.14;text-wrap:initial;transition:font-size .5s ease,color .5s ease}
.sl-q2.ge1 .qt{font-size:38px;color:var(--mute)}
.sl-q2 .q2{margin-top:48px;font-size:98px;line-height:1.1;font-weight:600;letter-spacing:-.02em;color:var(--ink);text-wrap:initial;white-space:nowrap}
.sl-q2 .q2 b{color:var(--acc-ink);white-space:nowrap}
.sl-q2 .exam{opacity:0;transition:opacity .5s ease}
.sl-q2.active .exam{opacity:1;transition-delay:.9s}
''')
