# A1. Memory models and knowledge injection into small models: full-text check

Checked on 2026-12-02 (KST). Every quote below was read in the full text file named under "What I read". Text marked **UNVERIFIED** was not found in what I read. Text marked **(our inference)** is my reading, not a statement in the paper.

Our four claims, for reference:
- C1: linear merging of a model trained on changed facts does not insert the new values (2.4-5.3% vs 97.4% with continued training + replay).
- C2: an uncorrected memory says the old value even when it reads the new document (58.0% vs 93.4% for the untrained model).
- C3: the memory helps only when question generation targets the attribute that will be asked (answer-aware); answer-unaware generation, more questions, a 2B memory, or past questions about other documents do not close the gap.
- C4: at fixed training size, test accuracy rises 9.0/44.3/63.3/74.6/78.2% for 0/1/2/4/6 distinct paraphrases aimed at the tested attribute; one question repeated 6 times gives 59.5%.

## Summary table

| Paper | Venue (verified) | Does training data use knowledge of the test questions? | Most relevant to | Conflicts with our framing? |
|---|---|---|---|---|
| MeMo | arXiv 2605.15156 v2 (May 2026); also an ICML 2026 workshop poster | Yes for BrowseComp-Plus and MuSiQue: the cross-document step (Step 5) groups documents per test question (that question's evidence documents plus an equal number of distractors). No for NarrativeQA (groups = chunks of one book). | C1 (merging), C3 | MeMo says its reflections "require no knowledge of future queries"; its own Table 8 / App. D contradict this for 2 of 3 datasets. This supports our framing. |
| WikiDYK | ACL 2026 (Long), pp. 16964-16980 | No. Training uses the raw fact or answer-unaware QA ("as comprehensively as possible"); test questions are written separately with other prompts and models. | C3 (answer-unaware QA is weak for causal LMs) | The paper explains the weak results by architecture (causal vs bidirectional), not by question targeting. That is a competing explanation a reviewer may raise. |
| Cartridges | ICLR 2026 (arXiv 2506.06266) | No. Seed prompts are generic and "do not mention anything related to the specifics of the corpora". | C3 (contrast), C1 (composition is a different operation) | It reaches ICL-level quality without knowing the test questions. But the setting differs (context distillation into the same model that answers). |
| SEAL | NeurIPS 2025 (arXiv 2506.10943) | Not at test time. The self-edit is generated from the passage alone. RL training rewards self-edits by accuracy on SQuAD *training* questions, so the generator learns what SQuAD tends to ask. | C3 | Answer-unaware augmentation (rewrite, implications) gives large gains over passage-only training (33.5 -> 46-56%). So "answer-unaware generation gives nothing" would be too strong. |
| Parametric RAG | SIGIR 2025, pp. 1240-1250 | No. Each document gets 1 rewrite + 3 QA pairs generated from the passage. But which document adapters are loaded is chosen by BM25 retrieval *with the test question*. | C1 (sums LoRAs), C3 | It merges per-document LoRAs by plain summation and reports gains. Those documents are complementary, not conflicting, so this does not contradict C1, but the distinction must be stated. |

---

## 1. MeMo: Memory as a Model

**Bibliographic data (verified, arXiv abs page + HTML v2):**
- Title: "MeMo: Memory as a Model"
- Authors: Ryan Wei Heng Quek, Sanghyuk Lee, Alfred Wei Lun Leong, Arun Verma, Alok Prakash, Nancy F. Chen, Bryan Kian Hsiang Low, Daniela Rus, Armando Solar-Lezama
- arXiv:2605.15156 [cs.CL]. v1 submitted 14 May 2026, v2 20 May 2026.
- Venue: arXiv preprint. icml.cc/virtual/2026/74613 lists it as a poster in the ICML 2026 workshop "Continual Adaptation at Scale: Towards Sustainable AI". I did not read the workshop version. No main-conference version found.

**What I read:** the whole arXiv v2 HTML: Abstract, §1-6, Algorithm 1, Tables 1-20, Appendices A-O. Figures 1-5 only through their captions (the plots are images).

**What it does.** A small Memory model (Qwen2.5-14B-Instruct in the main table, 1.5B in ablations) is trained with SFT on a large synthetic "reflection QA" set made from the corpus by a Generator (Qwen2.5-32B-Instruct). A frozen Executive model (Qwen2.5-32B-Instruct or Gemini-3-Flash) queries it through a three-stage multi-turn protocol (grounding, entity identification, answer seeking). Evaluated on BrowseComp-Plus (300 questions, 3,541 docs), NarrativeQA (293 questions, 10 books), MuSiQue (1,000 questions, 5,296 docs).

### 1.1 Setting
- §3 "Problem setting": frozen LLM with black-box access; target corpus D "containing knowledge that M_θ cannot reliably recall".
- §4.2: the Memory model is "optimized by minimizing the next-token prediction loss over answer tokens only", "never on source documents".

### 1.2 Five-step training-QA generation (§4.1, Algorithm 1)
Quote: "(1) fact extraction from raw documents, (2) consolidation of redundant or overlapping information, (3) verification and rewriting to ensure correctness and clarity, (4) entity surfacing to explicitly represent key entities, and (5) cross-document synthesis to integrate evidence across the corpus."
- Step 1: per chunk, "direct extraction" and "indirect extraction".
- Step 2: merges QA pairs that share an entity, time period or relation into multi-fact pairs.
- Step 3: checks that each pair is "self-contained", rewrites it or discards it.
- Step 4: "entity-surfacing QA pairs in which the question encodes the entity's attributes ... and the answer reveals its identity", to counter the reversal curse.
- Step 5: "operates over pre-defined document groups G = {G_1,...,G_R}"; produces "Converging clues" and "Parallel properties" pairs.
- Sizes (Table 11): 1,639,995 QA pairs (BrowseComp-Plus), 1,276,676 (NarrativeQA), 664,762 (MuSiQue).

### 1.3 Are Step-5 groups built from the test questions? Yes for BrowseComp-Plus and MuSiQue
- §4.1 describes the groups neutrally: "Such groups arise naturally, for example, when a large document is segmented into chunks (forming a single group) or from human-provided labels."
- Table 8 caption (App. D) shows how they were actually built: "group size denotes the number of chunks associated with a single question or document. **For BrowseComp-Plus and MuSiQue, each question is associated with a subset of chunks drawn from the corpus, and group size represents the number of chunks per question.** For NarrativeQA, each subset of chunks is derived from the original document used for multiple questions." The number of groups equals the number of test questions: n_group = 300 (BrowseComp-Plus) and 1,000 (MuSiQue).
- App. D, "Subset selection of negative documents": "Incorporating all available negative documents, which average 78 per question (up to 197) for BrowseComp-Plus and 17 per question (up to 18) for MuSiQue, would cause the group size to increase substantially ... Hence, we opted to only include up to N_evidence number of negative documents for each question in the corpus."
- §5 "Datasets": "pair each question's evidence documents with an equal number of negative documents". MuSiQue group sizes (min 4, median 4, max 8) fit 2-4 evidence documents plus the same number of distractors.
- **Precise wording for our paper:** for BrowseComp-Plus and MuSiQue, each Step-5 group is the set of documents attached to one test question: its gold evidence documents plus an equal number of distractors. The Generator never sees the test question or answer, but the grouping tells it which documents a test question will combine. For NarrativeQA the groups are the chunks of one book, with no test-question information.
- **Conflict inside MeMo:** §1 says "Our method is guided by a single design principle: reflections, corpus-derived structures that require no knowledge of future queries". This does not match the per-question grouping above.

### 1.4 Table 9: leave-one-out ablation (App. E.1)
Setting: Memory = Qwen2.5-1.5B-Instruct, Executive = Qwen2.5-32B-Instruct, mean ± std over 3 runs.

| Ablation | NarrativeQA data ratio | NarrativeQA acc | MuSiQue data ratio | MuSiQue acc |
|---|---|---|---|---|
| Baseline (all steps) | 1.000x | 24.00 ± 0.20 | 1.000x | **42.90 ± 1.39** |
| Step 1a removed | 0.434x | 20.48 | 0.381x | 30.00 |
| Step 1b removed | 0.598x | 22.98 | 0.651x | 37.33 |
| Step 2 removed | 0.739x | 24.69 | 0.621x | 37.10 |
| Step 3 removed | 2.078x | 28.90 | 1.128x | 41.70 |
| Step 4 removed | 0.378x | 23.21 | 0.501x | 39.10 |
| Step 5 removed | 0.002x | 6.37 ± 0.39 | 0.195x | **24.17 ± 0.25** |

- Our number is verified: MuSiQue 42.90 -> 24.17 without Step 5 (1.5B memory).
- **Caveat to state:** removing Step 5 also removes most of the training data (MuSiQue keeps 0.195x, NarrativeQA 0.002x). The paper says so: "accompanied by a near-total loss of training data". The ablation therefore mixes "no cross-document pairs" with "much less data".
- Small text/table mismatch: the text says Step 3 removal gives "1.100x" and "41.78%" on MuSiQue; the table says 1.128x and 41.70.

### 1.5 Table 2: main results (Memory = Qwen2.5-14B-Instruct, "results are reported at the best training epoch")

| Method | BrowseComp-Plus (Qwen2.5-32B-I / Gemini-3-F) | NarrativeQA | MuSiQue |
|---|---|---|---|
| Perfect Retrieval | 79.67 / 88.33 | 51.42 / 60.41 | 62.83 / 73.00 |
| BM25 | 1.11 / 27.00 | 10.24 / 14.33 | 20.00 / 23.20 |
| NV-Embed-V2 | 50.67 / 57.00 | 20.59 / 26.62 | 37.47 / 46.60 |
| HippoRAG2 | **56.11** / 66.33 | 21.39 / 23.21 | 42.17 / 57.00 |
| Cartridges | 0.00 / - | 3.75 / - | 8.57 / - |
| MeMo | 54.22 / **66.67** | **26.85** / **53.58** | **48.30** / **60.20** |

- All our numbers are verified: MeMo 14B 48.30 (MuSiQue), 26.85 (NarrativeQA), 54.22 (BrowseComp-Plus); HippoRAG2 42.17 / 21.39 / 56.11 (Qwen2.5-32B-Instruct Executive).
- Inconsistencies in the paper: (a) the §5.1 text says MeMo reaches "58.70%" on MuSiQue with Gemini-3-Flash, but Table 2 says 60.20; (b) Table 20 lists the 14B Full-SFT MuSiQue result as 50.07, which is the no-distractor (0×N) number from Table 3, not the 48.30 of Table 2.
- "Best training epoch" is not said to be chosen on a separate validation set. For merging it is explicitly the test set (see 1.7).

### 1.6 Tables 4-5: memory size and family (Qwen2.5-32B-I / Gemini-3-F)
- Table 4, Qwen2.5-1.5B-Instruct: **44.11** ± 2.22 / 61.00 (BrowseComp-Plus), **24.00** ± 0.20 / 47.44 (NarrativeQA), **42.90** ± 1.39 / 59.70 (MuSiQue). Verified.
- 14B: 54.22 / 66.67, 26.85 / 53.58, 48.30 / 60.20. The paper: "larger Memory models yield improved performance across all benchmarks and Executive models."
- Table 5 (about 1-2B, Qwen2.5-32B-I Executive): Gemma3-1B-IT 41.67 / 22.30 / 41.17; LFM2.5-1.2B 37.33 / 21.96 / 45.23.

### 1.7 Table 6 / Table 12: merging on NarrativeQA (§5.5, App. H.1)
- Setup: "partition NarrativeQA into two pairwise-disjoint subsets (K=2, with ~640k QA pairs each), SFT a separate Qwen2.5-14B-Instruct Memory model on each, and sweep six merging methods at three densities (yielding 14 configurations total)."
- App. H: "**We assume the corpora to be merged are pairwise disjoint.**"
- Checkpoint choice: "We evaluate every saved checkpoint of each run on the held-out NarrativeQA evaluation set and select the best-performing checkpoint per subset" (selection on the test questions).
- Table 6: Full retrain 26.85 ± 0.39 (Qwen2.5-32B-I), 53.58 (Gemini-3-F). Merge-TIES (ρ=0.3) **15.81** ± 0.39 (−11.04), 34.47 (−19.11).
- **The best merge is TIES ρ=0.3: confirmed.** "Merge-TIES (ρ=0.3) is the best of 14 configurations swept".
- Table 12 (Qwen2.5-32B-I Executive): Linear 11.60 ± 1.02; Task arithmetic 12.74; SLERP t=0.3/0.5/0.7: 11.60 / 7.85 / 11.60; TIES ρ=0.3/0.5/0.7: **15.81** / 12.17 / 12.06; DARE-Linear 15.47 / 9.78 / 13.65; DARE-TIES 11.72 / 12.97 / 11.04.
- The "full retrain" baseline is training on the union of the two corpora. It is not "continue training with replay".
- Compute claim: merging X+Y ≈ 48 vs full retrain X+(X+Y) ≈ 72 "8×H100 GPU-hours", a 33% saving at K=2, and "5.5× saving at K=10 (240 vs. 1,320 GPU-hours)".

### 1.8 Statements about updating, correcting, or "dynamic corpora"
- §4.3: "A practical desideratum of any knowledge integration system is the ability to incorporate new corpora incrementally without retraining ... We explore model merging ... to close this gap."
- §6 Conclusion: "It also provides a scalable pathway for knowledge integration, supporting efficient updates" and "**Future work includes more efficient memory construction, extensions to dynamic corpora**, and tighter coordination between the Executive model and Memory model."
- §1/Abstract motivate MeMo by knowledge that becomes "outdated as the world evolves".
- **No experiment changes or corrects an existing fact.** All merging is between disjoint corpora (explicit assumption). "Correct/correction" appears only for the Executive's "entity pivot correction" helper (App. J, Table 15). Nothing about a memory holding a stale value.
- App. B Limitations: "MeMo incurs an upfront training cost for each new corpus" and capacity limits. Nothing about stale facts.

### 1.9 Compute cost (App. G, plus H.1)
- App. G: "All experiments were conducted using NVIDIA H200 GPUs." Data generation: "approximately 240, 200, and 150 GPU-hours" (BrowseComp-Plus, NarrativeQA, MuSiQue). Training the 14B memory: "approximately 180, 150, 90 GPU-hours" per single run.
- App. C: Step 5 cost "scaling quadratically at O(k·C²·Q²)".
- Mismatch: H.1/Table 6 report a single 14B SFT run on ~640k pairs as "≈24 GPU-hours on 8×H100", so the full-NarrativeQA (1.28M pairs) union is ≈48. App. G says 150 GPU-hours on H200 for NarrativeQA. The units ("8×H100 GPU-hours" vs "GPU-hours") and the hardware disagree. Quote either one with its unit; do not combine them.

### 1.10 Other relevant points
- App. E.2: "Paraphrasing was excluded as the scale of generated pairs already provides sufficient coverage (≈600k–1.6M across the three datasets, see Table 11), and the potential gains were outweighed by the additional computational overhead." MeMo did not measure paraphrasing. Our C4 measures it directly.
- App. K: accuracy peaks around epoch 2. gzip compression ratios of 5.45-7.03× show "substantial lexical overlap" in the QA set.
- App. I, Table 13 (No Context vs Perfect Retrieval, Qwen2.5-32B-I): BrowseComp-Plus 0.00 vs 79.67; NarrativeQA 5.35 vs 51.42; MuSiQue 17.03 vs 62.83.

### 1.11 Relation to our claims
- **C1: consistent, and extends MeMo.** MeMo only merges disjoint corpora and still loses a lot: linear 11.60 and best (TIES) 15.81 vs 26.85 joint. It never tests merging a model trained on *changed* facts. Our sentence "merging in a model trained on the changed facts, as MeMo adds documents" matches what MeMo does. **Risk:** MeMo's best method is TIES ρ=0.3, not linear. If C1 tests only linear merging, a reviewer may ask about TIES.
- **C2: neutral.** The MeMo memory never reads documents at inference.
- **C3: supports.** For two of three datasets, MeMo's strongest data step is organized by test questions (1.3), and removing it drops MuSiQue 42.90 -> 24.17. This runs against MeMo's "no knowledge of future queries" principle. State it precisely: the grouping uses the test question's evidence-document set; the questions and answers themselves are not given to the Generator; NarrativeQA grouping is per book. Also note the data-volume confound (1.4). On size, MeMo finds 1.5B -> 14B helps (44.11 -> 54.22 BrowseComp-Plus, 42.90 -> 48.30 MuSiQue). That is not a contradiction: our 2B result is about closing the answer-aware gap, not about size helping at all.
- **C4: neutral, with a useful contrast.** MeMo dropped paraphrasing without measuring it (App. E.2).

---

## 2. WikiDYK

**Bibliographic data (verified, ACL Anthology bib + PDF, arXiv abs):**
- Title: "Bidirectional LMs are Better Knowledge Memorizers? A Benchmark for Real-world Knowledge Injection"
- Authors: Yuwei Zhang, Wenhao Yu, Shangbin Feng, Yifan Zhu, Letian Peng, Jayanth Srinivasa, Gaowen Liu, Jingbo Shang
- Proceedings of the 64th Annual Meeting of the ACL (Volume 1: Long Papers), pp. 16964-16980, July 2026, San Diego. DOI 10.18653/v1/2026.acl-long.771. arXiv:2505.12306 (v1, 18 May 2025).

**What I read:** the full ACL 2026 Anthology PDF (17 pages): Abstract, §1-6, Limitations, Appendices A (hyperparameters), B (all prompts), C (more results, Tables 7-11), D (proof). Figures 1, 3, 4 only as extracted axis text; I could not read plotted values.

**What it does.** A benchmark of 12,290 Wikipedia "Did You Know" facts (Jan 2022 - Apr 2025) with 77,180 questions in five types (Reliability, Generality, Paraphrase, Portability, Locality). It injects facts by continued training (next-token, synthetic QA, or span prediction) and finds that bidirectional LMs (Flan-T5) memorize better than causal LMs. It then proposes an ensemble of bidirectional LMs as an external knowledge store for an LLM.

### 2.1 Injection data vs test questions
- Training data is the fact text itself:
  - NTP: "We upsample by replicating each t for s times during training."
  - Synthetic QA (§4.2): "we prompt gpt-4.1-mini to convert the factual knowledge into all possible forms of questions". Prompt (App. B.6): "Given a context, please generate related questions as comprehensively as possible with corresponding answers. ... Context: {fact}". This is answer-unaware: it does not know which entity will be asked.
  - Span prediction (T5 objective) with "Exhaustive Masking Strategy": "we first generate all possible candidates of masked inputs given the minimum and maximum span lengths" (span length 1-5, App. A). **(our inference)** Every short span of the fact, including the answer entity, becomes a target at some point.
  - "We set s = 1,000 for all experiments" (Table 4 caption): each fact is seen about 1,000 times.
- Test questions are made separately, with other models and prompts (§3.2, App. B):
  - Reliability: GPT-4o, "The answer should be the bold_entity" and "The bold entity should not be mentioned in the question".
  - Paraphrase: GPT-4.1 paraphrases the reliability question ("We pick the first paraphrased question").
  - Generality: GPT-4.1, another aspect of the same fact.
  - Portability: o3-mini, the question with an entity replaced by its description (multi-hop).
  - Locality: GPT-4.1, a question about another entity, testing forgetting.
- Evaluation template: "{question}\nAnswer:", substring match and token F1.
- **No training data uses the test questions.** The paper does not report how often the answer-unaware training QA happens to match a test question (**UNVERIFIED / not measured**).

### 2.2 Headline results (Table 4, full 12,290 facts, s=1,000, Match)

| Model | Obj. | Reliability | Generality | Paraphrase | Portability | Locality |
|---|---|---|---|---|---|---|
| Llama-3.2-1B | QA | 16.92 | 29.80 | 13.83 | 1.55 | 4.81 |
| Qwen-2.5-1.5B | QA | 19.08 | 36.16 | 15.83 | 4.62 | 12.16 |
| Gemma-3-1B | QA | 8.17 | 15.28 | 4.06 | 1.04 | 27.19 |
| Llama-3.1-8B | QA | 6.90 | 15.70 | 3.72 | 1.02 | 39.44 |
| Llama-3.1-8B | SP | 16.09 | 16.67 | 12.23 | 3.20 | 42.04 |
| Flan-T5-220M | SP | 10.06 | 7.05 | 6.10 | 0.16 | 4.55 |
| Flan-T5-220M (ens) | SP | 39.16 | 20.96 | 25.72 | 2.26 | 44.59 |
| Flan-T5-770M | SP | 46.09 | 25.58 | 33.25 | 3.86 | 15.47 |
| Flan-T5-770M (ens) | SP | 52.82 | 31.84 | 40.02 | 6.56 | 49.58 |

- NTP is "mostly lower than 1%" on the first four types (§5.2).
- Abstract: CLMs show "a 23% lower accuracy in terms of reliability". The text does not say which numbers give 23%. **(our inference)** Table 8 (first 1,000 facts) has Flan-T5-770M 73.00 vs the best CLM, Gemma-3-1B-pt SP, 50.00: a 23-point gap.
- Static models (Table 3) are near zero on reliability (e.g., Qwen-2.5-1.5B 0.24). RAG (top-3 articles) gives e.g. Qwen-2.5-1.5B 21.92.
- Fewer facts (Table 7, first 100 facts): Flan-T5-770M 78.00, Gemma-3-1B SP 75.00, Gemma-3-1B QA 36.00 reliability.
- Fig. 4 (§5.4): more upsampling raises the first four types ("paraphrase further increases by up to 15%") and "saturates after 6000 upsampling".

### 2.3 Their framework: small LMs as an external knowledge store
- §4.5: facts are split by "(1) semantic clustering, where a Gaussian Mixture Model (GMM) groups facts ... and (2) temporal clustering". "Each cluster is then internalized by a dedicated BiLM". A DeBERTa-v3-large "scope classifier" routes each query: "queries are either routed to the most relevant BiLM or deferred to the base LLM if deemed out-of-scope by a confidence threshold". Out-of-scope negatives are 2004-2009 facts. The base LLM is Llama-3.1-8B.
- So the bidirectional LM answers in-scope questions *directly*. The LLM does not query the small model and reason over its answer as in MeMo; it only takes the questions routed away from the small models.
- Numbers (§5.2): "ensemble models further improve the performance by 29.1% match accuracy on reliability for Flan-T5-220M and 6.73% for the large version". These are percentage points: 10.06 -> 39.16 and 46.09 -> 52.82 (10 clusters, semantic).
- Ablation (Tables 6 and 11): semantic beats temporal clustering; a perfect router ("-perfect") gives e.g. 770M semantic-10 56.57 vs 52.82 learned.

### 2.4 Relation to our claims
- **C1, C2: neutral.** No conflicting or changed facts. The intro says the framework "enables efficient updates via localized retraining", but no experiment tests it.
- **C3: partly supports, with a competing explanation.** Answer-unaware synthetic QA leaves 1-2B causal LMs at 8-19% reliability even after 1,000 repetitions, which fits "answer-unaware generation does not close the gap". But the paper explains the gap by **architecture**: "Effectiveness of BiLMs may come from architecture rather than training objective", based on span prediction on CLMs vs Flan-T5 with matched objective and upsampling. It never compares answer-aware vs answer-unaware training. A reviewer could ask whether our C3 gap is a causal-LM memorization weakness. Our answer-aware vs answer-unaware comparison is within one causal LM, so it controls for architecture. Say so.
- **C4: neutral to mildly consistent.** Paraphrase match stays below reliability for every model (e.g., 770M: 33.25 vs 46.09), so paraphrased test wording costs accuracy even with exhaustive training. More repetition helps their bidirectional LMs up to about 6,000 repetitions (Fig. 4). That does not contradict our "6 repeats < 6 paraphrases" result, which compares at a fixed training size.

---

## 3. Cartridges

**Bibliographic data (verified):**
- Title: "Cartridges: Lightweight and general-purpose long context representations via self-study"
- arXiv:2506.06266 (v1 6 Jun 2025, v3 13 Jun 2025). Authors in arXiv v3: Sabri Eyuboglu, Ryan Ehrlich, Simran Arora, Neel Guha, Dylan Zinsley, Emily Liu, Will Tennien, Atri Rudra, James Zou, Azalia Mirhoseini, Christopher Ré.
- **Published at ICLR 2026** (proceedings.iclr.cc, pp. 42642-42687). The ICLR author list **omits Will Tennien**: Eyuboglu, Ehrlich, Arora, Guha, Zinsley, Liu, Rudra, Zou (James Y), Mirhoseini, Ré. Also presented at the ICML 2025 ES-FoMo III workshop (per the search snippet; not read). The bib key `eyuboglu2025cartridges` is kept as requested, but the venue year is 2026.

**What I read:** arXiv v3 HTML §1-6, Appendix C (seed prompts, chunking) and D (datasets: GenConvo, LongHealth, part of MTOB). In the ICLR 2026 camera-ready PDF: §4.1 seed prompts, §5.3, §5.4, §6 (limitations), App. A.5 (RULER). Not read: App. A.1-A.4 in full, B (related work), E (theory). Figures only through their captions.

**What it does.** For one long corpus (100k-484k tokens), it trains a small KV cache (prefix-tuning style, initialized from the first p tokens) offline while the LLM stays frozen. Training data comes from "self-study": the same model, with a chunk in context, writes a question and answers it. Training minimizes KL to the model with the chunk in context (context distillation). It matches ICL quality "while using 38.6× less memory and enabling 26.4× higher throughput".

### 3.1 Self-study data
- Algorithm 1: chunk the corpus (512-4,096 tokens), sample a seed prompt, then A asks and B answers with the chunk in context. "we set k=1, generating a synthetic conversation with one user message and one assistant message."
- Seed prompts (§4.1): "five different seed prompt types: structuring, summarization, question, use cases, and creative." "**Critically, in all our experiments the seed prompts are generic: they do not mention anything related to the specifics of the corpora we evaluated (e.g. no mention of translation for MTOB or medical terms for LongHealth).**" The same wording appears in the ICLR version. App. A.5 (ICLR): "we did not change the generic seed prompts".
- The "question" seed prompts (App. C.1) are generic, e.g., "Generate a question for an LLM that will test its knowledge of the information in the corpus above."
- **Seed prompts do not know the test questions.** Test sets: LongHealth (existing, 400 multiple-choice), MTOB, QASPER, and GenConvo, which the authors generated with Claude 3.7 Sonnet from the AMD 10-K using separate templates (factual, knowledge, disjoint, synthesize, structure, creative, counting, reasoning).
- Ablations: diverse seed prompts vs one: +7.9 chrF on MTOB (24.1 -> 32.0), +4.8 accuracy on LongHealth (43.6 -> 48.4). Context distillation vs next-token: +8.6 chrF on MTOB (24.9 -> 33.5).

### 3.2 Composition
- §5.4: "We train Cartridges across sizes {512, 1024, 2048, 4096} and long 10-K documents from AMD, Pepsi, AMEX, and Boeing. For each pair of Cartridges pairwise (6 pairs per cache size), we evaluate using a dataset of multi-document questions". "Composition" means concatenating the two caches along the sequence dimension, not merging weights.
- Result: composition "not only leads to coherent LLM generations off-the-shelf without any re-training ... but also substantially outperforms the use of a single Cartridge (i.e. for only AMD) or ICL (which struggles due to context length limits)". The measure is log-perplexity on gold answers with Llama-3B (Fig. 7 / ICLR Fig. 5). **The text gives no numbers; I could not read values from the figure.**
- ICLR §6: "we stop short of the stronger claim that CARTRIDGES are as effective when composed as they are when used in isolation. Future work should explore how to more effectively compose CARTRIDGES."

### 3.3 Relation to our claims
- **C1: neutral.** Composition concatenates caches for different documents. It is not weight merging and involves no conflicting facts.
- **C2: neutral.**
- **C3: contrast to discuss.** Cartridges reach ICL-level quality from generic, answer-unaware synthetic questions. Differences that may explain it: (i) the trained cache is used by the same model that generated and answered the training questions; (ii) the target is the full next-token distribution of the model *reading the chunk* (distillation), not a short Q->A pair; (iii) one fixed corpus per cache, with many training steps scaled by compute ("the longer an Cartridge is trained, the greater task performance"). In MeMo's Table 2, Cartridges with a Qwen2.5-32B-Instruct Executive score 0.00 / 3.75 / 8.57 (MeMo's reimplementation, not Cartridges' own result).
- **C4: neutral.**

---

## 4. SEAL: Self-Adapting Language Models

**Bibliographic data (verified):**
- Title: "Self-Adapting Language Models"
- arXiv:2506.10943 [cs.LG], v1 12 Jun 2025, v2 18 Sep 2025. arXiv authors: Adam Zweiger, Jyothish Pari, Han Guo, Ekin Akyürek, Yoon Kim, Pulkit Agrawal.
- **NeurIPS 2025** (Advances in Neural Information Processing Systems 38, Main Conference Track), pp. 74084-74115, DOI 10.52202/085713-2483. The NeurIPS author list is **Adam Zweiger, Jyo Pari, Han Guo, Yoon Kim, Pulkit Agrawal**: no Ekin Akyürek, and "Jyo" instead of "Jyothish".

**What I read:** arXiv v2 HTML §1-6 and Appendix B (B.1-B.11) in full. Appendix A (ARC few-shot) only the compute paragraph. In the NeurIPS camera-ready PDF I checked by text search that Table 2 numbers, B.1 and B.4 match v2; they do.

**What it does.** The model writes its own fine-tuning data (a "self-edit") from a new input, is updated with LoRA/SFT on it, and is rewarded by the updated model's downstream accuracy. Training uses ReST-EM (keep the best self-edits, SFT on them). Two uses: knowledge incorporation (SQuAD, no passage in context) and ARC few-shot.

### 4.1 Knowledge-incorporation setup
- Model: Qwen2.5-7B base. Data: SQuAD v1.1 "for the task of answering questions without the passage in-context".
- **The self-edit contains implications.** §3.2: "converts a given context C into a set of implications ... by prompting the model to 'List several implications derived from the content.' The output may include inferences, logical consequences, or restatements of the original passage." The exact prompt (B.3): "Let's read the following passage and produce a list of implications derived directly or indirectly from the content. Passage: {passage} Implications:". The model is "trained on the passage along with self-generated implications". Single passage: LoRA, the output split by newlines into training documents.
- **Are test questions seen?** No at evaluation: the self-edit is generated from the passage only. B.1: "We use the training set for RL training and a 200-article subset of the evaluation set for evaluation ... there is no overlap between these sets". B.4: "200-passage subset of the SQuAD evaluation set, consisting of a combined 974 evaluation questions (roughly 5 corresponding to each passage)".
- **But** RL rewards each self-edit by accuracy on that training passage's questions. B.2: "We evaluate each self-edit over 3 random seeds, training on the sequences and then evaluating the updated model on the corresponding questions." So the generator learns from SQuAD-style questions what is worth writing down. Limitations: "each passage comes bundled with reference QA. This coupling ... prevents RL training of SEAL from scaling to unlabeled corpora."
- "All results use tuned hyperparameters" (search spaces in Tables 3-4). **UNVERIFIED** which data was used for tuning; the paper does not say.

### 4.2 Numbers (Table 2, mean no-context SQuAD accuracy, graded by gpt-4.1)

| Method | Single passage (n=1; LoRA) | CPT (n=200; full FT) | CPT (n=2067; full FT) |
|---|---|---|---|
| Base model | 32.7 | 32.7 | 29.0 |
| Train on Passage | 33.5 | 36.0 | 31.2 |
| Passage + Synthetic (base model, no RL) | 39.7 | 50.6 | 43.4 |
| Passage + GPT-4.1 Synthetic | 46.3 | **59.4** | **49.2** |
| SEAL | **47.0** | 58.2 | 46.4 |

- **47.0% single passage: verified.** Text: "SEAL further improves accuracy to 47.0%, notably outperforming using synthetic data from GPT-4.1".
- **Continued pretraining with 200 passages: verified, 58.2%** ("In the n=200 setting, SEAL achieves an accuracy of 58.2%, exceeding its single-passage performance"). GPT-4.1 data is higher in CPT: 59.4 and 49.2.
- Base is 32.7 in Table 2 but 32.0 in Tables 7 and 9 (small inconsistency).
- B.11, Table 10 (single passage; original -> after 2 RL rounds; GPT-4.1 data): implications 39.7 -> 47.0 (46.3); implications-long 49.3 -> 54.4 (54.1); rewrite 49.4 -> 55.6 (54.4); self-QA 37.3 -> 48.7 (39.2); no-prompt 13.8 -> 18.9 (28.6).
- B.7: Qwen2.5-3B 25.1 -> 37.0 with SEAL. B.8: Generative Adapter scores 66.8 single-passage (vs SEAL 47.0) but 28.0 in CPT n=200. B.9: Entigraph (pairs+triples) 56.0 (n=200) and 48.6 (n=2067).
- §5: sequential self-edits show catastrophic forgetting (Fig. 6): "performance on earlier tasks gradually declines as the number of edits increases".

### 4.3 Relation to our claims
- **C1, C2: neutral.** No changed or conflicting facts. Sequential updates forget, which fits the general picture that sequential weight updates are fragile.
- **C3: mixed.** Supports: generation trained against question-answering reward beats untrained generation by 6-11 points in every prompt format, so aiming the data at what gets asked matters. **Contrast:** answer-unaware augmentation alone already gives large gains over passage-only training (33.5 -> 46.3 with GPT-4.1 implications, 49.4 with rewrites). If our paper says answer-unaware generation "does not help", that is too strong. Keep the claim at "does not close the gap / does not help the frozen LLM in our real-change setting". Also note the setting difference: SEAL updates the answering model itself; SQuAD questions are mostly single-sentence extractive.
- **C4: neutral.** Rewrites (paraphrases of the passage) help more than implications or self-QA in SEAL (Table 10). This fits the general value of varied wording, but these are not paraphrases aimed at a tested attribute.

---

## 5. Parametric RAG (Su et al.)

**Bibliographic data (verified):**
- Title: "Parametric Retrieval Augmented Generation"
- Authors: Weihang Su, Yichen Tang, Qingyao Ai, Junxi Yan, Changyue Wang, Hongning Wang, Ziyi Ye, Yujia Zhou, Yiqun Liu
- **Venue: SIGIR 2025** (48th International ACM SIGIR Conference, Padua, 13-18 July 2025). DOI 10.1145/3726302.3729957, pp. 1240-1250 (OpenAlex record; location from the SIGIR 2025 site). arXiv:2501.15915 (v1, 27 Jan 2025; header says "Conference: 2025; Under Review").
- The existing `su2025parametricrag` entry in refs.bib matches these data.

**What I read:** arXiv v1 HTML §1-6 in full (Tables 1-4), and the prompt file `all_prompt.md` in the official repo (github.com/oneal2000/PRAG). **Not read:** the ACM camera-ready PDF (dl.acm.org blocked automated download). Any differences in the published version are **UNVERIFIED**.

**What it does.** Offline, each corpus document becomes its own small LoRA (FFN layers only). Online it follows "Retrieve-Update-Generate": BM25 retrieves the top-3 documents for the question, their LoRAs are summed into the model, and the model answers without the documents in context.

### 5.1 How document parameters are made
- §3.2.1 Document augmentation, following Allen-Zhu and Li: "we prompt the LLM to rewrite the content multiple times using different wording, styles, or organizational structures" and then "prompt L again to generate question-answer (QA) pairs based on the original document". §4.3: "each document is rewritten once, and three QA pairs are generated based on the document (using the downstream LLM, if not mentioned explicitly)".
- QA prompt (repo): "generate three different questions based on the content of this passage. Each question should be answerable using the information provided in the passage." This is answer-unaware; it does not use the test questions.
- §3.2.2 Training: sequence x = [rewritten doc ⊕ q ⊕ a]; "The loss is computed not only on the answer but also across the entire concatenated sequence". LoRA r=2, α=32, lr 3e-4, 1 epoch, FFN only, random init.
- §3.3.2 Merge: "ΔW_merge = α · Σ_j A_j B_j^T", a plain sum over the top-k retrieved documents.
- §5.2 Warm-up: LoRA first trained on "600 sampled question-answer (QA) pairs ... selected from the training sets of our chosen benchmarks and are distinct from the test questions". It helps a lot (e.g., Qwen-1.5B CWQ 0.3280 -> 0.5018; LLaMA-8B HQA 0.3563 -> 0.4499). The main results use random init.
- §5.3 / Fig. 3: removing QA hurts more than removing rewriting; removing both hurts most (figure only; no numbers in text).
- §5.4 / Table 3: the model used for augmentation barely matters.

### 5.2 Numbers (Table 1, F1, top-3 BM25)
- LLaMA-8B, Total columns: 2WQA P-RAG 0.3932 vs Standard RAG 0.3372 (Combine Both 0.4258); HQA 0.3563 vs 0.2277 (0.4559); PopQA 0.2413 vs 0.1613; CWQ 0.4541 vs 0.3545.
- Not uniformly better: LLaMA-1B HQA total 0.1999 vs Standard RAG 0.2671; CWQ 0.3482 vs 0.3726. The paper: "P-RAG outperforms existing RAG frameworks in most of the benchmarks".
- Runtime (Table 4): P-RAG is 1.29-1.36× faster than Standard RAG, plus 0.32 s to merge and load the LoRAs.

### 5.3 Relation to our claims
- **C1: neutral, but needs a sentence.** P-RAG adds per-document LoRAs by linear summation and reports gains. Its documents are complementary Wikipedia passages; it never asks a summed adapter to overwrite a value the model already holds. Our C1 is about changed facts. A reviewer may cite P-RAG as evidence that linear adapter merging "injects knowledge", so the paper should make this difference explicit.
- **C2: neutral.**
- **C3: neutral to mildly consistent.** Augmentation is answer-unaware (3 generic QA pairs), but the adapters actually loaded are chosen by retrieval using the test question, and P-RAG works best combined with in-context RAG. The task-format warm-up (training-set QA) gives large gains. This fits "knowing what will be asked helps", though at the level of the task, not the test item.
- **C4: neutral.**

---

## Points that contradict or complicate our framing (short list)
1. **MeMo states its training data needs "no knowledge of future queries"**, but for BrowseComp-Plus and MuSiQue the Step-5 groups are per test question (Table 8, App. D). This supports us. Phrase it as "groups defined by each test question's evidence documents (plus matched distractors)", not "MeMo trains on the test questions". For NarrativeQA the groups are per book.
2. **The Step-5 ablation is confounded by data volume** (MuSiQue keeps 0.195×). Cite 42.90 -> 24.17 together with that caveat.
3. **MeMo's best merge is TIES (ρ=0.3), 15.81**; linear is 11.60. Its merging is between disjoint corpora (stated assumption) and is compared with retraining on the union, not with continued training plus replay.
4. **MeMo internal number mismatches:** 58.70 vs 60.20 (MuSiQue, Gemini); 48.30 vs 50.07 (14B MuSiQue in Table 20); compute units and hardware differ between App. G (H200, GPU-hours) and Table 6 (8×H100 GPU-hours).
5. **WikiDYK attributes weak injection to causal-LM architecture**, an alternative to our "targeting" explanation. We control for it by comparing within one causal LM.
6. **SEAL (and Cartridges) show answer-unaware augmentation can help a lot** in their settings. Our C3 should say "does not close the gap", not "has no effect".
7. **Bibliography:** Cartridges is ICLR 2026, without Will Tennien in the ICLR author list. SEAL is NeurIPS 2025, without Ekin Akyürek and with "Jyo Pari". MeMo is arXiv-only (plus an ICML 2026 workshop poster).
