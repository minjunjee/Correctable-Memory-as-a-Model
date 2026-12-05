# 08. Numbers check 2 (main.tex against the experiment repo)

Checked 2026-12-03 KST against `paper/main.tex` at commit 2839337 (575 lines). Line numbers below are main.tex lines. `\note`, `\tbd` and `\tbdc` (the "Per fact" accuracy and FLOPs and the matching sentences) were skipped.

Sources: `/home/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model` (abbreviated `CMM/`). Recomputed directly, not just copied from docs:
- every value in Table `tab:sources` (Q/s., Hit, Aim/s., FLOPs ratios), from `runs/exp22/*.json`, `runs/exp23/*.json`, `runs/exp20/k6_s0.json` and the question files `runs/exp17u/qa.jsonl`, `runs/exp17u12/qa.jsonl`, `runs/exp22/qa_F.jsonl`, `runs/exp23/qa_A6.jsonl`, using the code's own `same_ans` and `select()`;
- the Jaccard overlap between the test question and the training questions of the 2,000 §5 sentences, under both tokenizations used in the code;
- the curve-weighted prediction of §5 paragraph 3, and the same prediction on the 2,000 sentences;
- MQuAKE FLOPs ratios from `runs/exp15/tokens_*.json` and `train_*.json`;
- HoH initial-memory FLOPs from `runs/exp17*/train_k0.json`.

Everything that the previous check (05) fixed was re-verified; no regression found.

---

## 1. Problems

### WRONG

**W1. Line 302, option (iv): "Twelve questions per sentence, costing 1.7 times the FLOPs of memorizing with six."**
The untargeted-12 memory costs 6.12×10^17 FLOPs. The untargeted-6 memory, which is the memory that option (iv) replaces, costs 3.41×10^17. The ratio is **1.80** (`CMM/runs/exp17u12/train_k0.json` flops 6.120e17, `CMM/runs/exp17u/train_k0.json` 3.407e17; `CMM/docs/exp17-hoh.md:770` "6개일 때의 약 1.8배"). The 1.7 (actually 1.66) is the ratio to the *targeted*-six memory (3.69e17, `runs/exp17/train_k0.json`). Write 1.8, or say "1.7 times the targeted memory".

**W2. Line 375: "... against the 33--36\%, 41--47\% and 72\% they knew: the same order, 5--10 points lower ..."**
The gaps are 40.1 − {36.3, 33.3} = 3.8 and 6.8; 51.1 − {47.4, 41.1} = 3.7 and 10.0; 78.2 − {72.7, 71.6} = 5.5 and 6.6. The range is **3.7–10.0, so "4–10 points lower"** (`CMM/results/exp20_curve_prediction.json`, `CMM/docs/exp17-hoh.md:686, 770`).

**W3. Line 444: "Our memories are 0.8B models (2B in one experiment)".**
A 2B memory appears in **two** experiments: §5 / Figure 1 (exp20 v5.2, `CMM/runs/exp20/m2b_*.json`) and the exploratory run in Appendix F line 567 (exp17 v3.23, `CMM/docs/exp17-hoh.md:756-766`). Line 443's note also says "일부 2B".

**W4. Line 109: "the sentence and zero to four other sentences of the collection given as notes".**
The code samples **0, 2 or 4** other sentences (`CMM/exp15_mquake.py:212-216`, `CMM/exp17_hoh.py:331`: `rng.choice([0, 2, 4])`). Appendix E line 533 ("one, three or five notes") agrees with {0, 2, 4}. Write "zero, two or four".

### INCONSISTENT

**I1. Table `tab:candidates` row M (line 505): "Best 52.7\%, not above ClashEval (rejected)" vs Table `tab:untargeted` lines 321-322.**
The threshold rule (M) reaches 55.0% (six questions) and 57.7% (twice the budget) in Table `tab:untargeted`. Both were rejected on retention (−1.3, −2.2). 52.7% is the best *within one point of retention* (`CMM/docs/exp17-hoh.md:724, 748, 782`). Write "best within one point of retention: 52.7%".

