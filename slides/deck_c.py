"""Backup slides for questions, then the references. Ids start with b_ so the build leaves them out of the talk time."""
from parts import *
from deck_a import CP


def _row(k, name, sec, cells, cls=""):
    tds = "".join(f'<td class="{c}">{v}</td>' for v, c in cells)
    s = f'<span class="sec">{sec}</span>' if sec else ""
    return f'<tr class="r{k} {cls}"><td>{name}{s}</td>{tds}</tr>'


# ---------------------------------------------------------------- why merging fails
S("b_merge", "Backup: why merging fails", '''
<ol class="nl">
<li><b>The original memory's update is twice as large.</b><span class="ev">L2 norm of the weight change: 94.2 for the old memory, 43.7 for the second model. The ratio is about 2 in every layer.</span></li>
<li><b>Scaling the second model up does not fix it.</b><span class="ev">At matched norm the merged memory gives the new value on 58.5% of changed sub-questions, but answers only 19.1% of the unedited ones.</span></li>
<li><b>Neither does training it for as long.</b><span class="ev">24 epochs on the changes (norm 87.1): 59.8 to 64.5% new values, with 37.3 to 70.1% on unedited sub-questions across three merge methods.</span></li>
<li><b>The two updates are nearly orthogonal, and still interfere.</b><span class="ev">Cosine similarity 0.05 to 0.16 inside the 24 layers; 0.81 only in the shared embedding matrix.</span></li>
</ol>''', cite=CP, fn="Sec. 3.1 and Table 2 of the paper. Sub-question accuracy on MQuAKE-Remastered, one seed.", css='''
.sl-b_merge ol.nl li{margin-bottom:36px;font-size:46px}
.sl-b_merge ol.nl li .ev{font-size:31px;margin-top:10px;max-width:1560px}
''')

# ---------------------------------------------------------------- standard Transformer
S("b_arch", "Backup: a standard Transformer", '''
<table class="bt"><thead><tr><th>Result</th><th>Qwen3.5-0.8B<span class="thsub">hybrid</span></th><th>Qwen2.5-1.5B<span class="thsub">standard Transformer</span></th></tr></thead><tbody>''' +
  _row(1, "Merging at equal weights", "MQuAKE, questions whose answer changed", [("5.3", ""), ("6.9", "")]) +
  _row(2, "Old memory reading the new fact", "MQuAKE, questions whose answer changed", [("58.0", ""), ("33.5", "")]) +
  _row(3, "Training with replay", "MQuAKE, questions whose answer changed", [("97.4", ""), ("96.8", "")]) +
  _row(4, "Reader and memory, targeted questions", "HoH-QA, new value, update seed 0", [("73.1", ""), ("71.0", "")]) +
  _row(5, "Reader and memory, untargeted questions", "HoH-QA, new value, update seed 0", [("46.8", ""), ("42.9", "")]) +
  _row(6, "Targeted initial memory, untargeted updates", "HoH-QA, new value, update seed 0", [("27.9", ""), ("27.8", "")]) +
  _row(7, "One question to six per tested fact", "a new question about the tested fact, 2,000 sentences", [("44.3 to 78.2", ""), ("48.1 to 77.3", "")], cls="last") +
  '''</tbody></table>''', cite=CP, fn="Tables 1, 6, 10 and 11 of the paper. The 7B standard Transformer goes from 65.1 to 82.8 in the last row.", css='''
.sl-b_arch table.bt{font-size:30px}
.sl-b_arch table.bt td{padding:12px 26px}
.sl-b_arch table.bt td:first-child{padding-left:6px}
.sl-b_arch table.bt td .sec{font-size:20px;margin-top:2px}
.thsub{display:block;font-size:20px;color:var(--mute);font-weight:400;margin-top:2px}
''')

