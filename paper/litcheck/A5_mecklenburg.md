# Literature check A5: Mecklenburg et al. 2024, "Injecting New Knowledge into Large Language Models via Supervised Fine-Tuning"

Checked 2026-12-03 03:46 KST.

**Method.** I downloaded the arXiv HTML of v2 (`https://arxiv.org/html/2404.00213`, rendered from the v2 LaTeX), the arXiv PDF and the abs page. I converted the HTML to text locally and read all of it: abstract, §1-§7, the reference list and Appendices A-D. I opened all nine figure images (Fig. 1-5, Fig. 6a-c, Fig. 7) to read the numbers. The PDF was not converted because no PDF-to-text tool is installed, so section locations below follow the HTML; the HTML has no page numbers. Nothing below comes from memory. A number read off a plot that has no value labels is marked "≈ (read from plot)". Our own derived comparisons are marked **[our analysis]**.

Our claims, for reference (from `main.tex`):
- Claim 3: a question generator that does not know which attribute will be asked spreads its questions over the ~5 facts a Wikipedia sentence states, so only 1-2 land on the asked attribute.
- Claim 4: training uses 6 questions per sentence on 2,000 HoH-QA sentences with Qwen3.5-0.8B, and k of those questions are distinct paraphrases aimed at the asked attribute. Accuracy on an unseen question is 9.0 / 44.3 / 63.3 / 74.6 / 78.2% for k = 0/1/2/4/6. Repeating one aimed question 6 times gives 59.5%. A memory that must prepare for every fact needs 21-32 questions per sentence.

---

## Summary (read this first)

| Our point | Did Mecklenburg et al. show it? | Notes |
|---|---|---|
| An untargeted QA generator covers a document's facts unevenly, and some facts get few or no questions | **Yes** (§6.2, Fig. 2, Fig. 6) | Even at the 10x scale, about 20% of atomic facts get no generated question, and one fact gets >25. Coverage is measured with embeddings. They also say the generator's distribution need not match what users ask. |
| Generating a fixed number of paraphrased questions *per fact* fixes coverage | **Yes; this is their proposed method** (§3.2) | They extract atomic facts with GPT-4 and then write 10 paraphrased Q&A pairs per fact. |
| More distinct paraphrases per fact → higher accuracy | **Partly** (Fig. 3) | Fact-based 1x→5x→10x raises accuracy on all six documents. The results are per document, not per fact, and they are confounded with dataset size, which the authors themselves admit (§7). |
| At matched exposure, distinct questions beat repeating questions | **Partly** (§7, Fig. 5) | 10x data with 3 epochs beats 5x data with 6 epochs ("roughly equal in terms of training budget") on all six documents, "for some datasets this is only by 3-5%". There is **no** single-question repetition control. |
| Accuracy as a function of the number of questions aimed at *the asked attribute*, at a fixed per-sentence budget | **No** | They never relate the number of questions on a fact to accuracy on that fact. |
| Test questions written independently of the generator, so the generator does not know which fact will be asked | **No** | Their evaluation questions come from the same generator and the same fact list as training. They say so: "our training and evaluation datasets were generated according to the same procedure and are coming from the same distribution" (§7). |
| Updating facts that changed (stale vs new value) | **No** | They only inject new post-cutoff events. Forgetting is listed as future work (§7). |
| Small model, full study of a memory LM | **No** | They fine-tune GPT-4 (v0613) with LoRA. |

**Verdict.** Mecklenburg et al. are the direct prior for the coverage half of claim 3: an untargeted generator distributes questions over facts unevenly, and per-fact generation fixes this. We must cite them for it and must not present that observation as new. What they do not have:
1. The setting where the asked attribute is unknown to the generator. Their evaluation is built from the generator's own fact list, so every evaluated fact is one the generator targeted.
2. A measurement of how many aimed paraphrases one fact needs, at a fixed per-sentence budget.
3. A single-question repetition control.
4. A count of how many facts a sentence holds, which turns their fact-based fix into a cost of 4-5× more questions per sentence.
5. Changed facts.

