# 09 Reviewer 2: ARR review, claims audit and copy edit of `paper/main.tex`

Written 2026-12-03 05:24 KST.
What I read: `paper/main.tex` with the gray `\note{}` blocks ignored. `\tbdc` (the "per fact" row of Table 4) is treated as pending. I also read the clean PDF `/tmp/cmm_clean/main.pdf`, whose source differs from `main.tex` only in `\notesfalse`. I rendered every page and viewed Figure 1 and Table 4 at 200 dpi. I read the litcheck notes A1 to A6 in full where they bear on a sentence of the paper, and the earlier reviews 06 and 07.
Conventions: table and figure numbers follow the rendered PDF (Table 1 MQuAKE, Table 2 HoH targeted, Table 3 HoH untargeted, Table 4 question sources, Table 5 candidates, Table 6 more MQuAKE rows). "l. NNN" is the review line number in the clean PDF. Section numbers follow the PDF.
I do not repeat points from 06 and 07 that the current text already fixes. Some 06/07 points are still open; I repeat those only where I add something new (a specific row, a number, or a litcheck finding).

---

## 1. Review (ARR form)

### 1.1 Paper summary

The paper asks whether a MeMo-style memory can be kept correct when facts change. A MeMo-style memory is a small LM fine-tuned on generated questions and queried by a larger LLM. On MQuAKE-Remastered (one fact per sentence), merging a model trained on the changes leaves the questioner at 2.4 to 7.3% on edited cases across five merge methods. An outdated 0.8B memory that reads the current facts reaches 58.0%, against 93.4% for the pretrained model reading the same notes. Training with replay restores 97.4% at 28.5% of retraining FLOPs.
On real Wikipedia changes (HoH-QA), the memory's answers are checked against retrieved notes (the "evidence check"). This lifts a 9B reader of a store that keeps old sentences from 47.1% to 72.7% new-value accuracy, but only when the training questions were generated from the test answer (an oracle). Without the oracle the best memory reaches 52.7% at most one point of retention lost, and date filtering of the store alone reaches 76.6%.
A controlled experiment on 2,000 sentences fixes six questions per sentence and varies how many are distinct paraphrases asking for the tested attribute. Held-out accuracy goes from 9.0% to 78.2% as that number goes from 0 to 6; six copies of one question give 59.5%. The paper presents this as the reason untargeted memories fall short.

### 1.2 Strengths

1. **The paper reports its own negatives as clearly as its positives.** The oracle is named in the abstract, in §1 and in §4.1. The date-filter baseline, which beats the oracle system, is in the abstract. Every rejected HoH configuration is listed (Table 5), and so are the testbeds that were dropped (Appendix E). Few submissions disclose this much.
2. **Several controls answer the obvious alternative explanations directly:**
   - the evidence check applied to the reader's own closed-book answers (43.6%), which shows that the gain comes from the memory;
   - the clean-store reference (75.3%);
   - the repeated-question control (59.5%);
   - the "trained questions answered 95.7 to 99.7%" check;
   - the lexical-overlap subsets (Jaccard below 0.3, 0.4 and 0.5);
   - a 2B memory;
   - a replication on a disjoint sample of 900 changes and with a second initial memory.
3. **Training-cost bookkeeping is better than usual.** The update methods are compared at matched FLOPs and matched example counts (Table 1, Table 6). The 5.8% budget and the ten-batch results in Appendix F show where singling out the changes matters.
4. **The half/half transfer test (8.6% against 9.0%) is useful.** It addresses the "celebrity helps minority" objection that 06 raised (R2). The "attribute name" condition (68.5%) adds a middle point between oracle and blind generation.
5. **The practical message is useful even if the mechanism is debated.** A question-trained memory does not replace store hygiene. Updatable-memory papers should report date filtering as a baseline (§6).

### 1.3 Weaknesses, ranked by how much they would move a score

**W1. The non-oracle path for updates is not tested where it is cheapest: at update time, the changed attribute can be observed.**
HoH builds each question from a sentence pair that a Myers diff of the same article aligned (litcheck A3 §1). So the tested attribute of a change is, by construction, the part of the sentence that changed. At update time both versions are available, because the store keeps the old sentence (§2.2, l. 189–193).
The paper's only non-oracle use of this is the lexical change-span option (i) (§4.3, l. 440–445). It already lifts the memory alone from 20.0% to 46.3% new-value accuracy (Table 3). The obvious LLM version was not run: show the generator the old and the new sentence and ask for six paraphrased questions about what changed. 06 raised this as R1.1, and it is still missing.
More importantly, Table 3 never crosses the questions used in initial memorization (targeted or untargeted) with the questions used in monthly updates (targeted, change-aware or untargeted).
- New-value accuracy depends mostly on the update questions. Retention depends mostly on the initial memorization.
- §4.3 states "The bottleneck is what the initial memory knows" (l. 462). The only support is the Known column.
- Without the 2×2, a reader cannot tell how much of the 72.7 vs 52.7 gap belongs to updates and how much to initial memorization. The update part may be fixable from the diff without an oracle. The initial-memorization part is the hard limit the title promises.
- If change-aware updates on an untargeted initial memory came close to the oracle on new values, the paper's message would become "updates can be targeted from the diff; what a memory knows before any change is the limit". That claim is different from the current one and cleaner.
Needed: three rows in Table 3:
- targeted initial memory with untargeted updates;
- untargeted initial memory with targeted updates;
- untargeted initial memory with LLM change-aware updates.

