# 07 Editor: clarity edits for the Abstract and Sections 1-6

Source: `paper/main.tex`, read on 2026-12-03 KST. Gray `\note{}` and orange `\tbd{}` blocks are ignored.
Ground rules: no number, claim strength or citation changes. Multi-line ORIGINAL blocks follow the line breaks in the .tex, so each line can be found with a plain search.
Length: the 25 edits plus the seven offsetting cuts in Part B come to 23 words shorter than the current text (counted by script). The abstract stays at 197 words.
Items marked **[verify]** rely on how I read the setup. Check them before applying.

---

## Part A. The 25 edits, most important first

### 1. Abstract: "it" has no antecedent, "outdated store" is misleading, and "retraining" is ambiguous
ORIGINAL
```latex
On MQuAKE-Remastered, merging in a model trained on the changes leaves multi-hop accuracy on edited cases at 2.4--7.3\% across five methods, and an outdated 0.8B memory that reads the new facts lets it answer 58.0\% (53.1\% when told to follow its notes), against 93.4\% before memorization; retraining with replay restores 97.4\%.
On real Wikipedia changes (HoH-QA), an updated memory whose answers are checked against retrieved notes raises a 9B reader's new-value accuracy on an outdated store from 47.1\% to 72.7\%, but only when its training questions were written from the test answer, an oracle; without it, the best configuration that keeps unchanged facts within one point reaches 52.7\%, below the 76.6\% of filtering the store by date.
```
REPLACEMENT
```latex
On MQuAKE-Remastered, merging in a model trained on the changes leaves multi-hop accuracy on edited cases at 2.4--7.3\% across five merges; with the outdated 0.8B memory reading the new facts, accuracy is 58.0\% (53.1\% if the memory is told to follow them), against 93.4\% before memorization; training with replay restores 97.4\%.
On real Wikipedia changes (HoH-QA), checking an updated memory's answers against retrieved notes raises a 9B reader's new-value accuracy from 47.1\% to 72.7\% on a store keeping old sentences, but only when the memory's training questions were written from the test answer, an oracle; otherwise, the best memory that keeps unchanged facts within one point reaches 52.7\%, below the 76.6\% of filtering the store by date.
```
In the last abstract sentence, also change `aimed at it` to `asking for it`.
Reason: "lets it answer" has no antecedent ("it" cannot be the memory). "Five methods" conflicts with the four methods named in Section 1. "Retraining" is also the name of the 100% "Retraining from scratch" row. "Outdated store" suggests the new facts are missing, but the store holds both old and new sentences. "Without it" could refer to either the oracle or the check. (Word count unchanged.)

### 2. Sections 2.2 and 3.1: "edited hops" and "changed hops" are different sets with nearly the same name, and neither is defined
ORIGINAL (Section 2.2)
```latex
We also ask the memory every gold sub-question directly and report this \emph{hop accuracy}, which does not involve the questioner.
```
REPLACEMENT
```latex
We also report \emph{hop accuracy}, the memory's accuracy when asked the gold sub-questions of edited or unedited cases directly, without the questioner; sub-questions about changed facts are \emph{changed hops}.
```
ORIGINAL (Section 3.1)
```latex
On the changed hops the memory gives the old value 87.4\% of the time after linear merging at $\alpha=0.5$ and 94.2\% after TIES, the best merge in MeMo's own experiments, and it answers only 16.7--24.4\% of the edited hops, against 99.7\% after training with replay.
```
REPLACEMENT
```latex
On the changed hops the memory gives the old value 87.4\% of the time after linear merging at $\alpha=0.5$ and 94.2\% after TIES, the best merge in MeMo's own experiments; its hop accuracy on edited cases is only 16.7--24.4\%, against 99.7\% after training with replay.
```
Reason: Table 2's "Hop accuracy, Edited" column covers all sub-questions of edited cases (96.7 for the pretrained model reading notes). "Changed hops" covers only the hops whose fact changed (96.1 for the same model). Readers will treat the two as the same set. "Changed hop" appears from Section 1 on and is never defined.

