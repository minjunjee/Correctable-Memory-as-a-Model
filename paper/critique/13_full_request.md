# 비평 요청 13: 거의 완성된 원고 전체 (12월 03일 11:31 KST)

사용 방법: 아래 "Gemini에 붙여 넣을 글" 전체를 Gemini에 붙여 넣고, 받은 답을 채팅으로 주세요. 원고는 회색 메모를 뺀 평문이고 부록까지 들어 있습니다. 표는 '|'로 나눈 줄로 바꿨습니다.

이번 원고에서 바뀐 것: 실험 21 ~ 25 결과(다른 합치기, "메모를 따르라" 지시, 2B 기억, 사실마다 질문 만들기, 속성 이름만 알기, 자주 묻는 속성 목록만 알기, 문장 사이 전이, 생성기를 Claude Haiku로 바꾸기)를 넣었습니다. 숫자 대조 두 번과 독립 리뷰 세 번(critique/05, 08, 09, 10)도 반영했습니다.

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
 Memory-as-a-model systems such as MeMo fine-tune a small language model on questions generated from documents, and a larger LLM queries it instead of retrieving text. We ask whether such a memory can stay correct as facts change. On MQuAKE-Remastered, merging in a separate model trained on the changes leaves edited-case accuracy at 2.4–7.3% across five merges; with the outdated 0.8B memory reading the new facts, accuracy is 58.0%, against 93.4% before memorization; training with replay restores 97.4%. On real Wikipedia changes (HoH-QA), checking a memory's answers against retrieved notes raises a 9B reader's new-value accuracy from 47.1% to 72.7% on a store with old sentences, but only when the memory's training questions were written from the test answer, an oracle; otherwise, the best memories reach 52.7–57.7% while losing 0.5–2.2 points on unchanged facts, below the 76.6% of filtering the store by date. A controlled experiment points to the cause: at fixed training size, accuracy on held-out questions about an attribute rises from 9.0% to 78.2% as distinct paraphrases asking for it go from zero to six (59.5% for one question repeated six times); questions written from the attribute's name reach 67.8%, but from a list of common attributes only 52.4%.

% ================================================================ 뼈대 (2단계)

## Introduction

 Retrieval-augmented generation keeps knowledge in text and reads it at question time. Memory-as-a-model systems instead fine-tune a small language model on questions generated from a document collection and let a larger LLM query it as a tool [memo]. The memory answers from its weights, so the LLM does not read long retrieved passages; with a 14B memory and Qwen2.5-32B as the querying LLM, MeMo reports 48.3% on MuSiQue against 42.2% for HippoRAG2 [memo,gutierrez2025hipporag2].

 Facts change. Between the June and July 2024 Wikipedia snapshots, the sentence "Luka Dumančić \ldots\ plays for Rudeš" became "\ldots\ plays for NK Nafta Lendava." A memory that has learned the first version must start answering the second without losing what did not change, while the document store it was built from may still hold the old sentence. We ask whether a memory model can be kept correct as facts change, and what limits it.

 We first test three updates on MQuAKE-Remastered [mquake_remastered], where a 0.8B memory has memorized 5,186 facts before 1,358 of them change. Merging a model trained on the changes into the memory, MeMo's way of adding a collection, leaves the LLM that queries it (the questioner) at 2.4–7.3% on edited cases, whose answer changed, with linear, task-arithmetic, TIES or DARE merging. Reading does not fix an outdated memory either: given five retrieved current facts as notes, it still gives the old value on 19.8% of the sub-questions whose fact changed, and the questioner answers 58.0% of the edited cases, against 93.4% when the pretrained model reads the same notes; telling it to follow its notes gives 53.1%. Training on the changes together with replayed unchanged facts (training with replay) restores 97.4% on edited cases at 28.5% of the FLOPs of retraining from scratch.

 In MQuAKE every sentence states one fact, so every generated training question asks for the value the test will ask about. Wikipedia sentences state several facts. On real changes from HoH [ouyang2025hoh], a 9B reader answers from a store that keeps old sentences next to new ones; we add a monthly-updated memory and use its answer when the retrieved notes contain it. This raises new-value accuracy from 47.1% to 72.7%, but only when the memory's training questions were generated from the test answer (targeted questions, an oracle). Without the oracle, the best memories reach 52.7–57.7% while losing 0.5–2.2 points on unchanged facts, and filtering the store by date, without any memory, reaches 76.6%. A controlled experiment points to the cause. With six training questions per sentence, accuracy on a held-out question about one attribute rises from 9.0% to 78.2% as the number of distinct paraphrases asking for that attribute goes from zero to six, while repeating one such question six times gives 59.5%; the effect holds among sentences whose paraphrases share little wording with the test question. On the same sentences, questions written from the name of each sentence's tested attribute reach 67.8%, but a list of the 50 most commonly asked attributes gives 52.4% (untargeted questions: 46.8%), and paraphrasing every fact of a sentence reaches 63.7% with 18.8 questions per sentence.
 Our contributions are:

\setlength-sep0pt
- Merging, as used to add collections, does not insert changed values, and an outdated memory trained only on notes that agree with it keeps its old value on a fifth of changed sub-questions while reading the new one (Section <sec:mquake>).
- On real changes, an updated memory helps a reader of an outdated store mainly when its training questions were written from the answer that will be tested, and even then less than date filtering (Section <sec:hoh>).
- A controlled experiment relates the gap between targeted and untargeted memories to how many training questions ask for the tested attribute and whether they are distinct (Section <sec:why>).
- We match training FLOPs and data between training methods, wrote success criteria before most comparisons (exceptions in Tables \reftab:candidates and \reftab:mquake_more), and report rejected configurations (Appendices \refapp:hoh, \refapp:more).

## Setting

