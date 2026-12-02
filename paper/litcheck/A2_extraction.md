# Literature check A2: knowledge storage, extraction, and augmentation

Checked 2026-12-03 03:40 KST. Method: full text was downloaded (arXiv HTML, arXiv PDF, ACL Anthology PDF, ICLR/NeurIPS/PMLR proceedings pages), converted to text locally, and read. Figures that carry the numbers were opened as images. Each paper lists exactly what was read. Anything not read is marked UNVERIFIED. Nothing below comes from memory.

Our claims for reference:
- Claim 3: a question generator that does not know which attribute will be asked spreads its questions over the many facts in a sentence. Only 1-2 land on the asked attribute, so the memory helps little.
- Claim 4: 2,000 real Wikipedia sentences, a fixed budget of training questions per sentence (6 closed-book QA + the sentence text, 6 epochs), Qwen3.5-0.8B. Accuracy on an unseen test question about one attribute is 9.0 / 44.3 / 63.3 / 74.6 / 78.2% for 0 / 1 / 2 / 4 / 6 distinct paraphrased training questions on that attribute. The same single question repeated 6 times gives 59.5%. The trained questions themselves are answered 96-100% in every condition.

---

## Summary of the overlap (read this first)

| Part of claim 4 | Already shown before? | By whom, in what setting |
|---|---|---|
| (a) More distinct phrasings of a fact in training lead to better QA on that fact | **Yes, qualitatively** | Ovadia et al. 2024 (paraphrases of the *document*, 0/1/2/5/10, multiple choice, 7B, continued pretraining); Allen-Zhu & Li 2024 Part 3.1 (multiplicity/permutation of biographies, pretraining from scratch) |
| (b) At a matched number of exposures, distinct phrasings beat repeating one phrasing | **Partly** | Allen-Zhu & Li Part 3.1: every augmentation trained for the same 80,000 steps, so "bioS single" (one biography, ~540 passes) vs "multi5" is a matched-compute comparison. That is our inference from App. C; the paper does not call it an exposure control. Part 3.3 states the principle explicitly for *capacity*. Chang et al. 2024 compare duplicate vs paraphrase injection at the same count (10) and find **no** final advantage for paraphrase in log-probability, only slower forgetting. Ovadia et al. have **no** duplicate control. |
| (c) The trained items are learned near-perfectly while held-out probes of the same fact fail | **Yes** | Allen-Zhu & Li Part 3.1 Result 2; Jiang et al. 2024 ("perplexity curse"); Berglund et al. 2024 (same-direction vs reverse) |
| Augmentation on the **question side** (paraphrases of the training *question*), testing generalization to an **unseen phrasing of a question about the same fact**, in **SFT of a small pretrained LM** on **real** Wikipedia sentences | **Not found in these 7 papers** | Allen-Zhu & Li use one fixed question template per attribute and test on *other people*. Ovadia, Chang and EntiGraph paraphrase the *document*. Jiang never trains on questions about the test documents. |

Verdict: a reviewer who knows Part 3.1 and Ovadia et al. would call claim 4(a) a re-discovery. Without the exposure-matched duplicate condition and the question-side framing, it adds little. The defensible novelty is narrower:
1. The diversity effect holds on the query side, for the same fact, in fine-tuning of a pretrained model on real text.
2. It holds at a fixed per-sentence question budget, with an explicit "same question ×6" control: 59.5%, lower than 2 distinct phrasings (63.3%).
3. This connects to claim 3, because the budget is what the generator spreads across facts.

Chang et al. point the other way on duplication (duplicate injection gives *larger* immediate gains, including on paraphrased probes). We must cite them and explain the difference. Ovadia et al. confound paraphrase count with data size. Our control fixes that confound, and we should say so explicitly.

**Claim 3 has a close prior that is outside this group**: Mecklenburg et al. 2024, "Injecting New Knowledge into Large Language Models via Supervised Fine-Tuning" (arXiv 2404.00213). **Only the abstract was read.** The abstract says token-based scaling of generated QA data "may not provide uniform coverage of new knowledge" while fact-based scaling "ensure[s] even coverage across all facts". This is the same mechanism as claim 3. Full text UNVERIFIED; someone should read it before submission. EntiGraph (Yang et al.) cites it as a "fact-based synthetic QA generation procedure".