**W2. The non-oracle alternatives for memorization are weaker than the systems the paper speaks about, and the decisive one is pending.**
- *Budget.* The untargeted conditions use 6 to 12 questions per sentence. MeMo trains 664,762 QA pairs for MuSiQue's 5,296 documents, about 125 per document, with a five-step pipeline: fact extraction, consolidation, verification, entity surfacing and cross-document synthesis (A1 §1.2). The paper calls its memory "MeMo-style" but never says how its question budget compares with MeMo's. A reader cannot rule out that the limit is the budget.
- *Recipe.* The memory also trains on the sentence text and on reading examples, while MeMo trains "never on source documents" (A1 §1.1). One clause in §2.1 should say how this memory differs from MeMo's.
- *Per fact (pending).* This is the only condition that spends a realistic budget without knowing the question (18.8 questions per sentence). Its Hit is 62.8% (Table 4), below untargeted-12 (68.4%). So even if its accuracy lands near untargeted-12, the cause may be that the generator does not list the tested fact, or lists it with a different answer span, rather than the number of paraphrases. Mecklenburg et al.'s own figures show fact-based and token-based generation roughly equal at matched data size (A5 §3, their §7: "token-based scaling experiments in disguise"). The framing of §1 paragraph 4, §5 and §6 should be written so that it holds for either outcome.
- *Attribute name.* §6 (l. 589–593) presents the attribute-name condition (68.5%) as the deployable path ("a fixed set of fields per entity"). But each sentence's attribute name was extracted from that sentence's own test question (Limitations, l. 679–681). A schema tells you which fields exist, not which one will be asked of a given sentence. The deployable version is "six questions for every schema field the sentence states", and its cost multiplies like per-fact generation.
  - So "recovered most of the gap" holds for a per-sentence oracle on the attribute, not for a schema.
  - The Hit definition is not stated (exact string after normalization?). Attribute-name questions contain the tested answer in only 73.2% of sentences although the generator was told the attribute, which suggests answer-span mismatches inflate the misses.

**W3. "Distinct paraphrases" is only part of the effect: about half of it is the number of targeted questions, and nearest-question similarity accounts for more than half of the advantage of variety over repetition.**
Figure 1's own numbers split the effect of k into two steps:
- from k=1 (44.3) to one question repeated six times (59.5): +15.2, with more exposures and the same wording;
- from repetition to k=6 (78.2): +18.7, from variety.
The embedding-matched subset (§5, l. 534–539) is the cleanest control the paper has. Of the 313 sentences, those where the same paraphrase is the nearest training question to the test question under k=1, repetition and k=6, the paper reports 56.1, 72.7 and 81.0. There, variety adds only +8.3 over repetition, less than half of the full-set 18.7, while exposure adds +16.6.
The text reports these numbers without saying what they imply. "Paraphrases close to the test question help, but they do not account for the effect of k" (l. 527) is true of the k=1 to k=6 rise. It is not true of the variety-over-repetition contrast that the abstract's last sentence and the Conclusion lean on. The lexical subset (Jaccard below 0.4) keeps an 18.8-point advantage, so lexical overlap is not the explanation; semantic nearness partly is.
Wording affected:
- abstract, last sentence;
- contribution bullet 3;
- the §5 title "An Asked Attribute Needs Several Paraphrases";
- the Conclusion's "because each needs several distinct paraphrases".
All four should say "several training questions asking for it, ideally distinct". Report variety over repetition in bins of maximum embedding similarity on all 2,000 sentences.
A related problem is the half/half transfer test (l. 562–567). HoH attributes vary widely across sentences. Allen-Zhu & Li's transfer was within six shared attribute types (A2 §1). The paper does not say whether the two halves share attribute names. "So the cost is paid per sentence" is a general statement resting on one split with unmatched attribute types.

**W4. Related work is misrepresented in four places, and one in-text "same behavior" claim is a different phenomenon.** This was checked against litcheck.
- **(a) Knowledge conflicts.** §7 (l. 645–647) says "Readers and LLMs often favor memorized knowledge over contradicting context (Longpre; Xie; ClashEval)".
  - ClashEval's headline finding is the opposite: GPT-4o adopts incorrect context over a correct prior more than 60% of the time, and its prior bias is 2 to 4% (A3 §3).
  - Xie et al. find LLMs "highly receptive" to a single coherent counter-passage. They cling to memory only when supporting and contradicting evidence are both present (A3 §4.2).
  - §3.2 (l. 307–309) cites Xie for MQuAKE, where the notes hold only current facts. That is Xie's single-evidence condition, which predicts that the model follows the notes.
  - Longpre et al. are the matching precedent: a reader fine-tuned on a fact ignores a contradicting passage, most of all on training facts (memorization ratio 30%, 94% for the NewsQA-trained model). They also gave the known fix, mixing substitution examples into training (memorization ratio 29.5 to 2.6), which is the paper's row E.
- **(b) Mecklenburg et al.** §5's "What we add" sentence (l. 579–582: "a sentence's question budget is split across its facts, and the tested one receives few or none") restates Mecklenburg's main coverage finding without credit. They report that about 20% of atomic facts receive no question even at ten times the section's tokens, and say it is "unreasonable to assume this distribution will match that of a user querying" (A5 §4). The 07 draft credited this; the credit was cut. Also, "four paraphrases for every fact …, as Mecklenburg et al. propose" (l. 553–556) is inaccurate: their method writes ten per fact (A5 §2).
- **(c) CKL.** In CKL, Mix-Review learned updated facts worst: UpdatedLAMA 6.49 against 10.17 for plain continued training (A3 §6.2). Here replay works. §7 cites CKL only for "replay and regularization". One clause would answer the obvious question: here only unchanged facts are replayed, while CKL's replay corpus may still hold old versions. Separately, He et al. (2021) is about forgetting in dialogue response models, not about changing corpora (A3 §5), so it does not belong under "updates models on changing corpora".
- **(d) §3.2's HoH example (l. 300–309) is a different phenomenon.** It reports a memory *updated with replay* whose new-value accuracy drops from 55% to 45% when the notes hold both the old and the new sentence (37% old). That is stale context pulling an updated memory back, the HoH or Xie two-sided case. The MQuAKE finding is the reverse: an outdated memory ignoring correct notes. "The behavior is not specific to counterfactual edits" is therefore a non sequitur.
- **(e) Two citations that help but are under-used:**
  - MeMo's own best merge, TIES with ρ=0.3, already loses 11 points to retraining on the union of two *disjoint* corpora: 15.81 against 26.85 (A1 §1.7). Saying so sets expectations for §3.1.
  - MeMo's strongest generation step groups documents per test question (A1 §1.3). This is direct support for the paper's thesis, but it sits in §7 (l. 613–618) without being tied to the argument.
- **(f) Cartridges.** §6 lists Cartridges as a method that "may face the same dependence". Cartridges reach ICL-level quality from generic seed prompts that know nothing about the test (A1 §3). That makes it the nearest counterexample. If it is named, add one clause on the difference: it distills the full next-token distribution of the same model reading the chunk, not short QA pairs.

