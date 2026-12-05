# 10 Area chair: final pre-submission read and copy edit

Written 2026-12-03 06:45 KST.

**What I read**
- `paper/main.tex` (584 lines), skipping the `\note{}` blocks.
- The clean PDF `/tmp/cmm_clean/main.pdf`. Its source is identical to `main.tex` except for `\notesfalse` (checked with diff). It has 14 pages and the body ends at the bottom of page 8.
- All body pages rendered at 80 dpi; Figure 1, Table 3 and Table 4 at 200 and 400 dpi.
- Critiques 05, 08 and 09.

**What I checked against the experiment repo** (`Correctable-Memory-as-a-Model`)
- The new material, against the run files `runs/exp22/*`, `runs/exp23/*`, `runs/exp24/*`, `runs/exp25/*`, `results/exp22_curve.json` and the matching code.
- The design notes `docs/exp22`, `exp23`, `exp24` and `exp25`.

**Conventions**
- "tex NNN" is a `main.tex` line. "l. NNN" is the review line number printed in the clean PDF.
- Table and figure numbers follow the PDF:
  - Table 1: MQuAKE
  - Table 2: HoH, targeted
  - Table 3: HoH, untargeted
  - Table 4: question sets
  - Table 5: HoH candidates
  - Table 6: more MQuAKE rows
- Word deltas count whitespace-separated tokens.

**Constraints that every fix below respects**
- The abstract is exactly **200 words**, so abstract edits must be word-neutral.
- The body has **zero spare lines**: the Conclusion's last line is the last line of page 8, right column (l. 659). Section 5 of this report pairs every addition with a cut.

**Numbers in the new material that I recomputed and found correct**
- Table 4, all cells:
  - U6: 47.4/46.1 → 46.8
  - U12: 50.5/51.25 → 50.9
  - Per fact: 63.1/64.3 → 63.7; 18.8 Q/s.; 62.8 Hit; 2.39 Aim/s.; 4.351/1.712 = 2.54
  - Attribute name: 68.5/67.05 → 67.8; Aim/s. 3.93 over 2,000
  - Field list: 51.8/52.9 → 52.4; 1.03; 0.88
  - Haiku: 46.85; Hit 64.8; FLOPs 0.875
  - Oracle: 78.55/77.9 → 78.2
- "A quarter of the way" in §5: 5.6/21.0 = 0.27.
- "Within 3 points" (−0.2, −2.8, +0.3) and "5–9 points low" (5.5, 8.6, 7.2) in the curve sentence.
- "4–10 points below" (3.8–10.0).
- The 8.3-point and "11–28 within each bin" (10.9, 22.3, 28.3, 11.3) figures.
- "2B in two experiments".
- "1.8 times the FLOPs".
- The abstract's 52.7–57.7% and 0.5–2.2 points.

The problems are elsewhere: in how these numbers are described and connected.

---

## 1. Findings, ordered by importance

### 1. The Discussion's "a quarter of it" contradicts §5, and "the gap" there points at a gap that was never measured [consistency, clarity, claim]

**Where:** Discussion, tex 408, l. 579–583. The sentence is: "knowing each sentence's tested attribute recovered most of the gap, but a list of commonly asked fields recovered a quarter of it (Table 4)."

**What is wrong**
- §5 (tex 374, l. 544–545) defines the quarter as "a quarter of the way from untargeted questions **to the attribute name**":
  - (52.4 − 46.8) / (67.8 − 46.8) = 0.27.
- In the Discussion, "it" is the same gap that the attribute name "recovered most of". That can only be the gap from untargeted to oracle questions. Against that gap:
  - the attribute name recovers (67.8 − 46.8) / (78.2 − 46.8) = **0.67**;
  - the field list recovers 5.6 / 31.4 = **0.18, not a quarter**.
- The paragraph opens with HoH system numbers (47.1 → 72.7). A first reader will therefore take "the gap" to mean the HoH system gap. No HoH system was ever run with attribute-name or field-list questions.