Also flagged but not read: Berglund et al. 2023, "Taken out of context: On measuring situational awareness in LLMs" (arXiv 2309.00667). The Reversal Curse paper (§1.1, item 3) cites it as showing that paraphrases of facts help generalization. UNVERIFIED.

---

## 1. Allen-Zhu & Li, Physics of Language Models: Part 3.1

**Bibliographic data (verified).** "Physics of Language Models: Part 3.1, Knowledge Storage and Extraction." Zeyuan Allen-Zhu, Yuanzhi Li. Proceedings of the 41st International Conference on Machine Learning (ICML 2024), PMLR 235:1067-1077. arXiv:2309.14316 (v1 25 Sep 2023, v2 26 Dec 2023, v3 16 Jul 2024). Source: PMLR page metadata and BibTeX, arXiv abs page.

**What was read.** arXiv HTML v3, full text: abstract, §1-§8, Appendices A-H (prose). Figure 3 (heat map, image x8.png) and Figure 8 (celebrity, image x15.png) were opened and read. Figures 1, 2, 5, 7, 9 and 12 were not opened as images; their numbers come from the text only.

**What it does.** The authors generate synthetic biographies of N = 100,000 people with 6 attributes. "bioS" is template-based (about 50 templates per sentence). "bioR" is written by Llama. They pretrain GPT-2-style (124M / 302M / 682M) or Llama-architecture models **from random initialization**, then test whether QA fine-tuning on half the people lets the model answer about the other half. Linear probes (P-probing, Q-probing) locate where attribute information is stored.

**Specific findings, with location.**
- QA format. Each attribute has a single fixed question template, e.g. "What is the birth city of Anya Briar Forger?" (§2, "QA dataset"). Accuracy is exact match. The test is out of distribution **over people**: "does not encounter the same questions during training" means the questions about test people are not trained. The *template* is shared.
- Training length. bioS uses 80,000 steps and bioR uses 150,000 steps (App. C). The bioS 124M model is "pre-trained 540 passes" (Fig. 2 caption). Every augmentation uses the same step count, so augmented data sees each variant fewer times. This matched-compute reading is our inference from App. C.
- Result 1, mixed training (§3). Pretraining on all biographies plus QA for half the people gives out-of-distribution accuracy of "86.6% when mixed-trained on bioS single and 77.7% for bioR single". The model learns QA for the training half first, then aligns it with the biographies: "study to pass the test" (§3.1). A higher QA ratio helps (Remark 3.1, Fig. 10).
- Result 2, pretrain then fine-tune without augmentation (§4.1). "Despite a 99+% first-token accuracy during pretraining, the model exhibits zero-zero QA accuracy on P_test for all finetuning parameters". "Full-finetuning yields near-perfect in-distribution QA accuracy on P_train". This holds even when "each individual [is] exposed 1350 times during pretraining". The exception is birthdate (first attribute): 33.5% (Fig. 3).
- Result 3, knowledge augmentation (§4.2, Fig. 3, GPT-2 on bioS). "QA mean acc" is pretrain + LoRA QA fine-tune. "MIX mean acc" is mixed training.

  | pretraining data | QA fine-tune (P_test mean) | mixed training |
  |---|---|---|
  | bioS single | 9.7 | 86.6 |
  | single + fullname | 48.9 | 85.9 |
  | single + permute1 / 2 / 5 | 4.4 / 53.2 / 70.0 | 82.5 / 91.6 / 93.7 |
  | single + permute5 + fullname | 80.2 | 93.4 |
  | multi2 / multi5 (no permute) | **41.1 / 41.0** | 89.2 / 91.8 |
  | multi2 + permute / multi5 + permute | 91.2 / 96.6 | 91.6 / 95.5 |
  | multi5 + permute + fullname | 96.2 | 95.7 |
  | majority baseline | 2.7 | 2.7 |

  Text: "Pretraining on a dataset where each person has 5 diverse biography entries (i.e., different wording, sentence shuffling) boosts the QA fine-tune accuracy ... from 9.7% to 96.6%", and "More augmentation ⇒ better". Caveat visible in the figure: multiplicity **without** permutation does not improve from 2 to 5 entries (41.1 → 41.0). Footnote 15: English→French translation "boosts accuracy to about 40%". Footnote 15 also says permute1 alone hurts (4.4).