### 3. Section 2.2: the "reader" and the "outdated store" carry Section 4 and the abstract but are never introduced
ORIGINAL
```latex
A text store receives every new sentence but keeps the old one, since deleting it would require knowing which sentence a new one replaces; a question retrieves five sentences from it with BM25.
```
REPLACEMENT
```latex
A text store (the \emph{outdated store}) receives every new sentence but keeps the old one, since deleting it would require knowing which sentence a new one replaces; the \emph{reader}, Qwen3.5-9B, answers from five sentences BM25 retrieves from it.
```
Reason: Section 2 never says who reads the store. Only Table 1 hints at it. "Outdated store" is first used in Section 1 and never defined.

### 4. Sections 1 and 2.2: one role has four names (querying LLM, questioning LLM, the LLM, questioner)
ORIGINAL (Section 2.2)
```latex
Claude Haiku 5.5 answers each case by asking the memory one sub-question at a time and is told to rely only on the memory's answers (Appendix~\ref{app:prompts}).
```
REPLACEMENT
```latex
The \emph{questioner}, Claude Haiku 5.5, answers each case by asking the memory one sub-question at a time and is told to rely only on the memory's answers (Appendix~\ref{app:prompts}).
```
ORIGINAL (Section 1)
```latex
Merging a model trained on the changes into the memory, as MeMo adds a collection, leaves the questioning LLM at 2.4--7.3\% on cases whose answer changed, whether merged linearly, by task arithmetic, by TIES or by DARE.
```
REPLACEMENT
```latex
Merging a model trained on the changes into the memory, MeMo's way of adding a collection, leaves the LLM that queries it (the \emph{questioner}) at 2.4--7.3\% on \emph{edited} cases, whose answer changed, with linear, task-arithmetic, TIES or DARE merging.
```
Reason: "Questioner" is first used in line 152 without a definition. "As MeMo adds a collection" reads like a time clause. "Cases whose answer changed" turns into "the edited cases" one sentence later.

### 5. Section 4.3: Table 4's row labels ("change-span", "thr.") are never defined, and the four options are buried in one semicolon chain
ORIGINAL
```latex
We tried what is available without the test.
For a changed sentence, the words that differ from its old version contain HoH's answer for 72.3\% of changes, so we trained the update on questions whose answers are those words; we used the memory's answer only when its mean token probability passed a threshold chosen on development questions; we doubled the update budget; and we asked for twelve questions per sentence, which costs 1.7 times the memorization FLOPs.
```
REPLACEMENT
```latex
We tried four options that need no test answer.
(i) \emph{Change-span updates}: the words in which a changed sentence differs from its old version contain HoH's answer for 72.3\% of changes, so we trained updates on questions whose answers are those words. (ii) A \emph{threshold}: we used the memory's answer only when its mean token probability passed a threshold chosen on development questions. (iii) Twice the update budget. (iv) Twelve questions per sentence, costing 1.7 times the memorization FLOPs.
```
Reason: "what is available without the test" is vague. The labels (i) to (iv) now match the rows of Table 4. Also add "Change-span, thr.: options (i), (ii) in \S4.3" to the Table 4 caption (see Part D, F6).

### 6. Section 3.3 title and bridge: "retraining" names both the 28.5% replay update and the 100% from-scratch row
ORIGINAL
```latex
\subsection{Retraining with Replay Repairs the Memory}
```
REPLACEMENT
```latex
\subsection{Training with Replay Repairs the Memory}
```
ORIGINAL
```latex
In this benchmark, retraining has an advantage that real documents do not offer.
```
REPLACEMENT
```latex
In this benchmark, training has an advantage that real documents do not offer.
```
Reason: Table 2 uses "Retraining from scratch" for the 100% row. Use "retraining" only for that row (see Part C, item 2).

