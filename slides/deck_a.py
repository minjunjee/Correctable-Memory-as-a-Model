"""Slides 1 to 8: the question, one changing fact, and three obvious fixes on single-fact sentences."""
from parts import *

PRESENTER = "Minjun Jee"
CP = "A Memory Model Knows Only What It Was Asked, 2026"
FACTS = ["Luka Dumančić", "born 27 October 1998", "Croatian", "football player", "plays for Rudeš"]
NEWF = "plays for NK Nafta Lendava"
TESTQ = "Which team does Luka Dumančić play for?"

# ---------------------------------------------------------------- 1 title
def _mini():
    ws, x, o = [150, 230, 110, 170, 190], 0, []
    for i, w in enumerate(ws):
        c = "acc" if i == 4 else ""
        o.append(f'<g class="fc {c}"><rect x="{x}" y="0" width="{w}" height="50" rx="10"/></g>')
        if i < 4:
            o.append(qchip(x + w / 2 - 17, 68, s=34, extra=f' style="transition-delay:{0.5 + 0.35 * i:.2f}s"'))
        x += w + 12
    return "".join(o)


S("title", "Title", f'''
<div class="ts">
 <p class="ts-t">A Memory Model Knows<br>Only What It Was Asked</p>
 <p class="ts-s">Limits of updating question-trained language model memories</p>
 <svg class="ts-m" width="910" height="110" viewBox="-4 -4 910 110" aria-hidden="true">{_mini()}</svg>
 <p class="ts-b">Presented by {PRESENTER}</p>
</div>''', h1=False, css='''
.ts{position:absolute;left:110px;top:190px;width:1700px}
.ts-t{font-size:112px;line-height:1.05;font-weight:600;letter-spacing:-.028em;margin:0}
.ts-s{font-size:42px;color:var(--ink2);margin:40px 0 0}
.ts-m{display:block;margin:96px 0 0}
.ts-b{font-size:28px;color:var(--ink2);margin:96px 0 0}
.sl-title .qc{opacity:0;transform:translateY(-14px);transition:opacity .5s ease,transform .5s cubic-bezier(.2,.7,.2,1)}
.sl-title.active .qc{opacity:1;transform:none}
.sl-title .fc.acc rect{transition:fill .6s ease 2.1s,stroke .6s ease 2.1s;fill:var(--paper);stroke:var(--ink2)}
.sl-title.active .fc.acc rect{fill:var(--acc-soft);stroke:var(--acc)}
''')

# ---------------------------------------------------------------- 2 memory as a model
def _mam():
    o = ""
    for y, w in ((70, 330), (124, 270), (178, 310)):
        o += f'<rect x="0" y="{y}" width="{w}" height="36" rx="10" class="doc"/>'
    o += T(0, 268, "documents", 30, "g")
    o += arrow(356, 142, 470, 142, step=1) + T(413, 120, "generate", 26, "g", anchor="middle", step=1)
    rows = [(TESTQ, "Rudeš"), ("When was Luka Dumančić born?", "27 October 1998"), ("What nationality is Luka Dumančić?", "Croatian")]
    for (q, a), y in zip(rows, (98, 152, 206)):
        o += T(494, y, q, 30, "g", step=1) + T(1128, y, a, 30, "b", step=1)
    o += T(494, 268, "generated questions and answers", 30, "g", step=1)
    o += poly([(1250, 300), (1250, 372)], step=2) + T(1268, 346, "fine-tune", 26, "g", step=2)
    o += box(1000, 384, 700, 190, "memory", "a small language model (0.8B here)", size=44, step=2)
    o += box(0, 404, 400, 150, "querying LLM", "a large model", size=38, step=3)
    o += arrow(414, 446, 986, 446, step=3) + T(700, 428, TESTQ, 28, "", anchor="middle", step=3)
    o += arrow(986, 512, 414, 512, step=3) + T(700, 552, "Rudeš", 34, "b", anchor="middle", step=3)
    o += T(0, 676, "The knowledge lives in the weights.", 46, "b", step=4)
    o += T(0, 736, "No document is read at question time.", 46, "b", step=4)
    return svg(o, 750, "Documents become generated questions and answers, a small language model is fine-tuned on them, and a large model queries it")


S("mam", "Memory as a model", _mam(), steps=4, cite="MeMo: Quek et al., Memory as a Model, 2026")

# ---------------------------------------------------------------- 3 question 1
def _q1fig():
    o = '<rect x="0" y="0" width="470" height="470" rx="26" class="box"/>'
    k = 0
    for r in range(4):
        for c in range(4):
            cls = "tl hit" if k == 6 else "tl"
            o += f'<rect x="{37 + c * 102}" y="{37 + r * 102}" width="90" height="90" rx="12" class="{cls}"/>'
            k += 1
    o += T(235, 520, "what the network memorized", 26, "g", anchor="middle")
    return f'<div class="qfig">{svg(o, 540, "A grid of memorized facts; one of them has to change", w=470)}</div>'