**Replacement** (+3 words):
> "Our targeted questions used the answer itself, which no deployment has; knowing each sentence's tested attribute closed two thirds of the gap from untargeted to targeted questions, a list of commonly asked attributes under a fifth (Table 4)."

If room allows, add "on the sentences of Table 4," after "has;" and drop the final "(Table 4)" (+4 more words). It tells the reader that this is the controlled set, not the HoH system.

### 2. The curve-prediction sentence in §5 says "predicts" for a fit whose errors run in opposite directions, and gives an untested cause [claim, clarity]

**Where:** tex 377, l. 553–560.

**What is wrong**
- *Wrong direction.* On the 2,000 sentences, the curve **under**-predicts the three low-aim sets (U6, Haiku, field list) by 5–9 points. On the §4 memories it **over**-predicts the same kind of set (six untargeted questions) by 4–7 points. Either set of errors alone is fine. Together they show that the count of answer-containing questions does not carry accuracy from one setting to the other.
- *Untested cause.* The appositive "which hold six times as many sentences" presents a cause that was not tested. The §4 memories also differ in two other ways:
  - their training mix includes reading examples, while §5 has none (tex 342);
  - the test is different: "Known" counts development questions on old values and on unchanged facts, while §5 tests the HoH question about an unchanged-fact sentence.
- *Inaccurate method description.* "Weighting the curve by each set's number of …" does not describe the method. Appendix F reads the curve at each sentence's count and averages. As written, the sentence needs a second reading.
- *A likely reason for the under-prediction (for the authors, not for the paper).* The k = 0 point of the curve (9.0%) was built from questions whose answers neither contain **nor are contained in** the tested answer (tex 341). The prediction reads every sentence with zero *containing* questions at that k = 0 value, even when the sentence has questions whose answers are contained in the tested answer. Sentences with such partial matches are therefore under-predicted.

**Replacement** (−15 words):
> "Reading the curve at each sentence's number of training questions whose answer contains the tested answer comes within 3 points for the three non-oracle sets of Table 4 with the most such questions but underestimates the other three by 5–9 points, and overestimates what the memories of §4 knew by 4–10 (Appendix F)."

### 3. Table 3 sticks about 12 mm into the right margin; Tables 1 and 6 also overflow [format]

**Where:** `main.log` reports three overfull boxes:
- Overfull \hbox 35.6 pt at tex 310–325 (Table 3);
- 10.5 pt at tex 157–186 (Table 1, `table*`);
- 11.2 pt at tex 543–560 (Table 6).

The tables are the same in the clean build. At 200 dpi, Table 3's rules extend about 0.5 inch past its caption (page 6, right column).

**Why it matters:** ARR's format check flags content in the margins.

**Causes in Table 3**
- The spanner "Memory alone" is wider than its two columns. LaTeX widens the "Ret." column to fit it, which is why there is a visible gap between New and Ret.
- The row label "Untargeted, 12, change-span, thr." is long.

**Fix (no vertical cost)**
- Table 3:
  - spanner → `Alone` (the caption already says "Memory alone: the updated memory without notes"; change it to "Alone: …");
  - last row label → `Untargeted, 12, (i)+(ii)` (the caption already says the row uses (i), (ii) and (iv)).
- Table 1: `Outdated ($\theta_0$), reading, told to follow notes` → `Outdated ($\theta_0$), reading, follow notes`; `\quad $\alpha=1$ (fine-tuning on the changes only)$^\dagger$` → `\quad $\alpha=1$ (changes only)$^\dagger$`.
- Table 6: `Fine-tuning on changes, ten batches` → `Changes only, ten batches`; or set `\setlength{\tabcolsep}{2pt}`.

### 4. "Hit" is described one way in the caption, computed another way, and a third rule is used two paragraphs later [consistency, clarity]

**Where:** Table 4 caption (tex 396); §4.3 (tex 332, "has exactly the tested answer"); §5 curve sentence and Appendix F (tex 377, 575, "contains the tested answer").