### 7. Section 1, HoH paragraph: undefined "outdated store", "the answer that will be asked", and a dangling "Generated without it"
ORIGINAL
```latex
On real changes from HoH \citep{ouyang2025hoh}, we pair a monthly-updated memory with a 9B reader of an outdated store and use the memory's answer when it appears in the retrieved notes.
This raises new-value accuracy from 47.1\% to 72.7\%, but only when the memory's training questions were generated from the answer that will be asked, an oracle.
Generated without it, the best memory that keeps unchanged facts within one point reaches 52.7\%, and filtering the store by date, without any memory, reaches 76.6\%.
```
REPLACEMENT
```latex
On real changes from HoH \citep{ouyang2025hoh}, a 9B reader answers from a store that keeps old sentences next to new ones; we add a monthly-updated memory and use its answer when the retrieved notes contain it.
This raises new-value accuracy from 47.1\% to 72.7\%, but only when the memory's training questions were generated from the test answer, an oracle.
Without the oracle, the best memory that keeps unchanged facts within one point reaches 52.7\%, and filtering the store by date, without any memory, reaches 76.6\%.
```
Reason: a question is asked, not an answer. "Generated without it" attaches to the memory. The phrase "outdated store" is first used here, and the reader would take it to mean the new sentences are missing.

### 8. Section 1, reading result: "notes" and "changed hops" are used before they are introduced, and "this" is unclear
ORIGINAL
```latex
Reading does not fix an outdated memory either: given the five most relevant current facts, it still gives the old value on 19.8\% of the changed hops, and the LLM answers 58.0\% of the edited cases, against 93.4\% when the pretrained model reads the same notes; telling the memory to follow its notes lowers this to 53.1\%.
```
REPLACEMENT
```latex
Reading does not fix an outdated memory either: given five retrieved current facts as notes, it still gives the old value on 19.8\% of the sub-questions whose fact changed, and the questioner answers 58.0\% of the edited cases, against 93.4\% when the pretrained model reads the same notes; telling the memory to follow its notes lowers 58.0\% to 53.1\%.
```
Reason: "most relevant" is vague (it means the BM25 top five). "This" could refer to 19.8% or 58.0%.

### 9. Section 3, opening: the first sentence is literally false for three rows of Table 2
ORIGINAL
```latex
All rows in Table~\ref{tab:mquake} start from the same memory $\theta_0$, which has memorized the 5,186 original facts, and use the same questioner.
```
REPLACEMENT
```latex
All rows in Table~\ref{tab:mquake} use the same questioner; all but the pretrained and from-scratch rows start from $\theta_0$, which has memorized the 5,186 original facts.
```
Reason: the two "Pretrained" rows and "Retraining from scratch" do not start from $\theta_0$. A careful reader stops at this sentence.

### 10. Section 3.1, interpolation sweep: hop and multi-hop accuracy are mixed in one sentence, number pairs are unlabeled, and "weight" is ambiguous
ORIGINAL
```latex
As $\alpha$ grows, edited hop accuracy rises (18.3\% at 0.25, 95.0\% at 0.7) while unedited hop accuracy falls (98.8\% to 87.5\%); fine-tuning alone ($\alpha=1$) leaves 36.0\% of unedited cases.
On multi-hop questions the best balance is near $\alpha=0.6$--$0.7$ (65.0\% and 88.7\% at 0.6; 85.8\% and 79.2\% at 0.7), and no weight reaches 90\% on edited and 95\% on unedited cases, which replay achieves (97.4\% and 97.4\%).
```
REPLACEMENT
```latex
As $\alpha$ grows, hop accuracy rises on edited cases (18.3\% at 0.25, 95.0\% at 0.7) and falls on unedited ones (98.8\% to 87.5\%); fine-tuning alone ($\alpha=1$) leaves multi-hop accuracy on unedited cases at 36.0\%.
In multi-hop accuracy (edited, unedited), the best balance is near $\alpha=0.6$--$0.7$ (65.0\% and 88.7\% at 0.6; 85.8\% and 79.2\% at 0.7), and no $\alpha$ reaches 90\% and 95\%, which replay achieves (97.4\% and 97.4\%).
```
Reason: 36.0 is a multi-hop number placed right after hop numbers. "Leaves 36.0%" can be read as "loses 36.0%". "No weight" reads as model weights.