**W5. The headline non-oracle number depends on a knife-edge rule.**
The abstract's 52.7% is "the best memory that keeps unchanged facts within one point".
- In Table 3, "+ threshold" reaches 55.0% at 76.1% retention (−1.3) and misses the rule by 0.3 points.
- "+ twice the budget" reaches 57.7% at −2.2.
- Retention averages two accuracies over about a thousand questions each. The binomial SE at 77% on 1,000 questions is about 1.3 points. So the choice between 52.7 and 55.0 is at noise level. 06 R5 noted this; the headline still rests on it.
Two more gaps:
- The criterion "beating every baseline" (l. 450) does not list the baselines. If date filtering is one, no memory could pass.
- ClashEval's values for the 52.7 configuration ("+2.3" new, "+11.2" retention) appear in no table.
Fix: give the non-oracle result as a range with its retention cost: "52.7 to 57.7% while losing 0.5 to 2.2 points". Better, show the new-value-vs-retention frontier of all untargeted configurations.

**W6. The strongest baseline is favored by how HoH was built and is missing from the main table, and the real-change system is a RAG system.**
- **Date filtering is near-oracle on HoH.** HoH's old and new evidence sentences are near-duplicates by construction (a sentence-level diff of the same article; A3 §1). Date filtering, "removing every sentence that has a newer near-duplicate" (l. 413–414), is therefore close to an oracle on this benchmark. In a real store, a new value can appear in a reworded sentence, another section or another document, and this filter would not catch it. The point cuts both ways: the memory's relative value may be larger in real stores. One clause should say so.
- **An ordering the paper does not explain.** Date filtering (76.6) beats the clean store (75.3), although the clean store removes exactly the outdated sentences. What else does near-duplicate filtering remove?
- **The strongest baseline is only in the text.** The date-filter results (76.6 / 77.9; 80.4 / 80.7 with the check) are not in Table 2. Add two rows.
- **Framing.** This point is brief because the abstract now discloses the evidence check. On real changes, the memory works as a selector inside RAG. For MeMo's own architecture, which has no retrieval, the relevant row is "Updated memory alone": 65.8 new, 56.4 retention even with the oracle, because the monthly update without replay forgets.
  - §1 paragraph 1 ("the LLM does not read long retrieved passages") and the title set up that architecture, but §4 does not test it.
  - One sentence in §4.1 would close this: the replay-free recipe is chosen for the check, and a memory without retrieval would need replay (§3.3).

**W7. The merging and reading claims are under-specified, and the reading claim has low novelty.**
- **Merge hyperparameters.** They are reported nowhere: the task-arithmetic scale, the TIES density and scale, the DARE drop rate. MeMo's best is TIES with ρ=0.3; say whether that value was used.
- **DARE is weak evidence.** DARE's own paper says it fails when the deltas are large (A4 §1.4). θ₀ − θ_pre after six epochs of full fine-tuning may be in that regime, and the collapse to 39.2% on unedited cases matches that documented failure. DARE is therefore weak support for "merging keeps the old values".
- **θ_E alone is not reported.** θ_E is the pretrained model trained on the 1,358 changed facts only. Without its own accuracy on changed hops, one cannot tell whether merging failed to carry the new values or θ_E never learned them in a form that survives merging.
- **Reading claim (bullet 1).** It follows from the authors' recipe: §2.1 says "The notes in reading examples never contradict the memorized value", and MeMo's memory never reads at all. With Longpre's result and row E, this is a known behavior with a known fix. Scope the bullet to the recipe.

**W8. Statistical support is thinnest where the claims are strongest, and several numbers that measure almost the same thing disagree.**
- **Seeds and intervals:**
  - Table 1 has one seed (two for two rows) and no CIs on the merge rows.
  - Table 4 and the 2B memory have one seed each.
  - Figure 1 has two seeds and no error bars.
  - No contrast in §5 has a CI, including 8.6 against 9.0.
- **The link from the curve to HoH is weak.** The link (l. 540–549) is three ordered points that any monotone relation would predict, and it is off by 5 to 10 points. Present it as consistency, not as evidence for the mechanism.
- **Hit rates.** Several numbers measure nearly the same quantity with different matching rules and samples:
  - six untargeted questions: 51.0% (§4.4), 54.3% (Table 4, "is" the answer), 71.3% (§5, "contains" the answer);
  - twelve: 67.2% (§4.3), 67.4% (§4.4), 68.4% (Table 4), 82.3% (§5).
- **Other mismatches:**
  - 11,765 sentences in §5 against 11,800 in §2.2;
  - the cost of twelve questions, 1.7× (§4.3) against 1.43× (Table 4), on different bases.
  07 (F2, F3) flagged some of these; they are still there.

### 1.4 Questions to the authors

1. What accuracy does θ_E alone reach on changed hops? What were the scale for task arithmetic, the density and scale for TIES (ρ=0.3 as in MeMo?), and the drop rate for DARE?
2. What do the three runs in W1 give, as new-value and retention accuracy? The runs are: targeted initial memory with untargeted updates; untargeted initial memory with targeted updates; untargeted initial memory with change-aware updates.
3. Did you try showing the generator both the old and the new sentence and asking for questions about what changed? If so, how often did its questions have HoH's answer?
4. How does "Hit" match answers? Why do attribute-name questions miss the tested answer for 26.8% of sentences?
5. In the half/half experiment, do the two halves share attribute names? What accuracy do the k=0 sentences reach when their attribute name also occurs in the k=6 half?
6. On all 2,000 sentences, what is the gap between variety and repetition within bins of maximum embedding similarity between the test question and the training questions?
7. Why does date filtering (76.6) beat the clean store (75.3)? What does near-duplicate filtering remove besides outdated sentences? On HoH test changes, how often is the new sentence not a near-duplicate of the old one?
8. Which baselines does "beating every baseline" (§4.3) include? What new-value and retention accuracy does ClashEval's rule reach for the 52.7% configuration?
9. In §3.2's HoH example, was the memory outdated or updated? If it was updated, how is it the same behavior as θ₀ on MQuAKE?
10. Does replay exclude the old versions of changed facts? Is that why replay works here but learned updated facts worst in CKL?
11. On HoH test questions, how often do the five BM25 notes hold both the old and the new sentence? (§4.1 says "often".)
12. Where do the 2,000 sentences of §5 come from, and do they overlap the test changes of §4? (06 Q6; the text still does not say.)
13. Was "because both prompts asked for short answers" (§4.4) tested with an ablation?