**What the code does:** `same_ans` in `exp22_exhaustive.py:26` and `exp23_targeting.py:24` counts a question only if its answer has **the same word set** as the tested answer, with articles removed.

**What the caption says:** "whose answer has the tested answer's words". A reader takes that as containment, which is the looser rule.

**The visible result for a careful reader:** Under one reading of Hit, Claude Haiku beats Qwen by 10.6 points (64.8 against 54.2). Yet Appendix F predicts *lower* accuracy for Haiku (38.3 against 41.3). This is because Haiku writes exact answers and Qwen writes longer ones that contain the tested answer. The paper never says that the two numbers use different rules.

**Fix (0 words)**
- Caption: "Hit: % of sentences with a question whose answer has the same words as the tested answer (case and articles ignored)".
- Appendix F (tex 575): "we count the training questions whose answer contains the tested answer (looser than Hit in Table 4)" (+5 words, appendix, so free).

### 5. The Conclusion overstates two of its three sentences against the body [consistency, claim]

**Where:** tex 433–435, l. 652–659.

**What is wrong**
- *Sentence 1:* "Neither merging nor reading made an outdated small-model memory give the new values". §3.2 reports that the reading memory gives the new value on 72.4% of changed hops, and the questioner reaches 58.0%. Reading made it give *some* of the new values.
- *Sentence 2:* "an updated memory helped mainly when its training questions **targeted the tested attributes**". On HoH-QA the targeted questions were written **from the test answer**. Contribution bullet 2 and §4.1 say exactly this. Attribute-level targeting was tested only on the controlled 2,000-sentence set, never on HoH-QA.

**Replacement** (+4 words):
> "Merging kept an outdated small-model memory's old values, reading fixed only some, and training with replay fixed them. On real changes, an updated memory helped mainly when its training questions were written from the tested answers, and each tested attribute needed several distinct paraphrases. A question-trained memory pays off mainly when the attributes users will ask are known in advance."

**Budget note:** the last line of the Conclusion (l. 659) is about 60% full, so +4 words can push the body onto page 9. Apply this edit only together with cut K3 or K4 from section 5.

### 6. The half/half transfer result supports less than "the cost is paid per sentence" [claim]

**Where:** tex 375, l. 545–552.

**What is wrong**
- *One seed.* Only `runs/exp23/T50_s0.json` exists. It is compared with the two-seed mean of 9.0%, while seeds differ by up to 1.5 points (§5). Neither the sentence nor the Limitations says it is one seed.
- *Attributes are not shared.* Allen-Zhu & Li's transfer ran within six attribute types that every person shares. HoH attributes vary widely: 3,468 distinct attribute names among 6,999 questions, and the 50 most frequent cover only 31.6% (`docs/exp24-schema.md`). Most k = 0 sentences therefore have a tested attribute that no k = 6 sentence trained on. The null result may reflect that, not a per-sentence cost in general.

**Replacement** (+7 words):
> "… the second half answers 8.6% (one seed), as when no sentence gets any (9.0%); where tested attributes vary across sentences, as in HoH, the cost is paid per sentence."

Also add the run to the Limitations (item 9).

### 7. "accuracy follows the latter" (per-fact condition) is read off one pair that differs in question count [claim]

**Where:** tex 372, l. 534–537.

**What is wrong**
- *Confound.* Per-fact generation aims 2.4 questions at the tested answer against 1.2 for twelve untargeted questions. But it also trains on 18.8 questions per sentence against 10.2, which is 1.8 times as many and 2.54 times the oracle FLOPs.
- *A pair that goes the other way.* The field list (Aim/s. 1.0, 52.4%) is more accurate than twelve untargeted questions (Aim/s. 1.2, 50.9%). This is within seed noise, but it does not follow the "aim" ordering.
- *Better evidence the paper does not use.* The Haiku row covers more sentences than Qwen at the same aim (64.8 against 54.2 Hit; 0.7 Aim/s. each) and reaches the same accuracy. It supports "aim, not coverage" without the confound, and costs only a clause.

