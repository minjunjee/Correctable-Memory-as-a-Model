"""Slides 9 to 19: several facts per sentence, the reader and the memory, the controlled experiment, and what follows."""
from parts import *
from deck_a import CP, FACTS, NEWF, TESTQ, _mini

UNQ = ["What is the full name of the Croatian football player mentioned in the text?",
       "On what date was Luka Dumančić born?",
       "What nationality is Luka Dumančić?",
       "What profession does Luka Dumančić have?"]
TGQ = ["For which club does the Croatian footballer Luka Dumančić currently play?",
       "What is the current club affiliation of Luka Dumančić?"]

# ---------------------------------------------------------------- 9 several facts per sentence
def _multi():
    s, pos = sentence(0, 40, FACTS)
    o = s
    for i in range(4):
        x, w = pos[i]
        o += qchip(x + w / 2 - 23, 144, label=str(i + 1), step=1)
    o += T(0, 258, "What the question generator wrote for this sentence:", 26, "g", step=1, until=3)
    o += T(0, 258, "Untargeted questions: written from the sentence alone.", 26, "b", step=3)
    for i, q in enumerate(UNQ):
        o += T(0, 302 + i * 38, str(i + 1), 24, "m mono", step=1) + T(34, 302 + i * 38, q, 24, "g", step=1)
    x5, w5 = pos[4]
    o += f'<rect x="{x5 - 9}" y="31" width="{w5 + 18}" height="102" rx="20" class="ring-ok ping" data-step="2"/>'
    o += T(x5 + w5 / 2, 178, "no question", 26, "a b", anchor="middle", step=2, until=3)
    o += T(0, 492, "The test asks:", 26, "g", step=2) + T(190, 492, TESTQ, 34, "b", step=2)
    for j in range(5):
        o += qchip(x5 + w5 / 2 - 131 + j * 54, 144, cls="acc", step=3)
    o += T(0, 566, "Targeted questions: written from the answer the test will ask for. An oracle.", 26, "b a", step=3)
    for i, q in enumerate(TGQ):
        o += T(34, 610 + i * 38, q, 24, "a", step=3)
    o += T(34, 610 + 2 * 38, "and three more, all about the club", 24, "m", step=3)
    return svg(o, 700, "The sentence about Luka Dumančić states five facts; the generated questions ask about four of them and the test asks about the fifth")


S("multi", "Real sentences state several facts", _multi(), steps=3, cite=CP,
  fn="The actual questions Qwen3.5-9B generated for this sentence, after the paper's filters.", css='''
.sl-multi .ping.on{animation:ping .7s ease}
''')

# ---------------------------------------------------------------- 10 reader, store and memory
def _sys():
    o = f'<rect x="0" y="20" width="600" height="270" rx="16" class="box"/>' + T(28, 70, "outdated store", 34, "b")
    o += f'<rect x="24" y="96" width="552" height="50" rx="8" class="note"/>' + T(40, 130, "June   … who plays for Rudeš.", 24, "g")
    o += f'<rect x="24" y="158" width="552" height="50" rx="8" class="note new"/>' + T(40, 192, "July   … who plays for NK Nafta Lendava.", 24, "a")
    o += f'<rect x="24" y="224" width="420" height="16" rx="6" class="doc"/><rect x="24" y="250" width="500" height="16" rx="6" class="doc"/>'
    o += T(0, 330, "New sentences are added. Old ones are never deleted.", 26, "g")
    o += arrow(612, 155, 728, 155) + T(670, 135, "5 notes", 24, "g", anchor="middle")
    o += box(740, 90, 320, 130, "reader", "a 9B LLM", size=36)
    o += arrow(1072, 155, 1160, 155)
    o += N(1176, 140, 47.1, 76, "b", at=1, step=1) + T(1430, 140, "new value", 30, "g", step=1)
    o += N(1176, 232, 31.1, 76, "b m", at=1, step=1) + T(1430, 232, "old value", 30, "g", step=1)
    o += box(740, 400, 320, 130, "memory", "0.8B, updated every month", size=36, step=2)
    o += arrow(1072, 465, 1160, 465, step=2) + T(1176, 476, "its own answer, without notes", 30, "g", step=2)
    o += T(0, 632, "Evidence check: if the five notes contain the memory's answer, use it.", 38, "b", step=3)
    o += T(0, 686, "Otherwise use the reader's.", 38, "b", step=3)
    return svg(o, 710, "A reader LLM answers from a store that keeps old and new sentences; a monthly updated memory answers on its own; an evidence check combines them")