Their own Table 1 shows that the per-fact fix costs data. The 1x fact sets have token multipliers of 1.87-2.66. The text says "roughly 2x the tokens as the 1x token train sets" but does not state what the multiplier is relative to.

---

## 1. Bibliographic data (verified)

- Title: "Injecting New Knowledge into Large Language Models via Supervised Fine-Tuning".
- Authors (arXiv v2 metadata and HTML byline, in order): Nick Mecklenburg, Yiyou Lin, Xiaoxiao Li, Daniel Holstein, Leonardo Nunes, Sara Malvar, Bruno Silva, Ranveer Chandra, Vijay Aski, Pavan Kumar Reddy Yannam, Tolga Aktas, Todd Hendry. All are at Microsoft (HTML byline).
- arXiv:2404.00213 [cs.CL]. v1 was posted Sat 30 Mar 2024 01:56 UTC and v2 on Tue 2 Apr 2024 20:09 UTC. The v2 comment reads "16 pages; 7 figures. updated authors list". DOI 10.48550/arXiv.2404.00213. License CC BY-NC-ND 4.0.
- **Venue: arXiv preprint only, as far as I could find.** No later published version was found in any of these sources:
  - The arXiv abs page has no journal-ref.
  - Semantic Scholar API: venue "arXiv.org", journal "ArXiv abs/2404.00213"; the DBLP id is `journals/corr/abs-2404-00213`, i.e. CoRR only.
  - OpenAlex W4393758864: type "preprint", and its only location is arXiv. This is the source the `paper-search` skill wraps; the skill's scripts were not installed, so I called the OpenAlex API directly.
  - Crossref title search: no match.
  - Microsoft Research publication record (wp-json item 1021485): `msr_journal: ArXiv`, published 2024-04.
  - Web search: no ACL Anthology record.
  - A direct DBLP query was blocked by a bot check.
- Small inconsistency: the MSR record lists 11 authors and omits Todd Hendry. arXiv v2, which says "updated authors list", has 12. Semantic Scholar spells two names as "Yi-You Lin" and "B. Barros Silva", while arXiv uses "Yiyou Lin" and "Bruno Silva". The BibTeX entry uses the arXiv v2 forms.

## 2. Setup

**Data (§3).** Six English Wikipedia articles were fetched through the text-extracts API and split into cleaned sections:
- five post-cutoff 2023 events: Cricket World Cup, Super Bowl LVII, FIFA Women's World Cup, NCAA Men's Division I Basketball Tournament, and the "PGA" event;
- one pre-cutoff control, the 2018 FIFA World Cup.

Sports were chosen because they are "fact/statistic rich, easy to understand, and related information is mostly black-and-white for being pre- or post-cutoff" (§3).

- Naming caveat: §3 calls the "PGA" dataset the "2023 PGA Championship". However, its reference (Wikipedia contributors 2024a) is the "2023 Masters Tournament" article (oldid 1213024529), the prompt theme is "the recent 2023 PGA Master's Tournament" (App. A), and the sample facts are about the 2023 Masters, e.g. "Jon Rahm won the 2023 Masters Tournament" (App. C). If we name their datasets, we should avoid calling it the PGA Championship.

**Model and training (§4).**
- GPT-4 v0613 (cutoff September 2021), trained with LoRA rank 16, batch size 1, 3 epochs, with loss only on assistant tokens.
- The learning rate is **not reported**. They "do not exhaustively sweep" and "observe some signs of underfitting".
- They did not use the Azure OpenAI or OpenAI fine-tuning products.
- Inference uses temperature 0 and top_p 1.
- Correctness is a binary GPT-4 judgment; the judge prompt is in App. A.
- A RAG baseline uses Azure OpenAI hybrid search over the cleaned sections. "In none of the document/dataset-scaling configurations do we outperform RAG with fine-tuning" (§6.1).

**Token-based generation (§3.1).**
- Seed the question bank with one manually written Q&A pair from the overview section.
- For each section, repeatedly prompt GPT-4 (temperature 1, top_p 0.95) for "10 questions and answers probing the facts and statistics contained in the following snippet" (App. A). Stop "until the generated token count between unique questions and answers for that section surpasses 10 times our source section tokens."
- The 1x and 5x sets are subsets of the 10x generations. "All questions are unique from an exact match standpoint."