**I2. Table `tab:sources` (lines 393-397): denominators differ between columns and rows.**
- Attribute name: Q/s. 5.6 and Hit 73.2 are over all 2,000 sentences, but Aim/s. 4.0 is over the 1,978 sentences that got questions. Over 2,000 it is 3.93, so **3.9** (`CMM/exp23_targeting.py:123-125`; recomputed from `runs/exp23/qa_A6.jsonl`: Q/s 5.614 / Hit 73.15 / Aim 3.927 over 2,000; 5.677 / 73.96 / 3.971 over 1,978).
- Untargeted, 6: all three columns are over the 1,997 sentences with questions (`CMM/exp22_exhaustive.py:96-104`). Over 2,000 they are Q/s. 5.54 (→ 5.5), Hit 54.25, Aim/s. 0.66.
- Per fact: Q/s. and Hit are over 2,000 (18.81, 62.80).
- Accuracy uses 2,000 in every row, with sentences that have no question counted as wrong.

Recommend one denominator (2,000) for every column. The A6 Aim/s. would then be 3.9, the U6 Q/s. 5.5, and the other cells would not change at the shown precision.

**I3. Two different "Jaccard" scales: line 257/352 (the 0.7 filter) vs lines 370 and 572 (the leakage control at 0.3/0.4/0.5).**
- The 0.7 filter uses `exp17_hoh.jacc`. It lowercases, strips punctuation and removes a/an/the (`CMM/exp1_wake_write.py:28-32`).
- The leakage control uses `exp20_targets.toks`, which keeps articles (`CMM/exp20_similarity.py:28`).
- Recomputed on the 2,000 sentences: under the filter's tokenization every targeted paraphrase is below 0.7 (max 0.692), so line 352 is true as the filter defines it. Under the leakage-control tokenization, **66 of 2,000 sentences have a targeted paraphrase at ≥ 0.7** (max 0.77). The "434 sentences below 0.4" would be **516** under the filter's tokenization.
- `results/exp20_similarity.json` `bins_jaccard` drops the 37 k=6 sentences that are ≥ 0.71 on this scale (its bins sum to 1,963).

State the tokenization of each threshold, or recompute the leakage subsets with the filter's tokenization.

**I4. Figure 1 caption (line 357): "The diamond repeats one targeted question six times."**
The 2B repeated-question point is a hollow triangle (`paper/figures/fig_targets.py`). The 2B curve has no k = 4 run but is drawn as a straight segment from k = 2 to k = 6. The caption should mention the triangle and the missing 2B k = 4 point.

**I5. Completeness claims. Line 94: "list every configuration we evaluated (Appendices C, F)"; line 540: "Table~\ref{tab:mquake_more} lists the MQuAKE rows not shown in Table~\ref{tab:mquake}"; line 508: "Every other configuration evaluated on HoH-QA".**

MQuAKE runs that were evaluated but appear nowhere:
- The middle budget of v1.5, at 11.6% of retraining FLOPs: training with replay 96.3 / 97.4 against continued training (matched) 94.6 / 97.1 (`CMM/results/exp15_mquake.json` `ours_r1e2`, `samecost_r1e2`; FLOPs 1.085e16 / 9.372e16). This is the point between the 5.8% and 28.5% budgets that line 229 discusses.
- Interpolation at α = 0.8: 85.5 / 65.9 / 94.1 / 78.3 (`mergeft_a0.8`). α = 0.6 is given only in the text (line 204).
- The 3,000-edit and 6,334-edit splits of v1.2 (`CMM/runs/exp15/e3000/eval_*.json`, `e6334/eval_*.json`):
  - 3,000 edits: replay 96.0 / 97.7, continued training (matched) 94.9 / 97.6, retraining 96.5 / 97.8.
  - 6,334 edits: replay 95.7 / 93.7, retraining 96.3 / 95.2, continued training (same examples) 96.1 / 95.2.

HoH runs not in Table `tab:candidates` or Table `tab:untargeted`:
- M on the date-filtered store: 70.3 / 75.4, −6.2 against the filtered store (`docs/exp17-hoh.md:728`).
- Change-span memory on the filtered store: 63.9 / 67.0. The same memory in the 0.8B-reading system: 51.2 / 53.3 (line 711-712).
- Mix-review + M: 49.8 / 76.4 (line 750).
- Untargeted-6 memory in the 0.8B-reading system: 36.3 / 63.3 (line 690).