### 11. Section 4.3 title and opening: "Them" points to the previous subsection's title, there is a dangling modifier, and "reading" has two meanings
ORIGINAL
```latex
\subsection{Without Them, Most of the Gain Disappears}
```
REPLACEMENT
```latex
\subsection{With Untargeted Questions, Most of the Gain Disappears}
```
ORIGINAL
```latex
Without knowing what will be asked, most of the gain disappears (Table~\ref{tab:untargeted}).
With six untargeted questions per sentence, the check gives 44.7\%, below reading alone.
```
REPLACEMENT
```latex
With untargeted questions, most of the gain disappears (Table~\ref{tab:untargeted}): with six per sentence, the evidence check reaches 44.7\%, below the reader alone (47.1\%).
```
Reason: "the gain" does not know anything. In Section 3, "reading" means the memory reads notes; here it means the 9B reader. Use "the reader alone" (see Part C, item 6).

### 12. Section 4.2, dates: "filtering by date" (abstract, Section 1) is never linked to "newer near-duplicate"; "dates alone go far" is vague; "dated filtered store" is hard to parse
ORIGINAL
```latex
Real stores often carry dates, and dates alone go far.
Removing every sentence that has a newer near-duplicate gives the reader 76.6\% without any memory (77.9\% if the notes also show dates), more than the targeted memory on the unfiltered store.
On the filtered store, the evidence check reaches 80.4\%, and 80.7\% when the reader also sees dates, 2.8 points above the dated filtered store without memory (95\% CI $[+1.3, +4.4]$; 82.6\% on the disjoint sample).
```
REPLACEMENT
```latex
Real stores often carry dates, which allow \emph{date filtering}: removing every sentence that has a newer near-duplicate.
Without any memory, it gives the reader 76.6\% (77.9\% if the notes also show dates), more than the targeted memory on the unfiltered store (72.7\%).
On the date-filtered store, the evidence check reaches 80.4\%, and 80.7\% when the reader also sees dates, 2.8 points above the reader alone with the same dated notes (95\% CI $[+1.3, +4.4]$; 82.6\% on the disjoint sample).
```
Reason: this gives one name to the baseline that the abstract compares against. The comparison row for the 2.8 points is now explicit.

### 13. Section 3.2: a long sentence with "of which many" and a dangling "giving"
ORIGINAL
```latex
The behavior is not specific to counterfactual edits: on HoH-QA, a memory updated with replay answers 55\% of changed facts with the new value on its own and 45\% after reading five retrieved notes, of which many contain both sentences, giving the old value on 37\% (a smaller collection of 4,800 facts, two months, development questions).
```
REPLACEMENT
```latex
The behavior is not specific to counterfactual edits. On HoH-QA (4,800 facts, two months, development questions), a memory updated with replay gives the new value for 55\% of changed facts without notes and 45\% with five retrieved notes, which for many questions include both sentences; with notes it gives the old value for 37\%.
```
Reason: moving the setting to the front tells the reader which run the numbers come from before the numbers appear.

### 14. Section 2.2: "multi-hop accuracy" is the main MQuAKE metric but is never defined in the text
ORIGINAL
```latex
Following MQuAKE, a case is correct if any of its three paraphrased questions is answered correctly; we count an answer as correct if it contains the gold answer or one of its aliases after normalization.
```
REPLACEMENT
```latex
\emph{Multi-hop accuracy} counts a case as correct if, following MQuAKE, any of its three paraphrased questions is answered correctly, that is, with an answer containing the gold answer or an alias after normalization.
```
Reason: the term appears in the abstract, Table 2 and Section 3 before any definition.

### 15. Section 3.1: "loses most unchanged facts (39.2%)" reads as if 39.2% were lost
ORIGINAL
```latex
DARE also loses most unchanged facts (39.2\%).
```
REPLACEMENT
```latex
DARE also lowers accuracy on unedited cases to 39.2\%.
```
Reason: 39.2 is the multi-hop accuracy that remains, on unedited cases.