# ---------------------------------------------------------------- all systems on HoH-QA
S("b_hoh", "Backup: systems on HoH-QA, targeted questions", '''
<table class="bt"><thead><tr><th>System</th><th class="hl">New value</th><th>Old value only</th><th>Unchanged facts right</th></tr></thead><tbody>''' +
  _row(1, "Reader, store that keeps old sentences", "", [("47.1", "hl"), ("31.1", ""), ("77.4", "")]) +
  _row(2, "Updated memory alone", "", [("65.8", "hl"), ("4.1", ""), ("56.4", "")]) +
  _row(3, "ClashEval rule, adapted", "pick the answer with the higher token-probability percentile", [("70.4", "hl"), ("7.5", ""), ("77.8", "")]) +
  _row(4, "Evidence check", "", [("<b>72.7</b>", "hl"), ("8.8", ""), ("79.1", "")]) +
  _row(5, "Reader, clean store", "old sentences removed using the benchmark's record of which sentence replaced which", [("75.3", "hl"), ("0.7", ""), ("77.7", "")]) +
  _row(6, "Reader, date filtering", "", [("76.6", "hl"), ("2.3", ""), ("76.7", "")]) +
  _row(7, "Evidence check and date filtering", "", [("80.4", "hl"), ("1.8", ""), ("78.3", "")], cls="last") +
  '''</tbody></table>''', cite=CP, fn="Table 3 of the paper: HoH-QA test, 9B reader, 0.8B memory trained with targeted questions, three update seeds.", css='''
.sl-b_hoh table.bt{font-size:32px}
.sl-b_hoh table.bt td{padding:15px 26px}
.sl-b_hoh table.bt td:first-child{padding-left:6px}
table.bt td.hl,table.bt th.hl{background:var(--acc-soft)}
''')

# ---------------------------------------------------------------- is it word overlap?
def _leak():
    x0, x1, y0, y1 = 100, 960, 590, 70
    px = lambda k: x0 + (x1 - x0) * k / 6
    py = lambda v: y0 - (y0 - y1) * v / 100
    o = ""
    for v in (0, 25, 50, 75, 100):
        o += f'<path d="M{x0},{py(v):.1f} H{x1}" class="{"s-g" if v == 0 else "s-line"} f-none" stroke-width="{2.2 if v == 0 else 1.3}"/>'
        o += T(x0 - 16, py(v) + 10, str(v), 28, "m", anchor="end")
    o += T(x0 - 50, py(100) - 30, "a new wording of the question: % correct", 30, "g")
    for k in (1, 2, 4, 6):
        o += f'<path d="M{px(k):.1f},{y0} V{y0 + 10}" class="s-g f-none" stroke-width="2.2"/>' + T(px(k), y0 + 52, str(k), 36, "b", anchor="middle")
    o += T(x1, y0 + 104, "training questions about the tested fact, out of six", 30, "g", anchor="end")
    ks = [1, 2, 4, 6]
    allv, low = [44.3, 63.3, 74.6, 78.2], [25.0, 38.9, 49.9, 54.5]
    for vs, cls, w in ((allv, "s-m", 3), (low, "s-acc", 6)):
        d = "M" + " L".join(f"{px(k):.1f},{py(v):.1f}" for k, v in zip(ks, vs))
        o += f'<path d="{d}" class="{cls} f-none" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'
    for k, v in zip(ks, low):
        o += f'<circle cx="{px(k):.1f}" cy="{py(v):.1f}" r="12" class="f-acc pt"/>'
    o += T(px(6) - 20, py(78.2) - 18, "all 2,000 sentences", 30, "g", anchor="end")
    o += f'<circle cx="{px(6):.1f}" cy="{py(35.7):.1f}" r="13" class="pt gray"/>'
    o += T(px(6) - 28, py(35.7) + 12, "one question, six times: 35.7", 32, "b", anchor="end")
    tx = 1060
    o += T(tx, 70, "434 sentences whose training", 32, "g") + T(tx, 112, "questions share few words", 32, "g") + T(tx, 154, "with the test question", 32, "g")
    o += T(tx, 250, "one question", 38, "g") + N(tx + 640, 330, 25.0, 104, "b", anchor="end")
    o += T(tx, 400, "six questions", 38, "g") + N(tx + 640, 480, 54.5, 104, "b a", anchor="end")
    o += big(tx, 610, ["The curve still rises."], 48)
    return svg(o, 720, "On the 434 sentences with low word overlap, accuracy still rises from 25.0 to 54.5 percent with more distinct questions, against 35.7 for one question repeated")


S("b_leak", "Backup: is it word overlap?", _leak(), cite=CP,
  fn="Sec. 5 and Appendix F. Word overlap: Jaccard on lowercased words. Below 0.3 (152 sentences): 16.8 to 40.8, repetition 24.3. Below 0.5 (878): 30.1 to 64.4, repetition 44.5.", css='''
.sl-b_leak .pt{stroke:var(--paper);stroke-width:3}
''')