- Result 4, P-probing (§5.1, Fig. 5). In bioS single, probe accuracy stays low "(e.g., 2% for company name) until the token immediately preceding the target attribute". In multi5+permute, accuracy is "nearly 100% from the first special position".
- Result 5, Q-probing (§5.2, Fig. 7). "The QA finetune accuracy correlates closely with Q-probing accuracy". Knowledge must be stored nearly linearly on the name tokens.
- Result 6, "celebrity helps minority" (§6, Fig. 8). This is a second set of 100k people with augmented biographies; QA fine-tuning uses only the celebrities. Minority accuracy goes from "4.4% to 86.8% for the bioS data" and from "10.0% to 76.3%" for bioR. Replacing celebrities with WikiBook does not help (bioR single + wiki = 7.3, Fig. 8; Remark 6.1).
- Result 7 (§7). A BERT-like model with masked-LM pretraining fails except for single-word or independent-word attributes.

**How their setting differs from ours.**
1. They pretrain from scratch on synthetic biographies only. We fine-tune an already pretrained 0.8B model on real Wikipedia sentences. Jiang et al. (§4.1) report that the pretrain-then-fine-tune failure does **not** fully carry over to pretrained Llama-2: instruction tuning helps there. Footnote 7 of Part 3.1 says Jiang et al. "confirm[] our results also apply to the pretrained Llama-7B model". The two papers frame this differently.
2. Their augmentation is on the **document** side (biography rewrites). Ours is on the **question** side.
3. Their extraction test varies the **person** with a fixed question template. Our test varies the **question wording** for the **same** fact. Part 3.1 never tests robustness to question paraphrase.
4. Our training resembles "mixed training", since QA and sentence text are trained together. But our QA is about the same sentences, not about other people.

**Relation to claims 3-4.** Supports claim 4 in spirit: diversity of presentation, not repetition, makes knowledge extractable. Part 3.1 is also the strongest prior for 4(b), because "bioS single" repeats one text about 540 times under the same compute as the augmented runs. That is a pretraining, document-side, from-scratch setting. It says nothing about claim 3. Re-discovery risk: high for the general message, low for the question-side/same-fact form. Cite it as the origin of "knowledge augmentation" and state the three differences above.

---

## 2. Allen-Zhu & Li, Physics of Language Models: Part 3.3

**Bibliographic data (verified).** "Physics of Language Models: Part 3.3, Knowledge Capacity Scaling Laws." Zeyuan Allen-Zhu, Yuanzhi Li. International Conference on Learning Representations (ICLR 2025), pp. 14937-14946 (ICLR proceedings BibTeX). arXiv:2404.05405 (v1 only, 8 Apr 2024). The proceedings page range is 10 pages. A web-search summary called the ICLR version an "extended abstract", but I did not open the ICLR PDF, so its exact form is UNVERIFIED. All findings below come from arXiv v1.

**What was read.** arXiv HTML v1: abstract; §1 (summary of all results, incl. Remarks 1.1-1.4); §2.2 data definitions (bioS, bioS^simple, bioR, exposures); §5 Result 1-2 text incl. the bioS vs bioS^simple discussion; §6 (100 exposures); the key statements of §7 (Results 5-7) and §10 (junk data, Results 10-12); conclusion; Appendix A.3 paragraph on bioS^simple. **Not read**: the theory of §3-4 (Theorem 3.2 details), §8-9 in detail, the remaining appendices.

**What it does.** Same synthetic-biography family, trained from scratch. Capacity is measured as an information-theoretic lower bound on stored bits, divided by parameter count. They vary model size and architecture, training exposures, quantization, MoE and junk data.