### Memory as a Model

 A memory-as-a-model system has two parts [memo]. The memory is a small language model that answers a question with a short phrase from its weights. A larger LLM uses the memory as a tool: it writes sub-questions, reads the memory's answers, and composes the final answer. The memory learns a document collection by fine-tuning on question–answer pairs that another LLM generates from the documents, so that at test time it can answer questions about the collection without retrieval.

 Our memory is Qwen3.5-0.8B [qwen35], and Qwen3.5-9B writes its training questions. For every sentence it memorizes, the memory is trained on three kinds of examples: closed-book examples (a generated question and its answer, with no context), reading examples (the same kind of question with the sentence and zero, two or four other sentences of the collection given as notes, in random order), and the sentence itself as plain text. The notes in reading examples never contradict the memorized value. The loss covers only the answer tokens, except for plain text. Memorizing a collection takes six epochs of full fine-tuning (AdamW, learning rate 2×10^-5, batch size 16).

### Two Testbeds

 The two testbeds differ in several ways (counterfactual against real edits, multi-hop against single-hop questions, a questioner against a reader); the difference our analysis turns on is whether generated training questions automatically target the attribute that will be tested.

 MQuAKE-Remastered. We use the CF-6334 set of MQuAKE-Remastered [mquake_remastered] with its official 1,000-edit split; the set corrects contaminated and conflicting cases of MQuAKE [mquake]. Each fact is one sentence formed from the benchmark's cloze prompt, such as "The author of The French Lieutenant's Woman is John Fowles." The memory first memorizes 5,186 facts, of which 1,358 then change (John Fowles → William Gibson). We test with 1,000 edited cases, whose answer path passes through a changed fact, and 2,010 unedited cases, whose path does not; paths have two (2,464 cases), three (415) or four (131) hops. The questioner, Claude Haiku 5.5, answers each case by asking the memory one sub-question at a time and is told to rely only on the memory's answers (Appendix <app:prompts>). Multi-hop accuracy counts a case as correct if, following MQuAKE, any of its three paraphrased questions is answered correctly, that is, with an answer containing the gold answer or an alias after normalization. We also ask the memory every gold sub-question directly and report this hop accuracy, which does not involve the questioner, separately for edited and unedited cases; sub-questions about changed facts are changed hops.

 HoH-QA. HoH [ouyang2025hoh] compares monthly Wikipedia snapshots and generates a question about each changed fact. From its public data for July–December 2024 we keep, for each month, 300 changes that have an old answer, a new answer and an evidence sentence for each (150 for development, 150 for test), after filtering (Appendix <app:hoh>). In the example above, the question is "Which team does Luka Dumančić play for?" Old sentences of 10,000 other changes, whose new versions never enter the store, serve as facts that do not change. The memory first memorizes the 11,800 sentences valid in June 2024 and is then updated once a month with that month's new sentences. A text store (the outdated store) receives every new sentence but keeps the old one, since deleting it would require knowing which sentence a new one replaces; the reader, Qwen3.5-9B, answers from five sentences BM25 retrieves from it. On test questions we report new-value accuracy (New), the share of changed facts answered with the new value in the month the change arrives; old only, the share answered with the old value alone; and retention, the mean of two accuracies: on the old values of facts that have not changed yet, and on 1,000 facts that never change. An answer is correct if it contains every word of the gold answer.

### Matching Cost

 When we compare ways to train the memory at the same budget, we match both training FLOPs and the number of examples of each kind, counting FLOPs per example from its length (Appendix <app:training>); other rows report their FLOPs. Question generation is not counted. For differences between two rows we report 95% confidence intervals from a paired bootstrap over test questions (2,000 resamples on MQuAKE-Remastered and 10,000 on HoH-QA, with seeds averaged per question).

## Merging and Reading Do Not Update an Outdated Memory

 All rows in Table <tab:mquake> use the same questioner; all but the pretrained and from-scratch rows start from θ_0, which has memorized the 5,186 original facts. With θ_0 and no update, the questioner answers 98.1% of unedited cases (49.4% with the pretrained model) and 2.4% of edited cases; on the changed hops θ_0 gives the old value 99.4% of the time. The pretrained model's 49.4% on unedited cases, above its 39.6% hop accuracy, suggests that the questioner sometimes uses its own knowledge; hop accuracy supports every conclusion below.

== TABLE tab:mquake
- | Multi-hop accuracy | Hop accuracy | Training cost
- Memory | Edited | Unedited | Edited | Unedited | FLOPs | Examples
- Pretrained, no reading | 5.9 | 49.4 | 13.1 | 39.6 | 0 | 0
- Pretrained, reading | 93.4 | 97.4 | 96.7 | 99.1 | 0 | 0
- Outdated (θ_0), no reading | 2.4 | 98.1 | 18.0 | 98.9 | 0 | 0
- Outdated (θ_0), reading | 58.0 | 98.8 | 77.0 | 99.0 | 0 | 0
- Outdated (θ_0), reading, follow notes | 53.1 | 98.2 | 71.3 | 98.3 | 0 | 0
- Merging (MeMo-style), linear α=0.25 | 2.4 | 97.8 | 18.1 | 99.0 | 26.3% | 98,376
- Merging (MeMo-style), linear α=0.5 | 5.3 | 95.7 | 24.4 | 97.4 | 26.3% | 98,376
- Merging (MeMo-style), task arithmetic | 5.0 | 88.5 | 22.1 | 89.6 | 26.3% | 98,376
- Merging (MeMo-style), TIES | 3.7 | 96.8 | 20.7 | 97.9 | 26.3% | 98,376
- Merging (MeMo-style), DARE | 7.3 | 39.2 | 16.7 | 35.0 | 26.3% | 98,376
- Fine-tuning on the changes, then interpolating: α=0.25 | 2.9 | 97.7 | 18.3 | 98.8 | 17.5% | 65,584
- \quad α=0.5 | 24.3 | 95.7 | 49.3 | 97.5 | 17.5% | 65,584
- \quad α=0.7 | 85.8 | 79.2 | 95.0 | 87.5 | 17.5% | 65,584
- \quad α=0.9 | 81.3 | 49.1 | 92.5 | 65.0 | 17.5% | 65,584
- \quad α=1 (changes only)^\dagger | 78.0 | 36.0 | 90.8 | 54.3 | 17.5% | 65,584
- Continued training, matched | 96.9 | 97.3 | 99.7 | 98.5 | 28.5% | 131,168
- Training with replay^\dagger | 97.4 | 97.4 | 99.7 | 98.8 | 28.5% | 131,168
- Retraining from scratch | 96.8 | 98.0 | 99.8 | 99.2 | 100% | 374,922
- Caption: Updating a memory after 1,358 of its 5,186 facts change (MQuAKE-Remastered, 1,000-edit split). Multi-hop accuracy: Claude Haiku 5.5 answers 1,000 edited and 2,010 unedited cases by querying the memory one hop at a time. Hop accuracy: the memory answers each gold sub-question directly. Reading: the memory reads the five BM25-retrieved sentences of the currently valid facts. Training cost is relative to retraining from scratch. One seed; rows marked \dagger also have a second seed (training with replay: 96.8 / 97.6; fine-tuning on the changes: 78.8 / 40.0).