**Replacement, short** (+6 words):
> "… but aims more questions at it (2.4 against 1.2), and is more accurate, though with 1.8 times as many questions."

**Replacement, stronger** (+14 words): "… but aims more questions at it (2.4 against 1.2) and is more accurate; Claude Haiku's questions cover more sentences than Qwen's at the same aim and are not." Use this one only if K5 or K6 is taken.

### 8. Appendix F says smaller readers are hurt more and helped more; the 4B reader contradicts both halves [consistency]

**Where:** tex 566, l. 1161–1166. The sentence is: "With smaller readers the outdated store hurts more and the targeted memory helps more: … 38.1% to 70.1% for Qwen3.5-2B and from 50.1% to 72.0% for Qwen3.5-4B".

**What is wrong:** the 9B reader (Table 2) goes from 47.1% to 72.7%, a gain of 25.6.
- The 4B reader starts *higher* than the 9B one (50.1 > 47.1), so the store hurts it less.
- It gains *less* (21.9 < 25.6).
- Only the 2B reader fits the sentence (`docs/exp17-hoh.md` v3.11).

**Replacement** (appendix, free):
> "With the 2B reader the outdated store hurts more and the targeted memory helps more (new-value accuracy 38.1% to 70.1% with the evidence check); the 4B reader behaves like the 9B one (50.1% to 72.0%)."

### 9. The Limitations' seed list and generator sentence do not match the tables [consistency]

**Where:** tex 439–443, l. 661–683.

**What is wrong**
- *"Several numbers come from one seed (Table 1, the 2B memory) or two (the 0.8B memory in Figure 1)."* This omits three things:
  - Table 6, whose caption says one seed;
  - the half/half run (one seed);
  - the Claude Haiku row (one seed);
  - and Table 4's other rows are two-seed, so it belongs in the "two" list.
- *"Claude Haiku 5.5 gave the same result in one control."* The control was:
  - one seed, one condition (six untargeted questions);
  - with different sampling: Haiku used its default sampling with thinking off, while Qwen was greedy (`docs/exp25-generator.md`);
  - with Hit 10.6 points higher.
  The same *accuracy* is what it showed.
- *"we use them only to bound what a memory can contribute."* §5 also uses targeted paraphrases as the manipulated variable k.

**Replacements** (Limitations does not count toward the page limit, so these are free)
- "Several numbers come from one seed (Tables 1 and 6, the 2B memory, the half/half run and the Claude Haiku row) or two (Figure 1 and Table 4 for the 0.8B memory)".
- "(Claude Haiku 5.5, sampled rather than greedy, gave the same accuracy in one single-seed control)".
- "we use them to bound what a memory can contribute and, in §5, as the varied quantity".

### 10. §4.1's 81.2% looks like the same system as Table 2's 72.7%, but it ran on a smaller initial memory [clarity, which data/memory]

**Where:** tex 247, l. 370–374; also Appendix C, tex 484.

**What is wrong:** the sentence says "with this update the check reached 81.2% new-value accuracy against 62.0% for training with replay (development questions; Appendix C)". A reader who sees Table 2 a page later reads 72.7% for "the check" and suspects a large dev/test gap. In fact the 81.2% run (exp17 v3.9) used the **small initial memory** (six months, development questions, seed 0), not the 11,800-sentence one.

**Replacement** (+3 words): "(development questions, smaller initial memory; Appendix C)". Say the same in Appendix C.

### 11. Contribution bullet 4 and Appendix F still claim completeness the appendices do not have [claim]

**Where:** tex 94, l. 115–120 ("report the configurations we tried for each comparison, including rejected ones"); tex 536, l. 1149 ("Table 6 lists the MQuAKE rows not shown in Table 1").