**Specific findings, with location.**
- Abstract and §1: "language models can and only can store 2 bits of knowledge per parameter, even when quantized to int8".
- Exposures (§1, §6). "Achieving a 2bit/param capacity requires each knowledge piece to be visited 1000 times during training, termed 1000-exposure". "With 100 exposures, an undertrained GPT2's capacity ratio falls to 1bit/param" (Result 4). §6: "training with just 100 exposures results in a capacity loss of no more than 2x".
- Architecture (Results 5-7). At 1000 exposures, 2 bits/param holds for all architectures. At 100 exposures, "LLaMA/Mistral's capacity ratio is 1.3x lower than GPT2's", which they attribute to gated MLP.
- Diversity vs repetition, for capacity (§5, Result 2). bioS^simple has one fixed biography per person, so 1000 exposures = 1000 passes. bioS (rewritten) reaches 1000 exposures in under 1 pass. "it's more advantageous to rewrite the data 1000 times ..., training each for one pass ..., rather than training the same data for 1000 passes ... without data diversity, the model wastes capacity memorizing sentence structures". The gap in capacity is small ("approximately 2, albeit slightly lower"). The bigger cost of no diversity is extractability, which they cite from Part 3.1 ("nearly 0% extractable", App. A.3).
- Junk data (§10). With 7/8 junk tokens at 100 exposures, capacity degrades 20x. At 300/600/1000 exposures it degrades 3x/1.5x/1.3x. A domain-name prefix mitigates this.

**Relation to claims 3-4.** Only background. Arithmetic, our inference: 2 bits/param × 0.8B ≈ 1.6 Gbit, far more than 2,000 sentences need. In our runs each test attribute gets at most 6 phrasings × 6 epochs = 36 exposures, far below their 100/1000 regime. So our accuracy gaps are about generalization across phrasings, not capacity. Careful: their law is measured for from-scratch training on synthetic tuples, so applying it to a fine-tuned pretrained model is an extrapolation. Do not state it as fact. Use this paper to cite the exposure terminology and the "rewrite rather than repeat" principle. No re-discovery risk for our claims.

---

## 3. Ovadia et al., Fine-Tuning or Retrieval?

**Bibliographic data (verified).** "Fine-Tuning or Retrieval? Comparing Knowledge Injection in LLMs." Oded Ovadia, Menachem Brief, Moshik Mishaeli, Oren Elisha. Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (EMNLP 2024), Miami, pp. 237-250. DOI 10.18653/v1/2024.emnlp-main.15. arXiv:2312.05934 (v1 10 Dec 2023, v3 30 Jan 2024). Source: ACL Anthology .bib and PDF.

**What was read.** arXiv HTML v3, full text (§1-§8, Tables 1-2, Appendices). Figure 4 (paraphrase plot) was opened as an image. The **EMNLP Anthology PDF** text was compared for §5-6, Table 2 and Appendix A. Table 2 numbers are identical. In the EMNLP version Figures 3-4 move to Appendix A, and the paraphrase examples are Appendix C.

**What it does.** The paper compares unsupervised fine-tuning (continued pretraining on 256-token Wikipedia chunks, up to 5 epochs, LR 1e-6 to 5e-5) with RAG (bge-large-en + FAISS). Models: Llama2-7B, Mistral-7B, Orca2-7B. Benchmarks: five MMLU subjects and a new "current events" set of 910 GPT-4-written 4-choice questions on US events from Aug-Nov 2023. Evaluation is log-likelihood multiple choice.

**Specific findings, with location.**
- RAG beats fine-tuning (§5). "In all cases, RAG performed significantly better compared to the base models. Furthermore, using RAG with the base model as the generator was consistently better than only fine-tuning." Table 1 (MMLU), e.g. Anatomy 0-shot, Mistral 7B: base 0.556, +RAG 0.681, FT 0.570, FT+RAG 0.659.
- Current events (Table 2):

  | | Base | Base+RAG | FT-reg | FT-par | FT-reg+RAG | FT-par+RAG |
  |---|---|---|---|---|---|---|
  | Mistral 7B | 0.481 | 0.875 | 0.504 | 0.588 | 0.810 | 0.830 |
  | Llama2 7B | 0.353 | 0.585 | 0.219 | 0.392 | 0.326 | 0.520 |
  | Orca2 7B | 0.456 | 0.876 | 0.511 | 0.566 | 0.820 | 0.826 |