### 16. Section 4.3: "keeps 25.2% of the rest" is vague when the metric has a name
ORIGINAL
```latex
The main reason is that the memory does not know the answers: on its own it gives the new value on 20.0\% of changed facts and keeps 25.2\% of the rest, against 65.8\% and 56.4\% with targeted questions.
```
REPLACEMENT
```latex
The main reason is that the memory does not know the answers: on its own, its new-value accuracy is 20.0\% and its retention 25.2\%, against 65.8\% and 56.4\% with targeted questions.
```
Reason: this uses the defined metrics, matching the Table 4 columns. The next sentence has a separate problem; see Part D, F1.

### 17. Section 4.3: "The best that met the retention part" does not say which configuration
ORIGINAL
```latex
The best that met the retention part reaches 52.7\% (+5.6 over reading, 95\% CI $[+3.6, +7.6]$), level with ClashEval's rule on new answers ($+2.3$, $[0.0, +4.7]$) and 11.2 points above it on retention; doubling the budget reaches 57.7\% but loses 2.2 points of retention.
```
REPLACEMENT
```latex
The best within one point of retention (last row) reaches 52.7\% (+5.6 over the reader alone, 95\% CI $[+3.6, +7.6]$), level with ClashEval's rule on new values ($+2.3$, $[0.0, +4.7]$) and 11.2 points above it on retention; doubling the budget reaches 57.7\% but loses 2.2 points of retention.
```
Reason: this number reaches the abstract, so the reader should be able to find its row.

### 18. Section 4.3: garden path ("include one whose answer is the tested answer for 67.2% of sentences")
ORIGINAL
```latex
Twelve untargeted questions include one whose answer is the tested answer for 67.2\% of sentences; \S\ref{sec:why} shows that one such question is far from enough.
```
REPLACEMENT
```latex
For 67.2\% of sentences, at least one of twelve untargeted questions has the tested answer; \S\ref{sec:why} shows that one such question is far from enough.
```
Reason: the percentage attaches to the wrong noun on a first read. See also F2.

### 19. Section 5, link to Section 4: "orders what ... know" is vague, and "Counting, ..., 28.7% of sentences get none" is a dangling participle
ORIGINAL
```latex
The curve also orders what the memories of \S\ref{sec:hoh} know.
Counting, for each of their 11,765 sentences, the generated questions whose answer contains the tested answer, 28.7\% of sentences get none and 44.0\% get one with six untargeted questions, and 17.7\% and 29.3\% with twelve.
```
REPLACEMENT
```latex
The curve also ranks the memories of \S\ref{sec:hoh} by what they know.
For each of their 11,765 sentences, we count the generated questions whose answer contains the tested answer: with six untargeted questions, 28.7\% of sentences get none and 44.0\% get one; with twelve, 17.7\% and 29.3\%.
```
Reason: in the original, the condition ("with six") comes after the numbers it qualifies. See F3 and F9.

### 20. Section 4.4: "generator" names two different models, and "against 67.4%" has no comparison row
ORIGINAL
```latex
With twelve questions it was 72.4\% against 67.4\%, without a random control.
Even a log written by the test questions' own generator did not tell the generator which attribute would be asked.
```
REPLACEMENT
```latex
With twelve questions it was 72.4\% against 67.4\% for untargeted questions (no random control).
Even a log written by HoH's own question generator did not tell ours which attribute would be asked.
```
Reason: "the generator" means Qwen3.5-9B everywhere else. **[verify]** that 67.4% is the untargeted twelve-question baseline.

### 21. Section 4.1, the check: "pick the current sentence" and "falls back to reading" do not describe what the rule does
ORIGINAL
```latex
The check lets an updated memory pick the current sentence when the store holds both, and falls back to reading when the memory's answer has no support in the notes; it cannot reject a wrong answer that the notes happen to contain, such as an old value or another fact of the same sentence.
```
REPLACEMENT
```latex
When the notes hold both sentences, the check lets the memory's answer pick the new value; when that answer is absent from the notes, it falls back to the reader's answer.
It cannot reject a wrong answer that the notes happen to contain, such as an old value or another fact of the same sentence.
```
Reason: the memory picks an answer, not a sentence. "Reading" is the ambiguous word again.