**What is missing:** 08 I5 listed evaluated runs that appear nowhere:
- the 11.6% budget (replay 96.3 / 97.4 against continued training 94.6 / 97.1);
- the 3,000-edit and 6,334-edit splits;
- M on the date-filtered store (70.3 / 75.4);
- the change-span memory on the filtered store;
- the untargeted memory in the 0.8B-reading system.
None of these was added.

**Also:** "(exceptions marked)" is marked only in the captions of Tables 5 and 6. No reader can check "before most comparisons".

**Replacement** (−4 words):
> "We match training FLOPs and data between training methods, wrote success criteria before most comparisons (exceptions in Tables 5 and 6), and report rejected configurations (Appendices C, F)."

In Appendix F, write "Table 6 lists further MQuAKE rows". Alternatively, add the 11.6% row: it fills the gap between the 5.8% and 28.5% budgets that §3.3 discusses.

### 12. In the field-list sentence, "their" points at the wrong sentences, and the condition has four names [clarity, consistency]

**Where:** tex 374, l. 540–545. The sentence is: "A list of the 50 attribute names most often asked about other sentences, closer to what a deployment knows, covers only 32% of their questions and gives 52.4%".

**What is wrong**
- *"their" is ambiguous.* The 31.6% is over the 6,999 *other* sentences' questions. A reader takes "their" as the 2,000 test sentences. The number that matters for these sentences is different: the tested attribute is in the list, by name, for **29.8%** of them (`docs/exp24-schema.md`).
- *Four names for one condition:*
  - "Field list" (Table 4);
  - "list of the 50 attribute names" (§5);
  - "list of common attributes" (abstract);
  - "list of commonly asked fields" (Discussion).

**Replacement** (0 words):
> "A list of the 50 attribute names most often asked about other sentences, closer to what a deployment knows, covers only 30% of tested attributes and gives 52.4%, …"

The 29.8% counts exact name matches only (synonyms not counted). Say so in Appendix F if there is room.

Use "attribute list" everywhere, including the Table 4 row label ("Attribute list, 6").

### 13. "A log of past questions did not help either" says more than the hit-rate comparison shows [claim]

**Where:** tex 334, l. 469–473; Appendix F, tex 570–572.

**What the evidence is**
- Showing *similar* logged questions gave the same hit rate as showing *random* ones (59.6 against 59.8).
- Both raised the hit rate over untargeted questions (51.0). Appendix F attributes this to "short answers" without an ablation.
- No memory was trained on these questions, so nothing is known about accuracy.

What is shown is that choosing logged questions by similarity did not help.

**Replacement** (0 words):
> "Choosing logged questions by similarity did not help either: showing the generator the most similar of HoH's questions about other sentences gave a question with the tested answer as often as showing random ones (…)."

Alternatively, move the whole paragraph to Appendix F (cut K6, about −4 lines).

### 14. Three sentences in §4.3 and §5 need a second reading [clarity]

Each replacement is the same length as the original or shorter.

- **(a) tex 363, l. 517–523.**
  - Original: "On the 313 sentences where one paraphrase is the training question nearest to the test question (Qwen3-Embedding-4B) under $k=1$, repetition and $k=6$, …"
  - Replacement: "On the 313 sentences whose nearest training question to the test question (Qwen3-Embedding-4B) is the same paraphrase under $k=1$, repetition and $k=6$, …" (0)
  - Also: the within-bin "11–28" compares different sentences in each condition. Appendix F says so; the body does not. Add "(unpaired)" after "11–28" (+1).
- **(b) tex 341, l. 479–483.** "contains" is used in two senses in one sentence: an answer containing the tested answer, and a question containing it.
  - Original: "…; no training question contains the tested answer."
  - Replacement: "…; no training question mentions the tested answer." (0)