### Merging Keeps the Old Values

 MeMo adds a document collection by training a separate memory on it and merging the memories [memo]. That setting adds disjoint documents; here the two memories disagree on the same questions. We train the pretrained model (θ_\mathrmpre) on the changed facts alone and combine its weights θ_E with θ_0 by linear interpolation, (1-α)θ_0 + αθ_E. On the task vectors θ_0-θ_\mathrmpre and θ_E-θ_\mathrmpre, we also apply task arithmetic [ilharco2023taskarith], TIES [yadav2023ties] and DARE [yu2024dare]. We also interpolate θ_0 with a copy of itself fine-tuned on the changes, the variant used for lifelong editing [wikibigedit].

 Every MeMo-style merge keeps the old values. On edited cases the questioner answers 2.4% and 5.3% after linear merging and 5.0%, 3.7% and 7.3% after task arithmetic, TIES and DARE; DARE also lowers accuracy on unedited cases to 39.2%. On the changed hops the memory gives the old value 87.4% of the time after linear merging at α=0.5 and 94.2% after TIES, the best merge in MeMo's own experiments, and its hop accuracy on edited cases is only 16.7–24.4%, against 99.7% after training with replay. Interpolating with a fine-tuned copy instead trades one error for the other. As α grows, hop accuracy on edited cases rises to 95.0% at 0.7 (18.3% at 0.25) and on unedited ones falls (98.8% to 87.5%); fine-tuning alone (α=1) leaves multi-hop accuracy on unedited cases at 36.0%. In multi-hop accuracy (edited, unedited), the best balance is near α=0.7 (85.8% and 79.2%; Table <tab:mquake_more> adds 0.6 and 0.8), and no α reaches 90% and 95%, which training with replay achieves (97.4% and 97.4%). We have not identified why the old answer survives averaging.

### An Outdated Memory Often Keeps Its Old Value While Reading

 Reading the currently valid facts is the cheapest update and works for a model that has memorized nothing: with the pretrained model reading five retrieved sentences, the questioner answers 93.4% of the edited cases. With the outdated memory reading the same sentences, it answers 58.0% (difference -35.4, 95% CI [-38.8, -32.2]). Retrieval does not depend on the memory, so both read identical notes, and the new fact is almost always among them: the pretrained model gives the new value on 96.1% of the changed hops after reading them. The outdated memory gives the new value on 72.4% and its memorized old value on 19.8%; for example, asked "Which company is C-130J Super Hercules produced by?" with a note saying Rolls-Royce, it answers Lockheed Martin. Because one wrong hop derails a chain, missing 27.6% of the changed hops costs 35 points.

 The memory was never trained on notes that contradict it, and its prompt does not say what to do in that case. Adding the instruction "If the notes disagree with what you remember, answer according to the notes" does not help: the questioner then answers 53.1% of the edited cases, and the memory gives the old value on 24.1% of the changed hops; the instruction was never seen in training, which may explain the drop. Training the memory on conflicting notes does teach it to prefer them (on HoH-QA; Table <tab:candidates>, row E), but that is itself an update of the weights. Fine-tuned readers likewise answer from memory when a passage contradicts a training fact [longpre2021conflicts]; here we compare with the same model before memorization.

### Training with Replay Repairs the Memory

 Training the memory on the changes works if unchanged facts are trained alongside. Fine-tuning on the changed facts alone learns them (78.0% of edited cases) but loses most of the rest (36.0% of unedited cases). Mixing the changes with replayed questions about unchanged facts, a form of experience replay [rolnick2019replay], brings edited and unedited accuracy to 97.4% (96.8% and 97.6% with a second seed), against 96.8% and 98.0% for retraining from scratch, at 28.5% of retraining's FLOPs. At this budget, continued training on a uniform sample of all current facts, matched in FLOPs and in the number of examples of each kind, does as well (96.9% and 97.3%; difference on edited cases +0.5, 95% CI [-0.5, +1.5]). Singling out the changes matters at smaller budgets and when changes arrive over time: at 5.8% of retraining FLOPs, training with replay reaches 93.2% on edited cases against 65.9% for the uniform sample, and with the changes split into ten batches 93.4% against 86.2% (Appendix <app:more>). Replay is a standard continual-learning tool; Mix-Review, which mixes random pretraining data into fine-tuning [he2021mixreview], learned updated facts worst in CKL [jang2022ckl], whereas we replay questions about the memorized facts that did not change. We do not propose a new update method.

 MQuAKE favors trained memories: each fact is a sentence with a single value, so every generated question asks for the tested value; Section <sec:hoh> turns to Wikipedia sentences, which state several facts.

## Real Changes: The Memory Helps When Its Questions Target What Will Be Asked