### 22. Section 4.1: "The variable of this section" does not say which training is affected
ORIGINAL
```latex
The variable of this section is how the training questions are written.
```
REPLACEMENT
```latex
This section varies how training questions are written, for memorization and monthly updates alike.
```
Reason: the "Known" column of Table 4 (72 vs. 33-36 before any update) shows that the initial memorization also changes, but the text only describes updates. **[verify]**

### 23. Section 1: "restores 97.4% at 28.5% of the cost" does not say which accuracy or which cost
ORIGINAL
```latex
Training on the changes together with replayed unchanged facts restores 97.4\% at 28.5\% of the cost of retraining from scratch.
```
REPLACEMENT
```latex
Training on the changes together with replayed unchanged facts restores 97.4\% on edited cases at 28.5\% of the FLOPs of retraining from scratch.
```
Reason: "cost" becomes the unit actually measured, and the sentence now says which accuracy (unedited is also 97.4).

### 24. Section 5, cost estimate: "each" has a distant antecedent, and the closing clause hangs off a long sentence
ORIGINAL
```latex
If each needs four to six paraphrases to be retrieved under new wording 75--78\% of the time, a memory that must prepare for every fact needs about 21--32 questions per sentence, 3.5--5.3 times the six that suffice when the asked attribute is known, and it still covers only the facts the generator thought to ask about.
```
REPLACEMENT
```latex
If each fact needs four to six paraphrases to be retrieved under new wording 75--78\% of the time, a memory that must prepare for every fact needs about 21--32 questions per sentence, 3.5--5.3 times the six that suffice when the tested attribute is known.
Even then it covers only the facts the generator thought to ask about.
```
Reason: in the original, "each" refers to the "5.3 distinct answers" in the previous sentence. The split separates the arithmetic from the caveat.

### 25. Section 5, last paragraph: the appositive "a different measure, setting and side of variation" and "where the requirement binds" are cryptic
ORIGINAL
```latex
More document paraphrases help fine-tuning \citep{ovadia2024finetuning}, while duplicated passages raise log-probabilities at least as fast as paraphrases during pretraining \citep{chang2024acquire}, a different measure, setting and side of variation; and per-document generation leaves about 20\% of facts without any question \citep{mecklenburg2024injecting}.
What we add is where the requirement binds: when the questions are unknown, a sentence's question budget is split across its facts, and the asked one receives few or none.
```
REPLACEMENT
```latex
More document paraphrases help fine-tuning \citep{ovadia2024finetuning}; during pretraining, duplicated passages raise log-probabilities at least as fast as paraphrases \citep{chang2024acquire}, but with a different measure, setting and kind of variation.
Per-document generation leaves about 20\% of facts without any question \citep{mecklenburg2024injecting}.
What we add is when this becomes a bottleneck: when the questions are unknown, a sentence's question budget is split across its facts, and the tested one receives few or none.
```
Reason: the appositive had no clear head. The three prior findings are now in separate sentences. Citations are unchanged.

---

## Part B. Offsetting cuts (pure redundancy; they keep the page count)