- Paraphrases (§4.4, §6). "For the current events dataset, we created ten paraphrases for each chunk". The text says "For all models tested, the accuracy was a monotonically increasing function of the number of paraphrases used". Their hypothesis: "In order to teach pre-trained LLMs new knowledge, the knowledge must be repeated in numerous ways."
- Figure 4, values read from the plot (±0.005), at x = 0, 1, 2, 5, 10 paraphrases:
  - Mistral ≈ 0.504, 0.528, 0.562, 0.587, 0.588
  - Orca2 ≈ 0.511, 0.513, 0.522, 0.528, 0.566
  - Llama2 ≈ 0.219, 0.337, 0.333, 0.362, 0.392

  Llama2 dips slightly from 1 to 2 paraphrases, so the curve is not strictly monotone as plotted.
- Training loss drops at each epoch boundary, read as memorization/overfitting (§6, Fig. 3).
- **No duplicate control.** The paper does not describe a condition that repeats the original chunk as many times as the paraphrase condition. It also does not state that training steps or tokens were matched between FT-reg and FT-par. So the paraphrase gain is confounded with more training data. The data-size confound is our reading; the paper is silent on it.

**Relation to claims 3-4.** **Strongest overlap with claim 4(a).** They already published that more paraphrases lead to monotonically better fact learning in fine-tuning of pretrained LLMs, with a similar-looking saturating curve (Mistral 0.504 → 0.588 over 0 → 10). Differences:
1. They paraphrase the **document**; we paraphrase the **question**.
2. Their test is 4-choice log-likelihood; ours is open generation on an unseen phrasing.
3. Their paraphrase count is confounded with data size. Ours holds the per-sentence question budget fixed and adds the "same question ×6" control (59.5% vs 78.2%).
4. They use 7B models; we use 0.8B.

Their RAG > fine-tuning result is context for why a "memory model" must justify itself. Claim 4 must cite Ovadia as prior evidence for the paraphrase effect and present our contribution as the exposure-matched, query-side version.

---

## 4. Jiang et al., Instruction-tuned Language Models are Better Knowledge Learners

**Bibliographic data (verified).** "Instruction-tuned Language Models are Better Knowledge Learners." Zhengbao Jiang, Zhiqing Sun, Weijia Shi, Pedro Rodriguez, Chunting Zhou, Graham Neubig, Xi Victoria Lin, Wen-tau Yih, Srinivasan Iyer. Proceedings of the 62nd Annual Meeting of the ACL (Volume 1: Long Papers), Bangkok, pp. 5421-5434. DOI 10.18653/v1/2024.acl-long.296. arXiv:2402.12847 (v2, 26 May 2024; arXiv comment "ACL 2024").

**What was read.** arXiv HTML v2: abstract, §1-§5 complete (Tables 1-4), §6.1-6.2. The ACL Anthology PDF was checked for the headline numbers (17.8%, 27.6%, 30.3%, 48.1%). **Not read**: §7-8, Appendices A-D.

**What it does.** Wiki2023 is the first sections of Wikipedia articles in Category:2023, with LLM-generated QA pairs (4.93 questions per article on average). The test is 256 film articles. Llama-2 7B/70B are continually pretrained on the test documents and evaluated closed-book with exact match. They propose pre-instruction-tuning (PIT): train on QA pairs of *other* (train) documents before or together with documents.

**Specific findings, with location.**
- Perplexity curse (§1, §4.2, §5). Training "to the extent that perplexity is minimized to one" raises QA to 27.6% (7B). Instruction tuning raises it "further ... to 30.3%". "the amount of elicited knowledge is still limited, even though the perplexity of documents is minimized, a phenomenon we refer to as the 'perplexity curse'". Fig. 5a: "QA accuracy consistently improves as perplexity approaches one".
- Table 1 (7B / 70B, EM):

  | | 7B | 70B |
  |---|---|---|
  | closed-book | 9.5 | 17.2 |
  | open-book with doc | 72.2 | 78.2 |
  | continued pretraining | 27.6 | 41.7 |
  | + instruction tuning | 30.3 | 46.4 |
  | mix all data | 39.4 | 57.1 |
  | PIT | 45.4 | 62.7 |

  Table 2: PIT++ reaches 48.1 (7B). "improving QA accuracies by 17.8% on Llama-2 7B (30.3% → 48.1%) and 16.3% on Llama-2 70B (46.4% → 62.7%)". These are absolute points. There is an internal inconsistency: §4.1 text says 27.2% where the table says 27.6.