### Setup: An Outdated Store, a Reader, and an Updated Memory

 A 9B reader that answers from the outdated store gives the new value on 47.1% of the changed facts and the old value alone on 31.1%: five retrieved notes often contain both sentences, and the reader cannot tell which is current. An updated memory can help because it was trained on the new sentence. We combine the two with an evidence check: the memory answers without notes; if every word of its answer appears in the five retrieved notes, that answer is used, and otherwise the reader's answer is used. When the notes hold both sentences, the check lets the memory's answer pick the new value; when that answer is absent from the notes, it falls back to the reader's answer. It cannot reject a wrong answer that the notes happen to contain, such as an old value or another fact of the same sentence. We compare it with a rule adapted from ClashEval [wu2024clasheval], which chooses between a model's answers with and without context by calibrated token probabilities; we apply it to the memory's and the reader's answers.

 Each month the memory is fine-tuned on that month's new sentences only, without replay, for a total of 5.9×10^15 FLOPs and about 16,650 examples over six months (1.6% of memorizing the collection). With retrieval as a fallback, forgetting is cheap to recover from: at matched FLOPs, with this update the check reached 81.2% new-value accuracy against 62.0% for training with replay (development questions, smaller initial memory; Appendix <app:hoh>).

 This section varies how training questions are written, for memorization and monthly updates alike. With targeted questions, the generator is shown the sentence and the answer of the HoH question about it, and writes six paraphrased questions with that answer; this is an oracle, since it requires knowing what will be asked. With untargeted questions, the generator is shown only the sentence and writes questions about whatever facts it chooses, with their answers. In both cases we drop generated questions whose word overlap (Jaccard) with the test question is 0.7 or more.

### With Targeted Questions, the Memory Restores the Reader

 With targeted questions, the evidence check raises new-value accuracy from 47.1% to 72.7%, cuts old-only answers from 31.1% to 8.8%, and keeps retention (79.1% against 77.4%; Table <tab:hoh>). It stays 2.7 points below a reader of a clean store from which every old sentence was removed (95% CI [-5.1, -0.3]), a reference that assumes we know which sentences are outdated. It is above ClashEval's rule on the same answers by 2.3 points (95% CI [+1.0, +3.6]). The gain comes from the updated memory: applying the same check to the reader's own closed-book answers gives 43.6%. After the sixth monthly update, 66.5% of all changed facts are answered with the new value, because the memory forgets some earlier changes. The result replicates on a disjoint sample of 900 changes (75.8% against 49.3% for the reader alone) and with a second seed of the initial memory (73.4%).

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
- Caption: HoH-QA test questions, memory trained with targeted (oracle) questions, mean of three update seeds; only the last two rows use dates, to filter the store. New: changed facts answered with the new value in the month they change. Old: old value only. Ret.: retention (Section <sec:setting>). 6 mo.: new value on all 900 changed facts after six months. The clean store (italic) assumes outdated sentences are known and removed.

 Real stores often carry dates, which allow date filtering: removing every sentence that has a newer near-duplicate. Without any memory, it gives the reader 76.6% (77.9% if the notes also show dates), more than the targeted memory on the unfiltered store and even the clean store, possibly because it also removes 647 valid near-duplicates that distract BM25. On the filtered store, the evidence check reaches 80.4% (80.7% with dated notes, 2.8 points above the reader alone with the same notes, 95% CI [+1.3, +4.4]). A targeted memory therefore matters most when the store cannot tell old from new, and adds a smaller gain on top of date filtering.

### With Untargeted Questions, Most of the Gain Disappears

 With untargeted questions, most of the gain disappears (Table <tab:untargeted>): with six per sentence, the evidence check reaches 44.7%, below the reader alone (47.1%). The main reason is that the memory does not know the answers: on its own, its new-value accuracy is 20.0% and its retention 25.2%, against 65.8% and 56.4% with targeted questions. The check then makes things worse by accepting wrong memory answers that the notes happen to contain, such as another fact of the same sentence, which lowers retention from 77.4% to 69.2%. We tried four options that need no test answer. (i) Change-span updates: the words in which a changed sentence differs from its old version contain HoH's answer for 72.3% of changes, so we trained updates on questions whose answers are those words. (ii) A threshold: we used the memory's answer only when its mean token probability passed a threshold chosen on development questions. (iii) Twice the update budget. (iv) Twelve questions per sentence, costing 1.8 times the FLOPs of memorizing with six untargeted questions, reading examples included. No configuration met our criterion: beating every baseline, the reader alone and ClashEval's rule among them, on new values while losing at most one point of retention. The best configuration within one point of retention (Table <tab:untargeted>, last row) reaches 52.7% (+5.6 over the reader alone, 95% CI [+3.6, +7.6]), not clearly above ClashEval's rule on new values (+2.3, [0.0, +4.7]) and 11.2 points above it on retention; doubling the budget reaches 57.7% but loses 2.2 points of retention. On the date-filtered store, a memory trained with six untargeted questions makes the system worse (68.3% against 77.9% without memory, both with dated notes).

== TABLE tab:untargeted
- | Check | Alone | 
- Training questions | New | Ret. | New | Ret. | Known
- None (reader only) | 47.1 | 77.4 | – | – | –
- Targeted, 6 (oracle) | 72.7 | 79.1 | 65.8 | 56.4 | 72–73
- Untargeted, 6 | 44.7 | 69.2 | 20.0 | 25.2 | 33–36
- \quad + change-span updates | 55.4 | 67.5 | 46.3 | 18.6 | 33–36
- \quad + threshold | 55.0 | 76.1 | 46.3 | 18.6 | 33–36
- \quad + twice the budget | 57.7 | 75.2 | 52.3 | 15.2 | 33–36
- Untargeted, 12, (i)+(ii) | 52.7 | 76.9 | 42.7 | 27.8 | 41–47
- Caption: HoH-QA test questions by how the memory's training questions were written (three update seeds). Indented rows add options (i)–(iii) cumulatively; the last row uses (i), (ii) and (iv). Check: evidence check with the 9B reader. Alone: the updated memory without notes. Known: % of development questions the initial memory answers before any update (range over old values of not-yet-changed facts and unchanged facts).

 Much of the gap is already there before any update: a memory trained with targeted questions answers 72–73% of development questions about facts that have not changed, one with six untargeted questions 33–36%, and one with twelve 41–47%; change-span updates raise the memory's own new-value accuracy from 20.0% to 46.3% but lower its retention to 18.6% (Table <tab:untargeted>). For 67.2% of sentences, at least one of twelve untargeted questions has exactly the tested answer; Section <sec:why> shows that one such question is far from enough, and that knowing only the name of the tested attribute recovers most of the gap.
 Choosing logged questions by similarity did not help either: showing the generator the most similar of HoH's questions about other sentences gave a question with the tested answer as often as showing random ones (59.6% against 59.8% of sentences; Appendix <app:more>).