| Where | ORIGINAL | REPLACEMENT | Words |
|---|---|---|---|
| Figure 1 caption | `The diamond repeats one aimed question six times. Trained questions themselves are answered 95.7--99.7\% in every condition.` | `The diamond repeats one targeted question six times.` | -9 (the 95.7-99.7% figure is repeated in Section 5, line 390) |
| Section 3 opening | `hop accuracy, which does not involve the questioner, supports every conclusion below.` | `hop accuracy supports every conclusion below.` | -6 (the clause is kept at the definition, edit 2) |
| Section 3.3 bridge | `Each MQuAKE fact is a sentence with a single value, so every question the generator writes about it asks for that value, and the training questions target exactly the attribute the test asks about.` | `Each MQuAKE fact is a sentence with a single value, so every generated training question asks for the tested value.` | -14 (also restates Section 1, line 80) |
| Section 5, cost | `Asked for twelve questions per sentence, the generator produced 5.3 distinct answers on average after merging answers whose words contain one another (6.5 without merging).` | `Asked for twelve questions per sentence, the generator produced 5.3 distinct answers on average (Table~\ref{tab:testbeds}; 6.5 without merging).` | -7 (the merging rule is in the Table 1 caption) |
| Section 3.1 | `we merge once, as MeMo adds a collection, and ask unseen sub-questions.` | `we merge once, as MeMo does, and ask unseen sub-questions.` | -2 (also fixes the same dangling "as") |
| Section 2.1 | `The memory learns a document collection by fine-tuning on question--answer pairs that another LLM generates from the documents, so that at test time it can answer questions about the collection without retrieval.` | `The memory learns a document collection by fine-tuning on question--answer pairs that another LLM generates from the documents.` | -14 (line 106 and Section 1 already say it answers from its weights) |
| Table 3 caption | `The clean store (italic) assumes outdated sentences are known and removed.` | `Italic: the clean-store reference.` | -7 (Section 4.2, line 285, states the assumption) |

Net, including Part A: -23 words (Part A +36, Part B -59).

---

## Part C. Global term replacements

| # | Old | New | Where |
|---|---|---|---|
| 1 | "querying LLM" (MQuAKE context), "questioning LLM", "the LLM" | **questioner** (define in Section 1 at its first use and in Section 2.2) | Section 1 (lines 75, 76); "querying LLM" can stay at line 64 because it describes MeMo's own setup |
| 2 | "retraining with replay", bare "retraining", "retrained memory" | **training with replay** / **updated memory**; keep "retraining (from scratch)" only for the 100% row. Optional: rename the Table 2 row "Changes with replay" to "Training with replay" | Abstract; Section 3.3 title; line 257; Conclusion ("updated by retraining", "a retrained memory") |
| 3 | "new answers", bare "new" | **new-value accuracy** (define as "\emph{new-value accuracy} (New)" in Section 2.2, line 162) | Section 2.2; Section 4.1 (line 274); Section 4.2 (line 284); Section 4.3 (line 328); Section 6 (line 420) |
| 4 | "edited hops", "edited hop accuracy", "unedited hop accuracy" | **hop accuracy on edited / unedited cases**; **changed hops** only for sub-questions about changed facts | Section 3.1 (lines 225, 227) |
| 5 | "cases whose answer changed" | **edited cases** | Section 1 (line 75) |
| 6 | "reading alone", "for reading", "over reading", "falls back to reading" (when the 9B reader is meant) | **the reader alone** / **the reader's answer**. Keep "reading" for the memory reading notes (Section 3) | Section 4.1 (line 269); Section 4.2 (line 289); Section 4.3 (lines 322, 328) |
| 7 | "aimed (at)" | **targeted** / **asking for** | Abstract (line 52); Section 1 (line 87); Figure 1 caption (2 occurrences) |
| 8 | "the asked attribute", "the attribute that will be asked/tested", "the asked one" | **the tested attribute** for the attribute that HoH's test question asks about. Keep "what will be asked" for the deployment-level idea (titles, Sections 4.4 and 6) | Section 1 (lines 95, 96); Section 2.2 (line 121); Section 5 (lines 373, 408, 415) |
| 9 | "filtering the store by date", "Removing every sentence that has a newer near-duplicate", "filtered store", "dated filtered store", "Date and near-duplicate filtering" | **date filtering** / **date-filtered store** (defined once in Section 4.2). "Dated notes" stays for notes that show dates | Abstract; Section 1 (line 84); Section 4.2; Section 4.3 (line 329); Section 6 (line 427) |
| 10 | "outdated store" without definition | define in Section 2.2 (edit 3); in the abstract use "a store keeping old sentences" | Section 1; Section 4.1; Table 3; Section 6 |
| 11 | "monthly-updated memory", "retrained memory" | **updated memory** (after first use) | Section 1; Conclusion |
| 12 | "five methods" | **five merges** (the five MeMo-style rows of Table 2) | Abstract |
| 13 | "the generator" for HoH's question writer | **HoH's question generator**; keep "the generator" for Qwen3.5-9B only | Section 4.4 (line 368) |

