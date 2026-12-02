# 12. Numbers check 3 (main.tex against the experiment repo)

Checked 2026-12-03 08:48 KST against `paper/main.tex` at cmm-paper commit 8fec8f7 (585 lines, clean), experiment repo `Correctable-Memory-as-a-Model` (abbreviated `CMM/`) at 7feeabf. Line numbers are main.tex lines. `\note` lines and all 4B-memory numbers (still running) were skipped. The 4B *reader* of Appendix F is a finished run and was kept.

Recomputed directly rather than copied from docs:
- every cell of Table `tab:sources` over all 2,000 sentences, from the question files (`runs/exp22/qa_F.jsonl`, `runs/exp23/qa_A6.jsonl`, `runs/exp24/qa_S6.jsonl`, `runs/exp25/qa_H6.jsonl`, `qsets('U6'/'U12')`) with the code's own `select()` and `same_ans`; accuracies as two-seed means of the run jsons; FLOPs over `runs/exp20/k6_s0.json`;
- the six curve predictions of Appendix F (`exp22_curve.py` logic, extended to the Haiku and attribute-list sets), and which three sets have the most "contains" questions;
- every derived quantity listed in the request (two thirds, under a fifth, a quarter, 4–10, 5–9, within 3, 11–28, 8.3, 15.2/18.8, 33.9/24.0, 18.8/13.4, 1.8×, 2.54×, 13%).

All fixes from 08 were re-verified. No regression, apart from the partial fixes noted in I2 and I4.

---

## 1. Problems

### WRONG

**W1. Table `tab:sources`, row "by Claude Haiku 5.5", Q/s. = 5.5.**
The value is 10,896 questions / 2,000 sentences = **5.448, so 5.4**. `runs/exp25/H6_s*.json` stores `q_per_sentence` already rounded to 5.45, and the paper rounded that a second time. Source: recomputed from `CMM/runs/exp25/qa_H6.jsonl`. `CMM/docs/exp25-generator.md` ("문장당 질문 5.45개") carries the same double rounding.

**W2. Table `tab:sources`, row "Attribute list, 6", Q/s. = 5.7.**
The value is 11,298 / 2,000 = **5.649, so 5.6**. This is the same double rounding: `runs/exp24/S6_s*.json` stores 5.65. Source: recomputed from `CMM/runs/exp24/qa_S6.jsonl`. `CMM/docs/exp24-schema.md` ("문장당 질문 5.65개") has the same rounding.

### INCONSISTENT / SCOPE

**I1. Line 354: "(Figure~\ref{fig:targets}; the two seeds differ by at most 1.5 points)".**
- For 0.8B this is true. The largest seed difference is 1.5, on the repeated question.
- Figure 1 and its caption now also show **2B as a mean of two seeds**, and the 2B seeds differ by more:
  - k = 4: **2.55** (77.75 vs 80.30);
  - k = 2: 2.05 (72.45 vs 70.40);
  - k = 1: 1.7 (55.95 vs 57.65).
- Source: `CMM/results/exp20_targets.json` `m2b_*` `per_seed`.
- Fix: "the 0.8B seeds differ by at most 1.5 points (2B: at most 2.6)".

**I2. Limitations line 439: "Our memories are 0.8B models (2B and 4B in \S\ref{sec:why})".**
- This is a partial fix of 08 W3. The exploratory 2B memory of Appendix F (line 566) is a 2B memory outside §5. Source: `CMM/docs/exp17-hoh.md`, section "v3.23 결과", 2B with untargeted questions 47.4 / 47.1 vs 0.8B 44.0 / 38.3.
- Fix: "(2B and 4B in \S\ref{sec:why}, 2B also in an exploratory run in Appendix~\ref{app:more})".

**I3. Conclusion line 435: "A question-trained memory pays off mainly when the attributes users will ask are known in advance."**
- In §5 and the Discussion (lines 374, 408), knowing the *commonly asked attributes* in advance (the list of 50) recovers only 52.4%. That is under a fifth of the untargeted-to-targeted gap.
- Only the per-sentence attribute name recovers two thirds of the gap (67.8%).
- As written, the Conclusion reads as the list case. No HoH-QA system was run with attribute-name memories, so "pays off" in the system sense is also an extrapolation.
- Sources: `CMM/runs/exp24/S6_s*.json` (51.8, 52.9), `CMM/runs/exp23/A6_s*.json` (68.5, 67.05).
- Fix: "... mainly when it is known which attribute of each document will be asked".