**Fact-based generation (§3.2).**
- GPT-4 first breaks each section into atomic facts. The prompt asks that compound sentences be broken down further and that pronouns be avoided (App. A).
- "We iterate over the atomic facts and generate 10 unique question-answer pairs by querying GPT-4." A pair is accepted only if it is not already in the bank. "From this 10x set, we create the 1x and 5x scaling subsets."
- The prompt (App. A) says: "Consider first generating questions and answers that are very relevant and explicit to the fact, then paraphrase those questions and answers to reach the desired 10 Q&A pairs." The fact-based data is therefore **distinct paraphrases aimed at one fact**, close to our "targeted" condition.
- GPT-4 may "SKIP" facts that are too broad. Skipped facts are inspected by hand and then either dropped or regenerated without the skip option.
- 1x/5x/10x presumably means 1/5/10 questions per fact. That is implied by "10 unique question-answer pairs" per fact and "1x and 5x scaling subsets", but **the paper never states the per-fact count for 1x and 5x**. UNVERIFIED.

**Number of samples: not reported.** The paper gives no count of atomic facts, Q&A pairs or evaluation questions. The only size information is:
- Table 1 (§7), token multipliers for the fact-based train sets:
  - 1x: 1.87 (NCAA), 2.66 (Cricket), 2.12 (PGA), 2.02 (Superbowl), 2.17 (FIFA 23), 2.04 (FIFA 18);
  - 5x: 9.83-14.66;
  - 10x: 19.74-28.69.
- The statement "the 1x fact train sets having roughly 2x the tokens as the 1x token train sets".

From Fig. 6, the FIFA 2023 overview section alone has ≈41 atomic facts (x axis 0-40; read from plot).

**Evaluation sets and disjointness.**
- Token-based evaluation (§3.1): "generated according to an identical procedure, to 1x token scale. All questions were again ensured to be unique and not contained within the train set already." Disjointness is by **exact match only**, so paraphrases of training questions can appear in the evaluation set.
- Fact-based evaluation (§3.2): "generated on the accepted set of atomic facts using the prompt without the skip option, deduplicated on an exact match criterion, and at 1x scale." The paper **does not state** whether this deduplication is against the training set. Every evaluated fact is one that the training data targets with its own questions.
- §7: "our training and evaluation datasets were generated according to the same procedure and are coming from the same distribution."
- Which model is scored on which set (§5):
  - fact-trained models on the fact evaluation set;
  - token-trained models on the token evaluation set;
  - token-trained models on the fact evaluation set as a cross-check (§6.4).
  - Fact-trained models on the token evaluation set were not run (reason in §7: the token evaluation set does not cover all facts).
- No seeds, no confidence intervals and no evaluation-set sizes are reported. §6.1 says "statistically significant" without naming a test.

## 3. Main numbers

All accuracies are GPT-4-judged binary correctness. The bar charts print two-decimal labels, so the values below are exact to the label.

**Fig. 1, token-trained, token evaluation** (original / 1x / 5x / 10x / RAG):

| | orig | 1x | 5x | 10x | RAG |
|---|---|---|---|---|---|
| Cricket | .20 | .44 | .65 | .83 | .95 |
| FIFA 2018 (pre-cutoff) | .71 | .76 | .90 | .87 | .95 |
| FIFA 2023 | .21 | .47 | .69 | .79 | .95 |
| NCAA | .24 | .52 | .79 | .80 | .95 |
| PGA | .15 | .39 | .70 | .77 | .88 |
| Superbowl | .06 | .45 | .74 | .80 | .92 |

Text (§6.1):
- "Between the base model and the 1x train dataset, the accuracy more than doubles for each of our five post-cutoff events."
- PGA gains +78.6% relative from 1x to 5x. NCAA gains only 1% relative from 5x to 10x ("diminishing returns"). Cricket gains +26.8% from 5x to 10x.
- FIFA 2018 drops at 10x, which they attribute to "the lack of diversity in question generation (same style/distribution of Q&A) causing overfitting".
- Fine-tuned models get "within 16% (or better) of RAG".

**Fig. 3, fact-trained, fact evaluation:**