S("sys", "Testbed 2: a reader, a store, a memory", _sys(), steps=3, cite=CP,
  fn="HoH-QA: 11,800 sentences valid in June 2024, then 300 changes a month for six months (150 in the test). Reader: Qwen3.5-9B with five BM25 notes. Table 3.", css='''
.note.new{stroke:var(--acc);fill:var(--acc-soft)}
''')

# ---------------------------------------------------------------- 11 main result
def _row(k, name, sec, cells, step=None, cls=""):
    a = f' data-step="{step}"' if step is not None else ""
    tds = "".join(f'<td class="{c}">{v}</td>' for v, c in cells)
    return f'<tr class="r{k} {cls}"{a}><td>{name}<span class="sec">{sec}</span></td>{tds}</tr>'


S("res", "Does the memory help the reader?", '''
<table class="bt"><thead><tr><th>System</th><th class="hl">New value</th><th>Retention</th></tr></thead><tbody>''' +
  _row(1, "Reader alone", "9B LLM reading the outdated store", [("47.1", "hl"), ("77.4", "")]) +
  _row(2, "+ memory, targeted questions", "written from the test answer: an oracle", [("<b>72.7</b>", "hl"), ("79.1", "")], 1) +
  _row(3, "+ memory, untargeted questions", "written from the sentence alone", [("<b>44.7</b>", "hl"), ("69.2", "")], 2) +
  _row(4, "+ the two best oracle-free remedies", "twelve questions with a confidence threshold / twice the update budget", [("52.7 / 57.7", "hl"), ("76.9 / 75.2", "")], 3) +
  _row(5, "Date filtering, no memory", "drop older near-duplicate sentences from the store", [("<b>76.6</b>", "hl"), ("76.7", "")], 4, cls="last") +
  '''</tbody></table>''', steps=4, cite=CP,
  fn="Tables 3 and 4, HoH-QA test, three update seeds. New value: % of changed facts answered with the new value in the month of the change. Retention: % right on facts that have not changed.",
  css=table_css("res", [1, 2, 3, 4]) + '''
.sl-res table.bt{margin-top:6px}
.sl-res table.bt td{padding:17px 26px}
table.bt td.hl,table.bt th.hl{background:var(--acc-soft)}
table.bt tr[data-step]{transition:opacity .5s ease}
''')

# ---------------------------------------------------------------- 12 the ceiling
FC, FR, FCELL, FGAP = 50, 18, 22, 6


def _ceil():
    n_rd, n_un = 424, 505          # 47.1% and 56.1% of 900
    f, w, h = squares(0, 90, FC, FR, FCELL, FGAP, [("rd", 0, n_rd), ("mem", n_rd, n_un)], cls="fd", rx=3)
    o = T(0, 52, "The 900 changed facts of the test months", 26, "g") + f
    xd = round(0.766 * w)
    o += f'<path d="M{xd},66 V{90 + h + 16}" class="s-ink dash f-none" stroke-width="3" data-step="2"/>'
    o += T(xd, 52, "date filtering, no memory: 76.6%", 26, "b", anchor="middle", step=2)
    yb = 90 + h + 50
    o += T(0, yb, "the reader gives the new value: 47.1%", 30, "b")
    o += T(706, yb, "only the memory does: 9.0%", 30, "b a", step=1)
    o += N(1700, 300, 56.1, 84, "b", anchor="end", at=1, step=1)
    o += T(1700, 346, "a perfect chooser", 26, "g", anchor="end", step=1)
    o += T(1700, 380, "between the two", 26, "g", anchor="end", step=1)
    o += T(1700, 414, "answers", 26, "g", anchor="end", step=1)
    o += T(0, yb + 62, "A reader that is shown the memory's answer: 45.7%. With every remedy, the ceiling stays at 64 to 70%.", 28, "g", step=3)
    return svg(o, 710, "Of 900 changed facts the reader answers 47.1 percent, the memory adds 9.0 percent, and date filtering reaches 76.6 percent")


S("ceil", "Is it how we combine the two?", _ceil(), steps=3, cite=CP,
  fn="Table 4, memory trained on six untargeted questions per sentence, means of three update seeds; the squares are arranged schematically. A chooser picks one of the two answers per question.", css='''
.fd .rd{fill:var(--ink)}
.sl-ceil.ge1 .fd .mem{fill:var(--acc)}
''')