- Ordering matters (Table 2): "QA before doc (interleaved)" 45.9 vs "QA after doc (interleaved)" 43.2; grouped 38.2 vs 27.2. After document training, train-QA accuracy "dropped from almost perfect to 30%" (§5.1).
- Pretrained vs from scratch (§4.1). Their instruction-tuning gain "is different from Zhu and Li (2023a)". They attribute this to Llama-2's diverse pretraining. Table 4: on bioS, a PIT-trained Llama-2 7B gets 58.1 vs 29.6 for continued pretraining.
- Test questions are never trained on. PIT uses QA from *train* documents only.

**Relation to claims 3-4.** Supports our premise. Training on the document text alone gives low QA, analogous to our 9.0% with 0 attribute questions while the sentence text is trained. It also shows that QA-format training shapes how knowledge is stored. Their setting differs: they never train questions about the test documents, while we train questions about the same sentences and test an unseen phrasing. No overlap with the paraphrase-count or duplication result. Their "the trained QA is near perfect but test QA is low" pattern matches our 96-100% trained vs lower test accuracy. Re-discovery risk for claim 4: low. Cite Jiang for the perplexity curse and for the value of QA-format training.

---

## 5. Yang et al., Synthetic Continued Pretraining (EntiGraph)

**Bibliographic data (verified).** "Synthetic continued pretraining." Zitong Yang, Neil Band, Shuangping Li, Emmanuel Candès, Tatsunori Hashimoto. International Conference on Learning Representations (ICLR 2025), pp. 44379-44421 (ICLR proceedings BibTeX). arXiv:2409.07431 (v1 11 Sep 2024, v2 3 Oct 2024). A web-search result lists it as an ICLR 2025 Oral; the iclr.cc page itself was not opened, so the Oral status is UNVERIFIED. The OpenReview id in refs.bib (07yvxWDSla) was not checked by me.

**What was read.** arXiv HTML v2: §1-§5, §7, Appendix C (training), Appendix D (QA SFT), Appendix G (prompts). Figure 2 and Figure 7 were rendered from SVG and read. The ICLR camera-ready PDF text was checked for the headline numbers (39.49, 56.22, 455M, 38M, 80%). **Not read**: §6 theory, Appendices E, F, H.

**What it does.** The source corpus is QuALITY: 265 articles/books, 1.3M tokens. Test queries are the 4,609 QuALITY multiple-choice questions, rewritten to name the article ("In the context of article {article_name} by {author_name}, ..."). EntiGraph uses GPT-4-turbo to extract entities from each document, then writes text about all entity pairs and triplets, giving a 455M-token synthetic corpus. Llama 3 8B is continually pretrained on it (2 epochs, 10% RedPajama replay). Evaluation is 5-shot chain-of-thought.

**Specific findings, with location.**
- Scaling (§4.2, Fig. 2). Accuracy goes from 39.49% (Llama 3 8B Base) to 56.22% at 455M tokens. "We observe log-linear scaling of the accuracy in the number of synthetic tokens ..., up to 455M tokens".
- Baselines (§4.1-4.2). Raw CPT (4 epochs) gets 38.15%, below the base model. Rephrase CPT uses three fixed rephrase prompts (easy/medium/hard, adapted from Maini et al. and Ovadia et al.), stopped at 38M tokens. Read from Fig. 2: Rephrase reaches ≈46.9% at its last point (~33-38M tokens), versus ≈50.7-50.9% for EntiGraph at a similar token count. Text: "Rephrase CPT scales poorly compared with EntiGraph ..., suggesting that for synthetic CPT to scale, the synthetic data must be sufficiently diverse". Conclusion: paraphrases "show no improvement or asymptote early". The plotted Rephrase curve still rises roughly log-linearly with a lower slope, so "asymptote" is the authors' wording.
- Test questions are not used for synthesis. Generation prompts take only the document and entity names (§2.2, App. G). The queries are used only for evaluation; a QuALITY QA validation split tunes Raw CPT hyperparameters (App. C).
- RAG (§5, Table 3). EntiGraph CPT + RAG gets 62.60, Base + RAG 60.35, GPT-4 Oracle RAG 86.09. "EntiGraph continued pretraining provides >80% of the absolute performance improvement of RAG".
- QA SFT (App. D, Fig. 7). GPT-4 rewrites each article as many QA pairs (28M tokens), without seeing the test questions. Read from the plot: it reaches ≈53% at ≈28M tokens, above EntiGraph at the same token count (≈50.5%). The authors note it cost "over $5k to generate just 28M tokens".