| | orig | 1x | 5x | 10x | RAG |
|---|---|---|---|---|---|
| Cricket | .19 | .42 | .58 | .73 | .93 |
| FIFA 2018 | .71 | .76 | .83 | .86 | .94 |
| FIFA 2023 | .21 | .43 | .59 | .73 | .91 |
| NCAA | .31 | .51 | .66 | .72 | .94 |
| PGA | .15 | .28 | .48 | .63 | .80 |
| Superbowl | .07 | .42 | .62 | .72 | .82 |

Text (§6.3):
- "we see no negative drops in performance as we scale up, even for FIFA 2018".
- "scaling gains are more consistent as we go from 1x to 5x to 10x".
- At 10x, the gap to RAG is "brought to parity" with the gap between the FIFA 2018 base model and RAG.

**Fig. 4, token-trained, fact evaluation (cross-validation):**

| | orig | 1x | 5x | 10x | RAG |
|---|---|---|---|---|---|
| Cricket | .19 | .36 | .54 | .66 | .93 |
| FIFA 2018 | .71 | .74 | .81 | .82 | .94 |
| FIFA 2023 | .21 | .45 | .61 | .64 | .91 |
| NCAA | .31 | .53 | .62 | .65 | .94 |
| PGA | .15 | .32 | .44 | .48 | .80 |
| Superbowl | .07 | .47 | .53 | .60 | .82 |

Fig. 7 / §6.4: relative change from token evaluation to fact evaluation for the token-trained models.
- 1x: Cricket -19.1, FIFA18 -3.2, FIFA23 -5.5, NCAA +2.0, PGA -18.0, Superbowl +3.4%.
- 5x: -16.5 / -10 / -12.8 / -21.4 / -37.3 / -28.7%.
- 10x: -19.8 / -5.4 / -18.6 / -19.2 / -37.4 / -24.2%.

**[our analysis] Fact-trained vs token-trained on the same fact evaluation set (Fig. 3 vs Fig. 4).** The paper never puts these side by side.
- At 10x, fact-trained is better on every document: Cricket .73 vs .66, FIFA18 .86 vs .82, FIFA23 .73 vs .64, NCAA .72 vs .65, PGA .63 vs .48, Superbowl .72 vs .60.
- At 1x, token-trained is **equal or better on 4 of 6**: FIFA23 .45 vs .43, NCAA .53 vs .51, PGA .32 vs .28, Superbowl .47 vs .42. Fact-trained is better only on Cricket (.42 vs .36) and FIFA18 (.76 vs .74).
- At roughly matched data size the two methods are about equal. Fact-5x has 9.83-14.66× source tokens per Table 1, assuming the multiplier is relative to the source tokens like the token-based scale (also our inference); token-10x has 10×. Fact-5x vs token-10x on the fact evaluation set: Cricket .58 vs .66, FIFA18 .83 vs .82, FIFA23 .59 vs .64, NCAA .66 vs .65, PGA .48 vs .48, Superbowl .62 vs .60.
- So the fact-based advantage in the paper is largely a data-size advantage. The authors concede this: "These fact-based experiments are therefore token-based scaling experiments in disguise, though we maintain our endorsement of the fact-based method due to the coverage guarantees discussed previously" (§7).

**Fig. 2, fact coverage of the token-based training sets.** This is a stacked bar chart without value labels, so the numbers are ≈ (read from plot):

| | covered by 1x | cumulative 5x | cumulative 10x | uncovered at 10x |
|---|---|---|---|---|
| NCAA | ≈47% | ≈68% | ≈75% | ≈25% |
| Cricket | ≈61% | ≈75% | ≈84% | ≈16% |
| PGA | ≈44% | ≈66% | ≈76% | ≈24% |
| Superbowl | ≈44% | ≈67% | ≈76% | ≈24% |
| FIFA 2023 | ≈50% | ≈71% | ≈79% | ≈21% |
| FIFA 2018 | ≈53% | ≈72% | ≈80% | ≈20% |

The text gives only "about 20% of the facts are not covered by any example even in our 10x scaled datasets."