S("q1", "Question 1", '''
<div class="q"><p class="qn">Question 1</p>
<p class="qt">You know a friend's phone number by heart. They change it. Which one do you dial a month later?</p>
<p class="q2 rise" data-step="1">How do you change one fact inside a network's weights, and nothing else?</p></div>''' + _q1fig(), steps=1, h1=False, css='''
.tl{fill:var(--cell);transition:fill .5s ease}
.sl-q1.ge1 .hit{fill:var(--acc)}
.sl-q1.ge1 .tl:not(.hit){fill:var(--soft)}
''')

# ---------------------------------------------------------------- 4 a fact changes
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
    o += T(990, 540, "Give the new value.", 38, "b", step=3)
    o += T(990, 598, "Keep everything that did not change.", 38, "b", step=3)
    return svg(o, 660, "A Wikipedia sentence about Luka Dumančić changes its club between June and July 2024")


S("fact", "A fact changes", _fact(), steps=3, cite=CP,
  fn="HoH (Ouyang et al., ACL 2025) collects such changes from monthly Wikipedia snapshots. The paper uses July to December 2024.", css='''
.sl-fact .wrong{transform-box:fill-box;transform-origin:center}
.sl-fact.ge2 .wrong{animation:wob .5s ease .6s}
''')

# ---------------------------------------------------------------- shared: the two 100-square blocks
BW, BH = 794, 194
BC, BR, BCELL, BGAP = 20, 5, 34, 6


def _blocks(y, edited, unedited, captions, n_until=None):
    """Two 100-square blocks (edited cases, unedited cases) that are repainted at every click."""
    o = T(0, y - 30, "edited cases", 30, "g") + T(906, y - 30, "unedited cases", 30, "g")
    a, _, _ = squares(0, y, BC, BR, BCELL, BGAP, pct_marks(edited), cls="be")
    b, _, _ = squares(906, y, BC, BR, BCELL, BGAP, pct_marks(unedited), cls="bu")
    o += a + b
    n = len(edited)
    for k in range(n):
        until = k + 1 if k < n - 1 else None
        if k > 0 and edited[k] == edited[k - 1] and unedited[k] == unedited[k - 1]:
            continue
        hold = until
        j = k + 1
        while j < n and edited[j] == edited[k] and unedited[j] == unedited[k]:
            j += 1
        hold = j if j < n else None
        o += N(BW, y - 26, edited[k], 84, "b a", anchor="end", at=k, step=k, until=hold)
        o += N(906 + BW, y - 26, unedited[k], 84, "b", anchor="end", at=k, step=k, until=hold)
    for k, (c, cls) in enumerate(captions):
        if c is None:
            continue
        j = k + 1
        while j < len(captions) and captions[j][0] is None:
            j += 1
        o += T(0, y + BH + 76, c, 36, cls, step=k, until=(j if j < len(captions) else None))
    return o


def _blocks_css(slide, n):
    return (state_css(slide, ".be", n, "fill:var(--acc)") + state_css(slide, ".bu", n, "fill:var(--ink)"))


# ---------------------------------------------------------------- 5 fix 1: merging
def _merge():
    o = box(0, 0, 430, 140, "outdated memory", "memorized all 5,186 facts", size=38)
    o += T(459, 86, "+", 48, "g", anchor="middle")
    o += box(488, 0, 450, 140, "change model", "trained on the 1,358 changes", size=38)
    o += arrow(952, 70, 1024, 70)
    o += box(1036, 0, 480, 140, "merged memory", "(1 − α) · outdated + α · change", size=38)
    for k, a in enumerate(("α = 0", "α = 0.5", "α = 0.7", "α = 0.8")):
        o += T(1700, 88, a, 50, "b" if k else "b m", anchor="end", step=k, until=(k + 1 if k < 3 else None))
    ed, un = [2.4, 5.3, 72.5, 73.3, 73.3], [98.1, 95.7, 37.0, 18.6, 18.6]
    caps = [("Before merging: the old values, everywhere.", "g"),
            ("Equal weights: still the old value on 87% of changed sub-questions.", "b"),
            ("More weight on the changes: new values come in, unchanged facts fall out.", "b"),
            (None, ""), (None, "")]
    o += _blocks(290, ed, un, caps)
    o += T(0, 290 + BH + 136, "Task arithmetic, TIES and DARE at their default settings: at most 8.9% of edited cases, over three seeds.", 28, "g", step=4)
    return svg(o, 690, "Merging the outdated memory with a model trained on the changes, at increasing weight on the changes")