**Relation to claims 3-4.**
- Claim 4: EntiGraph supports the "diversity, not repetition" message. Its Rephrase result even shows that simple paraphrasing saturates. That is a nuance for us: our question paraphrases keep helping up to 6 (74.6 → 78.2 is already flattening).
- Claim 3: QA SFT is the closest analogue. Questions generated from a document without knowledge of the test questions *do* work here, but only at very large budgets (tens of millions of tokens for 1.3M source tokens). That fits claim 3's framing: under a small fixed budget, generated questions cover the asked attribute too thinly.

Setting differences: 8B model, continued pretraining at book level, multiple-choice CoT evaluation. Re-discovery risk: low.

---

## 6. Chang et al., How Do Large Language Models Acquire Factual Knowledge During Pretraining?

**Bibliographic data (verified).** "How Do Large Language Models Acquire Factual Knowledge During Pretraining?" Hoyeon Chang, Jinho Park, Seonghyeon Ye, Sohee Yang, Youngkyung Seo, Du-Seong Chang, Minjoon Seo. Advances in Neural Information Processing Systems 37 (NeurIPS 2024, Main Conference Track), pp. 60626-60668, DOI 10.52202/079017-1939. arXiv:2406.11813 (v3 12 Nov 2024; arXiv comment "Accepted at NeurIPS 2024").

**What was read.** arXiv PDF v3 text, pages 1-10 (abstract through §5) and Appendices A (Limitations) and B (dataset), plus arXiv HTML §1-§4.2. The HTML table rendering was garbled, so Table 2 was taken from the PDF. **Not read**: Appendices C-H in detail. Figures 2, 3 and 5 were not opened as images, so no numbers are taken from them.

**What it does.** Fictional Knowledge: 120 GPT-4-written passages about fictional entities, each with 15 cloze probes (5 memorization, 5 semantic paraphrase, 5 compositional). They resume OLMo 1B/7B pretraining from intermediate checkpoints (170B / 500B / 1.5T tokens) and inject a passage into the batch. They then track the **log probability** of probe targets step by step. There are three injection scenarios. In duplication, the same passage is injected 10 times, 100 steps apart. In paraphrase, a different paraphrase is used each time (9 paraphrases plus the original). In once, it is injected a single time.

**Specific findings, with location.**
- Acquisition is accumulation of "micro-acquisitions" with "subsequent forgetting" (§4.1, Fig. 2).
- Duplicate vs paraphrase (§4.1-4.2): "when the model is updated with the duplication injection scenario, the model shows a larger improvement of log probability in all acquisition depths, but also the forgetting is faster, eventually resulting in a similar level of improvement at the end of the training (t = 2000) compared to the paraphrase injection scenario." Also: "the gap between memorization and semantic generalization almost disappears in the paraphrase injection scenario". And: "the higher effectivity in the duplication injection scenario for semantic generalization and compositional generalization appears to be counterintuitive".
- Forgetting follows a power law in steps (§4.3). Decay constants are in Table 2 (OLMo-7B; lower = slower forgetting):

  | Scenario | Probe type | Early | Mid | Late |
  |---|---|---|---|---|
  | Duplication | Memorization | 0.26 | 0.25 | 0.20 |
  | Duplication | Semantic | 0.24 | 0.25 | 0.21 |
  | Paraphrase | Memorization | 0.20 | 0.21 | 0.18 |
  | Paraphrase | Semantic | 0.20 | 0.23 | 0.21 |

  Text: "the forgetting tends to be slower in the paraphrase injection scenario compared to the duplication injection scenario."
- Training on more tokens does not improve effectivity; a larger model does (§4.2). A smaller batch size (2048 → 128) gives faster forgetting (§4.3).
- §4.4 on deduplication: "presenting the model with duplicated texts with a short interval will result in the widening of the gap between memorization and generalization, which will drive the model to prefer generating memorized contexts compared to generalizing factual knowledge".
- Limitation (App. A): "we do not perform evaluations based on the generation output of the model". Everything is log-probability.

