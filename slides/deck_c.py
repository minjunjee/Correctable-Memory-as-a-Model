"""Backup slides for questions. Their ids start with b_ so the build leaves them out of the talk time."""
from parts import *
from deck_a import CP


def _row(k, name, sec, cells, cls=""):
    tds = "".join(f'<td class="{c}">{v}</td>' for v, c in cells)
    s = f'<span class="sec">{sec}</span>' if sec else ""
    return f'<tr class="r{k} {cls}"><td>{name}{s}</td>{tds}</tr>'


# ---------------------------------------------------------------- why merging fails
S("b_merge", "Backup: why merging fails", '''
<ol class="nl">
<li><b>The original memory's update is twice as large.</b><span class="ev">L2 norm of the weight change: 94.2 for the outdated memory, 43.7 for the change model. The ratio is about 2 in every layer.</span></li>
<li><b>Scaling the change model up does not fix it.</b><span class="ev">At matched norm the merged memory gives the new value on 58.5% of changed sub-questions, but answers only 19.1% of the unedited ones.</span></li>
<li><b>Neither does training it for as long.</b><span class="ev">24 epochs on the changes (norm 87.1): 59.8 to 64.5% new values, with 37.3 to 70.1% on unedited sub-questions across three merge methods.</span></li>
<li><b>The two updates are nearly orthogonal, and still interfere.</b><span class="ev">Cosine similarity 0.05 to 0.16 inside the 24 layers; 0.81 only in the shared embedding matrix.</span></li>
</ol>''', cite=CP, fn="Sec. 3.1 and Table 2 of the paper. Sub-question accuracy on MQuAKE-Remastered, one seed.", css='''
.sl-b_merge ol.nl li{margin-bottom:34px;font-size:36px}
''')

# ---------------------------------------------------------------- standard Transformer
S("b_arch", "Backup: a standard Transformer", '''
<table class="bt"><thead><tr><th>Result</th><th>Qwen3.5-0.8B<span class="thsub">hybrid</span></th><th>Qwen2.5-1.5B<span class="thsub">standard Transformer</span></th></tr></thead><tbody>''' +
  _row(1, "Merging at equal weights", "MQuAKE, edited cases", [("5.3", ""), ("6.9", "")]) +
  _row(2, "Outdated memory reading the new fact", "MQuAKE, edited cases", [("58.0", ""), ("33.5", "")]) +
  _row(3, "Training with replay", "MQuAKE, edited cases", [("97.4", ""), ("96.8", "")]) +
  _row(4, "Reader and memory, targeted questions", "HoH-QA, new value, update seed 0", [("73.1", ""), ("71.0", "")]) +
  _row(5, "Reader and memory, untargeted questions", "HoH-QA, new value, update seed 0", [("46.8", ""), ("42.9", "")]) +
  _row(6, "Targeted initial memory, untargeted updates", "HoH-QA, new value, update seed 0", [("27.9", ""), ("27.8", "")]) +
  _row(7, "One question to six per tested attribute", "held-out accuracy, 2,000 sentences", [("44.3 to 78.2", ""), ("48.1 to 77.3", "")], cls="last") +
  '''</tbody></table>''', cite=CP, fn="Tables 1, 6, 10 and 11 of the paper. The 7B standard Transformer goes from 65.1 to 82.8 in the last row.", css='''
.sl-b_arch table.bt{font-size:30px}
.sl-b_arch table.bt td{padding:12px 26px}
.sl-b_arch table.bt td .sec{font-size:20px;margin-top:2px}
''')

# ---------------------------------------------------------------- all systems on HoH-QA
S("b_hoh", "Backup: systems on HoH-QA, targeted questions", '''
<table class="bt"><thead><tr><th>System</th><th class="hl">New value</th><th>Old value only</th><th>Retention</th></tr></thead><tbody>''' +
  _row(1, "Reader, outdated store", "", [("47.1", "hl"), ("31.1", ""), ("77.4", "")]) +
  _row(2, "Updated memory alone", "", [("65.8", "hl"), ("4.1", ""), ("56.4", "")]) +
  _row(3, "ClashEval rule, adapted", "pick the answer with the higher token-probability percentile", [("70.4", "hl"), ("7.5", ""), ("77.8", "")]) +
  _row(4, "Evidence check", "", [("<b>72.7</b>", "hl"), ("8.8", ""), ("79.1", "")]) +
  _row(5, "Reader, clean store", "old sentences removed with the true replacements", [("75.3", "hl"), ("0.7", ""), ("77.7", "")]) +
  _row(6, "Reader, date filtering", "", [("76.6", "hl"), ("2.3", ""), ("76.7", "")]) +
  _row(7, "Evidence check and date filtering", "", [("80.4", "hl"), ("1.8", ""), ("78.3", "")], cls="last") +
  '''</tbody></table>''', cite=CP, fn="Table 3 of the paper: HoH-QA test, 9B reader, 0.8B memory trained with targeted questions, three update seeds.", css='''
.sl-b_hoh table.bt{font-size:32px}
.sl-b_hoh table.bt td{padding:15px 26px}
''')

# ---------------------------------------------------------------- checks
S("b_checks", "Backup: checks", '''
<ol class="nl">
<li><b>What the evidence check lets through.</b><span class="ev">Where it replaced the reader's answer on an unchanged fact, the memory was wrong 23% of the time with targeted questions, 43% with attribute names, 58% with untargeted questions.</span></li>
<li><b>The scoring rule.</b><span class="ev">An answer counts if it contains every word of the gold answer. On 600 sampled answers this agrees with an LLM judge 96.3% of the time.</span></li>
<li><b>Seeds.</b><span class="ev">Over three update seeds: replay 96.7 to 97.4% on edited cases; the four default merges at most 8.9%.</span></li>
<li><b>TIES at MeMo's density.</b><span class="ev">Keeping 30% of the entries, as MeMo's best merge does: 3.0% on edited cases, 97.2% on unedited ones.</span></li>
</ol>''', cite=CP, fn="Sec. 4.3, Appendix A and Appendix C of the paper.", css='''
.sl-b_checks ol.nl li{margin-bottom:34px;font-size:36px}
''')