---

## Part D. Flags for the authors (wording cannot fix these; please check)

- **F1** (Section 4.3, line 324): the check is said to accept wrong answers "such as old values of facts that have not changed yet". By the retention definition in Section 2.2, those old values are correct answers. The intended example may be another fact of the same sentence, or old values of facts that have already changed.
- **F2**: "has the tested answer" gives 67.2% (Section 4.3, rule "answer **is** the tested answer") and 67.4% (Section 4.4). Section 5 implies 82.3% with twelve questions (100 - 17.7, rule "answer **contains** the tested answer"). A reader will see a contradiction unless each passage names its matching rule and sample.
- **F3**: Section 5 says 11,765 sentences; Table 1 and Section 2.2 say 11,800.
- **F4**: Section 2.2 says "July--December 2024"; Appendix B says "June--December 2024 changes".
- **F5**: "1.7 times the memorization FLOPs" does not say whether the reference is memorization with six questions.
- **F6**: Table 4 does not say whether the indented rows are cumulative. Identical "Memory alone" values suggest that "+ threshold" builds on "+ change-span". State this in the caption, and define "change-span" and "thr." there.
- **F7** (Section 4.3, line 329): "an untargeted memory" on the date-filtered store does not say which configuration of Table 4.
- **F8** (Section 2.2): "1,000-edit split" next to "1,358 facts change" can be read as 1,000 changed facts. One clause would prevent this, for example: "1,000 edited cases, whose edits change 1,358 facts".
- **F9** (Section 5, line 402): "get one" should say whether it means exactly one or at least one. The weighting needs "exactly".
- **F10**: Table 3's header "System (no dates)" is not explained in the caption.

---

## Part E. Further small fixes (optional; within 2-3 words of the original length)

- Section 1, line 96: `relates the gap to the number of distinct paraphrases that reach the asked attribute` -> `relates the gap between targeted and untargeted memories to the number of distinct paraphrases that ask for the tested attribute`
- Section 1, line 88: `it predicts the order of what the HoH-QA memories know` -> `it predicts the order of how much the HoH-QA memories know`
- Section 1, line 97: `wrote criteria before each comparison` -> `wrote success criteria before each comparison`
- Section 2.2, line 146: move `with its official 1,000-edit split` directly after `the CF-6334 set of MQuAKE-Remastered \citep{mquake_remastered}` (it currently attaches to MQuAKE)
- Section 2.3, line 169: `Inference is cheap by comparison:` -> `Inference is cheap compared with training:`
- Section 3.1, line 219: define $\theta_{\mathrm{pre}}$ at first use (`We train the pretrained model ($\theta_{\mathrm{pre}}$) on the changed facts alone`) and split the sentence before `and, on the task vectors`
- Section 3.2, line 243: `(Appendix~\ref{app:hoh}, row E)` -> `(on HoH-QA; Appendix~\ref{app:hoh}, row E)`, because row E is a HoH-QA experiment, not MQuAKE
- Section 3.3, line 251: `brings both to 97.4\%` -> `brings edited and unedited accuracy to 97.4\%`; `at 28.5\% of its FLOPs` -> `at 28.5\% of retraining's FLOPs`
- Section 3.3, line 253: `at 5.8\% of retraining FLOPs it reaches 93.2\%` -> `at 5.8\% of retraining FLOPs, training with replay reaches 93.2\% on edited cases`
- Section 4.1, line 274: `this update gave the check 81.2\% new answers` -> `with this update the check reached 81.2\% new-value accuracy`
- Section 4.2, line 288: `Six months later,` -> `After the sixth monthly update,`
- Section 5, line 375: split after `about other attributes.` and replace `whose text does not contain it` with `whose text does not contain the tested answer`
- Section 6, line 427: split into two sentences at `, and a recurrent model's state`