**Relation to claims 3-4.** This is the most important **contrast** for claim 4(b), not a re-discovery. At an equal number of presentations (10), Chang et al. find duplication gives *larger* immediate gains even on paraphrased probes, and about the *same* end level. Paraphrase only forgets more slowly. We find the opposite at the end of training: 6 distinct phrasings give 78.2%, 6 copies of one question give 59.5%, while the trained question is still 96-100%.

Differences that can explain this:
1. Generation accuracy (ours) vs log-probability of a target span (theirs).
2. Question-side paraphrase in multi-epoch SFT (ours) vs passage-side injection into a large pretraining stream with 100-step gaps (theirs).
3. Our held-out test is a new question wording. Their semantic probe is a paraphrase of a sentence from the passage.

Their §4.4 sentence quoted above supports our interpretation: repeated identical text widens the memorization-generalization gap. The paper should cite Chang et al. explicitly, state that the duplicate vs paraphrase comparison exists, and explain why the outcomes differ. Otherwise a reviewer will raise it.

---

## 7. Berglund et al., The Reversal Curse

**Bibliographic data (verified).** "The Reversal Curse: LLMs trained on 'A is B' fail to learn 'B is A'." Lukas Berglund, Meg Tong, Max Kaufmann, Mikita Balesni, Asa Cooper Stickland, Tomasz Korbak, Owain Evans. This is the arXiv form of the names; the ICLR proceedings list "Maximilian Kaufmann", "Asa Stickland", "Tomek Korbak". International Conference on Learning Representations (ICLR 2024), pp. 18623-18642. arXiv:2309.12288 (v4, 26 May 2024).

**What was read.** arXiv HTML v4: abstract, §1, §2.1 (Experiment 1 incl. Table 1), start of §2.2, §2.3 (Experiment 3), start of §3. ICLR proceedings page and BibTeX. **Not read**: §4 and the Appendices.

**What it does / main finding.** GPT-3 (350M-175B) and Llama-1 are fine-tuned on fictitious "<name> is <description>" facts, with 30 facts and 30 paraphrases each. Models answer in the trained direction but not the reverse. Table 1 (GPT-3-175B, exact match): NameToDescription same direction 50.0 vs reverse 0.0; DescriptionToName 96.7 vs 0.1. "the model's likelihood for the correct name is not higher than for a random name". Including paraphrases, both-order auxiliary data, or QA format does not help ("Nothing helps", §1.1). Experiment 3 (instructions → Q/A examples, Llama-1 7B-30B): above 80% when the order matches, below 7% when reversed. Real-world test: GPT-4 parent questions 79% vs reverse 33%.

**Relation to claims 3-4.** Background for why phrasing matters. A held-out test question can fail if it needs the fact in a direction or form not seen in training. If any of our test paraphrases reverse the direction relative to the training questions (e.g. "Which X has attribute Y?" vs "What is X's Y?"), part of the gap could be reversal rather than paraphrase. **Check our test set for this.** Also note: in Berglund, 30 paraphrases per fact did **not** fix reversal. So paraphrase diversity helps within a direction, not across directions. Re-discovery risk for claim 4: none.

---

## Suggested wording for the related-work paragraph (for the authors to adapt)

- Allen-Zhu & Li (2024) showed, in pretraining from scratch on synthetic biographies, that knowledge is extractable by QA only when the pretraining text is augmented (rewrites, permutations). Ovadia et al. (2024) found that adding document paraphrases improves fine-tuned fact learning. Chang et al. (2024) found that duplicated injections give larger immediate gains but faster forgetting than paraphrased ones.
- We study the query side instead. We hold the number of training questions per sentence fixed and vary how many distinct phrasings target the asked attribute, with a repeated-question control.

## Items still UNVERIFIED

- Mecklenburg et al. 2024 (arXiv 2404.00213): full text not read (abstract only). Close to claim 3.
- Berglund et al. 2023, "Taken out of context" (arXiv 2309.00667): not read; cited by the Reversal Curse as showing that paraphrases help generalization.
- Part 3.3 ICLR 2025 proceedings version: form (full paper vs extended abstract) not checked.
- EntiGraph: ICLR 2025 Oral status and OpenReview id not checked directly.
- Part 3.1: the Llama-architecture results (Fig. 12) and the bioR heat map were not opened.