- **(c) tex 331, l. 456–459.** "Change-span updates raise … from 20.0% to 46.3% but leave its retention at 18.6%". Retention *fell* from 25.2%, so "leave" misleads. The paragraph's claim also mixes update numbers with "before any update".
  - Replacement (−4):
  > "Much of the gap is already there before any update: a memory trained with targeted questions answers 72–73% of development questions about facts that have not changed, one with six untargeted questions 33–36%, and one with twelve 41–47%; change-span updates raise the memory's own new-value accuracy from 20.0% to 46.3% but lower its retention to 18.6% (Table 3)."

### 15. The abstract's merging clause also describes the variant that works, and one pronoun is ambiguous [claim, clarity; word-neutral]

**Where:** tex 50–51, l. 007–019.

**What is wrong**
- *Merging.* "merging in a model trained on the changes leaves accuracy on edited cases at 2.4–7.3% across five merges". Interpolating θ₀ with *a copy fine-tuned on the changes* is also merging in a model trained on the changes, and it reaches 85.8% / 79.2% (Table 1, α = 0.7). The 2.4–7.3% holds for merging a *separately trained* model, which is MeMo's way of adding a collection.
- *Pronoun.* In "…raises a 9B reader's new-value accuracy … but only when its training questions were written …", "its" refers back past "a 9B reader's" to "a memory's".

**Replacement** (net 0 words)
- "merging in a separate model trained on the changes leaves edited-case accuracy at 2.4–7.3% across five merges" (+1, −2).
- "but only when the memory's training questions were written from the test answer" (+1).

---

### Further items (lower priority)

**16. Discussion, tex 413, l. 590–593: "date filtering beat every untargeted memory without any training".**
It also beat the targeted (oracle) memory, 76.6 against 72.7 (§4.2, bullet 2). The sentence understates the result and conflicts with bullet 2's "even then less than date filtering".
Replacement (+3): "date filtering beat every memory, even the targeted one, without any training".

**17. §4.2, tex 258 and 291, l. 392–396 and 409–411: date filtering beats the clean store.**
The clean store (75.3%) is introduced as "a reference that assumes we know which sentences are outdated". Two paragraphs later, date filtering, which only guesses, beats it (76.6%). This is unexplained, and a first reader will stop here. `docs/exp17-hoh.md` (v3.17) shows the filter also removes 647 currently valid sentences. If the cause is fewer near-duplicate distractors for BM25, say so in one clause. Otherwise call the clean store "a reference", not a bound.

**18. §4.3, tex 302–303, l. 443–450: the criterion and "level with".**
- "beating every baseline, the reader alone and ClashEval's rule among them" does not say whether date filtering is a baseline. If it is, no configuration could pass.
- "level with ClashEval's rule on new values (+2.3, [0.0, +4.7])" reads oddly for a +2.3 point estimate. Use "not clearly above ClashEval's rule on new values" (0 words).
- ClashEval's own values for this memory (about 50.4 / 65.7) appear in no table.

**19. §3.2, tex 218, l. 299–302: "Training the memory on conflicting notes does teach it to prefer them (… Appendix C, row E)".**
Table 5 row E gives "New 71%" with no comparison. The run file shows 71.0 against 45.0 for the same memory without that training (`docs/exp17-hoh.md` v3.2). Put the 45.0 in row E, and cite "Table 5, row E" rather than "Appendix C" (Table 5 renders on page 13, under Appendix D).

**20. Table 4: undefined columns and missing prompts (tex 385–396; Appendix B, tex 466–476).**
- "Acc." is not defined in the caption; add "Acc.: accuracy on the held-out HoH question".
- "Aim/s." is cryptic; "Hits/s." with the Hit definition would read better.
- Appendix B has no prompts for the attribute-name, attribute-list and per-fact sets.
- It does not say how attribute names were extracted (by Qwen3.5-9B from the test question).
- It does not say that the attribute list was mined from about 7,000 other sentences' questions.
- It does not give Haiku's sampling settings.
All of this is in `exp22/23/24/25`; the appendix space is free.

