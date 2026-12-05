# 비평 요청 17: 거의 완성된 원고 전체 (12월 04일 23:16 KST)

사용 방법: 아래 "Gemini에 붙여 넣을 글" 전체를 Gemini에 붙여 넣고, 받은 답을 채팅으로 주세요. 원고는 회색 메모를 뺀 평문이고 부록까지 들어 있습니다. 표는 '|'로 나눈 줄로 바꿨습니다.

이번 원고에서 바뀐 것(12월 4일 밤): 지난 비평(시니어 리뷰)의 지적을 반영했습니다. 4절 핵심 다섯 행을 표준 Transformer(Qwen2.5-1.5B)로 재현(부록 표), TIES 30% 확인(부록 A), 초록과 서론의 과장 표현 수정, 정의 보강(표 1, 4, 7, 부록 C).

---

## Gemini에 붙여 넣을 글

You are a strict senior reviewer for ACL Rolling Review. Below is the full text of a near-final long-paper draft (an analysis paper, not a method paper), including appendices. Tables are given as rows separated by '|'. Please give:
1. A score (soundness 1-5, overall assessment 1-5) and the three weaknesses that most limit the score, each with a concrete fix. Say whether each fix needs a new experiment (and roughly how expensive) or only rewriting.
2. Every sentence whose claim is stronger than the evidence shown in the paper (quote it, and propose a rewording that is not longer).
3. Places where a first-time reader cannot tell exactly what was measured, on which data, or how a number was computed (quote, and say what is missing).
4. Whether the positioning against prior work is fair: Allen-Zhu & Li 2024 (Physics of LMs 3.1), Ovadia et al. 2024, Mecklenburg et al. 2024, Chang et al. 2024, MeMo, WikiBigEdit, Longpre et al. 2021, Xie et al. 2024, ClashEval, CKL. What would a reviewer still call "already known", and what is genuinely new here?
5. Whether the title, abstract and contribution list match what the experiments show. Propose a better title if the current one overstates or understates the findings.
6. Line-level edits for the abstract and introduction: concise, plain English, no vague words.
Answer in English. Be specific and quote the text you refer to.

[PAPER TEXT]
## Abstract
 Memory-as-a-model systems such as MeMo fine-tune a small language model on generated questions, and a larger LLM queries it instead of retrieving text. We ask whether such a memory stays correct as facts change. On MQuAKE-Remastered, default MeMo-style merges leave edited facts at their old values (under 9% of edited cases correct across three seeds), reading new facts only partly overrides what the memory memorized, and continued training that includes unchanged facts restores it (97.4%). On monthly Wikipedia changes (HoH-QA), an updated memory brings a 9B reader of an outdated store near a clean store only when its training questions were written from the test answer (72.7% new-value accuracy vs.\ 47.1% alone, 75.3% clean); without the test answer it stays below date filtering (76.6%) under every combination rule we tested, including an oracle router. A controlled experiment explains the gap: a memory answers a held-out question about an attribute reliably only after training on several distinct paraphrases asking for it (44.3% with one, 78.2% with six), from 0.8B to 7B parameters. Question-trained memories therefore pay off mainly in undated stores where each document's queried attributes are known in advance.

% ================================================================ 뼈대 (2단계)

## Introduction

 Retrieval-augmented generation keeps knowledge in text and reads it at question time. Memory-as-a-model systems instead fine-tune a small language model on questions generated from a document collection and let a larger LLM query it as a tool [memo]. The memory answers from its weights, so the LLM does not read long retrieved passages; with a 14B memory and Qwen2.5-32B as the querying LLM, MeMo reports 48.3% on MuSiQue against 42.2% for HippoRAG2 [memo,gutierrez2025hipporag2].

 Facts change. Between the June and July 2024 Wikipedia snapshots, the sentence "Luka Dumančić \ldots\ plays for Rudeš" became "\ldots\ plays for NK Nafta Lendava." A memory that has learned the first version must start answering the second without losing what did not change, while the document store it was built from may still hold the old sentence. We ask whether a memory model can be kept correct as facts change, and what limits it.

 We first test updates on MQuAKE-Remastered [mquake_remastered], where a 0.8B memory memorizes 5,186 single-fact sentences before 1,358 change. Merging in a model trained on the changes, MeMo's way of adding a collection, leaves the querying LLM (questioner) under 9% correct on edited cases across four default merge methods and three seeds, because the original weights dominate; upweighting the changes instead loses unchanged facts. When the outdated memory reads five retrieved current facts, it still gives its old value on a fifth of changed sub-questions (58.0% of edited cases correct, against 93.4% before memorization). Training with replayed unchanged facts restores 97.4% at 28.5% of from-scratch FLOPs, and all three patterns replicate on a standard Transformer, Qwen2.5-1.5B-Instruct (one seed; default merges 5.2–10.7%).

 In MQuAKE every sentence states one fact, so generated questions automatically ask for the tested value; Wikipedia sentences state several. On monthly Wikipedia changes from HoH [ouyang2025hoh], checking a monthly-updated memory's answers against five retrieved notes raises a 9B reader's new-value accuracy on an outdated store from 47.1% to 72.7% only with targeted (oracle) questions written from the test answer. Without the oracle, every memory and combination rule we tried, including an oracle router and a reader shown the memory's answer, stays below filtering the store by date (76.6%), and a strong initial memory hurts when the monthly updates miss the changed attribute.
 A controlled experiment traces this gap to question targeting. At six training questions per sentence, held-out accuracy rises from 9.0% with no paraphrase of the tested attribute to 78.2% with six distinct ones, while one question repeated six times gives 59.5%; the effect holds under low lexical overlap and from 0.8B to 7B parameters, in hybrid and standard Transformers. Knowing only the name of each sentence's tested attribute recovers most of this gap (67.8% vs.\ 46.8% for untargeted questions), whereas a list of 50 common attributes does not (52.4%).
 Our contributions are:

\setlength-sep0pt
- Default merges leave old values and reading only partly overrides memorization, in hybrid and standard Transformer memories (Section <sec:mquake>).
- On Wikipedia changes, memories without test-answer questions stay below date filtering under every combiner we tested, and strong initial memories hurt when updates miss the changed attribute (Section <sec:hoh>).
- A controlled experiment links this gap to the number of distinct questions per tested attribute from 0.8B to 7B (Section <sec:why>).

## Setting

### Memory

 In a memory-as-a-model system [memo], a small memory LM learns a corpus by fine-tuning on LLM-generated question–answer pairs and answers sub-questions with short phrases from its weights, while a larger LLM issues sub-questions and composes the final answer without retrieval.

 Our default memory is Qwen3.5-0.8B [qwen35], and Qwen3.5-9B generates its training questions. Each memorized sentence yields closed-book QA pairs (no context), reading QA pairs (the sentence plus zero, two or four random collection sentences as notes that never contradict the memorized value), and the plain-text sentence itself. Unlike MeMo, which trains 1.5B–14B memories on QA pairs alone (\approx125 per multi-sentence document), we include plain text so every fact appears in training and reading examples so the memory keeps its ability to use notes (Appendix <app:dropped>). Loss is taken on answer tokens only (all tokens for plain text) over six epochs of full fine-tuning (AdamW, lr 2×10^-5, batch size 16).

### Testbeds

 Although our two testbeds differ in edit realism, hop count, and querying setup, our analysis turns on whether generated training questions automatically target the tested attribute.

 MQuAKE-Remastered. We use CF-6334 of MQuAKE-Remastered [mquake_remastered] (1,000-edit split), which fixes contaminated and conflicting cases in MQuAKE [mquake]. Each fact is a single-fact sentence from a cloze prompt (e.g., "The author of The French Lieutenant's Woman is John Fowles"). The memory memorizes 5,186 facts before 1,358 change (John Fowles → William Gibson). We evaluate 1,000 edited and 2,010 unedited multi-hop cases (2,464 two-hop, 415 three-hop, 131 four-hop). The questioner (Claude Haiku 5.5) asks one sub-question at a time using only the memory's answers (Appendix <app:prompts>). Following MQuAKE, multi-hop accuracy credits a case if any of its three question paraphrases yields an answer containing the gold answer or an alias (lowercased, punctuation and articles stripped). We also query the memory on every gold sub-question directly (hop accuracy, free of the questioner), calling sub-questions on edited facts changed hops.

 HoH-QA. From HoH's monthly Wikipedia snapshot diffs for July–December 2024 [ouyang2025hoh], we sample 300 filtered changes per month (150 dev, 150 test; Appendix <app:hoh>), each with old/new answers, old/new evidence sentences, and a question (e.g., "Which team does Luka Dumančić play for?"). Old sentences from 10,000 other changes (whose new versions never enter the store) serve as unchanged facts. The memory memorizes 11,800 sentences valid in June 2024 and updates monthly on new sentences. An outdated store appends new sentences without deleting old ones (which requires knowing what each replaces), and a Qwen3.5-9B reader answers from five BM25-retrieved sentences. We report new-value accuracy (New) in the month of change, old only, and retention (mean accuracy on not-yet-changed facts and 1,000 unchanging facts); an answer is correct if it contains all lowercased, punctuation-stripped words of the gold answer.

