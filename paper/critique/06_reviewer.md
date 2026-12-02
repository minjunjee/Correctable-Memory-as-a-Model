# Review 06: area-chair-level review of `paper/main.tex`

Written 2026-12-03 03:57 KST. Scope: `paper/main.tex` as a reviewer would see it (gray `\note{}` and orange `\tbd{}` ignored as pending), plus `paper/figures/fig_targets.png`. No other repository file was read.

## 한국어 요약 (가장 큰 문제 다섯)

1. **중심 주장("묻는 속성을 모르면 기억이 쓸모없다")이 오라클 대 직접 만든 약한 생성기의 비교에만 서 있다.** 현실적인 대안(옛 문장과 새 문장을 함께 보여 주고 바뀐 사실을 묻게 하기, Mecklenburg식 사실 단위 생성, 속성 이름만 알려 주기, MeMo 규모의 질문 수)이 없어서, 한계가 진짜인지 생성 방식과 예산의 산물인지 가를 수 없다.
2. **새로움이 약하다.** 5절은 Allen-Zhu & Li, Ovadia, Mecklenburg의 결과를 질문 쪽에서 다시 잰 것이고, 갱신과 무관한 정적 암기 실험이다. "문장당 21~32개" 비용 계산은 실험하지 않은 외삽이며, Allen-Zhu & Li의 "celebrity helps minority"(다른 개체에서 꺼내는 법이 전이됨)를 무시한다.
3. **혼동 변수.** (a) 두 무대는 문장당 사실 수 말고도 여섯 가지 이상이 다르다. (b) HoH에서 untargeted가 실패한 것은 기억이 몰라서가 아니라 근거 확인 규칙이 "다른 속성의 답인데 메모에 있는 단어"를 통과시켜서일 수 있다. (c) "처음 보는 질문"은 단어 Jaccard 0.7 미만일 뿐이라, k 곡선은 "시험 질문과 가까운 말바꿈이 하나라도 있을 확률"로도 설명된다.
4. **과장과 abstract-본문 불일치.** 오라클이라는 사실, 날짜 필터만으로 76.6%(오라클 기억 72.7%보다 높음)라는 사실, 근거 확인 규칙이 abstract에 없다. "All comparisons match training FLOPs and data", "pre-registered", "the gain disappears"(표 4에 57.7%, +10.6점이 있다), "explains"는 본문이 받치지 못한다. abstract는 201단어로 200단어 제한을 넘는다.
5. **통계.** MQuAKE 표는 seed 하나, 5절은 seed 둘에 CI가 없다. bootstrap이 seed 분산을 넣지 않는다. 유지율 1점 기준은 1,000문항의 표준오차(약 1.3점)보다 작고, 부정 판정이 CI 하한 0.0에 걸려 있다. 시험셋에서 13개 남짓한 설정을 고르고 그중 하나(L)는 시험 오류 분석 뒤에 설계됐다.

---

## 0. Overall assessment

| | Score | One-line reason |
|---|---|---|
| Soundness | 2.5 / 5 | Main negative result rests on an oracle-vs-weak-generator contrast and a combination rule that may itself cause the failure |
| Excitement | 2.5 / 5 | The extraction-needs-paraphrases principle is known; the update-specific contribution is mostly arithmetic |
| Overall | 2.5 (borderline Findings) | Could reach 3.5 if R1–R3 below are addressed |
| Reproducibility | 3 / 5 | Recipes are well specified; questioner is a closed API; HoH filtering is described |