**21. Intro, tex 86, l. 094–099: 52.4% and 63.7% have no reference point.**
The reader is never told that untargeted questions reach 46.8% on these sentences.
Replacement (+1): "…, but a list of the 50 most commonly asked attributes gives 52.4% (untargeted questions: 46.8%), and paraphrasing every fact of a sentence reaches 63.7% with 18.8 questions per sentence."
This replaces "uses three times as many questions and reaches 63.7%".

**22. Discussion, tex 409, l. 583–584: "Where fields are known, a timestamped structured store is the baseline to beat."**
No experiment in the paper tests a structured store. Write "would be the natural baseline" or cut it (−12 words).

**23. Discussion, tex 413, l. 595–596: "a recurrent model's state is no training-free substitute (Appendix D)".**
This rests on one model (RWKV-7 2.9B) and one way of composing states. Write "in our test, a recurrent model's state was no training-free substitute" (+3).

**24. Small mismatches.**
- 11,765 sentences (Appendix F) against 11,800 (§2.2): give the reason, presumably sentences without a tested answer.
- "1.8 times" (§4.3, with reading examples) against 1.43 / 0.85 = 1.68 (Table 4, without): name the basis once.
- Appendix E's title ("Testbeds We Tried and Dropped") does not fit its last paragraph ("Closed-book training only"), which Appendix A cites.

**25. §2.2, tex 125, l. 166–167: a redundant parenthetical.**
"(the split's edits change 1,358 facts)" repeats the previous sentence. Deleting it gives back 6 words (see cut K7).

**26. Figure 1 legend.**
- At 400 dpi, both legend handles look dashed. The white edge of the marker breaks the line, although the 0.8B curve is solid.
- The caption uses "dashed" to mean "2B not trained at k = 4".
- Draw handles without marker edges, or with `handlelength=3`.

---

## 2. Internal consistency: what I cross-checked and found consistent

**Abstract against body**
- 2.4–7.3% across five merges (Table 1).
- 58.0 against 93.4 (Table 1, §3.2).
- 97.4 (Table 1).
- 47.1 → 72.7 (Table 2).
- 52.7–57.7% with 0.5–2.2 points (Table 3: 76.9 and 75.2 against 77.4).
- 76.6 (Table 2).
- 9.0 → 78.2 and 59.5 (Figure 1).
- 67.8 and 52.4 (Table 4).

**Introduction**
- Paragraph 3 matches §3.
- Paragraph 4 matches §4 and §5. "three times as many questions": 18.8 / 6.
- "the effect holds among sentences whose paraphrases share little wording" matches the 434-sentence subset.

**Contribution bullets 1–3**
- "a fifth" = 19.8%.
- "even then less than date filtering" = 72.7 against 76.6.

**Figure 1 caption against the figure**
- Diamond and triangle.
- 2B dashed from k = 2 to k = 6.
- Two seeds and one seed.

**Table 4 caption**
- "two seeds (Haiku: one)" matches the run files.
- "of all 2,000" matches U6 (5.54), attribute name (3.93) and per fact (18.81).

**Table 2 caption**
- "only the last two rows use dates" holds.

**Table 3 caption**
- "(i)–(iii) cumulatively", and "(i), (ii) and (iv)" for the last row: hold.

**Table 5 row M**
- "Best within one point of retention 52.7%" matches §4.3.

**References**
- Every `\ref` lands on content that contains what the sentence says:
  - Appendix A: FLOPs.
  - Appendix B: questioner prompt.
  - Appendix C: HoH filtering, 81.2 / 62.0, row E.
  - Appendix D: recurrent state.
  - Appendix E: dropped testbeds and closed-book training.
  - Appendix F: 5.8% and ten batches; past questions; thresholds 0.3 and 0.5; embedding bins; curve prediction.
  - Table 6: α = 0.6 and 0.8.
  - Table 2 caption "(§2)": retention.
- Two exceptions:
  - "Appendix C, row E" lands on a table that renders under Appendix D (item 19);
  - "Table 6 lists the MQuAKE rows not shown in Table 1" is not complete (item 11).