### Cost

 Budget-matched training comparisons match both training FLOPs and per-type example counts using length-based FLOPs (Appendix <app:training>; question generation excluded). We pre-specified success criteria before most comparisons (exceptions in Tables \reftab:candidates and \reftab:mquake_more), report rejected runs (Appendices \refapp:hoh, \refapp:more), and compute 95% paired bootstrap CIs over test questions (2,000 resamples on MQuAKE, 10,000 on HoH-QA; seeds averaged per question).

## Memory Updates

 All rows in Table <tab:mquake> use the same questioner; all but the pretrained and from-scratch rows start from θ_0, which has memorized the 5,186 original facts. With θ_0 and no update, the questioner answers 98.1% of unedited cases (49.4% with the pretrained model) and 2.4% of edited cases; on the changed hops θ_0 gives the old value 99.4% of the time. The pretrained model's 49.4% on unedited cases, above its 39.6% hop accuracy, suggests that the questioner sometimes uses its own knowledge; hop accuracy supports every conclusion below.

== TABLE tab:mquake
- | Multi-hop accuracy | Hop accuracy | Training cost
- Memory | Edited | Unedited | Edited | Unedited | FLOPs | Examples
- Pretrained, no reading | 5.9 | 49.4 | 13.1 | 39.6 | 0 | 0
- Pretrained, reading | 93.4 | 97.4 | 96.7 | 99.1 | 0 | 0
- Outdated (θ_0), no reading | 2.4 | 98.1 | 18.0 | 98.9 | 0 | 0
- Outdated (θ_0), reading | 58.0 | 98.8 | 77.0 | 99.0 | 0 | 0
- Outdated (θ_0), reading, follow notes | 53.1 | 98.2 | 71.3 | 98.3 | 0 | 0
- Merging with a model trained on the changes alone (MeMo-style)
- \quad linear α=0.25 | 2.4 | 97.8 | 18.1 | 99.0 | 26.3% | 98,376
- \quad linear α=0.5^\ast | 5.3 | 95.7 | 24.4 | 97.4 | 26.3% | 98,376
- \quad linear α=0.7 | 72.5 | 37.0 | 86.1 | 48.0 | 26.3% | 98,376
- \quad linear α=0.8 | 73.3 | 18.6 | 88.3 | 21.3 | 26.3% | 98,376
- \quad task arithmetic^\ast | 5.0 | 88.5 | 22.1 | 89.6 | 26.3% | 98,376
- \quad TIES^\ast | 3.7 | 96.8 | 20.7 | 97.9 | 26.3% | 98,376
- \quad DARE^\ast | 7.3 | 39.2 | 16.7 | 35.0 | 26.3% | 98,376
- Fine-tuning a copy of θ_0 on the changes, then interpolating
- \quad α=0.25 | 2.9 | 97.7 | 18.3 | 98.8 | 17.5% | 65,584
- \quad α=0.5 | 24.3 | 95.7 | 49.3 | 97.5 | 17.5% | 65,584
- \quad α=0.7 | 85.8 | 79.2 | 95.0 | 87.5 | 17.5% | 65,584
- \quad α=0.9 | 81.3 | 49.1 | 92.5 | 65.0 | 17.5% | 65,584
- \quad α=1 (changes only)^\dagger | 78.0 | 36.0 | 90.8 | 54.3 | 17.5% | 65,584
- Continued training, matched | 96.9 | 97.3 | 99.7 | 98.5 | 28.5% | 131,168
- Training with replay^\ast | 97.4 | 97.4 | 99.7 | 98.8 | 28.5% | 131,168
- Retraining from scratch | 96.8 | 98.0 | 99.8 | 99.2 | 100% | 374,922
- Caption: Updating a memory after 1,358 of its 5,186 facts change (MQuAKE-Remastered, 1,000-edit split). Multi-hop accuracy: Claude Haiku 5.5 answers 1,000 edited and 2,010 unedited cases by querying the memory one hop at a time. Hop accuracy: the memory answers each gold sub-question directly (all sub-questions of a chain; changed hops: Table <tab:merge_scale>). Reading: the memory reads the five BM25-retrieved sentences of the currently valid facts. Training cost is relative to retraining from scratch (memorizing θ_0 on the original facts took 374,418 examples); training on the changes takes six epochs for merging, as in memorization, and four for the other updates. Seed 0 shown; ^\ast: three update seeds, multi-hop edited / unedited ranges 96.7–97.4 / 97.4–97.9 (replay), 5.3 / 95.7–96.2 (linear α=0.5), 3.2–3.7 / 96.4–96.8 (TIES), 4.8–5.5 / 87.9–89.8 (task arithmetic) and 7.3–8.9 / 37.2–39.2 (DARE); \dagger: second seed 78.8 / 40.0.