## What Untargeted Memories Lack: Questions per Tested Attribute

 Section <sec:hoh> suggests a simple variable: how many training questions about a sentence ask for the attribute that will be tested. We vary only that. We take 2,000 of the unchanged-fact sentences of Section <sec:hoh> that have six targeted questions and at least six untargeted questions about other attributes, that is, questions whose answer neither contains nor is contained in the tested answer; no training question mentions the tested answer. Each sentence is trained with exactly six closed-book questions plus its text, for six epochs, without reading examples. Of the six questions, k \in \0,1,2,4,6\ are distinct targeted paraphrases and the remaining 6-k are untargeted questions about other attributes; a control repeats one targeted question six times. Every condition has the same number of examples, and the test question is HoH's own question about the sentence, whose word overlap with every training question is below 0.7.

== FIGURE fig:targets: Accuracy on the HoH question about a sentence's tested attribute after training on six questions per sentence, of which k are distinct paraphrases asking for that attribute (2,000 sentences; mean of two seeds). Hollow and orange markers at k=6 repeat one targeted question six times.

 Accuracy rises with every added paraphrase: 9.0%, 44.3%, 63.3%, 74.6% and 78.2% for k = 0, 1, 2, 4, 6 (Figure <fig:targets>; the 0.8B seeds differ by at most 1.5 points, the 2B seeds by 2.6). Repeating one question six times reaches 59.5%, 15.2 points above one paraphrase and 18.8 below six distinct ones. In every condition the memory answers the questions it was trained on 95.7–99.7% of the time; what differs is whether it retrieves the fact under other wording. Targeted questions are longer, so k=6 costs 13% more FLOPs than k=0. Larger memories lift the curve, mostly at small k: from one paraphrase to six, a 2B memory gains 24.0 points and a 4B memory 17.8, and variety over repetition adds 13.4 and 11.6 (two seeds each; 95% CIs in Appendix <app:more>).

 Paraphrases close to the test question help, but they do not account for the effect of k. On the 434 sentences whose six targeted paraphrases all overlap the test question by less than 0.4 (Jaccard), accuracy still rises from 25.0% (k=1) to 38.9%, 49.9% and 54.5% (k=6), while repeating one question six times gives 35.7%; thresholds of 0.3 and 0.5 give the same pattern (Appendix <app:more>). On the 313 sentences whose nearest training question to the test question (Qwen3-Embedding-4B) is the same paraphrase under k=1, repetition and k=6, accuracy is 56.1%, 72.7% and 81.0%; variety over repetition adds 8.3 points here and 11–28 (unpaired) within each bin of nearest-question similarity (Appendix <app:more>).

 What it costs not to know the question. Table <tab:sources> trains the same 2,000 sentences with question sets that do not use the test answer. Untargeted generation reaches 46.8% with six questions per sentence (47.4% when Claude Haiku 5.5 writes them with the same prompt) and 50.9% with twelve. Generating four paraphrases for every fact the generator finds in a sentence (fact-based generation; mecklenburg2024injecting use ten) reaches 63.7% with 18.8 questions per sentence, at 2.54 times the oracle's training FLOPs; it covers the tested answer in fewer sentences than twelve untargeted questions (62.8% against 68.4%) but aims more questions at it (2.4 against 1.2) and is more accurate, though with 1.8 times as many questions. Knowing only the name of the tested attribute (taken from the test question), such as "current football club", reaches 67.8% with six questions per sentence. A list of the 50 attribute names most often asked about other sentences, closer to what a deployment knows, contains only 30% of the tested attributes word for word and gives 52.4%, a quarter of the way from untargeted questions to the attribute name. In pretraining, augmenting some people's biographies made the facts of other people extractable [allenzhu2024physics31]; in our fine-tuning, when a random half of the sentences gets six targeted paraphrases and the other half none, the second half answers 8.6% and 8.5% in two seeds, as when no sentence gets any (9.0%); where tested attributes vary across sentences, as in HoH, the cost is paid per sentence.
 Reading the curve at each sentence's number of training questions whose answer contains the tested answer comes within 3 points for the three non-oracle sets of Table <tab:sources> with the most such questions but underestimates the other three by 5–9 points, and overestimates what the memories of Section <sec:hoh> knew by 4–10 (Appendix <app:more>).

== TABLE tab:sources
- Question set | Q/s. | Hit | Aim/s. | Acc. | FLOPs
- Untargeted, 6 | 5.5 | 54.2 | 0.7 | 46.8 | 0.85
- \quad by Claude Haiku 5.5 | 5.4 | 64.8 | 0.7 | 47.4 | 0.88
- Untargeted, 12 | 10.2 | 68.4 | 1.2 | 50.9 | 1.43
- Attribute list, 6 | 5.6 | 62.2 | 1.0 | 52.4 | 0.88
- Per fact, 4 each | 18.8 | 62.8 | 2.4 | 63.7 | 2.54
- Attribute name, 6 | 5.6 | 73.2 | 3.9 | 67.8 | 0.90
- Targeted, 6 (oracle) | 6.0 | 100 | 6.0 | 78.2 | 1.00
- Caption: The 2,000 sentences and 0.8B memory of Figure <fig:targets>, trained with questions written by Qwen3.5-9B (except one row) without (top six) or with (bottom) the test answer; two seeds. Q/s.: questions per sentence (of all 2,000). Hit: % of sentences with a question whose answer has the same words as the tested answer (case and articles ignored); Aim/s.: such questions per sentence. Acc.: accuracy on the held-out HoH question. FLOPs: relative to the oracle.

 The need for varied exposure is known: in pretraining, facts became extractable only with augmented biographies unless QA was mixed in [allenzhu2024physics31], and more document paraphrases help fine-tuning [ovadia2024finetuning]; our memory trains on questions and text together, like the mixed case, and still needs several questions per attribute. Generated questions cover a document's facts unevenly [mecklenburg2024injecting]; we measure what this costs when the tested fact is unknown: it receives few or none of a sentence's questions.