Either add these rows or soften "every".

**I6. Line 448 (Limitations): "Several numbers come from one seed (Table~\ref{tab:mquake}, the 2B memory) or two (...)".**
The list omits Table `tab:sources`, whose Untargeted 6/12 and attribute-name rows are one seed (its caption says so), and the half-and-half transfer result on line 383 (8.6%, one seed, `CMM/runs/exp23/T50_s0.json`). That result is compared with the two-seed 9.0%.

**I7. Line 203: "As $\alpha$ grows, hop accuracy rises on edited cases (18.3\% at 0.25, 95.0\% at 0.7)".**
After α = 0.7, edited hop accuracy falls: 94.1 at 0.8, 92.5 at 0.9, 90.8 at 1 (`CMM/results/exp21_robust.json`). Say "rises up to α = 0.7".

**I8. Line 362: "(... the two seeds differ by at most 1.4 points)".**
This holds for k = 0..6 (max 1.4 at k = 1). The repeated question of the next sentence differs by **1.5** (58.70 vs 60.20, `CMM/runs/exp20/rep6_s*.json`). Either scope the statement to k or write 1.5.

**I9. Line 439 (Conclusion): "... mainly when its training questions targeted the attributes that would be asked, because each needs several distinct paraphrases."**
The abstract (line 52) and §5 say the controlled experiment "points to the cause", and §5 paragraph 3 only claims the order matches. The Conclusion states the cause as established. Suggest "which we trace to each attribute needing several distinct paraphrases".

### UNSUPPORTED (or worded beyond the source)

**U1. Line 381: "Generating four paraphrases for every fact the generator finds in a sentence, as \citet{mecklenburg2024injecting} propose".**
Mecklenburg et al. generate **10** paraphrased QA pairs per fact, with 1x/5x subsets (`paper/litcheck/A5_mecklenburg.md:18, 77-80`). The per-fact idea is theirs; "four" is our choice (`CMM/docs/exp22-exhaustive.md`, "같은 생각"). Suggest: "Following the per-fact generation of Mecklenburg et al., we generate four paraphrases for every fact ...".

**U2. Table `tab:candidates` row I (line 501): "within CI of the main system".**
New-value accuracy (+1.2 [−0.4, +2.9]) and the six-month value (+0.7 [−1.8, +3.1]) are within the CI. Retention is −0.8 [−1.4, −0.2], which excludes zero (`CMM/docs/exp17-hoh.md:466`). Say "no gain on new values; retention −0.8".

### Minor, no change strictly needed

- **Line 318, Known = 72 for targeted questions.** Every other row gives a range. The source pair is 72.7 / 71.6 (`docs/exp17-hoh.md:686`), so "72–73" would match the caption's "range".
- **Line 322, "+ twice the budget" shows "--" for Memory alone.** It was measured: 52.3 / 15.2 (`docs/exp17-hoh.md:748`).
- **Line 371, embedding-similarity subset.** In the 313-sentence subset the gap between six paraphrases and one question repeated is 8.3 points (81.0 − 72.7), against 18.8 overall. `CMM/docs/exp20-targeted-questions.md` notes this; the paper does not. A reviewer computing it will ask.
- **Table `tab:mquake_more`, "ten batches" rows.** `seq_ours` FLOPs are 2.6634e16 / 9.3720e16 = 28.42%, which rounds to 28.4 (paper 28.5).
- **The same quantity appears with three values, each on a different sentence set.** All are correct for their set. Name the set each time; otherwise a reader sees an inconsistency.
  - "≥ 1 training answer equal to the tested answer":
    - six untargeted questions: 51.0% (§4.4, 1,000 held-out sentences) and 54.3% (Table `tab:sources`, 2,000 sentences);
    - twelve untargeted questions: 67.2% (§4.2, 11,755 sentences), 67.4% (§4.4) and 68.4% (Table `tab:sources`).
  - §5 paragraph 3 uses a different definition ("contains"). On that definition, 71.3% of the 11,765 sentences have at least one such question.