### 1.5 Scores

| | Score | One-line justification |
|---|---|---|
| Soundness | **3 / 5** (Acceptable) | The numbers are consistent and the controls are good, but the main negative claim lacks the update-side non-oracle baseline and the 2×2 split (W1), its key memorization-side row is pending (W2), and nearest-question similarity explains part of the stated mechanism (W3). |
| Overall assessment | **3 / 5** (Findings) | An honest analysis with a useful practical message (store hygiene is a strong baseline), but claims 1 and 2 restate known phenomena, claim 4 is close to Allen-Zhu & Li, Ovadia and Mecklenburg, and several related-work characterizations need fixing. With W1 to W4 addressed it could reach 3.5. |
| (Confidence) | 4 / 5 | I checked the numbers against the tables and the related-work sentences against the litcheck notes. I did not rerun anything. |

---

## 2. Claims audit

### 2.1 Abstract, contributions and conclusion

| # | Claim as worded (location) | Evidence in the paper | Verdict | Proposed wording |
|---|---|---|---|---|
| A1 | "merging in a model trained on the changes leaves multi-hop accuracy on edited cases at 2.4--7.3\% across five merges" (abstract) | Table 1, MeMo-style rows: 2.4, 5.3, 5.0, 3.7, 7.3; one seed; hyperparameters not given | Supported as worded | Keep. Add the merge hyperparameters to Appendix A |
| A2 | "with the outdated 0.8B memory reading the new facts, accuracy is 58.0\% (53.1\% …), against 93.4\% before memorization" (abstract) | Table 1 | Supported. The cause is partly the recipe (reading examples never contradicted the memory) | Keep in the abstract (no room). Scope it in bullet 1 (see C1) |
| A3 | "training with replay restores 97.4\%" (abstract) | Table 1; continued training on a matched uniform sample does as well (96.9) | Supported | Keep |
| A4 | "raises … from 47.1\% to 72.7\% … but only when … an oracle; otherwise, the best memory that keeps unchanged facts within one point reaches 52.7\%, below the 76.6\% of filtering the store by date" (abstract) | Tables 2 and 3. 55.0% at −1.3 retention and 57.7% at −2.2 are excluded by the one-point rule. Date filtering is near-oracle on HoH's construction (W6) | Numbers supported. "within one point" picks a knife-edge headline (W5) | "otherwise, the best memories reach 52.7--57.7\% while losing 0.5--2.2 points on unchanged facts, below the 76.6\% of filtering the store by date." (20 words vs 22) |
| A5 | "A controlled experiment points to the cause: … rises from 9.0\% to 78.2\% as distinct paraphrases asking for it go from zero to six, against 59.5\% for one question repeated six times" (abstract) | Figure 1, two seeds. The control is given, but the matched-nearest subset shrinks variety over repetition to 8.3 points (W3) | Numbers supported; the wording leans on "distinct" | Optional, same length: "… rises from 9.0\% to 78.2\% as training questions asking for it go from zero to six distinct paraphrases; one question repeated six times gives 59.5\%." |
| T | Title: "Limits of Keeping a Small Language Model Memory Up to Date" | The limit identified (§4.3 "bottleneck is what the initial memory knows"; §5) is coverage at memorization, which also binds a static memory | Partly supported | Either keep and add the W1 2×2, or retitle: "… Keeping a Question-Trained Memory Up to Date" |
| C1 | Bullet 1: "Merging, as used to add collections, does not insert changed values, and an outdated memory often keeps its old value while reading the new one" | Table 1; 19.8% old values on changed hops; the recipe has no conflicting notes; the fix is known (Longpre; row E) | Overgeneral on reading | "… and a memory trained only on notes that agree with it keeps its old value on a fifth of changed sub-questions while reading the new one (§3)." |
| C2 | Bullet 2: "an updated memory helps a reader of an outdated store mainly when its training questions target the attribute that will be asked" | The HoH evidence uses questions generated from the *answer*. Attribute-level targeting is tested only in §5 (static) | Overclaim: "target the attribute" suggests attribute knowledge suffices | "… mainly when its training questions are written from the answer that will be tested (an oracle), and even then less than date filtering of the store (§4)." |
| C3 | Bullet 3: "relates the gap … to the number of distinct paraphrases that ask for the tested attribute" | Figure 1; repetition gives half the k=1→6 gain; matched-nearest subset (W3) | Partly supported | "… to how many training questions ask for the tested attribute and, less, to whether they are distinct (§5)." |
| C4 | Bullet 4: "We match training FLOPs and data between training methods, wrote success criteria before each comparison (exceptions marked), and list every configuration we evaluated" | Criteria appear only for the HoH systems (Table 5) and §4.3; Table 5 says the main criteria were written after the reader baseline ran on test; there is no timestamped record | "before each comparison" cannot be verified and is too broad | "We match training FLOPs and data when comparing update methods, fixed success criteria for the HoH-QA systems before test evaluation except where marked, and list every configuration we evaluated on both testbeds (Appendices C, F)." |
| K1 | Conclusion: "because each needs several distinct paraphrases" | The body says "points to" (abstract, §1). W3 | Causal overclaim | "… and a controlled experiment ties this to how many training questions ask for each attribute." |
| K2 | Conclusion: "Before keeping knowledge in weights rather than in text, one should know which attributes will be asked." | 0.8B and 2B memories, one generator, 6 to 12 (pending 18.8) questions per sentence; date filtering beats every memory on HoH | Overgeneral prescription | "A question-trained memory is worth updating mainly when the attributes users will ask about are known in advance." |
| K3 | Conclusion: "Neither merging nor reading updated an outdated small-model memory" | Reading does not update a memory; it is a way to use one | Imprecise | "Neither merging nor reading made an outdated memory give the new values; training with replay did." |

### 2.2 Body claims