How coverage is computed: atomic facts and Q&A pairs are embedded with text-embedding-ada-002 and compared by cosine similarity. Multilabel assignment is allowed, and the threshold was swept and set to 0.945 (§6.2).

**Fig. 6 (App. B), FIFA 2023 overview section, questions per atomic fact.** Read from the dot plots, ≈41 facts:

| scale | facts with ≥1 question | max questions on one fact |
|---|---|---|
| 1x | ≈12 | 3 |
| 5x | ≈24 | 12 |
| 10x | ≈26 | 26 |

So in this section ≈15 of 41 facts are still uncovered at 10x by my count. Oddity: facts #6 and #27 appear covered in the 5x plot but not in the 10x plot, even though 5x is stated to be a subset of 10x. This may be a plotting artifact; not resolved.

**Fig. 5 (§7), 3 vs 6 epochs, fact-trained, fact evaluation.** This is a line plot without labels; the 3-epoch values match Fig. 3. The 6-epoch values ≈ (read from plot):

| | 1x | 5x | 10x |
|---|---|---|---|
| FIFA23 | .55 | .69 | .76 |
| FIFA18 | .82 | .75 | .87 |
| PGA | .42 | .61 | .73 |
| NCAA | .66 | .70 | .76 |
| Cricket | .52 | .41 (anomaly) | .81 |
| Superbowl | .51 | .67 | .73 |

- Text: increases of "as much as by an absolute 10% at the 10x scale in the case of PGA or 15% at the 1x scale in the case of NCAA".
- The Cricket 5x 6-epoch run is an anomaly: "falls into an extremely low training loss regime that leads to overfitting" (Fig. 5 caption).

## 4. Exact quotes on coverage (with location)

- Abstract: "Our experiments on GPT-4 (OpenAI, 2023) demonstrate that while token-based scaling can lead to improvements in Q&A accuracy, it may not provide uniform coverage of new knowledge. Fact-based scaling, on the other hand, offers a more systematic approach to ensure even coverage across all facts."
- §1, contribution 1: "Our findings reveal that this method may not ensure complete or uniform coverage of new knowledge within a document corpus."
- §1, contribution 2: "This methodology prioritizes the even distribution of attention across all salient facts within a source document, ensuring that each piece of information is adequately represented in the training data."
- §3 (rationale for scaling with different questions): "We endeavor to scale Q&A datasets with different questions covering the same content – as opposed to simply training on the same data for more steps – as the increased examples will allow the model to see the contained target knowledge in more ways. This varied repetition increases the effectiveness of learning while mitigating overfitting as much as possible that would otherwise lead to significant performance degradation (Ovadia et al., 2024)."
- §6.2: "Consider however some particular fact or set of facts that our given model may struggle with – token-based question-answer pair generation is not guaranteed to cover those weak areas as we naively scale up."
- §6.2: "But as we can see in figure 2, about 20% of the facts are not covered by any example even in our 10x scaled datasets. For the facts that are covered, a desirable property might be an even distribution of question counts over them. [...] Instead, we see some facts are far more popular than others in terms of question coverage, with one fact in the 10x scaling receiving more than 25 questions – despite 20% of the facts receiving none at all."
- §6.2 (closest to our "generator does not know what will be asked"): "Clearly GPT-4 generated the questions for each section according to some distribution that is nonuniform; it is further unreasonable to assume this distribution will match that of a user querying about these events, so we are motivated to turn to an alternate dataset generation scheme in the hopes of covering more facts and increasing knowledge injection efficacy."
- §6.3: "On the consistent scaling gains, the model is guaranteed to see additional relevant examples for facts it was struggling with as scaling increases, and performance goes up in turn. More importantly, as full and even fact coverage in the evaluation set is guaranteed according to our dataset generation procedure, we have more confidence in these results representing a complete picture of the model's efficacy at ingesting the full content of each document."
- §6.4: "blindly scaling up based on token counts in the training sets does not gaurantee coverage of missed facts, particularly if GPT-4 is less likely to pay attention to them according to its distribution over Q&A." ("gaurantee" is the original spelling.)
- §7: "The token scaling does not have a fixed fact coverage due to the skewed Q&A distribution of GPT-4, and the fact scaling does not have a fixed token count as the fact number itself may vary per document [...] These fact-based experiments are therefore token-based scaling experiments in disguise".