### Merging

 MeMo adds a document collection by training a separate memory on it and merging the memories [memo]. That setting adds disjoint documents (where MeMo's best merge, TIES, already trails retraining on the union by 11 points); here the two memories disagree on the same questions. We train the pretrained model (θ_\mathrmpre) on the changed facts alone and combine its weights θ_E with θ_0 by linear interpolation, (1-α)θ_0 + αθ_E. On the task vectors θ_0-θ_\mathrmpre and θ_E-θ_\mathrmpre, we also apply task arithmetic [ilharco2023taskarith], TIES [yadav2023ties] and DARE [yu2024dare]. We also interpolate θ_0 with a copy of itself fine-tuned on the changes, the variant used for lifelong editing [wikibigedit].

 None of these merges inserts the new values while keeping unchanged facts. At default weights, the old values remain: edited-case accuracy is 2.4% and 5.3% after linear merging (α=0.25, 0.5) and 5.0%, 3.7% and 7.3% after task arithmetic, TIES and DARE (DARE also drops unedited cases to 39.2%; Table <tab:mquake>). On changed hops the memory gives the old value 87.4% of the time at α=0.5 and 94.2% after TIES, MeMo's best merge, with edited hop accuracy at 16.7–24.4% (99.7% with replay). Interpolating with a fine-tuned copy trades one error for the other: as α grows from 0.25 to 0.7, edited hop accuracy rises from 18.3% to 95.0% while unedited falls from 98.8% to 87.5% (α=1: 36.0% multi-hop unedited); the best multi-hop balance is near α=0.7 (85.8% / 79.2%; α=0.6, 0.8 in Table <tab:mquake_more>), well below replay (97.4% / 97.4%). Qwen2.5-1.5B-Instruct shows the same trade-off: α=0.7 and 0.8 reach 68.5% and 77.7% on edited cases but 66.0% and 34.1% on unedited ones (Table <tab:q25>).

 Task vectors. The original memory's task vector \tau_0=θ_0-θ_\mathrmpre has L2 norm 94.2 against 43.7 for \tau_E=θ_E-θ_\mathrmpre (θ_0: 374,418 examples on original facts; θ_E: 98,376), a ratio near 2 across all 24 layers (1.92–2.10) and embeddings (2.19), so equal averaging lets θ_0 dominate. The two vectors are nearly orthogonal inside the layers (cosine 0.05–0.16) and aligned only in the shared embeddings (0.81; overall 0.69). Upweighting θ_E via α or task-arithmetic scaling θ_\mathrmpre+\tau_0+c \tau_E (Table <tab:merge_scale>) flips changed hops to the new value (87.4% old at α=0.5 vs.\ 90.4% new at α=0.7) while collapsing unedited hops (97.4% to 48.0%; above α=0.8, edited hop accuracy also dips because edited chains contain unchanged hops). At matched norm (c=2.155), new values reach 58.5% on changed hops while unedited hops fall to 19.1%. Scaling \tau_E in layers alone gives 55.2% new values and 29.7% unedited hops, whereas embeddings alone add almost no new values (11.3%) yet cut unedited hops to 50.0%: without null-space constraints on prior representations [fang2025alphaedit], nearly orthogonal layer updates still perturb unchanged activations. Matching training steps instead (24 epochs on changes, 393,504 examples; \|\tau_E\|=87.1) behaves similarly: linear α=0.5, task arithmetic and TIES reach 59.8–64.5% new values on changed hops but 70.1%, 37.3% and 56.3% on unedited hops, reflecting θ_E's standalone hop accuracy of 84.4% edited and 5.9% unedited (84.2% and 4.7% at 24 epochs).

== TABLE tab:merge_scale
- | Hop accuracy | Changed hops
- Merge | Edited | Unedited | New | Old
- Linear, (1-α)θ_0+αθ_E
- α=0.25 | 18.1 | 99.0 | 1.1 | 99.5
- α=0.5 | 24.4 | 97.4 | 9.0 | 87.4
- α=0.7 | 86.1 | 48.0 | 90.4 | 7.4
- α=0.8 | 88.3 | 21.3 | 99.7 | 0.2
- α=0.9 | 85.7 | 10.7 | 99.9 | 0.0
- Task arithm., θ_\mathrmpre+\tau_0+c \tau_E
- c=1 | 22.1 | 89.6 | 7.2 | 86.1
- c=1.25 | 31.6 | 69.8 | 20.1 | 65.5
- c=1.5 | 42.2 | 48.5 | 35.6 | 44.1
- c=1.75 | 49.4 | 32.4 | 47.6 | 27.3
- c=2.155^\ast | 55.1 | 19.1 | 58.5 | 12.4
- c=3 | 49.8 | 9.8 | 55.7 | 4.9
- c=4 | 29.6 | 8.3 | 32.4 | 3.6
- Caption: Merging θ_0 with θ_E at increasing weight on θ_E (MQuAKE-Remastered, direct gold sub-questions, one seed). Changed hops: % of 1,986 changed sub-questions containing the new or old value (non-exclusive). ^\astNorm of c \tau_E matched to \tau_0.

### Reading

 Reading five BM25-retrieved current sentences works before memorization (93.4% edited cases; 96.1% new values on changed hops), but drops to 58.0% with the outdated memory (\Delta=-35.4, 95% CI [-38.8, -32.2]). Reading identical notes, θ_0 gives the new value on 72.4% of changed hops and its memorized old value on 19.8% (e.g., answering Lockheed Martin for C-130J Super Hercules despite a note stating Rolls-Royce); missing 27.6% of changed hops costs 35 multi-hop points.

 Appending "If the notes disagree with what you remember, answer according to the notes" (unseen in training) lowers accuracy to 53.1% (24.1% old values on changed hops). Training on conflicting notes teaches preference for notes (Table <tab:candidates>, row E) but requires updating weights. With Qwen2.5-1.5B-Instruct, persistence is stronger: edited accuracy falls from 84.6% (pretrained) to 33.5% (\Delta=-51.1, [-54.2, -47.9]), with old values on 47.7% of changed hops (Table <tab:q25>), echoing reader knowledge conflicts [longpre2021conflicts].

### Replay

 Fine-tuning on changes alone learns them (78.0% edited) but forgets unchanged facts (36.0% unedited). Mixing changes with replayed unchanged-fact questions [rolnick2019replay] restores 97.4% on both (96.7–97.4% / 97.4–97.9% over three seeds) vs.\ 96.8% / 98.0% from scratch at 28.5% of the FLOPs. Uniform continued training on all current facts matches this at 28.5% FLOPs (96.9% / 97.3%; \Delta=+0.5, [-0.5, +1.5]), whereas singling out changes wins at 5.8% FLOPs (93.2% vs.\ 65.9%) and across ten sequential batches (93.4% vs.\ 86.2%; Appendix <app:more>). Unlike Mix-Review [he2021mixreview], which mixes pretraining data and struggled on updates in CKL [jang2022ckl], we replay unchanged memorized facts. On Qwen2.5-1.5B-Instruct, replay reaches 96.8% while default merges stay at 5.2–10.7% (Table <tab:q25>). Because every MQuAKE sentence states one fact, generated questions always target the tested value; Section <sec:hoh> turns to multi-fact Wikipedia sentences.

## Memory with Retrieval

### Setup
 Unlike Section <sec:mquake>'s standalone memory, here the memory assists a reader over an existing text store that retains every unchanged fact, so cheap replay-free updates suffice.
 Reading five retrieved notes from the outdated store, Qwen3.5-9B gives the new value on 47.1% of changes and the old value alone on 31.1%, as retrieved notes often hold both versions. We combine memory and reader via an evidence check: the memory answers closed-book; if every word of its answer appears in the five retrieved notes, we use it, and otherwise fall back to the reader (which cannot block a wrong memory answer that happens to appear in the notes, such as an old value or another fact). We also test an adapted ClashEval rule [wu2024clasheval] that picks whichever source (memory alone or reader with notes) has the higher within-month mean token-probability percentile across that month's evaluation batch.

 Each month the memory fine-tunes on that month's new sentences without replay (5.9×10^15 FLOPs, \approx16,650 examples over six months; 1.6% of initial memorization), which beat replay at matched FLOPs because retrieval recovers forgotten facts (81.2% vs.\ 62.0% on dev, smaller memory; Appendix <app:hoh>).
 With targeted questions (an oracle), the generator sees the sentence and HoH's gold answer to write six paraphrases; with untargeted questions, it sees only the sentence. Both drop generated questions with \ge0.7 word-set Jaccard overlap with the test question.

### Targeted Questions

 With targeted questions, the evidence check lifts new-value accuracy from 47.1% to 72.7%, cuts old-only answers to 8.8%, and preserves retention (79.1% vs.\ 77.4%; Table <tab:hoh>), trailing a clean store (old sentences removed) by 2.7 points ([-5.1, -0.3]) and beating ClashEval's rule by 2.3 ([+1.0, +3.6]; applying the check to the reader's closed-book answers gives 43.6%). After six updates, accuracy across all 900 changes is 66.5% due to gradual forgetting; results replicate on 900 disjoint changes (75.8% vs.\ 49.3%) and a second initial-memory seed (73.4%).