| # | Claim (location) | Verdict | Proposed wording |
|---|---|---|---|
| B1 | §3.2 l. 300: "The behavior is not specific to counterfactual edits." followed by the HoH example | Not supported; the example shows a different phenomenon (W4d) | Cut it, or: "Notes holding both the old and the new sentence pull even an updated memory back to the old value on HoH-QA (§4)." |
| B2 | §3.2 l. 307: "This is the knowledge-conflict behavior observed for fine-tuned readers and LLMs (Longpre; Xie)" | Xie's single-evidence result predicts the opposite (W4a) | "Fine-tuned readers behave the same way on facts seen in training \citep{longpre2021conflicts}; here we measure it against the same model before memorization." |
| B3 | §4.3 l. 462: "The bottleneck is what the initial memory knows." | Asserted from the Known column alone (W1) | "Much of the gap is already there before any update:" (then the Known numbers) |
| B4 | §4.4 title "Past Questions Do Not Tell What Will Be Asked"; l. 487 "A log … did not tell ours which attribute would be asked" | One retrieval scheme over one log; no random control at twelve | Title: "A Log of Past Questions Did Not Help". Keep the sentence. |
| B5 | §4.4 l. 483: "… because both prompts asked for short answers" | Untested cause | "…, probably because both prompts asked for short answers." |
| B6 | §5 title "Why: An Asked Attribute Needs Several Paraphrases" | "Why" is causal; "Paraphrases" ignores the repetition result | "What Untargeted Memories Lack: Questions per Tested Attribute" |
| B7 | §5 l. 527: "Paraphrases close to the test question help, but they do not account for the effect of $k$." | True for k=1→6. For variety over repetition, the matched-nearest subset halves the effect | Add after the embedding sentence: "…; on these sentences variety adds 8.3 points over repetition, against 18.7 overall." |
| B8 | §5 l. 566: "so the cost is paid per sentence" | One split; whether attribute types are matched is not stated | "so in our setting the cost is paid per sentence." |
| B9 | §5 l. 540: "The curve also predicts the order of what the memories of §4 know." | Three points, 5 to 10 points off | "The curve is also consistent with what the memories of §4 know." |
| B10 | §6 l. 584: "A targeted memory is a cheap complement to an outdated store at query time" | Omits the oracle and the date-filter result | "With oracle questions, one 0.8B query (2\% of the reader's cost) raised new-value accuracy from 47.1\% to 72.7\%, still below date filtering." |
| B11 | §6 l. 591: "questions written from the attribute name alone recovered most of the gap" | Per-sentence attribute oracle (W2) | "… recovered most of the gap when each sentence's tested attribute was named; with only a schema, questions are needed for every field a sentence states." |
| B12 | §6 l. 602: "Date and near-duplicate filtering of the store beat every untargeted memory without training anything" | Supported on HoH; favored by HoH's construction (W6) | Add "on HoH-QA, whose old and new sentences are near-duplicates by construction". |

---

## 3. Related-work check against litcheck A1 to A6

| Sentence in the paper | What the source says (litcheck) | Verdict |
|---|---|---|
| §1 l. 037–041: MeMo 48.3 vs HippoRAG2 42.2, 14B memory, Qwen2.5-32B | Table 2 of MeMo (A1 §1.5) | Correct |
| §3.1 l. 228: "MeMo adds a document collection by training a separate memory on it and merging the memories" | MeMo explores merging to add disjoint corpora (§4.3, §5.5); its best merge loses 11 points to retraining on the union (A1 §1.7) | Correct; add the 11-point loss (W4e) |
| §3.1 l. 249: "TIES, the best merge in MeMo's own experiments" | TIES with ρ=0.3 is best of 14 configurations (A1 §1.7) | Correct; state ρ |
| §3.1 l. 263–266: WikiBigEdit 49.9 → 67.4 (Llama-2-7B), repeated interpolation | Table 5 of WikiBigEdit; their accuracy metric is not defined in the sections read (A4 §1.5) | Correct; "we merge once" is the right distinction |
| §3.2 l. 307–309 and §7 l. 645–647: Longpre, Xie, ClashEval as "favor memorized knowledge over contradicting context" | Longpre: yes, for facts seen in training. Xie: LLMs follow a single coherent counter-passage and cling only when both kinds of evidence are present. ClashEval: LLMs over-adopt wrong context (more than 60%); prior bias is 2 to 4% (A3 §3, §4) | **Misrepresented** (W4a) |
| §4.1 l. 366–370: ClashEval rule "adapted" | The original compares one model's answers with and without context (A3 §3) | Correct as "adapted"; the set used to compute percentiles is not stated |
| §3.3 l. 333–336: Mix-Review "mixes pretraining data into fine-tuning" | He et al. §3.3 (A3 §5) | Correct. CKL's contrary result is missing (W4c) |
| §7 l. 633–635: He et al. under "updates models on changing corpora" | Dialogue-model forgetting, not fact updates (A3 §5) | Loose; move the citation next to "replay" |
| §7 l. 635–638: StreamingQA "updating the retrieval index helps more than retraining the model" | The main gain comes from updating the index, and updating the generator adds a little; conflicting updates are left to future work (A6 §1.3) | Roughly correct. "retraining" → "updating". The future-work statement can also position the paper |
| §5 l. 561–563, 568–571: Allen-Zhu & Li: augmentation needed unless QA is mixed in; "celebrity helps minority" | 9.7 → 96.6 with augmentation; 86.6 with mixed training; transfer 4.4 → 86.8 within shared attribute types, in pretraining (A2 §1) | Correct; the second citation needs the "same attribute types" caveat (W3) |
| §5 l. 571–573: Ovadia "more document paraphrases help fine-tuning" | Yes, but with no duplicate control: the gain is confounded with data size (A2 §3) | Correct. The paper's exposure-matched design is the advance over it; say so in one clause |
| §5 l. 575–579: Chang "duplicated passages raise log-probabilities at least as fast as paraphrases" | Larger immediate gain, faster forgetting, about the same end level (A2 §6) | Correct but partial; see copy edit 22 |
| §5 l. 553–556: per-fact generation "as Mecklenburg et al. propose" (four per fact) | Ten paraphrased QA pairs per atomic fact; main finding: uneven coverage, about 20% of facts get no question (A5 §2, §4) | **Inaccurate count; coverage finding uncredited** (W4b) |
| §7 l. 653: Gekhman "fine-tuning on unknown facts is slow" | Yes (A6 §3.3) | Correct |
| §7 l. 650–656: Jiang, Berglund, Lin (Active Reading), Yang (EntiGraph) | As cited (A2, A6) | Correct |
| §6 l. 596–601: Cartridges "may face the same dependence" | Generic, test-agnostic seed prompts reach ICL-level quality (A1 §3) | Hedged but one-sided (W4f) |
| §7 l. 613–618: MeMo Step 5, 42.90 → 24.17 with the data-volume caveat | A1 §1.3 to 1.4 | Correct; under-used as support (W4e) |
| Appendix D: composition "as in state-composition methods (PICASO)" | Matches PICASO's Eq. 3 (CASO) without permutation averaging (A4 §3.1) | Correct |
| Not cited: WISE App. B.2 (linear merging of edit shards loses edits) | A4 summary | Optional support for claim 1 |
| Not cited: WikiDYK's architecture explanation for weak injection into causal LMs | A1 §2.4 | Optional clause: the targeted/untargeted comparison is within one causal LM, which controls for architecture |