Strengths worth keeping: training FLOPs and example counts reported for every training row; useful controls (the evidence check applied to the reader's own answer, 43.6%; the repeated-question control, 59.5%; the clean-store and date-filtered references); a replication on a disjoint sample of 900 changes; and unusually honest reporting of failed configurations (Table 5) and dropped testbeds (Appendix E). The negative message "store hygiene is a strong baseline" (§6) is useful to the community.

## 1. Summary (three sentences)

The paper asks whether a small language model trained on generated questions as a "memory" (MeMo-style) can be kept correct as facts change. On MQuAKE-Remastered (one fact per sentence) it reports that merging a model trained on the changes does not insert new values (2.4–5.3% edited accuracy), that an outdated memory partly ignores retrieved new facts (58.0% vs 93.4% for the pretrained model), and that continued training with replay repairs it (97.4%); on real Wikipedia changes (HoH-QA) an updated 0.8B memory, combined with a 9B reader through an "evidence check", lifts new-value accuracy from 47.1% to 72.7% only when its training questions are generated from the test answer (oracle), and reaches at most 52.7% (at ≤1 point retention loss) otherwise. A controlled experiment at six questions per sentence attributes this to the number of distinct paraphrases aimed at the tested attribute (9.0% → 78.2% for k = 0 → 6, 59.5% for one question repeated six times), from which the paper argues that not knowing the asked attribute multiplies the question budget by roughly the ~5 facts per sentence.

## 2. Strongest reasons to reject

### R1. The central "limit" is established only between an oracle and one weak, self-designed generator

The paper's thesis (title, §4.3, §5, §8: "only under a condition that existing systems do not state") is that a memory helps only if its training questions target the attribute that will be asked. But the evidence compares exactly two generators:

- **Targeted** (§4.1): the generator is shown *the test answer* and writes six paraphrases "whose answer is exactly the answer above" (Appendix B). This is not "knowing the attribute"; it is knowing the answer string of the test question, filtered only by word Jaccard < 0.7 against the test question. It is close to training on paraphrases of the test question.
- **Untargeted** (§4.1, Appendix B): one prompt, "Write n questions, each about a different fact", with n = 6 or 12.

Missing realistic alternatives that a reviewer will consider the obvious fixes, each of which could close much of the gap:

1. **Change-aware generation.** In an *update* setting, the changed attribute is observable: the old and new sentences are both available. Give the generator both and ask for questions about what changed. The paper's "diff-span" proxy (§4.3, words that differ, containing HoH's answer for 72.3% of changes) is a lexical heuristic, and §4.3's phrase "the most targeting information available without the test" is not true while this LLM-based variant is untried.
2. **Per-fact exhaustive generation** (Mecklenburg et al., whom §7 calls "closest to our analysis"): decompose a sentence into atomic facts, then write k paraphrases per fact. This is precisely the remedy §5 prices at "21–32 questions per sentence"; it should be run, not extrapolated.
3. **Attribute-type targeting.** §6 argues "Many deployments have such knowledge, for instance a fixed set of fields per entity", yet the oracle uses the answer value, not the field. Give the generator the relation/field name only (e.g., "current club") and measure.
4. **MeMo's own pipeline and budget.** §2.1 says MeMo trains on "665k generated pairs for 1,000 MuSiQue questions", far denser than 6–12 questions per sentence. The observed limit may simply be the reduced budget. §7 even notes that MeMo's evidence-grouping step accounts for 42.90 → 24.17, i.e., MeMo itself already relies on test-informed structure, which is the paper's best argument and is under-used.

Without (1)–(3), the reader cannot tell whether the limit is a property of question-trained memories or of one untargeted prompt.

### R2. Novelty relative to the cited prior work is thin, and §5 does not study updating