**I4. Line 486 "Table~\ref{tab:candidates} lists every other configuration we evaluated on HoH-QA" and the Table `tab:candidates` caption "Every other configuration evaluated on HoH-QA".**
This was carried over from 08 I5. The untargeted-6 memory on the date-filtered store is now in the text (line 305, 68.3). These evaluated HoH-QA runs are still in no table or text:

| Run | New / retention | Source (`CMM/docs/exp17-hoh.md`) |
|---|---|---|
| M on the date-filtered store | 70.3 / 75.4 (−6.2 [−8.3, −4.1] vs the filtered store) | "거른 저장소 위의 M" |
| Change-span memory, J on the filtered store | 63.9 / 67.0 | v3.19 table |
| Change-span memory, 0.8B system | 51.2 / 53.3 | v3.19 table |
| Mix-review memory + M | 49.8 / 76.4 | v3.22 "참고" |
| Untargeted-6 memory, 0.8B system | 36.3 / 63.3 | v3.16/v3.18 table |

Either add these runs or soften "every" to "the other configurations".

### MINOR (wording; the arithmetic holds)

**M1. Line 374: "contains only 30\% of the tested attributes".**
- The 29.8% counts only exact matches after lowercasing. Synonymous names are not counted (`CMM/docs/exp24-schema.md`, "뜻이 같은 다른 이름은 세지 않았다"; `CMM/runs/exp24/schema.json` `test_attr_in_list_exact` 29.8).
- 30% is therefore a lower bound. Suggest "contains, word for word, only 30\%".

**M2. The same 5.6-point gain of the attribute list is reported as two fractions with different reference gaps.**
- §5, line 374: "a quarter of the way from untargeted questions to the attribute name". 5.6 / 21.0 = 0.27.
- Discussion, line 408: "under a fifth" of the gap from untargeted to targeted questions. 5.6 / 31.4 = 0.18.
- Both are correct. A reader comparing them may still think they contradict each other. Name the reference gap in each, or use one of the two.

**M3. Appendix B, line 477: "written by Qwen3.5-9B with thinking off and greedy decoding".**
- `gen_batches` reruns sentences whose output failed parsing or the filters, up to twice, with sampling (T = 0.7, top-p 0.9). Sources: `CMM/exp16_evolving.py` `gen_batches`; the `sample=attempt > 0` calls in `exp22_exhaustive.py`, `exp23_targeting.py` and `exp24_schema.py`.
- How many sentences got their questions from a sampled retry, from the generation logs:

| Question set | Greedy | Sampled retry | Log |
|---|---|---|---|
| Attribute name | 1,947 | 31 | `logs/exp23/attr.log` |
| Per fact | 1,992 | 3 | `logs/exp22/gen.log` |
| Attribute list | 1,994 | 5 | `logs/exp24/schema.log` |

- Suggest "greedy decoding, with sampled retries for the 0.2–1.6\% of sentences whose output failed the filters".

---

## 2. What was checked

Status: OK, W, I, M (see above). Unless marked, the values are two-seed means.

### Table `tab:sources` (all over 2,000 sentences) and §5 text

| Row | Q/s. | Hit | Aim/s. | Acc. | FLOPs | Source | Status |
|---|---|---|---|---|---|---|---|
| Untargeted, 6 | 5.54 | 54.22 | 0.656 | (47.4+46.1)/2 = 46.75 | 1.4476/1.7116 = 0.846 | runs/exp22/U6_s*.json ×1997/2000 | OK |
| by Claude Haiku 5.5 | **5.448** | 64.75 | 0.6995 | (46.85+48.0)/2 = 47.43 | 1.4977/1.7116 = 0.875 | qa_H6.jsonl, H6_s*.json | **W1** |
| Untargeted, 12 | 10.204 | 68.4 | 1.165 | (50.5+51.25)/2 = 50.88 | 1.431 | U12_s*.json | OK |
| Attribute list, 6 | **5.649** | 62.25 (half-even → 62.2) | 1.026 | (51.8+52.9)/2 = 52.35 | 1.5048/1.7116 = 0.879 | qa_S6.jsonl, S6_s*.json | **W2** |
| Per fact, 4 each | 18.807 | 62.8 | 2.386 | (63.1+64.3)/2 = 63.7 | 4.351/1.7116 = 2.542 | qa_F.jsonl, F_s*.json | OK |
| Attribute name, 6 | 5.6145 | 73.15 | 3.927 | (68.5+67.05)/2 = 67.78 | 0.899 | qa_A6.jsonl, A6_s*.json | OK |
| Targeted (oracle) | 6.0 | 100 | 6.0 | (78.55+77.9)/2 = 78.23 | 1.00 | runs/exp20/k6_s*.json | OK |