# ---------------------------------------------------------------- checks
S("b_checks", "Backup: checks", '''
<ol class="nl">
<li><b>What the evidence check lets through.</b><span class="ev">Where it replaced the reader's answer on an unchanged fact, the memory was wrong 23% of the time with targeted questions, 43% when the generator was told the kind of fact, 58% with untargeted questions.</span></li>
<li><b>The scoring rule.</b><span class="ev">An answer counts if it contains every word of the gold answer. On 600 sampled answers this agrees with an LLM judge 96.3% of the time.</span></li>
<li><b>Seeds.</b><span class="ev">Over three update seeds: replay 96.7 to 97.4% on questions whose answer changed; the four default merges at most 8.9%.</span></li>
<li><b>TIES at MeMo's density.</b><span class="ev">Keeping 30% of the entries, as MeMo's best merge does: 3.0% on questions whose answer changed, 97.2% on the others.</span></li>
</ol>''', cite=CP, fn="Sec. 4.3, Table 1, Appendix A and Appendix C of the paper.", css='''
.sl-b_checks ol.nl li{margin-bottom:30px;font-size:44px}
.sl-b_checks ol.nl li .ev{font-size:30px;margin-top:8px;max-width:1580px}
''')

# ---------------------------------------------------------------- how often the tested fact is asked
def _cover():
    """Share of sentences whose untargeted training questions ask about the tested fact never, once, or more often."""
    bx, bw, bh = 0, 1700, 96
    rows = [("six untargeted questions per sentence", 150, (28.7, 44.0, 27.3), 88), ("twelve untargeted questions per sentence", 446, (17.7, 29.3, 53.0), 60)]
    names = ("never", "once", "twice or more")
    o = ""
    for title, y, vals, sz in rows:
        o += T(0, y - (112 if sz > 70 else 84), title, 46, "")
        acc = 0.0
        for v, name, cls in zip(vals, names, ("cv0", "cv1", "cv2")):
            sx, sw = bx + bw * acc / 100, bw * v / 100
            o += f'<rect x="{sx + 2:.1f}" y="{y}" width="{sw - 4:.1f}" height="{bh}" class="{cls}"/>'
            o += T(sx, y - 20, f"{v:.1f}%", sz, "b num" if cls != "cv2" else "num")
            o += T(sx, y + bh + 46, name, 42, "b" if cls != "cv2" else "")
            acc += v
    o += big(0, 686, ["With six questions, 7 sentences in 10", "ask about the tested fact once or never."], 56, lh=66)
    return svg(o, 800, "With six untargeted questions per sentence, 28.7 percent of sentences have no question about the tested fact and 44.0 percent have one; with twelve, 17.7 and 29.3 percent")


S("b_cover", "Backup: how often is the tested fact asked?", _cover(), cite=CP,
  fn="Appendix F of the paper: the memories of Sec. 4, 11,765 distinct sentences. A question counts if its answer contains the tested answer.", css='''
.cv0{fill:var(--ink)} .cv1{fill:#9aa1ab} .cv2{fill:none;stroke:var(--mute);stroke-width:2.5}
''')

# ---------------------------------------------------------------- references
S("b_refs", "References", '''
<ul class="rf">
<li>Quek et al. <b>MeMo: Memory as a Model.</b> 2026.</li>
<li>Zhong et al. <b>MQuAKE-Remastered: Multi-Hop Knowledge Editing Can Only Be Advanced with Reliable Evaluations.</b> ICLR 2025.</li>
<li>Ouyang et al. <b>HoH: A Dynamic Benchmark for Evaluating the Impact of Outdated Information on Retrieval-Augmented Generation.</b> ACL 2025.</li>
<li>Wu et al. <b>ClashEval: Quantifying the Tug-of-War between an LLM's Internal Prior and External Evidence.</b> NeurIPS 2024.</li>
<li>Ilharco et al. <b>Editing Models with Task Arithmetic.</b> ICLR 2023.</li>
<li>Yadav et al. <b>TIES-Merging: Resolving Interference When Merging Models.</b> NeurIPS 2023.</li>
<li>Yu et al. <b>Language Models are Super Mario: Absorbing Abilities from Homologous Models as a Free Lunch.</b> ICML 2024.</li>
<li>Allen-Zhu and Li. <b>Physics of Language Models: Part 3.1, Knowledge Storage and Extraction.</b> ICML 2024.</li>
<li>Mecklenburg et al. <b>Injecting New Knowledge into Large Language Models via Supervised Fine-Tuning.</b> 2024.</li>
<li>Hu et al. <b>RouterBench: A Benchmark for Multi-LLM Routing System.</b> 2024.</li>
</ul>''', css='''
ul.rf{margin:0;padding:0;list-style:none}
ul.rf li{font-size:26px;line-height:1.3;margin:0 0 20px;color:var(--ink2);max-width:1600px}
ul.rf li b{font-weight:500;color:var(--ink)}
''')