§5 states "The principle is not new" and cites Allen-Zhu & Li (Physics 3.1) and Ovadia et al. The k-sweep (k = 0 gives 9.0% even though the sentence text is trained) is the known storage-vs-extraction gap (Allen-Zhu & Li 3.1; Jiang et al.'s "perplexity curse"); the variety-beats-repetition control is Allen-Zhu & Li's multiplicity/permutation augmentation moved to the question side; uneven coverage of per-document questions is Mecklenburg et al. The claimed addition, "where the principle binds: in a memory that must be updated ... the asked one receives one or two" (§5), is not an update result at all: the controlled experiment in §5 trains a *static* memory on 2,000 sentences once. Nothing in §5 involves a change, a replay, or a month.

More importantly, the cost claim ("needs 21–32 questions per sentence, four to five times ...", §5 and abstract's last sentence) assumes the per-attribute cost is paid per sentence. Allen-Zhu & Li 3.1 show that extraction ability transfers across entities ("celebrity helps minority": augmenting some individuals makes the others' facts extractable). If asking "which club" for half of the footballers teaches the memory to extract clubs for the other half, the multiplicative cost is wrong. §5's design (all 2,000 sentences at the same k) cannot detect this transfer. Relative to Chang et al., the positioning paragraph is fair, but it also highlights that the paper measures only one side (question-side variation); a document-side condition (paraphrased sentences, as in Ovadia/Allen-Zhu) at matched tokens is needed before claiming question-side variation as the binding factor.

Relative to WikiBigEdit: the merging negative result is presented as contrasting with WikiBigEdit's positive LoRA-merge result, but the paper does not run WikiBigEdit's repeated-merge protocol, so the contrast is explained only verbally (§3.1, last paragraph). Relative to MeMo: MeMo never proposes merging for overwriting facts, so "the way MeMo adds documents" (abstract, §1, §3.1) tests something MeMo does not claim; it is a fine diagnostic but should not be framed as a failure of MeMo.

### R3. Confounds that could each explain a headline result

**(a) Cross-testbed attribution.** §2.2: "We use two testbeds that differ in one property that turns out to matter: how many facts a sentence states." They differ in at least seven: counterfactual vs real edits; 2–4-hop via an agentic questioner vs single-hop; Claude Haiku 5.5 vs Qwen3.5-9B; memory-as-tool vs evidence-check combination; a clean current store (MQuAKE, "the currently valid facts", Table 2 caption) vs a store that keeps old sentences (HoH); 5,186 vs 11,800 items; targeted generation (MQuAKE uses the targeted prompt, Appendix B) vs untargeted. The section title "Retraining Works When One Sentence Holds One Fact" (§3) and the abstract's "when, as there, each sentence states one fact" are untested causal claims. Worse, the HoH targeted result shows retraining *does* work with multi-fact sentences when targeted, so the operative variable is targeting, not facts per sentence. A direct test is cheap: pack several MQuAKE facts into one sentence/paragraph and use untargeted generation.

**(b) The evidence check may manufacture the untargeted failure.** §4.1: the memory's answer is used "if every word of its answer appears in the five retrieved notes". An untargeted memory that answers *a different attribute of the same sentence* (e.g., the birth date when asked for the club) produces words that do appear in the notes, so the check accepts a wrong answer and overrides a correct reader. This predicts exactly what Table 4 shows: untargeted-6 falls *below* reading (44.7 vs 47.1) and loses retention (69.2 vs 77.4). If so, the negative result is about the combination rule, not about what the memory knows. The paper needs an error decomposition and a rule that checks answer type or lets the reader verify (see Q3, F-A2). Relatedly, §4.1's "falls back to reading when the memory has forgotten or never learned a fact" is true only when the wrong answer is absent from the notes; an old value present in the stale store also passes.

**(c) "Unseen" questions are only lexically filtered.** §4.1 and §5 drop training questions with word Jaccard ≥ 0.7 to the test question and conclude "the memory sees its wording for the first time" (§5). Example from the paper's own case: test "Which team does Luka Dumančić play for?" vs a plausible targeted paraphrase "Which football club is Luka Dumančić playing for?" has Jaccard ≈ 0.36 and survives. With k distinct paraphrases, the chance that at least one is a near-paraphrase of the test question grows with k, so the k-curve (Figure 1) and the 78.2 vs 59.5 contrast are both also predicted by "max similarity to the test question", without any appeal to variety of wording as a mechanism. Accuracy must be reported as a function of the maximum semantic similarity between the test question and the training questions, or tested on questions from a different generator or human-written ones.

**(d) Questioner leakage on MQuAKE.** Table 2: "Pretrained, no reading" has 39.6% unedited *hop* accuracy but 49.4% unedited *multi-hop* accuracy. With independent hops a 2-hop chain at 39.6% per hop would land near 16–25%, even before the stricter 3–4-hop cases. Best-of-three paraphrases helps, but the gap suggests Claude Haiku 5.5 answers from its own knowledge despite the instruction. That leakage pulls edited cases toward real-world (old) answers for every memory, so the absolute numbers in "Merging ... leaves edited answers at 2.4–5.3%" partly reflect the questioner.

**(e) "An outdated memory overrides what it reads" may be a training-recipe artifact.** §3.2 concedes "during memorization its notes always agreed with the memorized value", and the "told to follow notes" row is TBD. Table 5 row E shows that training the memory to pick the new value from conflicting notes reaches 71% new answers. So override is learnable away; the claim in §3.2 "retrieval does not remove the need to correct the weights" and contribution 1's "an outdated memory overrides retrieved new facts" are too general. Also "overrides" overstates 19.8% old answers on changed hops when 72.4% are already new.

### R4. Overclaiming and framing that the body does not support

- **Architecture mismatch.** Abstract sentence 1 and §1 define the system as "a frozen LLM queries this memory instead of retrieving text". The HoH system (§4) is retrieval plus a word-overlap check in which the memory acts as a selector among retrieved sentences. The positive HoH result is therefore not about MeMo's architecture; the abstract does not mention retrieval or the check at all.
- **Title/framing vs content.** "Limits of Keeping a Small Language Model Memory Up to Date": the binding limit identified (§4.3 "The bottleneck is what the initial memory knows"; §5) applies equally to a static memory. Either show an update-specific interaction or reframe as a coverage limit that updates expose.
- **Omitted strongest baseline in the abstract.** §4.2: date filtering with no memory gives 76.6% (77.9% with dates), *above* the oracle-targeted memory system (72.7%). §6 then says this is "close to the targeted one", which inverts the order. The abstract reports 47.1 → 72.7 against the weakest store and omits 76.6.
- **"Without Them, the Gain Disappears" (§4.3 title).** Table 4 lists 55.0% (+7.9) and 57.7% (+10.6) for untargeted memories at retention 76.1 and 75.2. That is a trade-off, not disappearance; the 52.7 headline is produced by a ±1-point retention cutoff (see R5).
- **Contribution 4: "All comparisons match training FLOPs and data."** Table 2 compares rows at 17.5%, 26.3%, 28.5% and 100% FLOPs; "Fine-tuning on the changes only" (17.5%) is contrasted with Mix-Review (28.5%) to argue replay is necessary; Table 4 has "twice the update budget"; Untargeted-12 vs Targeted-6 differ in data. Only the continued-training vs Mix-Review pair and the §5 sweep are matched. Question-generation compute (9B generating every question) is never counted.
- **"we wrote every success criterion before seeing test results" / "pre-registered criterion" (§1, §4.3).** No verifiable record is cited, and Table 5 row L is "Designed after test error analysis". Either give an anonymized timestamped record or say "criteria fixed before test evaluation, except L".
- **Other strong verbs:** "fail" and "cannot update a memory" (§1 contribution 1, §8) from two α values of linear interpolation and one prompt; "A controlled experiment explains why" (abstract, §1) for an ordinal agreement that the paper itself says undershoots ("Those memories know less than the curve predicts ... we did not test this", §5); "the trained questions themselves are always answered" (§1) vs "96–100%" (§5); "more questions, a larger memory or past questions do not close the gap" (§1) when the larger memory is measured only on "Known" (+3–9 points) and the 2B controlled result is TBD; "Past Questions Do Not Tell What Will Be Asked" (§4.4) from one retrieval scheme over one log.
- **Internal contradiction on deployability.** §4.1: "Targeted questions are not available in practice". §6: "Many deployments have such knowledge ... there a memory can be trained with targeted questions." And when the field schema is known, a timestamped structured store is the natural baseline, which is not discussed.

### R5. Statistical weakness and test-set reuse

- Table 2 (all MQuAKE claims): "One seed". Figure 1: two seeds, no error bars, no CIs over the 2,000 sentences.
- §2.3 CIs are "a paired bootstrap over test questions". With three seeds (Tables 3, 4), it is unclear whether seed variance enters; per-question averaging over seeds understates uncertainty. Report seed SDs and a hierarchical bootstrap.
- The retention criterion ("without losing more than one point of retention", §4.3) is below the noise floor of 1,000 retention questions (binomial SE ≈ 1.3 points at 77%). Pass/fail at that line is not meaningful.
- The negative verdict "indistinguishable from ClashEval's rule ... (+2.3, 95% CI [0.0, +4.7])" sits exactly on a CI bound of 0.0, and the same +2.3 appears for the targeted comparison (§4.2, CI [+1.0, +3.6]). Please confirm these are different quantities.
- Many configurations (Table 5, A–M, plus Table 4 rows) were evaluated on HoH test. For the negative claim, selection is conservative; for the positive claim (72.7, and the 80.7 on the filtered store), selection inflates. The replication on a disjoint 900-change sample helps and should be reported for every headline number.
- Several headline differences have no CI at all: merging rows, date filter (76.6) vs targeted system (72.7), untargeted rows vs reading (+5.6, +7.9, +10.6), all k contrasts.

### R6. Core evidence is incomplete, and two update-specific measurements are missing

- Claims 1 and 2 currently rest on two linear-interpolation rows and on a prompt that never told the memory what to do on conflict; task arithmetic, TIES, DARE, α = 0.6–0.9 and "told to follow notes" are pending. If "follow notes" closes most of the 58.0 → 93.4 gap, claim 2 collapses into a prompt issue.
- **Persistence across months is not measured.** "new" is measured "in the month the change arrives" (§2.2), with a replay-free monthly update (§4.1). A paper about keeping a memory up to date must report whether July's new values survive the August–December updates (end-of-period accuracy on all months' changes).
- MQuAKE is a knowledge-editing benchmark; no editing baseline (MEMIT, AlphaEdit, WISE/GRACE, or MQuAKE's own retrieval-based MeLLo) is reported, although §1 contribution 1 speaks of "the two cheapest ways to update a memory model".
- On MQuAKE the paper's own numbers show that a pretrained 0.8B model reading the clean store (93.4 / 97.4) nearly matches the best update (97.4 / 97.4) at zero training cost; a questioner + store baseline without any memory is missing. This should be stated, since it bears on whether a memory is needed at all.

## 3. Questions for the authors

1. How many test questions are behind each HoH number (Tables 3–4)? What exactly varies across the "three seeds" (update order, sampling of generated questions, initial memory)? Do the bootstrap CIs include seed variance?
2. What is the distribution of the maximum similarity (word Jaccard and an embedding similarity) between each test question and the memory's training questions, for targeted, untargeted-6/12 and each k in §5? How does accuracy vary within similarity bins?
3. In untargeted HoH runs, what fraction of system errors are memory answers that belong to a different attribute of the same sentence and pass the evidence check? What does "Corrected memory alone" (Table 3 row) look like for untargeted memories?
4. §4.3 says "The bottleneck is what the initial memory knows". By what mechanism does the initial memory's accuracy on old values limit new-value accuracy after an update trained on the new sentence? Please show new-value accuracy conditional on Known-before, per question.
5. Did you try giving the generator both the old and the new sentence and asking for questions about what changed? Why is diff-span coverage only 72.3%?
6. In §5, which question is repeated in the control, and is it the same across seeds? How were the 2,000 sentences sampled, and do they overlap with the §4 test changes?
7. Is there cross-entity transfer? In HoH untargeted runs, what is the accuracy on sentences that received zero questions about the tested attribute, and does it depend on how many *other* sentences received such questions? (Allen-Zhu & Li 3.1 predicts transfer.)
8. If you integrate Figure 1 over the empirical per-sentence distribution of k (about 49% of sentences have k = 0 under untargeted-6, per §4.4), what Known value does the curve predict, and how does it compare with 33–36%?
9. MQuAKE: how often is the questioner's final answer unsupported by every memory answer in its trace? Could you rerun a subset with an open-weight questioner or a "no own knowledge" check?
10. Table 2 "Hop accuracy, Edited": which hops are included? θ0 gives the old value on 99.4% of changed hops (§3), yet edited hop accuracy is 18.0%; are unchanged hops of edited cases or post-edit hops about new entities included?
11. How are reading examples built in memorization (number of notes, whether the gold sentence is always present, whether notes ever conflict)? Does Table 5 row E imply that the override in §3.2 disappears when conflicts are in training?
12. Where were success criteria recorded, and which evaluations on HoH test happened before they were fixed?
13. The 10,000 "facts that do not change" are "old evidence sentences of other changes" (§2.2, Appendix C). These facts did change in reality; are any of their new versions in the store or in the reader's pretraining, and how does that affect the retention metric?
14. Appendix C reports replay-free vs Mix-Review on *test* ("70.9% against 52.6%"), while §4.1 says "on development questions". Which is it, and what does "with the 0.8B memory also reading" mean?
15. Why 0.8B? With roughly 11,800 × 5 facts, capacity (Allen-Zhu & Li 3.3, ~2 bits/parameter) should not bind. Is the 2B "+3–9 points" on Known consistent with that?
16. How was ClashEval calibrated (data, which model's probabilities), and is it applied to exactly the same memory answers?
17. "5.3 distinct answers" (§5): are these distinct *facts*? Sub-spans ("1998" vs "27 October 1998") or near-duplicates would make 5.3 an over-count, not "a lower bound".

## 4. Actionable fixes, ranked by impact on acceptance

### Overall top five (across categories)

1. [Experiment] Realistic targeting baselines (change-aware, per-fact, attribute-type, higher budget) on HoH.
2. [Analysis + experiment] Separate the memory's knowledge from the evidence-check artifact.
3. [Rewrite] Abstract and framing: disclose the oracle, report the date filter, name the combination rule, drop "explains" and the untested cost multiplier, ≤200 words.
4. [Experiment] Semantic-leakage control for "unseen" questions in §4 and §5.
5. [Experiment] Cross-testbed causal test of facts-per-sentence, or drop that causal claim.

### A. Needs a new experiment (ranked)

1. **Realistic targeting on HoH** (addresses R1). Run (i) change-aware generation from old+new sentences, (ii) per-fact decomposition with k paraphrases per fact at 18–36 questions/sentence, (iii) field-name targeting. Report new, old-only, retention and FLOPs including generation. If (i) closes the gap, the paper becomes "updates are easy when you target the diff; initial coverage is the hard part", which is a cleaner and more useful claim.
2. **Combination-rule ablation** (R3b). Add an answer-type or reader-verification check (e.g., the reader judges whether the memory's answer answers the question given the notes), and report the untargeted memory under it.
3. **Leakage-controlled evaluation** (R3c). Re-filter with an embedding-similarity threshold or evaluate on questions from a different generator / a small human-written set; re-plot Figure 1 with similarity-matched test questions.
4. **Facts-per-sentence test on MQuAKE** (R3a). Merge 3–5 MQuAKE facts into one sentence or paragraph, use untargeted generation, and show retraining with replay fails or succeeds. Without this, delete the causal claim from §3's title and the abstract.
5. **Cross-entity transfer in §5** (R2). Mixed design: half the sentences at k = 6, half at k = 0 (same attribute type), measure the k = 0 half. This directly tests the multiplicative cost claim.
6. **Persistence over months** (R6). End-of-December accuracy on all months' changes for replay-free vs Mix-Review updates.
7. **Complete the TBD rows** with ≥3 seeds: merging variants and α sweep, "told to follow notes", 2B in §5. Add WikiBigEdit's repeated-merge protocol on MQuAKE if the merging claim is kept general.
8. **Missing baselines**: one or two editing methods (MEMIT/AlphaEdit, WISE) and MeLLo on MQuAKE; questioner + clean store without memory; on HoH a recency-aware reader prompt and a timestamped key-value store for the "known fields" scenario.
9. **Document-side condition in §5**: k paraphrased sentences instead of k questions at matched tokens, to position against Ovadia, Allen-Zhu & Li and Chang et al.
10. **Seeds**: ≥3 for Table 2 and Figure 1; error bars on Figure 1.

### B. Needs new analysis of existing runs (cheap, high value)

1. Error decomposition for untargeted HoH (wrong-attribute answers that pass the check; old values that pass the check).
2. Accuracy vs max similarity to training questions (all conditions).
3. Prediction of Known from Figure 1 integrated over the empirical k distribution (§5 paragraph 3 currently compares to k = 1, which is the wrong point because 49% of sentences have k = 0).
4. Per-question link between Known-before and New-after (§4.3).
5. Hierarchical bootstrap (questions × seeds) for every headline difference, including 76.6 vs 72.7 and the untargeted rows vs reading.
6. MQuAKE questioner trace audit (answers unsupported by memory).
7. Show the new-vs-retention trade-off curve for all untargeted configurations (Table 4 + Table 5 M) instead of a ±1-point pass/fail.

### C. Needs rewriting (ranked)

1. **Abstract** (see §6 below for a 190-word candidate).
2. **Framing**: state in §1 that the HoH system is retrieval plus a memory used as a selector; either reframe the title around coverage, or show an update-specific effect. Move the evidence check into §1 paragraph 4 before "lifts a 9B reader".
3. **Remove or qualify overclaims** listed in R4: "All comparisons match", "pre-registered", "fail"/"cannot", "explains", "always", "the gain disappears", "the most targeting information available", "close to the targeted one", "only under a condition that existing systems do not state".
4. **Reconcile §3 and §4 on replay**: §3.3 argues replay is required; §4.1 uses no replay and justifies it by fallback to reading. Say explicitly that the HoH memory alone forgets (Table 3, "Corrected memory alone", retention 56.4) and that the system, not the memory, keeps retention.
5. **Reconcile deployability statements** (§4.1 vs §6) and add the structured-store caveat.
6. **Fix numerical/label inconsistencies** (list in §5 of this review).
7. **Trim §6's RWKV paragraph** to one sentence or move it entirely to the appendix; it does not test the targeting problem its heading names.
8. **Related work**: add continual QA/temporal (StreamingQA, Liška et al. 2022), self-updatable memory models (MemoryLLM, Wang et al. 2024), plug-in knowledge modules (Caccia et al. 2025; Memory Decoder, Cao et al. 2025), fact learning at scale with diverse self-generated data (Active Reading, Lin et al. 2025), and new-knowledge fine-tuning (Gekhman et al. 2024). Verify each before citing.

## 5. Writing problems (quoted, by section)

**Abstract**
- "Memory-as-a-Model systems" (capitalized, plural) vs "Memory-as-a-model systems" (§1); only one such system is cited.
- "leaves edited answers at 2.4–5.3%": "edited answers" is undefined; it is the questioner's multi-hop accuracy on edited cases.
- "an outdated memory answers 58.0% of edited cases": the memory answers hops; the questioner (Claude Haiku 5.5) answers cases.
- "against 93.4% for the untrained model": "untrained" means "pretrained, not memory-trained"; ambiguous.
- "Continued training with replay repairs the memory (97.4%)": in Table 2, 97.4 is "Changes with replay (Mix-Review)" and "Continued training, matched" is 96.9.
- "a corrected 0.8B memory lifts a 9B reader of an outdated store": "corrected", "reader", "store" undefined; the evidence check is not mentioned; "corrected" here means replay-free fine-tuning, not the replay recipe of the previous sentence.
- "without harming other facts": means retention within one point.
- "accuracy on unseen questions": only Jaccard < 0.7.

**§1 Introduction**
- "Three updates come to mind", "helps less than one would hope": informal.
- "as known continual-learning recipes predict": recipes do not predict; "as prior continual-learning work reports".
- Paragraph 4 states HoH numbers before any mechanism by which a memory can "lift a 9B reader".
- "the trained questions themselves are always answered" vs "96–100%" (§5).
- "four to five times the six": 21/6 = 3.5, 32/6 = 5.3; say "3.5–5×".
- Contribution 2 "a larger memory ... do[es] not close the gap": supported only on Known.

**§2 Setting**
- §2.1 "three kinds of examples": mixing ratios, number of notes, presence of distractors, and whether notes ever conflict are not given, yet §3.2 depends on them.
- §2.1 "our memory is smaller so that every comparison below can be repeated with matched training cost": also say the question budget per sentence is far below MeMo's.
- Table 1 "Facts memorized 11,800": these are sentences (5.3 facts each by the paper's own count); "Sentences memorized".
- Table 1 "Test questions: 2–4 hop, via an LLM | single hop": HoH answers also go through an LLM (the reader); the row conflates question type with answering system.
- §2.2 "Ten thousand old evidence sentences of other changes serve as facts that do not change": reads as a contradiction; explain that these changes are excluded from the simulated timeline.
- §2.2 "From its July–December 2024 changes" vs Appendix C "June–December 2024".
- §2.2 "an answer is correct if it contains every word of the gold answer": no normalization or length limit stated; lenient toward verbose answers.
- §2.3 "two methods are matched when both agree": both what? ("when their FLOPs and example counts agree").
- §2.3 "costs 2% of a 9B reader's query": state the basis (FLOPs with the five-note prompt).

**§3 MQuAKE**
- Title "Retraining Works When One Sentence Holds One Fact": §3 never varies facts per sentence.
- §3 opening "(49.4% with the pretrained model), so answers come from memorized facts": the inference does not follow (see R3d).
- §3.1 "$\theta_{\mathrm{pre}}$" used without definition.
- Three hop-level measures ("Hop accuracy, Edited" in Table 2; "on the changed hops ... old value 99.4%"; "new value on 72.4%") are never reconciled; define which hops each includes.
- §3.2 "a 19.8% error on the changed hops costs 35 points": the error on changed hops is 27.6% (100 − 72.4); 19.8% is the old-value share only.
- §3.2 "a memory updated with replay answers 55% ... 45% ... 37% (development questions, §4)": §4 uses a replay-free memory; which memory is this, and where are its CIs?
- Table 2 caption "Reading: the memory reads the five BM25-retrieved sentences of the currently valid facts": say explicitly that, unlike HoH, the MQuAKE store contains no outdated sentences.

**§4 HoH-QA**
- §4.1 opens with a result ("gives the new value on 47.1%") before defining the system; swap order.
- §4.1 "The check is a tool for measuring how much the memory knows": then the direct measure is "Corrected memory alone"; the headline should be the system number with that caveat, or the memory-alone number.
- §4.1 "at matched FLOPs this update served the reader better than Mix-Review on development questions (Appendix C)": Appendix C reports test.
- Table 3 header "System (no dates)" and caption "mean of three seeds": seeds of what; no n; no SD.
- Table 4 caption "Known: share of test questions ... (development questions)": test or development? "33–36": range over what?
- "diff-span" (Table 4) is never named in the text; the text says "the words that differ from its old version".
- §4.3 "our pre-registered criterion of beating every baseline": list the baselines; does it include the date filter?
- §4.3 "twelve untargeted questions include one whose answer is the tested attribute for only 67.0% of sentences" vs §4.4 "67.4% for twelve".
- §4.4: how many questions does the log-guided prompt generate? Without that, 59.6% vs 51.0% (six) vs 67.4% (twelve) cannot be compared. "the gain over 51.0% came from asking for short answers": by which ablation?

**§5 Controlled experiment**
- "so the memory sees its wording for the first time": not implied by Jaccard < 0.7.
- "18.8 points below six distinct paraphrases": 78.2 − 59.5 = 18.7 (unless unrounded values; then say so).
- "far too little to explain a 34-point difference between k=1 and k=6": the 13% FLOPs gap is between k = 0 and k = 6; compare like with like.
- Paragraph 3 compares Known with the curve at the *mean* k (1.1 → "44.3%"), which is the wrong comparison (see B3).
- "a lower bound on how many facts a sentence offers": distinct answer strings can over-count facts (sub-spans, variants).
- Figure 1: no error bars; y-label "unseen-question accuracy" should become "held-out test-question accuracy" unless leakage is controlled; consider overlaying the observed HoH Known points at their empirical k.

**§6 Discussion**
- "one 0.8B query, 2% of the reader's cost, moved new answers from 47.1% to 72.7%": omits generation and training cost and the oracle.
- "more than any untargeted memory and close to the targeted one": 76.6–77.9 is above 72.7.
- "A training-free memory does not escape the problem": the RWKV experiment tests forgetting and state composition, not question targeting; the heading names a problem the paragraph does not test.

**§8 Conclusion**
- "only under a condition that existing systems do not state": MeMo's evidence grouping (§7) is a form of that condition; "only" is not established for other sizes or generators.
- "Merging and reading cannot update a memory": two α values of linear interpolation and one prompt.

**Limitations**: add the evidence-check dependence, that targeted questions also benefit retention questions (the 10,000 unchanged facts use HoH answers too), lexical-only leakage control, the closed-API questioner, and test-set reuse.

**Appendices**
- Appendix A "a budget of half of what Mix-Review would spend on the month's changes with equal replay": rephrase with numbers.
- Table 5 row J "Passed (74.5%)": if J passed, why is the main system the plain check at 72.7%? Explain the choice.
- Table 5 caption "All except M use targeted questions": state in §4 that system design was done with oracle memories.
- Appendix D: "$M-2$" vs "$m$"; "segment tree" intuition missing.
- Appendix E: "Closed-book training only" is not a testbed; "EvolvingQA" lacks a citation.

## 6. Does the abstract state claims the body supports?

**Length: 201 words** by whitespace count (with `\%` stripped and no citations), over the 200-word limit.

| Abstract sentence | Body support | Verdict |
|---|---|---|
| 1. MaaM definition | §1, §2.1 | OK, but plural "systems" rests on one cited system |
| 2. Research question | — | OK |
| 3. Merging 2.4–5.3%; outdated memory 58.0% vs 93.4% | Table 2, one seed; merging = two linear α only; "follow notes" control pending | Numbers supported; generality ("merging" as a class) not yet; "untrained" misleading |
| 4. "Continued training with replay repairs the memory (97.4%) when, as there, each sentence states one fact" | 97.4 supported (Mix-Review row) | The "when" clause is untested and contradicted by HoH targeted success on multi-fact sentences |
| 5. 47.1 → 72.7 if targeted; ≤52.7 otherwise | Tables 3–4, three seeds, replicated | Numbers supported, but (i) "target the attribute" hides that the generator saw the test answer (oracle); (ii) the evidence check and retrieval are not mentioned; (iii) the date filter at 76.6 without memory is omitted; (iv) 52.7 depends on a ±1-point retention cutoff while 57.7 exists |
| 6. "A controlled experiment explains why": 9.0 → 78.2; 59.5 | Figure 1, two seeds | Numbers supported; "explains" overclaims (ordinal agreement, undershoot unexplained, lexical-only leakage control); "unseen" overclaims |
| 7. "not knowing what will be asked multiplies the questions a memory needs" | §5 arithmetic only | Not tested; ignores cross-entity transfer |

**Candidate abstract (190 words, uses only numbers in the body):**

> Memory-as-a-model systems such as MeMo fine-tune a small language model on questions generated from documents, and a larger LLM queries it instead of retrieving text. We ask whether such a memory can be kept correct when facts change. On MQuAKE-Remastered, where each sentence states one fact, merging in a model trained on the changes leaves edited multi-hop accuracy at 2.4–5.3%, and an outdated 0.8B memory that reads the new facts supports 58.0%, against 93.4% before memorization; continued training with replay restores 97.4%. On real Wikipedia changes (HoH-QA), where a sentence states about five facts, an updated memory whose answers are checked against retrieved notes raises a 9B reader's new-value accuracy from 47.1% to 72.7% only when its training questions are written from the test answer, an oracle; without it, the best configuration that preserves unchanged facts reaches 52.7%, and filtering the store by date without any memory reaches 76.6%. A controlled experiment at fixed training size points to the cause: accuracy on held-out questions about an attribute rises from 9.0% to 78.2% as distinct paraphrases about it go from zero to six, against 59.5% for one question repeated six times.

If the realistic-targeting experiments (A1) are run, the fourth sentence should report the best non-oracle result instead of the cutoff-dependent 52.7%.