---

## 3. Page budget

**Current state:** the body ends on the last line of page 8, right column (l. 659), so there is no slack. Figures and tables float at page tops on pages 4–7. A cut on page 8 cannot move a float, so cuts on page 8 are the safest.

### 3.1 Additions proposed above (body only)

| Item | Where | Words | Line risk |
|---|---|---|---|
| 1 | Discussion paragraph 1 | +3 | 0 to +1 (last line l. 589 holds only "ories.") |
| 2 | §5 curve sentence | −15 | −1 to −2 |
| 5 | Conclusion | +4 | **+1 (pushes the body to page 9 unless paired with K3 or K4)** |
| 6 | §5 cost paragraph | +7 | +1 |
| 7 (short) | same paragraph | +6 | together with item 6, +1 to +2; partly offset by item 2 in the next paragraph |
| 10 | §4.1 | +3 | 0 to +1 (l. 374 is about 70% full) |
| 11 | bullet 4 | −4 | −1 (l. 120 holds "dices C, F).") |
| 12, 13, 14(a), 14(b), 15 | various | 0 | 0 |
| 14(c) | §4.3 | −4 | 0 |
| 16 | Discussion paragraph 2 | +3 | 0 to +1 |
| 21 | Intro paragraph 4 | +1 | 0 |

The net is about +4 words. Because the additions are spread over several paragraphs, the worst case is **+4 lines** and the expected case +2.

### 3.2 Cuts with zero or near-zero content loss

Each of K1–K4 trims a paragraph whose last line holds one or two words, so a few words free a whole line.

| # | Cut | Saves |
|---|---|---|
| K1 | §3.2 paragraph 2 (last line l. 306 = "orization."): "here we measure the effect against the same model before memorization" → "here we compare with the same model before memorization" | 1 line |
| K2 | §3.2 paragraph 1 (last line l. 290 = "hop accuracy."): "missing 27.6% of the changed hops costs 35 points of multi-hop accuracy" → "… costs 35 points" | 1 line |
| K3 | §5 last paragraph (last line l. 573 = "or none."): "we measure what this costs when the tested fact is unknown: a sentence's question budget is split across its facts, and the tested one receives few or none." → "we measure what this costs when the tested fact is unknown: it receives few or none of a sentence's questions." (−8 words) | 1 line, on page 8 |
| K4 | Discussion paragraph 1 (last line l. 589 = "ories."): "we measured it only for fine-tuned memories" → "we tested only fine-tuned memories" | 1 line, on page 8 |
| K5 | §3.1, tex 200: delete "On edited cases the questioner answers 2.4% and 5.3% after linear merging and 5.0%, 3.7% and 7.3% after task arithmetic, TIES and DARE;". Start the sentence "Every MeMo-style merge keeps the old values (Table 1); DARE also lowers …". The five numbers are in Table 1, the abstract and §1. | 2 lines |
| K6 | §4.3 past-questions paragraph (tex 334, 5 lines) → append to the previous paragraph: "Choosing logged questions by similarity did not help either (Appendix F)." | 3–4 lines |
| K7 | §2.2, tex 125: delete "(the split's edits change 1,358 facts)" (item 25) | 0–1 line |

**Recommended pairing**
- Apply **K3 and K4 together with the Conclusion edit** (item 5). Both are on page 8, so they absorb it without moving any float.
- Apply **K1 and K2** for items 6, 7 and 10.
- Keep **K5 and K6** in reserve; they add about 6 lines if the reflow is unkind.
- K1–K4 lose no content.

After any edit, run `tools/clean_pages.sh` and check that "본문(결론) 끝" still reports page 8.

### 3.3 No-cost fixes

These change no body length:
- Table 3, 1 and 6 widths (item 3);
- the Table 4 caption (items 4 and 20; captions may change length but sit inside the float);
- everything in the Limitations, the appendices and the abstract (items 8, 9, 15, 19, 20).