| Line | Claim | Check | Status |
|---|---|---|---|
| 371 | 46.8; 47.4 (Haiku, same prompt); 50.9 | above; exp25 prompt = exp17 unaware prompt | OK |
| 372 | 63.7, 18.8 q/s, 2.54×; 62.8 vs 68.4; 2.4 vs 1.2; "1.8 times as many" | 18.8/10.2 = 1.84 | OK |
| 373 | 67.8 with six questions | A6 | OK |
| 374 | 50 names; "only 30%"; 52.4; "a quarter of the way" | schema.json 29.8 (exact match); 5.6/21.0 = 0.27 | OK (M1, M2) |
| 375 | other half 8.6 / 8.5 in two seeds; 9.0 for k = 0 | runs/exp23/T50_s0/s1 `by_group.k0` | OK |
| 377 | within 3 for the top three; "5–9" for the other three; "4–10" for §4 | gaps A6 +0.3, F −2.8, U12 −0.2; U6 +5.4, Haiku +9.1, list +7.2; §4 3.7–10.0. Top three by "contains" mean count: A6 4.71, F 3.41, U12 1.75 (then list 1.44, U6 1.06, Haiku 0.89) | OK |
| 396 caption | two seeds; top six without the test answer; Hit definition; 9B except one row | runs; same_ans | OK |

### §5 other numbers, Figure 1

| Line | Claim | Source | Status |
|---|---|---|---|
| 349 | 0.8B and 2B two-seed means; hollow and orange repeat markers | exp20_targets.json; fig_targets.py (orange filled diamond for 0.8B, hollow triangles for 2B); PDF regenerated 08:41, after the results | OK |
| 354 | 9.0, 44.3, 63.3, 74.6, 78.2 | 8.98, 44.30, 63.25, 74.62, 78.22 | OK |
| 354 | seeds differ ≤ 1.5 | 0.8B max 1.5 (rep6); 2B max 2.55 | I1 |
| 355 | 59.5; +15.2 over k = 1; −18.8 vs k = 6 | 59.45 − 44.30 = 15.15; 78.22 − 59.45 = 18.77 | OK |
| 356 | trained questions 95.7–99.7% | 95.72 (k0) … 99.65 (rep6); 2B also within range | OK |
| 357 | k = 6 costs 13% more than k = 0 | 1.7116 / 1.5113 = 1.133 | OK |
| 358 | 2B: +24.0 (k = 1 → 6), variety over repetition +13.4; "mostly at small k" | 80.83 − 56.80 = 24.03; 80.83 − 67.45 = 13.38; 2B − 0.8B by k = 0, 1, 2, 4, 6: +6.8, +12.5, +8.2, +4.4, +2.6 | OK (4B skipped) |
| 362 | 434 sentences: 25.0, 38.9, 49.9, 54.5; repeated 35.7; 0.3 and 0.5 give the same pattern | results/exp20_similarity_jaccard.json (seed mean) | OK |
| 363 | 313 sentences: 56.1, 72.7, 81.0; +8.3; 11–28 within bins | exp20_similarity.json; 10.9, 22.3, 28.3, 11.3 | OK |

### Appendix F (new or changed paragraphs) and Table `tab:mquake_more`

| Line | Claim | Source | Status |
|---|---|---|---|
| 557-558 | α = 0.6: 65.0 / 88.7; α = 0.8: 85.5 / 65.9; 17.5% | results/exp21_robust.json mergeft_a0.6, a0.8 | OK |
| 561 | caption: one seed | exp21 | OK |
| 576 | "contains" count; 3 and 5 interpolated; > 6 treated as 6 | exp22_curve.py | OK |
| 577 | predictions 41.3, 38.3, 51.1, 45.2, 66.5, 67.5; measured 46.8, 47.4, 50.9, 52.4, 63.7, 67.8 (order of the table) | recomputed (41.31, 38.29, 51.10, 45.19, 66.47, 67.47); exp22_curve.json; docs/exp24, exp25 | OK |
| 578 | 28.7% none / 44.0% one of 11,765; twelve 17.7 / 29.3; predictions 40.1, 51.1, about 78; vs 33–36, 41–47, 72–73 | results/exp20_curve_prediction.json (re-weighted with the two-seed curve: 40.09, 51.05); exp17-hoh.md v3.16/v3.18 (36.3/33.3), v3.21 (47.4/41.1), 72.7/71.6 | OK |
| 581-583 | thresholds 0.3/0.4/0.5 rows; embedding bins 49.0/82.5/91.2/98.0 vs 38.1/60.2/62.9/86.7; 516 on the filter scale | exp20_similarity*.json; 08 I3 | OK |
| 566-573 | 2B +3–9; readers 38.1→70.1 / 76.7 and 50.1→72.0 / 78.5; J at 0.5/1/2× 42.5, 74.5, 78.7; 59.6 / 59.8 / 51.0; 72.4 vs 67.4 | 08 (unchanged) | OK |