---

## 4. Copy-edit list

Each item gives the original (exact `main.tex` text, searchable), a replacement and the word change. Items marked **[verify]** depend on facts I could not check.

### 4.1 Sentences

1. **Abstract, opaque qualifier.**
   ORIGINAL: `otherwise, the best memory that keeps unchanged facts within one point reaches 52.7\%, below the 76.6\% of filtering the store by date.`
   REPLACEMENT (editorial only): `otherwise, the best memory that loses at most one point on unchanged facts reaches 52.7\%, below the 76.6\% of filtering the store by date.` (+1). See A4 for the version that fixes the claim (−2).
2. **§1, term used before its definition; "targeted" never introduced before bullet 3.**
   ORIGINAL: `This raises new-value accuracy from 47.1\% to 72.7\%, but only when the memory's training questions were generated from the test answer, an oracle.`
   REPLACEMENT: `This raises new-value accuracy, the share of changed facts answered with the new value, from 47.1\% to 72.7\%, but only when the memory's training questions were generated from the test answer (\emph{targeted} questions, an oracle).` (+12; pay with the cuts in §5)
3. **§1, inconsistent term.** ORIGINAL: `questions written from the name of the asked attribute alone reach 68.5\%` → `questions written from the name of the tested attribute alone reach 68.5\%` (0)
4. **§2.1, unused notation.**
   ORIGINAL: `The \emph{memory} $M_\theta$ is a small language model with weights $\theta$; given a question, it returns a short answer from its weights.`
   REPLACEMENT: `The \emph{memory} is a small language model that answers a question with a short phrase from its weights.` (−6; $M_\theta$ and $\theta$ never reappear, and $\theta_0$ is defined in §3)
5. **§2.2, still reads as a contradiction** (06 flagged it; still open).
   ORIGINAL: `Ten thousand old evidence sentences of other changes serve as facts that do not change.`
   REPLACEMENT: `Old sentences of 10,000 other changes, whose new versions never enter the store, serve as facts that do not change.` (+4)
6. **§3.1, a number not in any table.**
   ORIGINAL: `the best balance is near $\alpha=0.6$--$0.7$ (65.0\% and 88.7\% at 0.6; 85.8\% and 79.2\% at 0.7)`
   REPLACEMENT: `the best balance is near $\alpha=0.7$ (85.8\% and 79.2\%)` (−9). Alternatively, add the α=0.6 row to Table 6.
7. **§3.2, non sequitur and a misattributed citation (B1, B2).** ORIGINAL: the two sentences beginning `The behavior is not specific to counterfactual edits.` and `This is the knowledge-conflict behavior observed for fine-tuned readers and LLMs`.
   REPLACEMENT: `Fine-tuned readers behave the same way on facts seen in training \citep{longpre2021conflicts}; here we measure it against the same model before memorization.` (−52)
8. **§3.3, missing contrast with CKL.**
   ORIGINAL: `Replay is a standard continual-learning tool, related to Mix-Review, which mixes pretraining data into fine-tuning \citep{he2021mixreview}; we do not propose a new update method.`
   REPLACEMENT: `Replay is a standard continual-learning tool \citep{he2021mixreview}; unlike Mix-Review in CKL, which learned updated facts poorly \citep{jang2022ckl}, we replay only unchanged facts. We do not propose a new update method.` (+6) **[verify]** that the old versions of changed facts are excluded from replay.
9. **§4.3, unlisted baselines.**
   ORIGINAL: `No configuration met our criterion of beating every baseline while losing at most one point of retention.`
   REPLACEMENT: `No configuration met our criterion: beat the reader alone and ClashEval's rule while losing at most one point of retention.` (+2) **[verify]** the list.
10. **§4.3, comparison values the reader cannot find.** In `level with ClashEval's rule on new values ($+2.3$, $[0.0, +4.7]$) and 11.2 points above it on retention`, the ClashEval values for this configuration are in no table. Add a "ClashEval rule" column or row to Table 3, or give the two values in the text.
11. **§4.3, an unsupported claim (B3).** ORIGINAL: `The bottleneck is what the initial memory knows.` → `Much of the gap is already there before any update.` (+1)
12. **§4.3, a cost that conflicts with Table 4.** ORIGINAL: `(iv) Twelve questions per sentence, costing 1.7 times the FLOPs of memorizing with six.` → `(iv) Twelve questions per sentence (1.7 times the FLOPs of memorizing with six, including reading examples).` (+2; Table 4 reports 1.43 on a closed-book-only basis) **[verify]**
13. **§4.4 title (B4).** `Past Questions Do Not Tell What Will Be Asked` → `A Log of Past Questions Did Not Help` (−1)
14. **§4.4, untested cause (B5).** ORIGINAL: `both are above the 51.0\% of untargeted questions because both prompts asked for short answers.` → `both are above the 51.0\% of untargeted questions, probably because both prompts asked for short answers.` (+1)
15. **§5 title (B6).** `Why: An Asked Attribute Needs Several Paraphrases` → `What Untargeted Memories Lack: Questions per Tested Attribute` (+1)
16. **§5, arithmetic.** ORIGINAL: `Repeating one question six times reaches 59.5\%, 18.8 points below six distinct paraphrases.` 78.2 − 59.5 = 18.7. Write 18.7, or say that the difference is taken before rounding. (0)
17. **§5, hard to parse, and the result is not interpreted.**
    ORIGINAL: `With embedding similarity (Qwen3-Embedding-4B), on the 313 sentences whose training question nearest to the test question is the same under $k=1$, the repeated question and $k=6$, accuracy is 56.1\%, 72.7\% and 81.0\%.`
    REPLACEMENT: `On the 313 sentences where one paraphrase is the training question nearest to the test question (Qwen3-Embedding-4B) under $k=1$, repetition and $k=6$, accuracy is 56.1\%, 72.7\% and 81.0\%, respectively; here variety adds 8.3 points over repetition.` (+5)