## Discussion

 A memory needs to know what will be asked. With targeted questions, one 0.8B query (2% of the reader's cost) raised new-value accuracy from 47.1% to 72.7%, still below date filtering. Our targeted questions used the answer itself, which no deployment has; on the sentences of Table <tab:sources>, knowing each sentence's tested attribute closed two thirds of the gap from untargeted to targeted questions, a list of commonly asked attributes under a fifth. Where fields are known, a timestamped structured store would be the natural baseline. Methods that compress documents into parameters through generated queries [memo,eyuboglu2025cartridges,su2025parametricrag] may face the same dependence; we tested only fine-tuned memories.

 Baselines for updatable memories. On HoH-QA, whose old and new sentences are near-duplicates by construction, date filtering beat every memory, even the targeted one, without any training; evaluations of updatable memories should include it, and in our test a recurrent model's state was no training-free substitute (Appendix <app:state>). Questions about what changed, such as change-span updates, need the old version of a sentence, and a system that can find it can also delete it from the store.

## Related Work

 Knowledge in small models and parameters. MeMo trains a memory on generated questions and merges memories of disjoint collections, without changing memorized facts [memo]; removing its step that groups documents by the evidence of test questions lowers MuSiQue accuracy from 42.90% to 24.17% (1.5B memory), though it also removes most training data. Other work stores knowledge in small modular models [wikidyk2026], per-document LoRAs [su2025parametricrag], KV caches trained on synthetic conversations [eyuboglu2025cartridges], memory tokens written without gradients [wang2024memoryllm], or self-written training data [zweiger2025seal]. These add knowledge; we study what happens when it changes.

 Editing, continual learning and merging. Editing methods rewrite facts in weights [rome,memit,fang2025alphaedit] or route edits to side memories [grace,wise], and MQuAKE tests whether edits propagate to multi-hop questions [mquake,mquake_remastered]. Continual knowledge learning updates models on changing corpora with replay and regularization [jang2022ckl,jang2022temporalwiki]; on streaming news QA, updating the retrieval index helps more than updating the model [liska2022streamingqa]; and lifelong editing at scale favors fine-tuning with repeated interpolation and retrieval [wikibigedit], whereas we merge once, as MeMo does. Merging methods [wortsman2022soups,ilharco2023taskarith,yadav2023ties,yu2024dare] combine models fine-tuned for different tasks; we merge memories that disagree on the same facts.

 Knowledge conflicts and extraction. Readers fine-tuned on a fact often ignore a passage that contradicts it [longpre2021conflicts]; LLMs follow such a passage unless evidence for their memory is also present [xie2024conflicts], and less so the more confident their prior [wu2024clasheval]; outdated documents reduce RAG accuracy [ouyang2025hoh]. Facts learned in one form are often not retrievable in another [allenzhu2024physics31,jiang2024preinstruct,berglund2024reversal], fine-tuning on unknown facts is slow [gekhman2024finetuning], and varied or synthetic data helps [ovadia2024finetuning,yang2025entigraph,mecklenburg2024injecting,lin2025activereading], though in pretraining duplicates raise log-probabilities as fast as paraphrases and are forgotten faster [chang2024acquire].

## Conclusion
 Merging kept an outdated small-model memory's old values, reading fixed only some, and training with replay fixed them. On real changes, an updated memory helped mainly when its training questions were written from the tested answers, and each tested attribute needed several distinct paraphrases. A question-trained memory pays off mainly when it is known which attribute of each document will be asked.

## Limitations

 Our memories are 0.8B models (2B and 4B in Section <sec:why>, 2B in one exploratory run), and Qwen3.5-9B writes the training questions (Claude Haiku 5.5, sampled rather than greedy, gave the same accuracy in one control); the gain from one paraphrase to six shrinks with memory size (33.9, 24.0 and 17.8 points for 0.8B, 2B and 4B), as does the gain from variety over repetition (18.8, 13.4 and 11.6), so much larger memories may need fewer. We use two testbeds; real changes whose consequences require multi-step inference are not covered. HoH-QA's test questions are themselves generated about the changed attribute, so "the attribute that will be asked" is defined by that generator; real users may ask about other facts. Targeted questions use the test answer and are an oracle; we use them to bound what a memory can contribute and, in Section <sec:why>, as the varied quantity, and the attribute names of Section <sec:why> were extracted from each sentence's test question, which is also a per-sentence oracle. Several numbers come from one seed (Tables \reftab:mquake and \reftab:mquake_more) or two (Figure <fig:targets> for the 0.8B and 2B memories, Table <tab:sources>); HoH-QA results use three seeds of the update and, for the replications, a second initial memory and a disjoint sample of changes; the questioner in MQuAKE sometimes uses its own knowledge (Section <sec:mquake>). Before HoH-QA we tried three testbeds and dropped them for data problems (Appendix <app:dropped>).

## Ethics Statement
 We use public benchmarks built from Wikipedia and Wikidata and open-weight models; Claude Haiku 5.5 is used through its public API. A memory that keeps outdated facts can give wrong answers with confidence; our results argue for checking a memory's answers against current documents, not for replacing them.

\nocitememo
\bibliographyrefs

# APPENDIX

## Training Details and FLOPs

 All memories are trained with full fine-tuning in bf16 autocast with fp32 weights, AdamW (learning rate 2×10^-5, no weight decay), batch size 16, a cosine schedule with 30 warm-up steps, and batches of examples of similar length (on HoH-QA and in Section <sec:why>, at most 6,144 padded tokens per batch; 2,048 for the 4B memory, which otherwise runs out of GPU memory, so its batches split slightly more often). Memorizing a collection, including the memory trained on the changes for merging, takes six epochs; the other MQuAKE updates take four; HoH-QA monthly updates use a budget of half of what training with replay (one replayed question per new one) would spend on the month's changes. The training FLOPs of an example of T tokens are 6NT for the matrix multiplications (N = 7.52×10^8 multiply-accumulate parameters of Qwen3.5-0.8B), plus the causal attention of the six full-attention layers and the state updates of the 18 gated delta rule layers, which add 2–3%. We count every example the method trains on, including replay. For merging (Section <sec:merge>), task arithmetic adds both task vectors with weight 1; TIES keeps the 20% largest entries of each task vector (MeMo's best TIES kept 30%), elects signs and averages the agreeing entries, with scale 1; DARE drops 90% of each task vector's entries at random, rescales the rest by 10 and adds them. We keep reading examples in memorization because a memory trained on closed-book examples alone lost the ability to use notes (Appendix <app:dropped>). Inference is cheap compared with training: on HoH-QA a query to the 0.8B memory costs 2% of a 9B reader's query, while memorizing the collection costs 3.7×10^17 training FLOPs.