### Table `tab:hoh` new rows and §4.2

| Line | Claim | Source | Status |
|---|---|---|---|
| 282 | 9B + date filtering 76.6 / 2.3 / 76.7 / 75.0 | exp17-hoh.md v3.17 table | OK |
| 283 | check + date filtering 80.4 / 1.8 / 78.3 / 77.7 | same | OK |
| 292 | 77.9 with dated notes; above clean store 75.3; 647 valid sentences removed | v3.17 table; review item 1 ("지금 유효한 문장 647개") | OK |
| 293 | 80.7, +2.8 [+1.3, +4.4] | v3.17 판정 1 | OK |
| 294 | "smaller gain on top of date filtering" | +3.8 vs +25.6 | OK |
| 286 | caption: three seeds, only the last two rows use dates | v3.17 (seed 3개) | OK |
| 496 | row E "71% (45% without it)" | exp17-hoh.md 후보 E table (71.0 vs Mix-review + reading 45.0) | OK |
| 498, 502 | rows I and M wording (08 U2, I1) | fixed | OK |
| 486, 505 | "every other configuration" | runs listed in I4 missing | I4 |

### Abstract, Introduction, contributions

| Line | Claim | Status |
|---|---|---|
| 47-53 | abstract is 200 words (`wc`, the limit exactly) | OK |
| 50, 74-76 | 2.4–7.3 over five merges; 58.0 vs 93.4; 53.1; 19.8; 97.4 at 28.5% | OK |
| 51, 82-83 | 47.1 → 72.7 (oracle); best memories 52.7–57.7, retention −0.5 / −2.2 (76.9, 75.2 vs 77.4); date filtering 76.6 | OK |
| 52, 85 | 9.0 → 78.2; repeated 59.5; low-overlap subset | OK |
| 52, 86 | attribute name 67.8; list 52.4; untargeted 46.8; per fact 63.7 with 18.8 q/s | OK |
| 91 | old value on "a fifth" of changed sub-questions | 19.8% | OK |
| 92 | below date filtering even with targeted questions | 72.7 < 76.6 | OK |

### Discussion, Conclusion, Limitations

| Line | Claim | Check | Status |
|---|---|---|---|
| 407 | 2% per query; 47.1 → 72.7; below date filtering | 8.6e10 / 4.1e12; 72.7 < 76.6 | OK |
| 408 | attribute name closes two thirds; list under a fifth | (67.8 − 46.8) / (78.2 − 46.8) = 0.669; 5.6 / 31.4 = 0.178 | OK (M2) |
| 413 | date filtering beat every memory | 76.6 > 72.7, 57.7, 68.3, 70.3 | OK |
| 433-434 | merging kept old values; reading fixed some; replay fixed them; several distinct paraphrases | Tables 1 and 4, Fig. 1 | OK |
| 435 | "pays off mainly when the attributes users will ask are known in advance" | list 52.4 vs per-sentence name 67.8 | I3 |
| 439 | memory sizes | Appendix F 2B omitted | I2 |
| 439 | Haiku sampled, same accuracy in one control | 47.4 vs 46.8 (pre-registered ±5); default sampling, thinking off (docs/exp25) | OK |
| 439 | k = 1 → 6 gain 33.9, 24.0 (17.8 skipped); variety 18.8, 13.4 (9.8 skipped) | 78.22 − 44.30 = 33.92; 24.03; 18.77; 13.38 | OK |
| 442 | attribute names are a per-sentence oracle | exp23 extracts from the test question | OK |
| 443 | one seed: Tables 1 and 7, 4B; two seeds: Fig. 1 (0.8B, 2B), Table 4 | all Table 4 rows and 2B points have s0 and s1 | OK |

### Appendix B prompts for the new question sets

| Set | Check | Status |
|---|---|---|
| Per fact | text = `exp22_exhaustive.prompt_f` (four questions per fact, shortest phrase) | OK |
| Attribute name | naming prompt = `exp23_targeting.p_attr` (examples elided); question prompt = `p_q` | OK |
| Attribute list | `exp24_schema.p_schema`; 6,999 log questions, 3,468 names, top 50 cover 31.6% (`runs/exp24/schema.json`) | OK |
| Haiku | same untargeted prompt (`exp25_generator.prompt`), thinking disabled, default sampling | OK |
| All | "greedy decoding" | sampled retries exist | M3 |