# ---------------------------------------------------------------- 13 the controlled experiment
KX = {0: 0, 1: 1, 2: 2, 4: 4, 6: 6}
CURVES = {"0.8B": [9.0, 44.3, 63.3, 74.6, 78.2], "2B": [15.8, 56.8, 71.4, 79.0, 80.8], "4B": [23.5, 64.6, 74.9, 80.3, 82.3],
          "1.5B": [8.7, 48.1, 65.4, 76.8, 77.3], "7B": [20.0, 65.1, 74.9, 80.3, 82.8]}


def _k():
    x0, x1, y0, y1 = 120, 1010, 590, 50
    px = lambda k: x0 + (x1 - x0) * k / 6
    py = lambda v: y0 - (y0 - y1) * v / 100
    ks = [0, 1, 2, 4, 6]
    o = ""
    for v in (0, 25, 50, 75, 100):
        o += f'<path d="M{x0},{py(v):.1f} H{x1}" class="{"s-g" if v == 0 else "s-line"} f-none" stroke-width="{2 if v == 0 else 1.5}"/>'
        o += T(x0 - 18, py(v) + 8, f"{v}%" if v == 100 else str(v), 22, "m", anchor="end")
    o += T(0, py(100) - 30, "held-out accuracy", 22, "m")
    for k in ks:
        o += T(px(k), 630, str(k), 28, "b", anchor="middle")
        for j in range(6):            # six training questions, k of them ask for the tested attribute
            cx, cy = px(k) - 27 + (j % 3) * 20, 646 + (j // 3) * 20
            o += f'<rect x="{cx:.1f}" y="{cy}" width="16" height="16" rx="3" class="{"kq on" if j < k else "kq"}"/>'
    o += T((x0 + x1) / 2, 722, "k: how many of the six training questions ask for the tested attribute", 24, "g", anchor="middle")
    # other sizes, drawn first so the main curve stays on top
    slots = {"7B": 96, "4B": 130, "2B": 164, "0.8B": 198, "1.5B": 232}
    names = {"7B": "7B, standard Transformer", "4B": "4B", "2B": "2B", "0.8B": "0.8B", "1.5B": "1.5B, standard Transformer"}
    for nm in ("2B", "4B", "7B", "1.5B"):
        vs = CURVES[nm]
        d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
        o += f'<path d="{d}" class="s-m f-none" stroke-width="2.5" stroke-linejoin="round" data-step="3"/>'
        o += f'<path d="M{x1 + 8},{py(vs[-1]):.1f} L{x1 + 44},{slots[nm] - 8}" class="s-line f-none" stroke-width="1.5" data-step="3"/>'
        o += T(x1 + 52, slots[nm], names[nm], 24, "g", step=3)
    vs = CURVES["0.8B"]
    d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
    o += f'<path d="{d}" class="s-acc f-none draw" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" pathLength="1" data-step="1"/>'
    for i, (k, v) in enumerate(zip(ks, vs)):
        o += f'<circle cx="{px(k):.1f}" cy="{py(v):.1f}" r="9" class="f-acc pt" style="transition-delay:{0.15 * i + 0.1:.2f}s" data-step="1"/>'
        dx = 0 if i else 30
        o += T(px(k) + dx, py(v) - 22, f"{v:.1f}", 28, "b", anchor="middle", step=1, until=3, extra=f' style="transition-delay:{0.15 * i + 0.1:.2f}s"')
    o += f'<path d="M{x1 + 8},{py(vs[-1]):.1f} L{x1 + 44},{slots["0.8B"] - 8}" class="s-line f-none" stroke-width="1.5" data-step="3"/>'
    o += T(x1 + 52, slots["0.8B"], names["0.8B"], 24, "a b", step=3)
    o += f'<circle cx="{px(6):.1f}" cy="{py(59.5):.1f}" r="11" class="rep" data-step="2"/>'
    o += T(px(6) - 26, py(59.5) + 9, "one question, repeated six times: 59.5", 26, "b", anchor="end", step=2)
    tx = 1130
    for i, s in enumerate(("2,000 sentences", "six training questions per sentence", "k ask for the tested attribute", "the test is a new question about it")):
        o += T(tx, 340 + i * 42, s, 28, "g" if i != 2 else "b")
    o += T(tx, 560, "Its own training questions:", 28, "g", step=4)
    o += T(tx, 602, "96 to 100% in every condition.", 28, "b", step=4)
    o += T(tx, 668, "The fact is stored.", 36, "b", step=4)
    o += T(tx, 716, "Asking for it is what fails.", 36, "b", step=4)
    return svg(o, 740, "Held-out accuracy rises from 9.0 to 78.2 percent as the number of distinct training questions about the tested attribute goes from zero to six")


S("k", "One variable: questions per tested attribute", _k(), steps=4, cite=CP,
  fn="Fig. 1 and Table 6, two seeds. 0.8B, 2B, 4B: Qwen3.5 (hybrid); 1.5B, 7B: Qwen2.5 (standard Transformer). The test question is HoH's own question about the sentence.", css='''
.kq{fill:var(--cell)} .kq.on{fill:var(--acc)}
.pt[data-step]{transition:opacity .3s ease}
.rep{fill:var(--paper);stroke:var(--acc);stroke-width:4.5}
''')

# ---------------------------------------------------------------- 14 a stronger memory can hurt
def _strong():
    cx1, cx2, ry1, ry2 = 760, 1300, 300, 540
    o = T((cx1 + cx2) / 2, 44, "monthly updates trained on", 28, "g", anchor="middle")
    o += T(cx1, 100, "targeted questions", 32, "b", anchor="middle") + T(cx2, 100, "untargeted questions", 32, "b", anchor="middle")
    o += f'<path d="M490,130 H1570" class="s-ink f-none" stroke-width="1.5"/><path d="M0,405 H1570" class="s-line f-none" stroke-width="1.5"/>'
    for y, s in ((ry1, "targeted questions"), (ry2, "untargeted questions")):
        o += T(0, y - 40, "initial memory trained on", 28, "g") + T(0, y + 4, s, 32, "b")
    o += N(cx1, ry1, 72.7, 110, "b", anchor="middle", at=0, suffix="")
    o += N(cx2, ry2, 44.7, 110, "b", anchor="middle", at=0, suffix="")
    o += N(cx1, ry2, 76.0, 110, "b", anchor="middle", at=1, suffix="", step=1)
    o += N(cx2, ry1, 28.7, 110, "b a", anchor="middle", at=2, suffix="", step=2)
    o += T(cx2, ry1 + 54, "old value instead: 46.5", 28, "a", anchor="middle", step=2)
    o += T(0, 672, "It knows the old value well, and no update question asks it to change.", 34, "b", step=3)
    o += T(0, 720, "The check then accepts the old value, because the store still holds the old sentence.", 30, "g", step=3)
    return svg(o, 740, "New-value accuracy when the initial memory and the monthly updates use targeted or untargeted questions")


S("strong", "A better memory can hurt", _strong(), steps=3, cite=CP,
  fn="Table 5: % of changed facts answered with the new value, evidence check, three update seeds. Retention follows the initial memory: 78 to 79% targeted, 69 to 70% untargeted.")

# ---------------------------------------------------------------- 15 without the oracle
S("gen", "Without the oracle", '''
<table class="bt"><thead><tr><th>What the question writer knows</th><th>Memory alone<span class="thsub">held-out, 2,000 sentences</span></th><th class="hl">With the reader<span class="thsub">new value</span></th><th>With the reader<span class="thsub">retention</span></th></tr></thead><tbody>''' +
  _row(1, "Only the sentence", "six untargeted questions", [("46.8", ""), ("44.7", "hl"), ("69.2", "")]) +
  _row(2, "The 50 most-asked attributes", "a list built from questions about other sentences", [("52.4", ""), ("46.4", "hl"), ("70.4", "")], 1) +
  _row(3, "Every fact in the sentence", "four paraphrases per fact: 18.8 questions per sentence", [("63.7", ""), ('<span class="nr">not run</span>', "hl"), ("", "")], 2) +
  _row(4, "The name of the tested attribute", "for example “current football club”", [("<b>67.8</b>", ""), ("<b>66.1</b>", "hl"), ("73.7", "")], 3) +
  _row(5, "The test answer", "the oracle", [("78.2", ""), ("72.7", "hl"), ("79.1", "")], 4, cls="last") +
  '''</tbody></table>''', steps=4, cite=CP,
  fn="Tables 4 and 7. Memory alone: accuracy on held-out questions after training on the 2,000 sentences of the controlled experiment. With the reader: HoH-QA test with the evidence check. Reader alone: 47.1 / 77.4. Date filtering: 76.6.",
  css=table_css("gen", [1, 2, 3, 4]) + '''
.sl-gen table.bt{margin-top:6px}
.sl-gen table.bt td{padding:17px 26px}
.thsub{display:block;font-size:20px;color:var(--mute);font-weight:400;margin-top:2px}
.nr{font-size:24px;color:var(--mute)}
''')

# ---------------------------------------------------------------- 16 when to use such a memory
S("when", "When to use such a memory", '''
<ol class="nl">
<li><b>Dated documents, edited in place.</b> Filter the store by date.<span class="ev">76.6% without any memory. On the filtered store only the oracle memory still added new values: 80.7% against 77.9%.</span></li>
<li class="rise" data-step="1"><b>Fixed, known fields.</b> Keep a structured store.</li>
<li class="rise" data-step="2"><b>Undated free text, known attributes.</b> A question-trained memory, with several distinct questions per attribute.<span class="ev">With attribute names known: 19.0 points more new values than the reader alone, at a cost of 3.7 points of retention.</span></li>
<li class="rise" data-step="3"><b>Open-ended questions over multi-fact text.</b> Not reliable yet.</li>
</ol>''', steps=3, cite=CP, fn="Sec. 6 of the paper.", css='''
.sl-when ol.nl li{margin-bottom:40px;font-size:36px}
''')

# ---------------------------------------------------------------- 17 limits
S("cav", "Limits", '''
<ol class="nl">
<li><b>The test asks about the value that changed.</b><span class="ev">HoH writes its questions about the changed attribute. Real users may ask about anything in the sentence.</span></li>
<li><b>The edits are in place.</b><span class="ev">Old and new sentences are near-duplicates, which is what date filtering exploits. Updates reworded across documents were not tested.</span></li>
<li><b>One kind of memory.</b><span class="ev">Fine-tuned language models from 0.8B to 7B. LoRA memories, key-value caches and weight editors were not run.</span></li>
<li><b>Seeds.</b><span class="ev">Three update seeds for the main rows; one or two for the standard-Transformer replications and the 2,000-sentence experiments.</span></li>
</ol>''', cite=CP, fn="From the paper's Limitations section.", css='''
.sl-cav ol.nl li{margin-bottom:34px;font-size:36px}
''')

# ---------------------------------------------------------------- 18 back to question 1
S("back", "Back to question 1", f'''
<div class="q wide"><p class="qn">Question 1, again</p>
<p class="qt">How do you change one fact inside a network's weights, and nothing else?</p>
<p class="q2 rise" data-step="1">When every question hits the fact: train on the change, with replay.</p>
<p class="q2 rise" data-step="2">When sentences hold several facts: you can only update, or find, what the questions asked for.</p></div>
<svg class="bk-m" width="910" height="110" viewBox="-4 -4 910 110" aria-hidden="true">{_mini()}</svg>''', steps=2, h1=False, css='''
.q.wide{width:1500px}
.sl-back .q2{margin-top:44px;font-size:40px}
.bk-m{position:absolute;left:110px;top:880px}
''')

# ---------------------------------------------------------------- 19 references
S("refs", "References", '''
<ul class="rf">
<li>Quek et al. <b>MeMo: Memory as a Model.</b> 2026.</li>
<li>Zhong et al. <b>MQuAKE-Remastered: Multi-Hop Knowledge Editing Can Only Be Advanced with Reliable Evaluations.</b> ICLR 2025.</li>
<li>Ouyang et al. <b>HoH: A Dynamic Benchmark for Evaluating the Impact of Outdated Information on Retrieval-Augmented Generation.</b> ACL 2025.</li>
<li>Wu et al. <b>ClashEval: Quantifying the Tug-of-War between an LLM's Internal Prior and External Evidence.</b> NeurIPS 2024.</li>
<li>Ilharco et al. <b>Editing Models with Task Arithmetic.</b> ICLR 2023. Yadav et al. <b>TIES-Merging.</b> NeurIPS 2023. Yu et al. <b>Language Models are Super Mario</b> (DARE). ICML 2024.</li>
<li>Allen-Zhu and Li. <b>Physics of Language Models: Part 3.1, Knowledge Storage and Extraction.</b> ICML 2024.</li>
<li>Mecklenburg et al. <b>Injecting New Knowledge into Large Language Models via Supervised Fine-Tuning.</b> 2024.</li>
<li>Hu et al. <b>RouterBench: A Benchmark for Multi-LLM Routing System.</b> 2024.</li>
</ul>''', css='''
ul.rf{margin:0;padding:0;list-style:none}
ul.rf li{font-size:28px;line-height:1.35;margin:0 0 24px;color:var(--ink2);max-width:1600px}
ul.rf li b{font-weight:500;color:var(--ink)}
''')