## Prompts

 Memory. Notes:\textbackslash n- <note>\textbackslash n\ldots\textbackslash n\textbackslash nQuestion: <q>\textbackslash nAnswer with a short phrase only. (no Notes block when the memory answers without reading), in the model's chat template.

 Questioner (MQuAKE-Remastered). System prompt: "You answer a question by asking a memory system. The memory holds the latest facts, and they can differ from what you know, so never use your own knowledge: every fact must come from the memory. Ask for one fact at a time, as a short question that names its subject explicitly. [\ldots] Reply with exactly one line: ASK: <question> to ask the memory, or FINAL: <answer> when the memory's answers are enough." followed by one worked example; at most six questions per case.

 Targeted questions. "Sentence: <s>\textbackslash nAnswer: <a>\textbackslash n\textbackslash nWrite 6 differently worded questions whose answer is exactly the answer above. Each question must name the subject explicitly, must be understandable without the sentence, and must not contain the answer." MQuAKE facts use: "Sentence: <s>\textbackslash n\textbackslash nThis sentence states one fact: a subject, a property of the subject, and a value. Write 6 differently worded questions that ask for the value. [same constraints]"

 Untargeted questions. "Sentence: <s>\textbackslash n\textbackslash nWrite n questions, each about a different fact stated in the sentence, with its short answer copied exactly from the sentence. [same constraints]"

 Questions guided by past questions. The untargeted prompt preceded by "Here are questions that users actually asked about other, similar documents:" and eight logged questions, with "Prefer the kinds of facts the users above asked about" and an instruction to answer with the shortest phrase (one to four words).
 Question sets of Table <tab:sources>. All are written by Qwen3.5-9B with thinking off and greedy decoding (sampled retries for under 2% of sentences whose output failed the filters), except the Claude Haiku 5.5 row (same untargeted prompt, thinking off, default sampling), and filtered as the untargeted questions. Per fact: "List every distinct fact stated in this sentence that a user could ask about. For each fact, give its short answer copied exactly from the sentence (the shortest phrase, usually one to four words) and write 4 differently worded questions whose answer is that answer. [same constraints]" Attribute name: Qwen3.5-9B first names the attribute a test question asks about ("Name the attribute this question asks about, as a short generic phrase that does not mention the entity or any possible answer"); the generator then gets the sentence and that name: "Write 6 differently worded questions that ask for this attribute of the subject of the sentence, with the short answer copied exactly from the sentence [\ldots]". Attribute list: the same naming step on the HoH questions of the 6,999 other unchanged-fact sentences gives 3,468 distinct names; the 50 most frequent cover 31.6% of those questions, and the generator gets all 50: "Users of this memory ask about facts of these kinds: <list>. Write 6 differently worded questions about facts of these kinds that the sentence states [\ldots]".

## HoH-QA Construction

 We start from HoH's public QA file, which compares the June–December 2024 snapshots [ouyang2025hoh], and use the changes of July to December. A change is kept if it has a question, old and new answers of at most 60 characters, and old and new evidence sentences that contain their answers; we drop changes whose two answers normalize to the same string, changes that return to an earlier value, changes between two non-numeric answers that are 75% similar or more (spelling changes), questions that do not name their subject, and repeated questions. For each of the six months we sample 300 changes (150 development, 150 test); the 10,000 facts that never change are old evidence sentences of other changes (1,000 of them test retention). The initial memory memorizes the 11,800 sentences valid in June 2024 for six epochs (3.7×10^17 FLOPs). Each month, the memory is fine-tuned on that month's new sentences only; at matched FLOPs and data, this replay-free update served the evidence check better than training with replay, both with the 9B reader (development questions, smaller initial memory of 4,800 facts: 81.2% against 62.0% new-value accuracy) and with the 0.8B memory reading the notes itself (test: 70.9% against 52.6%), because forgotten facts are recovered by reading. Table <tab:candidates> lists the other configurations we compared on HoH-QA.

== TABLE tab:candidates
- p4.6cm | Configuration | Outcome (criterion written before the result)
- A–D | Training-side changes: replay neighbors of changed facts first; spend more on still-wrong facts; more replay for numeric answers; an unlikelihood term on old answer tokens | None above the trade-off line of replay ratios (development)
- E | Train the memory to pick the new value from notes holding both sentences | New 71% (45% without it), retention -8.4 (rejected)
- F, G | E with dated notes; G also mixes newer-dated notes about other facts into training | F: new 87.3%, retention -4; G: 86.0%, -5.8 (rejected)
- H, I | H: replay facts changed in earlier months; I: in the 9B system, train only on questions about changed facts, without reading examples | H: +4.1 after six months but -10.4 in the arrival month; I: new answers within CI of the main system, retention -0.8 [-1.4, -0.2] (rejected)
- J | Evidence check; the reader uses dated notes when the memory's answer is absent | Passed (74.5%); below the date-filtered store
- K | Expand the retrieval query with the memory's answer | Retention -12.5 (rejected)
- L | Discard support from notes that have a newer near-duplicate | Designed after test error analysis; ties the date-filtered store
- M | Confidence threshold on the memory's answer (untargeted memories) | Best within one point of retention 52.7%, not above ClashEval (rejected)
- Caption: Other configurations compared on HoH-QA (development questions unless a test result is given). All except M use targeted questions. The criteria for the main 9B system (Table <tab:hoh>) were written after its reader-alone baseline had been run on test questions; L was designed after test error analysis.