- **Optional strengthening of §5 paragraph 3.** With the same "contains" weighting on the 2,000 sentences of Table `tab:sources`, the curve predicts 41.3% (U6), 51.1% (U12) and 67.5% (attribute name). The measured values are 47.4, 50.5 and 68.5. On equal sentence counts the curve matches U12 and A6 within 1 point, and U6 is 6 points *above* the prediction. This fits the paper's explanation that the §4 memories fall 4–10 points below the curve because they hold six times as many sentences.

---

## 2. Everything checked

Status: OK, W (wrong), I (inconsistent), U (unsupported), m (minor note). Values are as printed in the paper. A source written `docs/...` or `results/...` is under `CMM/`.

### Abstract and Introduction

| Line | Claim | Source | Status |
|---|---|---|---|
| 50, 74 | merging 2.4–7.3% on edited cases across five merges (2.4, 5.3, 5.0, 3.7, 7.3) | results/exp21_robust.json | OK |
| 50, 75 | outdated memory reading 58.0%, told to follow 53.1%, pretrained reading 93.4% | exp21_robust.json | OK |
| 50, 76 | training with replay 97.4% at 28.5% of retraining FLOPs | exp15_mquake.json; tokens_ours / tokens_retrain = 2.668e16 / 9.372e16 | OK |
| 51, 82 | 47.1 → 72.7 new-value accuracy, oracle questions | docs/exp17-hoh.md:489, 494 | OK |
| 51, 83 | best untargeted memory within 1 point of retention 52.7%; date filtering 76.6% | exp17-hoh.md:782-784, 624 | OK |
| 52, 85 | 9.0 → 78.2 (k = 0 → 6), repeated 59.5% | results/exp20_targets.json (8.98, 78.22, 59.45) | OK |
| 52 | "at fixed training size" (84,000 examples each; FLOPs differ by up to 13%) | runs/exp20/*.json | OK |
| abstract | 199 words (≤ 200) | wc | OK |
| 64 | MeMo 48.3 vs HippoRAG2 42.2 (14B memory, Qwen2.5-32B) | docs/prior-numbers.md:148-160 | OK |
| 68 | Luka Dumančić, June/July 2024 snapshots | 05 #36, litcheck A3 | OK |
| 73 | 5,186 facts, 1,358 change | exp15-mquake.md:104 | OK |
| 75 | old value on 19.8% of changed sub-questions | exp21_robust.json world-read old 19.8 | OK |
| 85 | effect holds on low-overlap sentences | exp20_similarity_jaccard.json | OK (see I3) |
| 86 | attribute name 68.5%; per fact uses three times as many questions | runs/exp23/A6_s0.json; 18.81 / 6 = 3.1 | OK |

### §2 Setting

| Line | Claim | Source | Status |
|---|---|---|---|
| 108 | 0.8B memory, 9B question writer | code | OK |
| 109 | "zero to four other sentences" | exp15_mquake.py:216, exp17_hoh.py:331 use {0, 2, 4} | W4 |
| 112 | 6 epochs, AdamW, lr 2e-5, batch 16 | code, train jsons | OK |
| 122-125 | CF-6334, 1,000-edit split; 1,000 edited / 2,010 unedited; 2,464 / 415 / 131 hops | exp15 doc, 05 | OK |
| 133-138 | 300 changes/month (150/150), 10,000 unchanged facts, 11,800 sentences, 1,000 retention facts, retention definition | exp17-hoh.md:25-27, 261 | OK |
| 145 | 2,000 resamples (MQuAKE), 10,000 (HoH) | exp15-mquake.md:146, exp17_pair.py | OK |

### §3 MQuAKE and Table 1 (`tab:mquake`)

| Line | Claim | Source | Status |
|---|---|---|---|
| 151 | θ0: 98.1 unedited, 2.4 edited, old value on 99.4% of changed hops; pretrained 49.4 | exp21_robust.json world | OK |
| 152 | pretrained hop accuracy 39.6 | exp15_mquake.json base | OK |
| 163-167 | first five rows (5.9/49.4/13.1/39.6; 93.4/97.4/96.7/99.1; 2.4/98.1/18.0/98.9; 58.0/98.8/77.0/99.0; 53.1/98.2/71.3/98.3) | exp21_robust.json | OK |
| 169-173 | merges (2.4/97.8/18.1/99.0; 5.3/95.7/24.4/97.4; 5.0/88.5/22.1/89.6; 3.7/96.8/20.7/97.9; 7.3/39.2/16.7/35.0), 26.3%, 98,376 | exp21_robust.json; tokens_editonly 2.462e16 / 9.372e16 = 26.3% | OK |
| 175-179 | interpolation α = 0.25, 0.5, 0.7, 0.9, 1 (2.9/97.7/18.3/98.8 ... 78.0/36.0/90.8/54.3), 17.5%, 65,584 | exp21_robust.json; tokens_ft 1.640e16 = 17.5% | OK |
| 181-183 | matched 96.9/97.3/99.7/98.5; replay 97.4/97.4/99.7/98.8; retraining 96.8/98.0/99.8/99.2; 28.5% / 131,168; 100% / 374,922 | exp15_mquake.json, exp15-mquake.md:299-303 | OK |
| 186 | second seed 96.8/97.6 (replay), 78.8/40.0 (fine-tuning) | exp15_mquake.json ours_s1, ft_s1 | OK |
| 200 | 2.4, 5.3, 5.0, 3.7, 7.3; DARE unedited 39.2 | exp21_robust.json | OK |
| 201 | old value 87.4% (α = 0.5), 94.2% (TIES); edited hop accuracy 16.7–24.4 vs 99.7 | exp21_robust.json | OK |
| 203 | "As α grows, hop accuracy rises on edited cases (18.3, 95.0)"; unedited 98.8 → 87.5; α = 1 unedited 36.0 | exp21_robust.json (falls after 0.7) | I7 |
| 204 | 65.0/88.7 at 0.6, 85.8/79.2 at 0.7, no α reaches 90/95 | exp21_robust.json | OK |
| 206 | WikiBigEdit 49.9 → 67.4 (Llama-2-7B) | 05 | OK |
| 210-214 | 93.4 vs 58.0, −35.4 [−38.8, −32.2], 96.1, 72.4, 19.8, C-130J example, 27.6% → 35 points | exp21_robust.json, exp15-mquake.md:160 | OK |
| 218 | 53.1%, old value on 24.1% | exp21_robust.json | OK |
| 219 | conflicting-notes training (row E) | exp17-hoh.md:184-195 | OK |
| 220 | HoH 4,800 facts, 2 months, dev: 55% / 45% / 37% | exp17-hoh.md:178 (58.0/52.7 → 55.4; 45.3/44.7; 37.3) | OK |
| 226-228 | 78.0/36.0; 97.4 (96.8/97.6 seed 1); 96.8/98.0; 28.5%; matched 96.9/97.3; +0.5 [−0.5, +1.5] | exp15-mquake.md:299-303 | OK |
| 229 | 5.8%: 93.2 vs 65.9; ten batches 93.4 vs 86.2 | exp15-mquake.md:309-326 | OK (11.6% budget omitted, I5) |

### §4 HoH-QA and Tables 2–3 (`tab:hoh`, `tab:untargeted`)

| Line | Claim | Source | Status |
|---|---|---|---|
| 242 | 9B reader 47.1 new / 31.1 old | exp17-hoh.md:489 | OK |
| 250 | 5.9×10^15 FLOPs, ~16,650 examples, 1.6% of memorizing | exp17-hoh.md:410, 673 (16,652); 5.88e15 / 3.69e17 = 1.59% | OK |
| 251 | dev 81.2 vs 62.0 at matched FLOPs | exp17-hoh.md:461, 464 (5.85 vs 5.87e15) | OK |
| 255-257 | six targeted paraphrases; Jaccard 0.7 filter | exp16_evolving.py:166, exp17_hoh.py:179, 188 | OK (scale, see I3) |
| 261 | 72.7, old-only 31.1 → 8.8, retention 79.1 vs 77.4 | exp17-hoh.md:489, 494 | OK |
| 262 | −2.7 [−5.1, −0.3] vs clean store | exp17-hoh.md:502 | OK |
| 263 | +2.3 [+1.0, +3.6] vs ClashEval | exp17-hoh.md:498 | OK |
| 264 | check on reader's own answers 43.6 | exp17-hoh.md:491 | OK |
| 265 | 66.5 after six months | exp17-hoh.md:494 | OK |
| 266 | replication 75.8 vs 49.3; second initial memory 73.4 | exp17-hoh.md:654, 660, 680 | OK |
| 276-283 | all 28 cells of Table `tab:hoh` | exp17-hoh.md:488-496 | OK |
| 286 | three update seeds, 900 changed facts | exp17-hoh.md:410, 484 | OK |
| 292 | filtering 76.6 (77.9 with dates) | exp17-hoh.md:624-625 | OK |
| 293 | 80.4; 80.7; +2.8 [+1.3, +4.4]; 82.6 on the disjoint sample | exp17-hoh.md:627-631, 656 | OK |
| 298-300 | 44.7 < 47.1; memory alone 20.0/25.2 vs 65.8/56.4; retention 77.4 → 69.2 | exp17-hoh.md:686-692 | OK |
| 302 (i) | change span contains the answer for 72.3% | exp17-hoh.md:699 | OK |
| 302 (iv) | 12 questions cost "1.7 times" memorizing with six | runs/exp17u12/train_k0 6.12e17 / runs/exp17u/train_k0 3.41e17 = 1.80 | W1 |
| 304 | 52.7, +5.6 [+3.6, +7.6]; ClashEval +2.3 [0.0, +4.7]; retention +11.2; 57.7, −2.2 | exp17-hoh.md:748, 784 | OK |
| 305 | filtered store 68.3 vs 77.9 | exp17-hoh.md:691, 625 | OK |
| 317-323 | Table `tab:untargeted` cells (47.1/77.4; 72.7/79.1/65.8/56.4; 44.7/69.2/20.0/25.2; 55.4/67.5/46.3/18.6; 55.0/76.1/46.3/18.6; 57.7/75.2; 52.7/76.9/42.7/27.8) | exp17-hoh.md:686-782 | OK |
| 318 | Known 72 (source 72.7/71.6) | exp17-hoh.md:686 | m |
| 319-323 | Known 33–36, 41–47 | exp17-hoh.md:686, 770 | OK |
| 322 | memory alone "--" (measured 52.3/15.2) | exp17-hoh.md:748 | m |
| 326 | caption: cumulative (i)–(iii); last row (i), (ii), (iv); three seeds | exp17-hoh.md:701-784 | OK |
| 332 | 72%; 33–36%; 41–47% | exp17-hoh.md:686, 770 | OK |
| 333 | 67.2% of sentences (twelve, exact answer) | exp17-hoh.md:740 (7,896 / 11,755) | OK (set naming, m) |
| 338-341 | 4,500 logged sentences, 8 questions, 1,000 held out; 59.6 / 59.8 / 51.0; 72.4 vs 67.4 | results/exp19_workload.json (wa6_v2, rand6_v2, unaware6, wa12_v2, unaware12) | OK |

### §5, Figure 1 and Table 4 (`tab:sources`)

| Line | Claim | Source | Status |
|---|---|---|---|
| 349 | 2,000 sentences; untargeted answers neither contain nor are contained in the tested answer; no question contains it | exp20_targets.py:32-52 (pool 3,504) | OK |
| 350-351 | six closed-book questions + text, 6 epochs, no reading; k ∈ {0,1,2,4,6}; repeated-question control | exp20_targets.py:62-84 | OK |
| 352 | same number of examples; test question overlap < 0.7 | runs/exp20 examples = 84,000; recomputed max 0.692 (filter scale) | OK (I3) |
| 357 | caption: 2,000 sentences, 0.8B two seeds, 2B one seed, diamond | runs/exp20; fig_targets.py | I4 |
| 362 | 9.0, 44.3, 63.3, 74.6, 78.2 | exp20_targets.json (8.98, 44.30, 63.25, 74.62, 78.22) | OK |
| 362 | seeds differ ≤ 1.4 points | per_seed: k1 1.4; rep6 1.5 | I8 |
| 363 | repeated 59.5, 18.8 below | 78.22 − 59.45 = 18.77 | OK |
| 364 | trained questions answered 95.7–99.7% | exp20_targets.json (95.72 ... 99.65) | OK |
| 365 | k = 6 costs 13% more FLOPs than k = 0 | 1.7116e16 / 1.5113e16 = 1.133 | OK |
| 366 | 2B: 15.8, 56.0, 72.5, 81.0, repeated 66.9; +25.0; +14.1 | runs/exp20/m2b_*.json (55.95, 72.45, 80.95; 80.95 − 66.9 = 14.05) | OK |
| 370 | 434 sentences < 0.4: 25.0, 38.9, 49.9, 54.5, rep 35.7 | results/exp20_similarity_jaccard.json | OK (I3: 516 on the filter scale) |
| 371 | 313 sentences: 56.1, 72.7, 81.0 | results/exp20_similarity.json k6_where_first_is_closest | OK (gap 8.3 not stated, m) |
| 375 | 28.7% / 44.0% of 11,765; twelve 17.7% / 29.3%; predictions 40.1, 51.1, ~78 | results/exp20_curve_prediction.json; recomputed with interpolation at k = 3, 5 | OK |
| 375 | "5–10 points lower" | gaps 3.7–10.0 | W2 |
| 375 | "six times as many sentences" (11,800 / 2,000 = 5.9) | — | OK |
| 380 | 47.4% (six), 50.5% (twelve) | runs/exp22/U6_s0.json, U12_s0.json | OK |
| 381 | per fact 18.8 questions per sentence | recomputed from qa_F.jsonl: 18.806 over 2,000 | OK |
| 381 | "four ... as Mecklenburg et al. propose" | litcheck/A5_mecklenburg.md:18, 77 (10 per fact) | U1 |
| 382 | attribute name 68.5%, six questions; "current football club" (174 of 2,000 attribute names) | runs/exp23/A6_s0.json; qa_A6.jsonl | OK |
| 383 | half-and-half: second half 8.6% vs 9.0% | runs/exp23/T50_s0.json (k0 group 8.6; k6 group 78.8) | OK (one seed, I6) |
| 393 | Untargeted 6: 5.6 / 54.3 / 0.7 / 47.4 / 0.85 | U6_s0.json (5.55, 54.3, 0.657; 1.4476e16 / 1.7116e16 = 0.846) | OK (I2: over 1,997) |
| 394 | Untargeted 12: 10.2 / 68.4 / 1.2 / 50.5 / 1.43 | U12_s0.json (10.204, 68.4, 1.165; 2.4490e16 / 1.7116e16 = 1.431) | OK |
| 395 | Per fact: 18.8 / 62.8 / 2.4 | recomputed (18.806, 62.80, 2.386 over 2,000) | OK |
| 396 | Attribute name: 5.6 / 73.2 / 4.0 / 68.5 / 0.90 | A6_s0.json; 1.5388e16 / 1.7116e16 = 0.899; Aim over 2,000 = 3.93 | I2 |
| 397 | Oracle: 6.0 / 100 / 6.0 / 78.2 / 1.00 | exp20 k6 (answer set to the test answer) | OK |
| 400 | caption: one seed (oracle two); Hit = answer is the tested answer (code: same word set without articles); FLOPs relative to oracle | exp22_exhaustive.py:26-28, 101; exp23_targeting.py:24-26 | OK |
| 405-406 | Allen-Zhu & Li mixed training; Chang; Ovadia | 05 #27, litcheck A2 | OK |

### §6 Discussion, §7 Related Work, Conclusion, Limitations

| Line | Claim | Source | Status |
|---|---|---|---|
| 412 | one 0.8B query = 2% of the reader's; 47.1 → 72.7 | exp17-hoh.md:484 (8.6e10 / 4.1e12) | OK |
| 414 | attribute name recovers most of the gap | 68.5 within 47.4 → 78.2 (69%) and 9.0 → 78.2 (86%) | OK |
| 419 | filtering beats every untargeted memory | 76.6 > 57.7, 68.3, 70.3 | OK |
| 424 | MeMo 42.90 → 24.17 (1.5B) | prior-numbers.md:203 | OK |
| 439 | "because each needs several distinct paraphrases" | §5 only "points to" | I9 |
| 444 | "2B in one experiment" | exp20 v5.2 and exp17 v3.23 | W3 |
| 448 | one-seed list | omits Table `tab:sources` and T50 | I6 |

### Appendices

| Line | Claim | Source | Status |
|---|---|---|---|
| 463 | bf16 autocast, fp32 weights, cosine, 30 warm-up, 6,144 padded tokens (HoH, §5) | code, 05 | OK |
| 464 | six epochs for memorizing and for θE; four for other MQuAKE updates; HoH half budget | exp15_mquake.json `_train` (editonly 6, ft 4, ours 4) | OK |
| 465 | N = 7.52×10^8; attention and delta-rule terms add 2–3% | exp15-mquake.md:250-254 | OK |
| 468, 487 | 2% per query; 3.7×10^17 | runs/exp17/train_k0.json 3.69e17 | OK |
| 472-480 | prompts (memory, questioner, targeted, untargeted, past-question) | exp16_evolving.py:166, exp17_hoh.py:128 | OK (no prompts for the attribute-name and per-fact sets, m) |
| 485-486 | filters, 300/month, 10,000 + 1,000 | exp17-hoh.md:23-26 | OK |
| 488 | dev 81.2 vs 62.0; test 70.9 vs 52.6 | exp17-hoh.md:425-426, 461-464 | OK |
| 498 | A–D below the trade-off line | exp17-hoh.md:156-163 | OK |
| 499 | E: 71%, −8.4 | exp17-hoh.md:191-195 | OK |
| 500 | F 87.3, −4; G 86.0, −5.8 | exp17-hoh.md:217-219, 276 | OK |
| 501 | H +4.1 / −10.4; I "within CI" | exp17-hoh.md:448, 466 | U2 |
| 502 | J passed 74.5, below the filtered store | exp17-hoh.md:495, 624 | OK |
| 503 | K retention −12.5 | exp17-hoh.md:540 | OK |
| 504 | L ties the filtered store (+0.1 [−2.2, +2.4]) | exp17-hoh.md:633 | OK |
| 505 | M "Best 52.7%" | 55.0, 57.7 also M (rejected) | I1 |
| 522-525 | RWKV: −2.0 to +5.0; 46.0 vs 80.0; 15–24; 44.5/37.0/8.5; 66–71; 29%; 19.0; 67% → 82% at 13% | 05, docs/exp18-delta-state.md | OK |
| 530-533 | FactConsolidation 63/28/9; EvolvingQA 59.7, 88–90 vs 91; WikiBigEdit 71 of 26,861; 68 → 17–37, 59–66 | 05 | OK |
| 540-541 | "lists the MQuAKE rows not shown in Table 1" | 11.6% budget, α = 0.8, 3,000/6,334 edits missing | I5 |
| 551-559 | Table `tab:mquake_more` (93.2/96.5, 65.9/96.3, 93.4/97.2, 86.2/97.0, 41.5/14.2, 96.4/97.4, 96.9/97.6, 97.6/98.0, 97.8/99.1; FLOPs 5.8, 5.8, 28.5, 28.5, 17.5, 35.0, 28.5, 28.5, 100) | exp15-mquake.md:299-326; tokens/train jsons | OK (seq_ours 28.42% → 28.4, m) |
| 562 | caption: matched run chosen before its result | exp15-mquake.md:284-296 | OK |
| 567 | 2B +3–9 points before any update | exp17-hoh.md:766 (+3.4 / +8.8) | OK |
| 568 | 2B 38.1 → 70.1, 4B 50.1 → 72.0; retention 76.7, 78.5 | exp17-hoh.md:589-590 | OK |
| 569 | J at 0.5×/1×/2× budget: 42.5, 74.5, 78.7 | exp17-hoh.md:672-674 | OK |
| 572 | thresholds 0.3 (152), 0.4 (434), 0.5 (878) values | exp20_similarity_jaccard.json | OK (I3) |