18. **§5, a 70-word sentence; "get one" is ambiguous; 11,765 vs 11,800.**
    ORIGINAL: `With six untargeted questions, 28.7\% of their 11,765 sentences get no question whose answer contains the tested answer and 44.0\% get one (twelve: 17.7\% and 29.3\%); weighting the curve by these counts gives 40.1\%, 51.1\% and about 78\% for targeted questions, against the 33--36\%, 41--47\% and 72\% they knew: the same order, 5--10 points lower, plausibly because they memorize six times as many sentences.`
    REPLACEMENT: `With six untargeted questions, 28.7\% of their 11,765 sentences with a tested answer get no question whose answer contains it and 44.0\% get exactly one (twelve: 17.7\% and 29.3\%). Weighted by these counts, the curve gives 40.1\% and 51.1\% (about 78\% for targeted questions); the memories knew 33--36\%, 41--47\% and 72\%, the same order but 5--10 points lower, plausibly because they memorize six times as many sentences.` (+4) **[verify]** the reason for 11,765.
19. **§5, wrong count for the cited method (W4b).**
    ORIGINAL: `Generating four paraphrases for every fact the generator finds in a sentence, as \citet{mecklenburg2024injecting} propose,`
    REPLACEMENT: `Generating four paraphrases for every fact the generator finds in a sentence (fact-based generation; \citealp{mecklenburg2024injecting}),` (−1)
20. **§5, hidden oracle.** ORIGINAL: `Knowing only the name of the tested attribute, such as ``current football club'', reaches 68.5\%` → `Knowing only the name of the tested attribute (taken from the test question), such as ``current football club'', reaches 68.5\%` (+5)
21. **§5 (B8).** ORIGINAL: `so the cost is paid per sentence.` → `so in our setting the cost is paid per sentence.` (+3)
22. **§5, appositive without a head, and partial.**
    ORIGINAL: `During pretraining, duplicated passages raise log-probabilities at least as fast as paraphrases \citep{chang2024acquire}, with a different measure, setting and kind of variation.`
    REPLACEMENT: `In pretraining, duplicated passages raise log-probabilities at least as fast as paraphrases but are forgotten faster \citep{chang2024acquire}.` (−5)
23. **§5, uncredited prior finding (W4b).**
    ORIGINAL: `What we add is when this becomes a bottleneck: when the questions are unknown, a sentence's question budget is split across its facts, and the tested one receives few or none.`
    REPLACEMENT: `Generated questions cover a document's facts unevenly \citep{mecklenburg2024injecting}; we measure what this costs when the tested fact is unknown: a sentence's question budget is split across its facts, and the tested one receives few or none.` (+6)
24. **§6, claim stronger than the evidence (B10).**
    ORIGINAL: `A targeted memory is a cheap complement to an outdated store at query time: one 0.8B query, 2\% of the reader's, raised new-value accuracy from 47.1\% to 72.7\%.`
    REPLACEMENT: `With oracle questions, one 0.8B query (2\% of the reader's cost) raised new-value accuracy from 47.1\% to 72.7\%, still below date filtering.` (−6)
25. **§6, a per-sentence oracle presented as a schema (B11).** ORIGINAL: `In our controlled setting, questions written from the attribute name alone recovered most of the gap (Table~\ref{tab:sources}).` → `Questions written from each sentence's attribute name recovered most of the gap (Table~\ref{tab:sources}); with only a schema, every field a sentence states needs questions.` (+6)
26. **§6, mixes a baseline with a failed alternative.**
    ORIGINAL: `Date and near-duplicate filtering of the store beat every untargeted memory without training anything, and a recurrent model's state used as a training-free memory forgets earlier notes and cannot compose independently read notes (Appendix~\ref{app:state}); evaluations of updatable memories should include such baselines.`
    REPLACEMENT: `On HoH-QA, whose old and new sentences are near-duplicates by construction, date filtering beat every untargeted memory without training anything; evaluations of updatable memories should include it.` (−10). Move the pointer to Appendix D into Limitations.
27. **§7, misrepresented citations (W4a).**
    ORIGINAL: `Readers and LLMs often favor memorized knowledge over contradicting context \citep{longpre2021conflicts,xie2024conflicts,wu2024clasheval}, and outdated documents reduce RAG accuracy \citep{ouyang2025hoh}.`
    REPLACEMENT: `Readers fine-tuned on a fact often ignore a passage that contradicts it \citep{longpre2021conflicts}; LLMs follow such a passage unless evidence for their memory is also present \citep{xie2024conflicts}, and less so the more confident their prior \citep{wu2024clasheval}; outdated documents reduce RAG accuracy \citep{ouyang2025hoh}.` (+22; this fixes an error, so it is worth the space)