## 5. What they control and what they do not

- **Questions per fact.** Fact-based generation fixes 10 Q&A pairs per atomic fact at 10x; the per-fact counts at 1x and 5x are implied but not stated. The count is uniform across facts, but they never report accuracy *per fact* as a function of how many questions that fact received. For token-based data the per-fact count is not controlled; it is measured after the fact (Fig. 2, Fig. 6) and never linked to per-fact accuracy. **No analysis like our k-sweep.**
- **Distinct paraphrases vs repetition.** There is no condition that repeats one question.
  - The design choice in §3 ("different questions ... as opposed to simply training on the same data for more steps") is asserted, citing Ovadia et al. 2024, not tested.
  - The closest test is §7 / Fig. 5: "we look to compare the 5x 6 epoch results with the 10x 3 epoch ones, which should be roughly equal in terms of training budget but vary in terms of their scaling. In all six datasets, the 10x 3 epoch configuration outperforms the 5x 6 epoch one, though for some datasets this is only by 3-5%. Some of our gains may therefore be attributed to simply longer training, but the consistent outperformance gives us confidence our scaling via different questions has its benefits too."
  - This is 10 distinct × 3 passes vs 5 distinct × 6 passes, so the repeated arm still has 5 distinct paraphrases. It is a weaker version of our "1 question × 6" control.
  - The Cricket 5x 6-epoch point is an overfitting anomaly, so on that document the comparison is confounded.
- **Updating facts that changed.** Not studied. All target knowledge is new (post-cutoff events). The pre-cutoff FIFA 2018 article is a control for already-known knowledge, not a conflicting update. There is no stale vs new value, no editing, and no test of forgetting. §7 lists "the potential impact on the model's proficiency in previously learned concepts" as future work.
- **Model scale and type.** Only GPT-4 with LoRA. No small models and no comparison across model sizes.
- **Domain.** Only sports Wikipedia articles (§7 limitation).

## 6. How our work differs (suggested framing)

- **Same as theirs:** an untargeted generator distributes questions unevenly over the facts in a text, and per-fact paraphrase generation is the fix. Cite them for this; do not claim it as new.
- **Different from theirs:**
  1. *The asked fact is unknown to the generator.* Their evaluation questions come from the same generator and fact list, so the asked fact is by construction one the training data targets. Our test questions (HoH-QA) are written independently, and the generator must guess which of ~5 facts per sentence will be asked.
  2. *Per-attribute dose-response at a fixed budget.* We vary the number of distinct aimed paraphrases (0/1/2/4/6) inside a fixed 6-question budget and measure accuracy on the asked attribute. They vary only total dataset size (1x/5x/10x) and report per-document accuracy, confounded with data size by their own account.
  3. *Repetition control.* We repeat one aimed question 6 times (59.5% vs 78.2% for 6 distinct). Their closest comparison (10x×3 vs 5x×6 epochs) keeps 5 distinct paraphrases in the repeated arm.
  4. *The cost of full coverage.* We combine facts per sentence (5.3) with paraphrases needed per fact to get 21-32 questions per sentence. Their Table 1 shows the same kind of cost in tokens: about 2× at 1x and 20-29× source tokens at 10x. They do not frame it as the cost of not knowing the question.
  5. *Changed facts, small memory model.* We update facts that changed, in a 0.8B memory LM. They inject new events into GPT-4 with LoRA.
- **Possible sentence for related work** (check the wording against the final text):
  > Mecklenburg et al. (2024) found that QA pairs generated per document section cover its facts unevenly, with about a fifth of the atomic facts receiving no question even at ten times the section's token count. They proposed generating a fixed number of paraphrased questions for every extracted fact. Their evaluation questions are generated from the same fact list, so every tested fact is one the generator targeted. We study the case where the test is written independently and the generator does not know which of a sentence's facts will be asked, and we measure how many aimed paraphrases a single fact needs.
- Avoid saying that they showed "fact-based beats token-based at equal data". They did not, and at roughly matched data size the two are about equal on their own figures (§3 above, our analysis).