S("merge", "Fix 1: merge in the changes", _merge(), steps=4, cite=CP,
  fn="Table 1. MQuAKE-Remastered, 1,000-edit split: 1,000 edited and 2,010 unedited multi-hop cases. A questioner LLM asks the memory one hop at a time.",
  css=_blocks_css("merge", 5))

# ---------------------------------------------------------------- 6 fix 2: reading
def _read():
    o = T(0, 30, "Which company is C-130J Super Hercules produced by?", 32, "b")
    for i in range(5):
        c = "note hit" if i == 1 else "note"
        o += f'<rect x="0" y="{56 + i * 42}" width="900" height="34" rx="8" class="{c}"/>'
    o += T(18, 56 + 42 + 25, "The company that produced C-130J Super Hercules is Rolls-Royce.", 24, "a md")
    o += arrow(912, 157, 988, 157)
    o += box(1000, 92, 260, 130, "memory", "reads five notes", size=36)
    o += arrow(1272, 157, 1340, 157)
    o += T(1354, 169, "answer", 34, "g", step=0, until=3)
    w, _w = fact(1354, 115, "Lockheed Martin", cls="old wrong", step=3)
    o += w
    y = 370
    o += f'<g data-step="1">' + T(0, y - 30, "a model that never memorized, reading", 30, "g")
    a, _, _ = squares(0, y, BC, BR, BCELL, BGAP, [("on", 0, 93)], cls="br")
    o += a + N(BW, y - 26, 93.4, 84, "b a", anchor="end", at=1) + '</g>'
    o += f'<g data-step="2">' + T(906, y - 30, "the outdated memory, reading", 30, "g")
    b, _, _ = squares(906, y, BC, BR, BCELL, BGAP, [("on", 0, 58)], cls="br")
    o += b + N(906 + BW, y - 26, 58.0, 84, "b a", anchor="end", at=2) + '</g>'
    o += T(0, y + BH + 76, "On 1 in 5 changed sub-questions it still answers with the value it memorized.", 36, "b", step=3)
    return svg(o, 690, "The outdated memory reads retrieved notes that state the new fact")


S("read", "Fix 2: let it read the new fact", _read(), steps=3, cite=CP,
  fn="Table 1 and Sec. 3.2, edited cases. Both are the 0.8B model reading the same five notes; the outdated memory gives its old value on 19.8% of changed sub-questions. MQuAKE's edits are counterfactual: in this benchmark the producer was changed to Rolls-Royce.", css='''
.note.hit{stroke:var(--acc);stroke-width:2.5;fill:var(--acc-soft)}
.br .on{fill:var(--acc)}
.sl-read .wrong{transform-box:fill-box;transform-origin:center}
.sl-read.ge3 .wrong{animation:wob .5s ease .5s}
''')

# ---------------------------------------------------------------- 7 fix 3: replay
def _replay():
    o = ""
    for i in range(18):
        o += qchip(i * 58, 0, s=46, cls="acc" if i % 3 == 0 else "")
    o += T(0, 92, "Continue training: one question about a changed fact, two replayed questions about unchanged facts.", 28, "g")
    ed, un = [2.4, 97.4, 97.4, 97.4], [98.1, 97.4, 97.4, 97.4]
    caps = [("Before: the outdated memory.", "g"), ("New values in, unchanged facts kept.", "b"), (None, ""), (None, "")]
    o += _blocks(250, ed, un, caps)
    o += N(906, 250 + BH + 86, 28.5, 64, "b", at=2, step=2)
    o += T(1116, 250 + BH + 84, "of the compute of retraining from scratch", 30, "g", step=2)
    o += T(0, 644, "The catch: here every sentence states one fact,", 36, "b", step=3)
    o += T(0, 694, "so every training question asks for the value the test asks for.", 36, "b", step=3)
    return svg(o, 710, "Training on the changes together with replayed unchanged facts restores both edited and unedited cases")


S("replay", "Fix 3: train again, with replay", _replay(), steps=3, cite=CP,
  fn="Table 1. Training with replay: 97.4% / 97.4% (96.7 to 97.4 and 97.4 to 97.9 over three seeds) at 28.5% of from-scratch FLOPs.",
  css=_blocks_css("replay", 4))

# ---------------------------------------------------------------- 8 question 2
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
<p class="qt">You studied a page from six practice questions. The exam asks about a detail none of them covered. Can you answer?</p>
<p class="q2 rise" data-step="1">How many practice questions does one detail need?</p></div>''' + _q2fig(), steps=1, h1=False, css='''
.sheet{fill:var(--paper);stroke:var(--ink2);stroke-width:2.5}
.pbar{fill:var(--cell);transition:fill .5s ease}
.sl-q2.ge1 .pbar.last{fill:var(--acc)}
''')