28. **§7, loose citation.** In `with replay and regularization \citep{jang2022ckl,jang2022temporalwiki,he2021mixreview}`, drop `he2021mixreview` here. It is cited in §3.3. (0)
29. **§8, the three Conclusion sentences:** use K1, K2 and K3 from §2.1 (about −4 in total).
30. **Limitations, incomplete list.** ORIGINAL: `Several numbers come from one seed (Table~\ref{tab:mquake}, the 2B memory)` → `Several numbers come from one seed (Tables~\ref{tab:mquake} and \ref{tab:sources}, the 2B memory)` (+2)
31. **Appendix C, Table 5 caption, wrong term.** `after its reading baseline had been run on test questions` → `after its reader-alone baseline had been run on test questions` (0)
32. **Appendix F, metric name.** `new answers rise from 38.1\% to 70.1\%` → `new-value accuracy rises from 38.1\% to 70.1\%`; `new answers are 42.5\%, 74.5\% and 78.7\%` → `new-value accuracy is 42.5\%, 74.5\% and 78.7\%` (+1 each)
33. **Appendix E, missing citation.** `\paragraph{EvolvingQA}:` has no citation; add one.

### 4.2 Terminology to unify

| Concept | Variants in the text | Use | Where |
|---|---|---|---|
| The attribute HoH's test question asks about | "asked attribute" (l. 093, §5 title), "attribute that will be asked/tested" (bullet 2, §2.2, §5 l. 491), "tested attribute" | **tested attribute**; keep "what will be asked" only for the deployment-level idea | §1 paragraph 4, §5 title, bullet 2 |
| Accuracy on changed facts | "new-value accuracy", "new answers" (Appendix F), bare "new values" (§4.3 l. 455) | **new-value accuracy** | Appendix F, §4.3 |
| The §5 test question | "held-out" (abstract, §1), "unseen-question accuracy" (Figure 1 y-axis) | **held-out** | Figure 1 axis |
| Date-based cleaning | "date filtering", "date-filtered store", "Date and near-duplicate filtering" (§6) | **date filtering** | §6 |
| The reader-only baseline | "reader alone", "reading baseline" (Table 5 caption) | **reader alone** | Table 5 caption |
| Hit rate | "has exactly the tested answer" (§4.3), "had the tested answer" (§4.4), "answer is the tested answer" (Table 4), "contains the tested answer" (§5) | Name the matching rule and the sample each time, or report a single rule | §4.3, §4.4, §5, Table 4 |
| Targeted / untargeted | used in bullet 3 before the definition in §4.1 | define in §1 (edit 2) | §1 |

### 4.3 Figures and tables as rendered

- **Figure 1.**
  - The y-axis says "unseen-question accuracy (%)". The text says "held-out", and the leakage analysis shows the test questions are not entirely unseen. Use "held-out question accuracy (%)".
  - The 2B line is drawn straight through k=4, where there is no 2B point. Readers will read off a value of about 77. Draw the 2→6 segment dashed, or show markers only.
  - There is no indication of seed spread. The text gives at most 1.4 points; one phrase in the caption would do.
- **Table 2.** The strongest baseline is missing. Add "9B reader + date-filtered store (dated notes)" at 77.9 and "Evidence check, date-filtered store, dated notes" at 80.7, with Old, Ret. and 6 mo. The caption's "no system sees dates" then needs "except the two dated rows".
- **Table 3.**
  - "+ twice the budget" has "--" under "Memory alone" with no explanation.
  - The caption does not say what the criterion's baselines are (copy edit 9).
  - If the W1 runs are done, add the 2×2 rows here.
- **Table 4.**
  - "Aim/s." is cryptic; use "Hits/s." and define it with Hit.
  - State the matching rule for Hit (exact after normalization?).
  - The caption should say that Q/s. is below the nominal 6 or 12 because of filtering.
- **Table 1.**
  - Two rows add little to the argument: α=0.9 lies between 0.7 and 1, and linear merging at α=0.25 equals no update. See cut 5.
  - The caption gives second-seed values for two rows only.

---

## 5. Five cuts: most space, least loss

The body currently fits with about 3 lines to spare. The additions recommended above cost about 120 words plus about 5 table lines, roughly 15 column lines:
- copy edits 2, 5, 8, 9, 17, 18, 20, 21, 23, 25 and 27;
- one MeMo-differences clause in §2.1;
- two rows in Table 2;
- the W1 rows and one sentence for Table 3.
The copy edits with negative deltas (4, 6, 19, 22, 24, 26, K1 to K3) give back about 40 words, roughly 3 lines. The five cuts below free about 26 to 28 lines. Line estimates assume about 12 words per column line.

| # | Cut | Saves | What is lost |
|---|---|---|---|
| 1 | **Move §4.4 (past questions) to Appendix F**, leaving one sentence at the end of §4.3: "A log of past questions about other sentences did not help the generator find the tested attribute (Appendix F)." | ≈10 to 11 lines (113 → 18 words, plus the subsection heading) | Little. One retrieval scheme over one log, no random control at twelve, a side question |
| 2 | **Fold §5's last paragraph into §7's "Knowledge conflicts and extraction"**. Allen-Zhu & Li, Ovadia and Chang are cited in both places, and Allen-Zhu & Li a third time in §5's cost paragraph. Keep in §5 only edit 23 (the "what we add" sentence, with the Mecklenburg credit); move the Chang clause (edit 22) to §7. | ≈5 lines (101 → about 40 words in §5, +10 in §7) | Nothing; it is duplication |
| 3 | **Replace §3.2's HoH example and conflict sentence** with edit 7 | ≈4 to 5 lines (74 → 22 words) | Nothing; it also removes a non sequitur (W4d) |
| 4 | **Compress §1 paragraph 3**, which repeats the abstract's MQuAKE numbers and §3. Drop the 19.8% old-value clause, the 53.1% clause and "with linear, task-arithmetic, TIES or DARE merging". All three are in §3, and 53.1% is also in the abstract. The paragraph becomes: setup; merging at 2.4–7.3%; reading at 58.0% against 93.4%; replay at 97.4% for 28.5% of the FLOPs. | ≈3 lines (145 → about 112 words) | Nothing; the dropped numbers appear on the next two pages |
| 5 | **Table 1: move two rows to Table 6** ("Merging, linear α=0.25" and "interpolating α=0.9"). Adjust §3.1 to "2.4–7.3% across five merges (Tables 1 and 6)" and keep the sweep sentence on 0.25, 0.5, 0.7 and 1. | ≈4 column lines (two full-width rows) | Little; both rows appear in Table 6 and the abstract range is unchanged |

Small extra: copy edits 24 and 26 in §6 together free about 1 more line. The RWKV pointer moves to Limitations, so Appendix D stays referenced.