## A Training-Free Alternative: Recurrent State as Memory

 Setup. We read notes with RWKV-7 G1 2.9B [peng2025rwkv7] and question it from the resulting state only (the text is not kept). HoH-QA buckets hold the old sentence, M-2 sentences about other entities and the new sentence; synthetic chain-tracking tasks (moving box contents; chains of acquisitions between fictitious companies) require following the whole history, and we retroactively delete one note that changes the answer. Within one layer, reading a note updates the state as S \leftarrow S A + B, and these transitions compose associatively, so a tree over notes could recompose the state in O(\log m) after a deletion. Above the first layer, however, a note's (A, B) depends on the notes before it, so we compute each note's transitions from the same header alone, as in state-composition methods [liu2025picaso], and compare the composed state with re-reading.

 Results. Reading 5–20 notes in order, the state gives the new value as often as Qwen3.5-4B reading the same notes (differences of -2.0 to +5.0 points, all CIs spanning zero; with two notes it is far behind, 46.0% against 80.0%) and the old value less often, but it also recalls a fact in the middle of the notes 15–24 points less often, so it forgets earlier notes rather than correcting them. Composing independently computed transitions keeps mainly the last note: recall of a middle fact falls to 44.5%, 37.0% and 8.5% for 5, 10 and 20 notes (66–71% when reading in order), and after deleting a note it agrees with re-reading on 29% of chain questions with 10 notes. Placing blank notes before each independently read note, so that it is not read as the first, raises middle-fact recall at 20 notes only to 19.0%. A different scheme keeps the transitions computed in context and drops the deleted note: it already agrees with re-reading on 67% of chain questions with 10 notes, and re-reading the two notes after the deletion raises this to 82% at 13% of the cost of re-reading everything.

## Testbeds We Tried and Dropped

 FactConsolidation [memoryagentbench]: in its longest list, at most 63 of 100 multi-hop questions can be answered by following the changed values; 28 of the rest need an old value and 9 cannot be reached, and published rule-based solutions answer most single-hop questions from the numbering of the sentences.
 EvolvingQA [kim2024evolvingqa]: 59.7% of the questions used to test unchanged knowledge also appear in its training split, the same edit recurs across months, and retrieval without training already reaches 88–90% against a 91% ceiling of reading the gold sentence.
 WikiBigEdit [wikibigedit]: of the 26,861 subject–relation pairs in its first time step, only 71 appear again in the next, and the value before a change is not included, so it measures adding facts rather than correcting memorized ones.
 Closed-book training only. In early experiments, a memory trained on closed-book questions alone lost the ability to answer from notes (reading accuracy fell from 68% to 17–37%); mixing reading examples with one, three or five notes kept it at 59–66%.

## Additional Results

 MQuAKE-Remastered: budget and timing. Table <tab:mquake_more> lists further MQuAKE-Remastered rows. Singling out the changes and replaying unchanged facts is level with uniform continued training at 28.5% of retraining FLOPs, but far ahead at 5.8% and ahead when the changes arrive in ten batches.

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

 HoH-QA: reader size, memory size and budget. In an exploratory run on a smaller collection (4,800 facts), a 2B memory trained with six untargeted questions answered only 3–9 points more development questions before any update than the 0.8B memory. With the 2B reader the outdated store hurts more and the targeted memory helps more (new-value accuracy 38.1% to 70.1% with the evidence check, retention 76.7%); the 4B reader behaves like the 9B one (50.1% to 72.0%, retention 78.5%). With the dated-reading variant J (Table <tab:candidates>), new-value accuracy is 42.5%, 74.5% and 78.7% at half, one and two times the default monthly budget; at half the budget the memory learns too few new values.

 Questions guided by past questions. We showed the generator, for each of 1,000 held-out sentences, the eight most similar of HoH's questions about 4,500 other sentences. Some generated question had the tested answer for 59.6% of sentences, the same as with eight random logged questions (59.8%); both prompts also asked for short answers, unlike the untargeted prompt (51.0%). With twelve questions it was 72.4% against 67.4% for untargeted questions (no random control).

 Predicting accuracy from the curve. For each sentence we count the training questions whose answer contains the tested answer (looser than Hit in Table <tab:sources>) and read off the curve of Figure <fig:targets> at that count (3 and 5 interpolated, more than 6 treated as 6). Averaged over sentences, this predicts 41.3%, 38.3%, 51.1%, 45.2%, 66.5% and 67.5% for the six question sets of Table <tab:sources> written without the test answer, which reach 46.8%, 47.4%, 50.9%, 52.4%, 63.7% and 67.8%. For the memories of Section <sec:hoh>, with six untargeted questions 28.7% of their 11,765 distinct sentences get no such question and 44.0% get one (twelve: 17.7% and 29.3%); the predictions of 40.1%, 51.1% and about 78% (targeted) compare with 33–36%, 41–47% and 72–73% of development questions that these memories answered before any update.

 Confidence intervals for Section <sec:why>. Averaging the two seeds per sentence and resampling the 2,000 sentences jointly for both conditions (10,000 paired bootstrap samples), the gain from one paraphrase to six is 33.9 points (95% CI [32.0, 35.8]), 24.0 [22.2, 25.9] and 17.8 [16.2, 19.4] for the 0.8B, 2B and 4B memories; the gain of six distinct paraphrases over one question repeated six times is 18.8 [17.1, 20.5], 13.4 [11.8, 14.9] and 11.6 [10.1, 13.1]; and repetition over a single paraphrase adds 15.2 [13.4, 16.9], 10.7 [9.0, 12.3] and 6.2 [4.6, 7.7].

 Leakage control at other thresholds. Restricting Section <sec:why> to sentences whose six targeted paraphrases all overlap the test question by less than a threshold gives, for k = 1, 2, 4, 6 and the repeated question: 16.8, 28.6, 36.2, 40.8 and 24.3% below 0.3 (152 sentences); 25.0, 38.9, 49.9, 54.5 and 35.7% below 0.4 (434); 30.1, 46.6, 60.0, 64.4 and 44.5% below 0.5 (878). Binning sentences by the embedding similarity between the test question and the most similar training question (below 0.8, 0.8–0.85, 0.85–0.9, at least 0.9), six distinct paraphrases reach 49.0, 82.5, 91.2 and 98.0% and one question repeated six times 38.1, 60.2, 62.9 and 86.7%; the bins hold different sentences for the two conditions. These overlaps are computed on lowercased words with articles kept; on the word sets of the 0.7 filter, which drop articles and punctuation, the subset below 0.4 has 516 sentences.