== TABLE tab:hoh
- System | New | Old | Ret. | 6 mo.
- 9B reader, no notes | 2.7 | 4.4 | 4.5 | 2.7
- 9B reader + outdated store | 47.1 | 31.1 | 77.4 | 47.8
- Check on the reader's own answer | 43.6 | 31.1 | 72.3 | 43.9
- Updated memory alone | 65.8 | 4.1 | 56.4 | 52.9
- ClashEval rule (adapted) | 70.4 | 7.5 | 77.8 | 61.6
- Evidence check | 72.7 | 8.8 | 79.1 | 66.5
- 9B reader + clean store | 75.3 | 0.7 | 77.7 | 75.1
- 9B reader + date filtering | 76.6 | 2.3 | 76.7 | 75.0
- Evidence check + date filtering | 80.4 | 1.8 | 78.3 | 77.7
- Caption: HoH-QA test questions with targeted (oracle) memory questions (mean of three update seeds; last two rows use dates). New: new-value accuracy in the month of change; Old: old value only; Ret.: retention (Section <sec:setting>); 6 mo.: all 900 changes after six months.

 When entries carry timestamps, date filtering (removing older sentences with \ge0.5 word-set Jaccard similarity among BM25's top 20 matches for each post-June sentence) reaches 76.6% without any memory (77.9% with dated notes, each prefixed by its snapshot month), slightly above the clean store as it also prunes 647 distracting valid near-duplicates. Adding the targeted memory reaches 80.4% (80.7% with dated notes, +2.8 over reader alone, [+1.3, +4.4]).

### Untargeted Questions

 With six untargeted questions per sentence, the evidence check falls to 44.7% (Table <tab:untargeted>): the memory alone knows only 20.0% of new values and 25.2% retention, and wrong memory answers present in the notes drag system retention from 77.4% to 69.2%. We tested four test-answer-free remedies: (i) change-span updates targeting words where the new sentence differs from its old version (72.3% contain HoH's answer, though knowing the old sentence is an alignment the outdated store lacks and would already yield the 75.3% clean store by deletion); (ii) a dev-tuned confidence threshold; (iii) twice the update budget; and (iv) twelve questions per sentence (1.8× memorization FLOPs). None met our pre-set criterion (beating reader alone and ClashEval's rule on New while losing \le1 retention point): "Untargeted, 12" reaches 52.7% (+5.6 over reader, [+3.6, +7.6]; +2.3 over ClashEval's 50.3%, [0.0, +4.7], and +11.2 on retention), while doubling the budget hits 57.7% at -2.2 retention; on the date-filtered store, untargeted memory hurts (68.3% vs.\ 77.9%). Crucially, even an oracle router [hu2024routerbench] picking whichever of reader or memory is right per question caps at 56.1% for six untargeted questions and 64.3–69.6% across all remedies (Table <tab:untargeted>, Ceil.), all below memory-free date filtering (76.6%; targeted ceiling: 76.9%). A combiner that writes its own answer does no better: shown the memory's answer below the notes (Appendix <app:prompts>), the 9B reader reaches 45.7–59.4% with these untargeted memories and 62.6% with the targeted one, 10.1 points below the evidence check (three seeds). Knowing only each sentence's tested attribute name (the generator of Section <sec:why>, given the name but not the answer) recovers much of the new-value gap in the full system, 66.1% (+19.0 over the reader, [+16.0, +22.2]), but loses 3.7 retention points ([-4.8, -2.6]), and its router bound (72.0%) also stays below date filtering. A list of the 50 attributes most often asked about other sentences (Section <sec:why>) gives only 46.4% (+1.8 over six untargeted questions, [-0.8, +4.3]). The retention losses come from the check accepting wrong memory answers that happen to appear in the notes: where it replaced the reader's answer on a retention question (16–21% of them; test, three seeds), the memory was wrong 23% of the time with targeted, 43% with attribute-name and 58% with untargeted questions.

== TABLE tab:untargeted
- | Check | Alone | | 
- Training questions | New | Ret. | New | Ret. | Ceil. | Known
- None (reader only) | 47.1 | 77.4 | – | – | – | –
- Targeted, 6 (oracle) | 72.7 | 79.1 | 65.8 | 56.4 | 76.9 | 72–73
- Attribute name, 6^\ddagger | 66.1 | 73.7 | 58.3 | 48.3 | 72.0 | 60–64
- Attribute list, 6 | 46.4 | 70.4 | 27.7 | 33.3 | 59.4 | 42–45
- Untargeted, 6 | 44.7 | 69.2 | 20.0 | 25.2 | 56.1 | 33–36
- \quad + change-span | 55.4 | 67.5 | 46.3 | 18.6 | 66.1 | 33–36
- \quad + threshold | 55.0 | 76.1 | 46.3 | 18.6 | 66.1 | 33–36
- \quad + twice the budget | 57.7 | 75.2 | 52.3 | 15.2 | 69.6 | 33–36
- Untargeted, 12, (i)+(ii) | 52.7 | 76.9 | 42.7 | 27.8 | 64.3 | 41–47
- \quad ClashEval rule | 50.3 | 65.7 | – | – | 64.3 | 41–47
- Caption: HoH-QA test accuracy by training-question source (three update seeds). Indented rows add (i)–(iii) cumulatively; "Untargeted, 12" uses (i), (ii), (iv), followed by ClashEval's rule on that memory. Ceil.: oracle-router upper bound picking the right answer of reader or memory. Known: % of dev questions answered before updates (not-yet-changed old values and unchanging facts). ^\ddaggerQuestions written from each sentence's tested attribute name, a weaker per-sentence oracle (Section <sec:why>); Attribute list: from a list of the 50 attributes most often asked about other sentences, no oracle.

 Crossing initial memorization with monthly updates separates their roles (Table <tab:crossing>): retention tracks the initial memory (78.2–79.1% targeted vs.\ 69.2–69.6% untargeted), whereas untargeted updates perform worse atop a targeted initial memory than an untargeted one (28.7% vs.\ 44.7%), as strongly memorized old values persist (38.2% alone) and pass the check against old sentences in the store, mirroring Section <sec:mquake>. Even before updates, untargeted memories answer only 33–47% of dev questions vs.\ 72–73% for targeted ones (Known), and although 67.2% of sentences get at least one exact-answer hit among twelve untargeted questions (retrieving similar logged questions gives 59.6% vs.\ 59.8% random at six; Appendix <app:more>), Section <sec:why> shows why one hit is insufficient. A standard Transformer memory (Qwen2.5-1.5B-Instruct, one update seed) reproduces every row within 4 points (Table <tab:q25hoh>; 71.0% targeted, 42.9% untargeted, 27.8% crossed).

== TABLE tab:crossing
- Training questions | Check | Alone
- Initial | Updates | New | Old | Ret. | New | Old
- Targeted | Targeted | 72.7 | 8.8 | 79.1 | 65.8 | 4.1
- Targeted | Untargeted | 28.7 | 46.5 | 78.2 | 12.3 | 38.2
- Untargeted | Targeted | 76.0 | 6.6 | 69.6 | 71.9 | 1.9
- Untargeted | Untargeted | 44.7 | 25.4 | 69.2 | 20.0 | 9.3
- Caption: HoH-QA test questions when the initial memory and the monthly updates use different training questions (six per sentence; three update seeds). Old: % of changed facts answered with the old value alone. Check: evidence check with the 9B reader; Alone: the updated memory without notes. The first and last rows are the targeted and untargeted rows of Table <tab:untargeted>.

## Question Targeting

 To isolate how many training questions ask for the tested attribute, we take 2,000 unchanged-fact sentences from Section <sec:hoh> that have six targeted questions and at least six untargeted questions about other attributes (whose answers neither contain nor are contained in the tested answer; no question mentions the tested answer). Each sentence is trained for six epochs on its plain text plus six closed-book questions (no reading examples): k \in \0,1,2,4,6\ distinct targeted paraphrases and 6-k untargeted questions, or one targeted question repeated six times, tested on HoH's question (<0.7 Jaccard overlap).

== FIGURE fig:targets: Held-out accuracy after training on six questions per sentence, of which k are distinct paraphrases of the tested attribute (2,000 sentences, two-seed mean; hollow markers at k=6: one question repeated six times; Table <tab:sizes>).

 Accuracy rises with every paraphrase: 9.0%, 44.3%, 63.3%, 74.6% and 78.2% for k = 0, 1, 2, 4, 6 (Figure <fig:targets>; seeds differ by \le1.5, 2.6 and 2.9 points for 0.8B, 2B and 4B), whereas repeating one question six times gives 59.5% (+15.2 over k=1, -18.8 vs.\ k=6). Trained questions themselves reach 95.7–99.7% in every condition; what changes is answering an unseen question about the tested attribute (k=6 costs 13% more FLOPs than k=0).
 Model size. Across Qwen3.5 2B/4B and standard Transformers Qwen2.5-1.5B/7B-Instruct (Table <tab:sizes>), larger memories lift small-k accuracy, shrinking the k=1→ 6 gain from 33.9 (0.8B) to 24.0 (2B) and 17.8 (4B) and variety over repetition from 18.8 to 13.4 and 11.6. Qwen2.5-1.5B tracks the 0.8B curve within 4 points at every k (\Delta_1=29.2, \Delta_\mathrmR=14.8), ruling out a hybrid-specific artifact, and Qwen2.5-7B (20.0% at k=0, 65.1% at k=1) still gains 17.6 points at k=6 and 9.4 from variety ([8.1, 10.8]; Adafactor, compared loosely across sizes); every other gain in Table <tab:sizes> has a 95% CI lower bound \ge10 points (Appendix <app:more>).

== TABLE tab:sizes
- Memory | k=0 | 1 | 2 | 4 | 6 | Rep. | \Delta_1 | \Delta_\mathrmR
- 0.8B | 9.0 | 44.3 | 63.3 | 74.6 | 78.2 | 59.5 | 33.9 | 18.8
- 2B | 15.8 | 56.8 | 71.4 | 79.0 | 80.8 | 67.5 | 24.0 | 13.4
- 4B | 23.5 | 64.6 | 74.9 | 80.3 | 82.3 | 70.7 | 17.8 | 11.6
- 1.5B^\ast | 8.7 | 48.1 | 65.4 | 76.8 | 77.3 | 62.5 | 29.2 | 14.8
- 7B^\dagger | 20.0 | 65.1 | 74.9 | 80.3 | 82.8 | 73.4 | 17.6 | 9.4
- Caption: Held-out accuracy by distinct targeted paraphrases k of six questions (2,000 sentences, two seeds). Qwen3.5 except standard Transformers ^\astQwen2.5-1.5B- and ^\dagger7B-Instruct (trained with Adafactor). Rep.: one question repeated 6×; \Delta_1: k=6 minus 1; \Delta_\mathrmR: k=6 minus Rep.

 Lexical proximity does not explain the curve: on the 434 sentences where all six paraphrases have <0.4 Jaccard overlap with the test question, accuracy still climbs from 25.0% (k=1) to 38.9%, 49.9% and 54.5% (k=6) vs.\ 35.7% for repetition (0.3 and 0.5 thresholds in Appendix <app:more>). On the 313 sentences where the paraphrase used at k=1 and in Rep.\ is also the k=6 paraphrase nearest to the test question (Qwen3-Embedding-4B), accuracy is 56.1%, 72.7% and 81.0% (+8.3 from variety vs.\ +18.8 overall; +11–28 unpaired within similarity bins): roughly half of variety's gain comes from landing a paraphrase closer to the test wording, and half from multi-phrasing exposure itself.

 Generators. Training the same 2,000 sentences without test answers (Table <tab:sources>), untargeted generation reaches 46.8% at six questions (47.4% with Claude Haiku 5.5) and 50.9% at twelve. Writing four paraphrases per extracted fact [mecklenburg2024injecting] reaches 63.7% at 18.8 questions per sentence (2.54× oracle FLOPs), covering fewer tested answers than untargeted-12 (62.8% vs.\ 68.4%, due to omitted facts or wider spans) but aiming more questions per sentence at them (2.4 vs.\ 1.2). Naming each sentence's tested attribute reaches 67.8% at six questions, whereas the 50 most frequent attribute names from other sentences match 30% of tested attributes verbatim and reach 52.4%. Unlike pretraining biography transfer [allenzhu2024physics31], giving half the sentences k=6 and half k=0 leaves the k=0 half at 8.6% and 8.5% (vs.\ 9.0%): across HoH's diverse attributes, the cost is paid per sentence. Reading Figure <fig:targets> at each sentence's count of answer-containing questions matches the three highest-aim non-oracle sets within 3 points, underestimates the other three by 5–9 (partial overlaps at k=0), and overestimates Section <sec:hoh>'s 6× larger memories by 4–10 (Appendix <app:more>).

== TABLE tab:sources
- Question set | Q/s. | Hit | Aim/s. | Acc. | FLOPs
- Untargeted, 6 | 5.5 | 54.2 | 0.7 | 46.8 | 0.85
- \quad by Claude Haiku 5.5 | 5.4 | 64.8 | 0.7 | 47.4 | 0.88
- Untargeted, 12 | 10.2 | 68.4 | 1.2 | 50.9 | 1.43
- Attribute list, 6 | 5.6 | 62.2 | 1.0 | 52.4 | 0.88
- Per fact, 4 each | 18.8 | 62.8 | 2.4 | 63.7 | 2.54
- Attribute name, 6 | 5.6 | 73.2 | 3.9 | 67.8 | 0.90
- Targeted, 6 (oracle) | 6.0 | 100 | 6.0 | 78.2 | 1.00
- Caption: Training the 2,000 sentences (0.8B memory, two seeds) with Qwen3.5-9B questions (except row 2) without (top six) or with (bottom) the test answer. Q/s.: questions/sentence; Hit: % of sentences with a question whose answer equals the tested answer as a word set; Aim/s.: hits/sentence; FLOPs: vs.\ oracle.

## Discussion

 Knowing the question. On Table <tab:sources>, per-sentence attribute names closed two thirds of the untargeted-to-oracle gap (in the full system, three quarters of it in new values but under half in retention), but 50 common attributes closed under a fifth (under a tenth in the full system).

 When to use such a memory. If documents are edited in place and dated, filter the store by date: it beat every memory we trained, and on the filtered store only the oracle-targeted memory still added new values (80.7% vs.\ 77.9% with dated notes), while attribute-name and attribute-list memories lowered them (74.9% and 68.1%). If the fields users ask about are fixed and known, a timestamped structured store holds them directly. A question-trained memory fits undated free-text stores with known attribute types: train it on several distinct paraphrases per expected attribute (Section <sec:why>), update it on each new document, and use its answer only when the retrieved notes contain it (Section <sec:hoh>); with attribute names known, this raised new-value accuracy by 19.0 points at a cost of 3.7 retention points. For open-ended questions about multi-fact documents, our memories were unreliable.

 Baselines. Because HoH edits sentences in place, near-duplicate date filtering beat every memory without training; reworded updates across distinct documents remain untested (a recurrent-state memory, RWKV-7, forgot more than reading; Appendix <app:state>).

## Related Work

 Parametric knowledge. MeMo fine-tunes a small LM on generated QA and merges disjoint collections without editing memorized facts [memo]; without grouping questions by test-evidence document, its MuSiQue accuracy falls from 42.9% to 24.2%. Others store corpus knowledge in modular LMs [wikidyk2026], LoRAs [su2025parametricrag], KV caches [eyuboglu2025cartridges], memory tokens [wang2024memoryllm] or self-edits [zweiger2025seal].

 Editing and merging. Weight editors [rome,memit,fang2025alphaedit] and side-memory routers [grace,wise] target specific edits, evaluated multi-hop on MQuAKE [mquake,mquake_remastered]. Continual learning uses replay and regularization [jang2022ckl,jang2022temporalwiki], though index updates beat model updates on streaming QA [liska2022streamingqa], and lifelong editing favors repeated interpolation with retrieval [wikibigedit] over MeMo's one-shot task-vector merges [wortsman2022soups,ilharco2023taskarith,yadav2023ties,yu2024dare].

 Conflicts and extraction. Fine-tuned readers favor memorized facts over contradicting passages [longpre2021conflicts], whereas general LLMs follow counter-evidence unless memory-supporting text co-occurs [xie2024conflicts] or priors are confident [wu2024clasheval], degrading RAG on outdated stores [ouyang2025hoh]. Single-form facts resist extraction under new phrasings [allenzhu2024physics31,jiang2024preinstruct,berglund2024reversal], unknown-fact SFT is slow [gekhman2024finetuning], and diverse synthetic QA/rewrites help [ovadia2024finetuning,yang2025entigraph,mecklenburg2024injecting,lin2025activereading], whereas duplicates fade faster [chang2024acquire]; even mixing text and QA, unknown test attributes receive too few paraphrases.

## Conclusion
 When every sentence states one fact, replay updates a small LM memory reliably, whereas MeMo-style merging keeps old values (or loses unchanged facts when rescaled) and reading fixes only part of an outdated memory's answers. On HoH's in-place Wikipedia changes, our 0.8B and 1.5B memories without test-answer questions stay below date filtering, even under an oracle router or with per-sentence attribute names, and strong initial memories hurt when updates miss the changed attribute. Across 0.8B–7B models, reliable extraction requires multiple varied questions per tested attribute, so question-trained memories pay off mainly when each document's queried attributes are known; evaluations should report how training questions relate to test queries.

## Limitations

 Our memories are 0.8B models (2B, 4B and a 7B Transformer in Section <sec:why>, 2B in one exploratory run), and Qwen3.5-9B writes the training questions (Claude Haiku 5.5, sampled rather than greedy, gave the same accuracy in one control); the gain from one paraphrase to six shrinks with memory size (33.9, 24.0 and 17.8 points for 0.8B, 2B and 4B Qwen3.5 memories; 29.2 and 17.6 for 1.5B and 7B Qwen2.5 Transformers), as does the gain from variety over repetition (18.8, 13.4 and 11.6; 14.8 and 9.4), but 4B and 7B gain about the same (17.8 and 17.6), so whether much larger memories need fewer questions is untested; the main experiments use Qwen3.5-0.8B, a hybrid of gated delta rule and full attention layers; Sections \refsec:mquake and \refsec:why also test standard Transformers (Qwen2.5-1.5B-Instruct, one seed in Section <sec:mquake>, and Qwen2.5-7B-Instruct in Section <sec:why>), and Section <sec:hoh> for its main rows (Qwen2.5-1.5B-Instruct, one update seed). Other query-trained parametric memories [memo,eyuboglu2025cartridges,su2025parametricrag] may share this sensitivity; we tested only fine-tuned LMs. We use two testbeds; Wikipedia changes whose consequences require multi-step inference are not covered. We do not apply locate-and-edit methods [rome,memit,fang2025alphaedit] to the memory: they edit subject–relation triples rather than the question–answer pairs a MeMo memory is trained on, and MQuAKE showed that their edits rarely propagate to multi-hop questions [mquake]. HoH-QA's test questions are themselves generated about the changed attribute, so "the attribute that will be asked" is defined by that generator; real users may ask about other facts. Targeted questions use the test answer and are an oracle; we use them to bound what a memory can contribute and, in Section <sec:why>, as the varied quantity, and the attribute names of Section <sec:why> were extracted from each sentence's test question, which is also a per-sentence oracle. Several numbers come from one seed (Tables \reftab:mquake except its three-seed rows, \reftab:merge_scale, \reftab:mquake_more and \reftab:q25) or two (Figure <fig:targets>, Tables \reftab:sizes and \reftab:sources); HoH-QA results use three seeds of the update and, for the replications, a second initial memory and a disjoint sample of changes; the questioner in MQuAKE sometimes uses its own knowledge (Section <sec:mquake>). Before HoH-QA we tried three testbeds and dropped them for data problems (Appendix <app:dropped>). The question sets of Table <tab:sources> were compared with the memory alone on 2,000 sentences; of them, attribute-name and attribute-list questions were also run in the full HoH-QA system (Table <tab:untargeted>).

## Ethics Statement
 We use public benchmarks built from Wikipedia and Wikidata and open-weight models; Claude Haiku 5.5 is used through its public API. A memory that keeps outdated facts can give wrong answers with confidence; our results argue for checking a memory's answers against current documents, not for replacing them.

\bibliographyrefs

# APPENDIX

\raggedbottom

## Training Details

 All memories are trained with full fine-tuning in bf16 autocast with fp32 weights, AdamW (learning rate 2×10^-5, no weight decay; the 7B memory in Section <sec:why> instead uses Adafactor without first moments to fit on one GPU, with activation checkpointing for k=0, 1, 6 and Rep.\ and without it, which gives the same gradients, for k=2 and 4), batch size 16, a cosine schedule with 30 warm-up steps, and batches of examples of similar length (on HoH-QA and in Section <sec:why>, at most 6,144 padded tokens per batch; 2,048 for the 4B and 7B memories, which otherwise run out of GPU memory, so their batches split slightly more often). Memorizing a collection, including the memory trained on the changes for merging, takes six epochs; the other MQuAKE updates take four; HoH-QA monthly updates use a budget of half of what training with replay (one replayed question per new one) would spend on the month's changes. The training FLOPs of an example of T tokens are 6NT for the matrix multiplications (N = 7.52×10^8 multiply-accumulate parameters of Qwen3.5-0.8B), plus the causal attention of the six full-attention layers and the state updates of the 18 gated delta rule layers, which add 2–3%. We count every example the method trains on, including replay. For merging (Section <sec:merge>), task arithmetic adds both task vectors with weight 1; TIES keeps the 20% largest entries of each task vector (MeMo's best TIES kept 30%; with 30% the questioner answers 3.0% of edited and 97.2% of unedited cases, as with 20%), elects signs and averages the agreeing entries, with scale 1; DARE drops 90% of each task vector's entries at random, rescales the rest by 10 and adds them. We keep reading examples in memorization because a memory trained on closed-book examples alone lost the ability to use notes (Appendix <app:dropped>). Inference is cheap compared with training: on HoH-QA a query to the 0.8B memory costs 2% of a 9B reader's query, while memorizing the collection costs 3.7×10^17 training FLOPs.

## Prompts

 Each prompt below is the user turn of the model's chat template, with thinking turned off; text in angle brackets is filled in, and line breaks are as shown. Question generators answer with one JSON object, which we parse and filter: an answer must be copied from the sentence, at most 60 characters long and absent from its question, and a question must share less than 0.7 word overlap (Jaccard) with the test question about the sentence.

 Memory. Without notes, the Notes block is omitted. When the 9B reader is shown the memory's answer (Section <sec:hoh>), the line Memory: a model trained on this collection and updated every month answers "<answer>". It may be outdated or wrong. follows the notes.
\beginpromptbox Notes:\\
- <note 1>\\
...\\
- <note 5>\par Question: <question>\\ Answer with a short phrase only.
\endpromptbox

 Questioner. System prompt of Claude Haiku 5.5 on MQuAKE-Remastered.
\beginpromptbox You answer a question by asking a memory system. The memory holds the latest facts, and they can differ from what you know, so never use your own knowledge: every fact must come from the memory.\\ Ask for one fact at a time, as a short question that names its subject explicitly. Each question asks for exactly one property of one named thing: never put two steps into one question (ask "Who developed X?" and then "Who is the chief executive officer of <answer>?", not "Who is the chief executive officer of the developer of X?"). Use the memory's last answer as the subject of the next question, and keep asking until every step of the question is covered.\\ Reply with exactly one line: ASK: <question> to ask the memory, or FINAL: <answer> when the memory's answers are enough. The final answer is a short phrase.\par Example\\ Question: In which country is the university where the director of Solaris studied?\\ ASK: Who is the director of Solaris?\\ Memory: Andrei Tarkovsky\\ ASK: Which university did Andrei Tarkovsky study at?\\ Memory: Gerasimov Institute of Cinematography\\ ASK: In which country is Gerasimov Institute of Cinematography located?\\ Memory: Russia\\ FINAL: Russia
\endpromptbox The questioner may ask at most six questions per case.

 MQuAKE-Remastered facts. Training questions for each fact sentence.
\beginpromptbox Sentence: <sentence>\par This sentence states one fact: a subject, a property of the subject, and a value. Write 6 differently worded questions that ask for the value. Each question must name the subject explicitly, must be understandable without the sentence, and must not contain the value.\\ Output one JSON object and nothing else, like \"a": "<the value, copied from the sentence>", "qs": ["...", "..."]\.
\endpromptbox

 Targeted questions. The answer is HoH's answer for the sentence.
\beginpromptbox Sentence: <sentence>\\ Answer: <answer>\par Write 6 differently worded questions whose answer is exactly the answer above. Each question must name the subject explicitly, must be understandable without the sentence, and must not contain the answer.\\ Output one JSON object and nothing else, like \"qs": ["...", "..."]\.
\endpromptbox

 Untargeted questions. n is 6 or 12.
\beginpromptbox Sentence: <sentence>\par Write <n> questions, each about a different fact stated in the sentence, with its short answer copied exactly from the sentence. Each question must name the subject explicitly, must be understandable without the sentence, and must not contain its answer.\\ Output one JSON object and nothing else, like \"qa": [\"q": "...", "a": "..."\, ...]\.
\endpromptbox

 Past questions. The eight logged questions are the most similar to the sentence by BM25, or random ones for the control.
\beginpromptbox Here are questions that users actually asked about other, similar documents:\\
- <logged question 1>\\
...\\
- <logged question 8>\par Sentence: <sentence>\par Write <n> questions that users are likely to ask about facts stated in this sentence, in the same style as the questions above, each with its short answer copied exactly from the sentence. Prefer the kinds of facts the users above asked about. Each question must name the subject explicitly, must be understandable without the sentence, and must not contain its answer.\\ The answer must be the shortest phrase from the sentence that answers the question, usually one to four words (for example "582", "Elisa Spiropali", "Rudeš"), never a whole clause or sentence.\\ Output one JSON object and nothing else, like \"qa": [\"q": "...", "a": "..."\, ...]\.
\endpromptbox

 Question sets. All question sets of Table <tab:sources> are written by Qwen3.5-9B with greedy decoding (sampled retries for under 2% of sentences whose output failed the filters), except the Claude Haiku 5.5 row, which uses the untargeted prompt with default sampling. Per fact:
\beginpromptbox Sentence: <sentence>\par List every distinct fact stated in this sentence that a user could ask about. For each fact, give its short answer copied exactly from the sentence (the shortest phrase, usually one to four words) and write 4 differently worded questions whose answer is that answer. Each question must name the subject explicitly, must be understandable without the sentence, and must not contain its answer.\\ Output one JSON object and nothing else, like \"facts": [\"a": "...", "qs": ["...", "...", "...", "..."]\, ...]\.
\endpromptbox Attribute name: Qwen3.5-9B first names the attribute that the sentence's test question asks about,
\beginpromptbox Question: <test question>\par Name the attribute this question asks about, as a short generic phrase that does not mention the entity or any possible answer (for example "current football club", "year of death", "population").\\ Output one JSON object and nothing else, like \"attribute": "..."\.
\endpromptbox
and then writes the questions from the sentence and that name (names that contain the answer are discarded):
\beginpromptbox Sentence: <sentence>\\ Attribute: <attribute name>\par Write 6 differently worded questions that ask for this attribute of the subject of the sentence, with the short answer copied exactly from the sentence (the shortest phrase, usually one to four words). Each question must name the subject explicitly, must be understandable without the sentence, and must not contain the answer.\\ Output one JSON object and nothing else, like \"qa": [\"q": "...", "a": "..."\, ...]\.
\endpromptbox Attribute list: the naming step above, applied to the HoH questions of the 6,999 other unchanged-fact sentences, gives 3,468 distinct names; the 50 most frequent cover 31.6% of those questions and are all given to the generator:
\beginpromptbox Sentence: <sentence>\par Users of this memory ask about facts of these kinds: <50 attribute names, comma-separated>.\par Write 6 differently worded questions about facts of these kinds that the sentence states, each with its short answer copied exactly from the sentence (the shortest phrase, usually one to four words). Each question must name the subject explicitly, must be understandable without the sentence, and must not contain the answer.\\ Output one JSON object and nothing else, like \"qa": [\"q": "...", "a": "..."\, ...]\.
\endpromptbox

## HoH-QA Construction

 We start from HoH's public QA file, which compares the June–December 2024 snapshots [ouyang2025hoh], and use the changes of July to December. A change is kept if it has a question, old and new answers of at most 60 characters, and old and new evidence sentences that contain their answers; we drop changes whose two answers normalize to the same string, changes that return to an earlier value, changes between two non-numeric answers that are 75% similar or more (spelling changes), questions that do not name their subject, and repeated questions. For each of the six months we sample 300 changes (150 development, 150 test); the 10,000 facts that never change are old evidence sentences of other changes (1,000 of them test retention). New is averaged over the 900 test changes, each scored in its arrival month. Retention averages each question's accuracy over the months in which it is scored (a not-yet-changed fact until its change month, an unchanging fact in all six) and then takes the mean of the two group averages. For the adapted ClashEval rule, an answer's confidence is the arithmetic mean of its tokens' probabilities, and percentiles are taken over all test questions of the month (changed, not-yet-changed and unchanging pooled). To check the word-containment scoring, we sampled 600 test predictions (reader alone and the evidence check with targeted and with untargeted memories; new values, not-yet-changed old values and unchanging facts) and asked Claude Haiku 5.5 whether each gives the gold value: the two agree on 96.3%, the judge accepts 0.5–2.0 points more per system (number words, partial spans), and the rule accepts a few hedged answers such as "4 or 5" for 5, so the rule does not tilt the comparisons. The initial memory memorizes the 11,800 sentences valid in June 2024 for six epochs (3.7×10^17 FLOPs). Each month, the memory is fine-tuned on that month's new sentences only; at matched FLOPs and data, this replay-free update served the evidence check better than training with replay, both with the 9B reader (development questions, smaller initial memory of 4,800 facts: 81.2% against 62.0% new-value accuracy) and with the 0.8B memory reading the notes itself (test: 70.9% against 52.6%), because forgotten facts are recovered by reading. Table <tab:candidates> lists the other configurations we compared on HoH-QA.

== TABLE tab:candidates
- p5.4cm>\raggedright\arraybackslashp3.0cm>\raggedright\arraybackslashp3.8cm>\raggedright\arraybackslashp1.8cm | What we changed | Compared with | Result | Verdict
- Training the memory differently (0.8B memory reading notes, two months, development questions)
- A | Replay first the facts most similar to the changed ones | \multirow43.0cm\raggedright Training with replay at replay ratios 0, 0.25, 0.5, 0.75 | \multirow43.8cm\raggedright No candidate more than one point above the trade-off between new values and retention | \multirow41.8cm\raggedright Rejected
- B | Spend more updates on facts the memory still gets wrong | | | 
- C | Spend half of the replay on facts with numeric answers | | | 
- D | Lower the probability of the old answer's first token | | | 
- \addlinespace E | Train reading on notes that hold both the old and the new sentence, with the new value as the answer | Training with replay | New values 71.0% vs.\ 45.0%; retention -8.4 | Rejected (retention)
- F | As E, with a date on every note | Training with replay, dated notes | New values 87.3% vs.\ 43.7%; retention -4.0 | Rejected (retention)
- G | As F, with some training notes holding newer sentences about other facts | Training with replay, dated notes | New values 86.0% vs.\ 43.7%; retention -5.8 | Rejected (retention)
- H | Spend half of the replay on facts changed in earlier months (six months, smaller memory) | Update without replay | All changed facts after six months +4.1; month of arrival -10.4 | Rejected
- Combining the memory with the 9B reader (targeted memories except M)
- I | Train monthly updates only on closed-book questions about the changes (smaller memory) | Main system (Table <tab:hoh>) | New values +1.2 (CI includes 0); retention -0.8 [-1.4, -0.2] | Rejected
- J | Evidence check; when the memory's answer is not in the notes, the reader sees dated notes | 9B reader with dated notes | 74.5% (test) | Passed; below date filtering
- K | Add the memory's answer to the retrieval query | Main system | Retention -12.5 | Rejected
- L | Ignore notes that support the memory's answer but have a newer near-duplicate | Date filtering | Ties date filtering | Not judged: designed after test errors
- M | Use the memory's answer only above a confidence threshold (untargeted memories) | Reader alone; ClashEval's rule | 52.7% within one point of retention; not above ClashEval | Rejected
- Caption: Other configurations we compared on HoH-QA. Each was judged against a criterion written before its result, except the main 9B system (Table <tab:hoh>), whose criteria were written after its reader-alone baseline had been run on test questions, and L. New values: new-value accuracy in the month of the change; retention: change in retention, in points, relative to the comparison. Development questions unless marked test.

## Recurrent State

 Setup. We read notes with RWKV-7 G1 2.9B [peng2025rwkv7] and question it from the resulting state only (the text is not kept). HoH-QA buckets hold the old sentence, M-2 sentences about other entities and the new sentence; synthetic chain-tracking tasks (moving box contents; chains of acquisitions between fictitious companies) require following the whole history, and we retroactively delete one note that changes the answer. Within one layer, reading a note updates the state as S \leftarrow S A + B, and these transitions compose associatively, so a tree over notes could recompose the state in O(\log m) after a deletion. Above the first layer, however, a note's (A, B) depends on the notes before it, so we compute each note's transitions from the same header alone, as in state-composition methods [liu2025picaso], and compare the composed state with re-reading.

 Results. Reading 5–20 notes in order, the state gives the new value as often as Qwen3.5-4B reading the same notes (differences of -2.0 to +5.0 points, all CIs spanning zero; with two notes it is far behind, 46.0% against 80.0%) and the old value less often, but it also recalls a fact in the middle of the notes 15–24 points less often, so it forgets earlier notes rather than correcting them. Composing independently computed transitions keeps mainly the last note: recall of a middle fact falls to 44.5%, 37.0% and 8.5% for 5, 10 and 20 notes (66–71% when reading in order), and after deleting a note it agrees with re-reading on 29% of chain questions with 10 notes. Placing blank notes before each independently read note, so that it is not read as the first, raises middle-fact recall at 20 notes only to 19.0%. A different scheme keeps the transitions computed in context and drops the deleted note: it already agrees with re-reading on 67% of chain questions with 10 notes, and re-reading the two notes after the deletion raises this to 82% at 13% of the cost of re-reading everything.

## Discarded Testbeds

 FactConsolidation [memoryagentbench]: in its longest list, at most 63 of 100 multi-hop questions can be answered by following the changed values; 28 of the rest need an old value and 9 cannot be reached, and published rule-based solutions answer most single-hop questions from the numbering of the sentences.
 EvolvingQA [kim2024evolvingqa]: 59.7% of the questions used to test unchanged knowledge also appear in its training split, the same edit recurs across months, and retrieval without training already reaches 88–90% against a 91% ceiling of reading the gold sentence.
 WikiBigEdit [wikibigedit]: of the 26,861 subject–relation pairs in its first time step, only 71 appear again in the next, and the value before a change is not included, so it measures adding facts rather than correcting memorized ones.
 Closed-book training. In early experiments, a memory trained on closed-book questions alone lost the ability to answer from notes (reading accuracy fell from 68% to 17–37%); mixing reading examples with one, three or five notes kept it at 59–66%.

## Additional Results

 Budget and timing. Table <tab:mquake_more> lists further MQuAKE-Remastered rows. Singling out the changes and replaying unchanged facts is level with uniform continued training at 28.5% of retraining FLOPs, but far ahead at 5.8% and ahead when the changes arrive in ten batches.

== TABLE tab:mquake_more
- Memory | FLOPs | Edited | Unedited
- Replay, 5.8% | 5.8% | 93.2 | 96.5
- Continued, matched | 5.8% | 65.9 | 96.3
- Replay, ten batches | 28.5% | 93.4 | 97.2
- Continued, ten batches | 28.5% | 86.2 | 97.0
- Changes only, ten batches | 17.5% | 41.5 | 14.2
- Continued, same examples | 35.0% | 96.4 | 97.4
- Continued, same FLOPs | 28.5% | 96.9 | 97.6
- Replay, reading | 28.5% | 97.6 | 98.0
- Retraining, reading | 100% | 97.8 | 99.1
- Interpolating, α=0.6 | 17.5% | 65.0 | 88.7
- Interpolating, α=0.8 | 17.5% | 85.5 | 65.9
- Caption: Further MQuAKE-Remastered rows (multi-hop accuracy, one seed). Replay: training with replay; Continued: continued training on a uniform sample of current facts; Interpolating: with a copy fine-tuned on the changes. "Same examples" and "same FLOPs" match only one of the two quantities; Table <tab:mquake> uses the run matched in both, chosen before its result was known.

 Standard Transformer. Table <tab:q25> repeats the main rows of Table <tab:mquake> with Qwen2.5-1.5B-Instruct as the memory, with the same questions, training settings and questioner (one seed; training FLOPs estimated from the 0.8B formula times the ratio of matrix-multiply parameters, 2.05).

== TABLE tab:q25
- | Multi-hop | Hop acc. | Changed hops
- Memory | Ed. | Uned. | Ed. | Uned. | New | Old
- Outdated | 2.4 | 98.2 | 18.0 | 98.6 | 1.2 | 99.3
- Pretrained + read | 84.6 | 98.3 | 95.4 | 99.1 | 94.5 | 4.8
- Outdated + read | 33.5 | 98.7 | 55.9 | 98.9 | 46.9 | 47.7
- Linear 0.5 | 6.9 | 97.6 | 25.7 | 98.0 | 10.5 | 84.0
- Linear 0.7 | 68.5 | 66.0 | 83.7 | 75.9 | 85.2 | 12.0
- Linear 0.8 | 77.7 | 34.1 | 90.2 | 45.5 | 99.0 | 0.6
- Task arith. | 10.7 | 86.9 | 30.1 | 88.4 | 16.8 | 72.5
- TIES | 5.2 | 98.1 | 23.4 | 98.3 | 7.7 | 88.0
- DARE | 8.8 | 42.1 | 18.3 | 44.8 | 8.8 | 48.9
- Replay | 96.8 | 98.1 | 99.5 | 98.9 | 99.8 | 0.1
- Caption: MQuAKE-Remastered with a Qwen2.5-1.5B-Instruct memory (one seed). Ed./Uned.: edited and unedited cases; read: reading five retrieved current facts; Replay: training with replay. Changed hops: % of the 1,986 changed sub-questions whose answer contains the new or the old value (not mutually exclusive). Merges combine the outdated memory with a model trained on the changes alone, as in Table <tab:mquake>.

 Standard Transformer on HoH-QA. Table <tab:q25hoh> repeats the main rows of Tables \reftab:untargeted and \reftab:crossing with Qwen2.5-1.5B-Instruct as the memory (same questions, training settings, 9B reader and evidence check; update seed 0 only).

== TABLE tab:q25hoh
- Training questions | 1.5B, check | 1.5B, alone | 0.8B, check
- Initial | Updates | New | Ret. | New | Ret. | New | Ret.
- Targeted | Targeted | 71.0 | 79.5 | 64.8 | 60.2 | 73.1 | 79.3
- Attr.\ name | Attr.\ name | 63.9 | 74.4 | 55.7 | 52.6 | 66.7 | 73.2
- Untarg. | Untarg. | 42.9 | 71.1 | 18.9 | 30.6 | 46.8 | 69.7
- Targeted | Untarg. | 27.8 | 78.9 | 12.2 | 59.6 | 27.9 | 78.1
- Untarg. | Targeted | 74.2 | 69.6 | 68.6 | 26.0 | 76.1 | 69.4
- Caption: HoH-QA test questions with a Qwen2.5-1.5B-Instruct memory, next to the 0.8B memory (both update seed 0). Check: evidence check with the 9B reader; alone: the updated memory without notes. Targeted minus untargeted: +28.1 new-value points, [+24.8, +31.4].

 Reader and memory size. In an exploratory HoH-QA run on a smaller collection (4,800 facts), a 2B memory trained with six untargeted questions answered only 3–9 points more development questions before any update than the 0.8B memory. With the 2B reader the outdated store hurts more and the targeted memory helps more (new-value accuracy 38.1% to 70.1% with the evidence check, retention 76.7%); the 4B reader behaves like the 9B one (50.1% to 72.0%, retention 78.5%). With the dated-reading variant J (Table <tab:candidates>), new-value accuracy is 42.5%, 74.5% and 78.7% at half, one and two times the default monthly budget; at half the budget the memory learns too few new values.

 Query logs and curve prediction. In the past-question test of Section <sec:hoh>, showing the generator, for each of 1,000 held-out sentences, the eight most similar of HoH's questions about 4,500 other sentences yielded a question with the tested answer for 59.6% of sentences, the same as with eight random logged questions (59.8%; both prompts also asked for short answers, unlike the untargeted prompt at 51.0%); with twelve questions it was 72.4% against 67.4% for untargeted questions (no random control). In the curve check of Section <sec:why>, counting each sentence's training questions whose answer contains the tested answer (looser than Hit in Table <tab:sources>) and reading Figure <fig:targets> at that count (3 and 5 interpolated, more than 6 treated as 6) gives 41.3%, 38.3%, 51.1%, 45.2%, 66.5% and 67.5% for the six non-oracle sets of Table <tab:sources>, against actual accuracies of 46.8%, 47.4%, 50.9%, 52.4%, 63.7% and 67.8%. For the memories of Section <sec:hoh>, with six untargeted questions 28.7% of their 11,765 distinct sentences get no such question and 44.0% get one (twelve: 17.7% and 29.3%), giving curve values of 40.1%, 51.1% and about 78% (targeted) against 33–36%, 41–47% and 72–73% answered on development questions before any update.

 Confidence intervals. Averaging the two seeds per sentence and resampling the 2,000 sentences jointly for both conditions (10,000 paired bootstrap samples), the gain from one paraphrase to six is 33.9 points (95% CI [32.0, 35.8]), 24.0 [22.2, 25.9] and 17.8 [16.2, 19.4] for the 0.8B, 2B and 4B memories; the gain of six distinct paraphrases over one question repeated six times is 18.8 [17.1, 20.5], 13.4 [11.8, 14.9] and 11.6 [10.1, 13.1]; and repetition over a single paraphrase adds 15.2 [13.4, 16.9], 10.7 [9.0, 12.3] and 6.2 [4.6, 7.7]. For Qwen2.5-1.5B-Instruct the three gains are 29.2 [27.3, 31.1], 14.8 [13.1, 16.5] and 14.4 [12.7, 16.1], and for Qwen2.5-7B-Instruct 17.6 [16.1, 19.2], 9.4 [8.1, 10.8] and 8.2 [6.7, 9.8].

 Leakage thresholds. Restricting Section <sec:why> to sentences whose six targeted paraphrases all overlap the test question by less than a threshold gives, for k = 1, 2, 4, 6 and the repeated question: 16.8, 28.6, 36.2, 40.8 and 24.3% below 0.3 (152 sentences); 25.0, 38.9, 49.9, 54.5 and 35.7% below 0.4 (434); 30.1, 46.6, 60.0, 64.4 and 44.5% below 0.5 (878). Binning sentences by the embedding similarity between the test question and the most similar training question (below 0.8, 0.8–0.85, 0.85–0.9, at least 0.9), six distinct paraphrases reach 49.0, 82.5, 91.2 and 98.0% and one question repeated six times 38.1, 60.2, 62.9 and 86.7%; the bins hold different sentences for the two conditions. These overlaps are computed on lowercased words with articles kept; on the word sets of the 0.7 filter, which drop articles and punctuation, the subset below 0.4 has 516 sentences.

