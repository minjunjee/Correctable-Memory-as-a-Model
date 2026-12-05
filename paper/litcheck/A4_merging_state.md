# A4. Model merging, knowledge editing, and recurrent state as memory: full-text check

Checked on 2026-12-03 (KST). Every quote below was read in the full text named under "What I read". Text marked **UNVERIFIED** was not found in what I read. Text marked **(our inference)** is my reading, not a statement in the paper.

How I read: I downloaded the arXiv HTML full text (latest version, listed per paper), converted it to plain text with equations kept as LaTeX, and read the sections listed. For WikiBigEdit I also checked the PMLR camera-ready PDF for the passages we would cite. Venues were checked on the proceedings page (PMLR, proceedings.neurips.cc) or on OpenReview records (venue field), not from memory.

Our claims, for reference:
- Claim 1: interpolating (alpha 0.25 / 0.5) a memory fine-tuned on changed facts with the original memory does not insert the new values (2.4-5.3% on edited MQuAKE cases).
- Appendix: RWKV-7 2.9B recurrent state as memory; composing per-document transitions read independently (as in PICASO) loses earlier documents (middle-fact recall 8.5% at 20 notes) and fails retroactive deletion (29% agreement with re-reading).

## Summary table

| Key | Venue (verified) | Source of venue | Relation to our paper |
|---|---|---|---|
| ilharco2023taskarith | ICLR 2023 (poster) | arXiv comment; OpenReview 6t0Kwf8-jrj "ICLR 2023 poster" | Our interpolation is a single task vector scaled by alpha (our inference). Background for claim 1. |
| wortsman2022soups | ICML 2022, PMLR 162:23965-23998 | PMLR | alpha = 0.5 is a two-model uniform soup. Background. |
| yadav2023ties | NeurIPS 2023 (poster), NeurIPS 36:7093-7115 | proceedings.neurips.cc; OpenReview | Says merging still lags multitask training. Mild support. |
| yu2024dare | ICML 2024, PMLR 235:57755-57775 | PMLR; OpenReview "ICML 2024 Poster" | Says DARE fails when deltas are large; "SFT primarily unlocks ... rather than introducing new capabilities". Tangential. |
| wikibigedit | ICML 2025 (poster), PMLR 267:59326-59354 | PMLR; OpenReview "ICML 2025 poster" | **CONTRAST.** Interpolation merging (LoRA-Merge) is their best same-cost method and does raise update accuracy above pre-update. Must be addressed when stating claim 1. |
| rome | NeurIPS 2022, NeurIPS 35:17359-17372 | proceedings.neurips.cc | Editing baseline. |
| memit | ICLR 2023 (notable top 25%) | OpenReview MkbcAHIYgyS | Editing baseline. |
| grace | NeurIPS 2023 (poster), NeurIPS 36:47934-47959 | proceedings.neurips.cc; OpenReview | Side memory as discrete codebook with deferral radius. |
| wise | NeurIPS 2024 (poster), NeurIPS 37:53764-53797 | proceedings.neurips.cc; OpenReview | Side memory + router; **its App. B.2 shows linear merging of edit shards loses edits** (support for claim 1). |
| fang2025alphaedit | ICLR 2025 (Oral) | arXiv journal-ref; OpenReview HvSytvg3Jh "ICLR 2025 Oral" | Editing baseline; reports low MQuAKE multi-hop scores. |
| liu2025picaso | ICLR 2025 (poster) | arXiv comment; OpenReview 88TC1AWV27 "ICLR 2025 Poster" | The composition rule our appendix tests. |
| guo2026loglinear | ICLR 2026 (poster) | OpenReview mOJgZWkXKW "ICLR 2026 Poster"; iclr.cc/virtual/2026/poster/10007581; ML Anthology | Multi-scale states (Fenwick tree) instead of one state. |
| das2024larimar | ICML 2024, PMLR 235:10109-10126 | PMLR; OpenReview "ICML 2024 Poster" | Memory with exact write and exact forget; contrast for our deletion result. |
| peng2025rwkv7 | COLM 2025 | OpenReview ayB1PACN5j, venue "COLM 2025" (venueid colmweb.org/COLM/2025/Conference) | The model used in the appendix; state update form. |
| berges2024memorylayers | ICML 2025, PMLR 267:3831-3842 (arXiv Dec 2024) | PMLR | Background on parametric key-value memory. Note: the paper is ICML **2025**, not 2024; the requested key keeps "2024". |

---

## 1. Model merging

### 1.1 Task arithmetic (Ilharco et al., ICLR 2023)

**Bibliographic data:** "Editing Models with Task Arithmetic". arXiv:2212.04089 (v3, 31 Mar 2023; arXiv comment: "In Proceedings of the 11th International Conference on Learning Representations (ICLR 2023)"). OpenReview forum 6t0Kwf8-jrj, venue "ICLR 2023 poster".
- Author list differs between records: arXiv v3 lists 7 authors (Ilharco, Ribeiro, Wortsman, **Gururangan**, Schmidt, Hajishirzi, Farhadi). The OpenReview record and ML Anthology list 6 (no Gururangan). I could not open the OpenReview camera-ready PDF (bot challenge). The .bib uses the arXiv v3 list; check before submission.

**What I read (arXiv HTML v3):** Abstract; §2 Task Vectors (definition and the editing paragraph); §4.1-4.2; §6 Discussion including "Limitations"; Appendix A footnote on lambda = 0.5.

**What it does:** A task vector is the fine-tuned weights minus the pre-trained weights; adding, negating, or combining task vectors (with a scaling coefficient chosen on validation data) steers the model.

**Quotes:**
- §2: "The task vector $\tau_t$ ... is given by the element-wise difference between $\theta_{ft}^t$ and $\theta_{pre}$" and "Task vectors can be applied to any model parameters $\theta$ from the same architecture, via element-wise addition, with an optional scaling term $\lambda$, such that the resulting model has weights $\theta_{new}=\theta+\lambda\tau$. ... Note that adding a single task vector to a pre-trained model with $\lambda=1$ results in the model fine-tuned on that task."
- App. A, footnote 5: adding two task vectors with $\lambda=0.5$ "is equivalent to a uniform average of the weights of the fine-tuned models."
- §4.1: adding all 8 image-classification task vectors "reaches an average performance of 91.2%" normalized accuracy.
- §6 Limitations: "Task vectors are restricted to models with the same architecture ... we perform arithmetic operations only on models fine-tuned from the same pre-trained initialization".
- Its experiments are image classification, toxicity reduction in GPT-2, and GLUE tasks. I found no fact-level knowledge-update experiment in what I read.

**Relation to claim 1 (our inference):** With $\tau=\theta_{ft}-\theta_{mem}$, our interpolation $(1-\alpha)\theta_{mem}+\alpha\theta_{ft}=\theta_{mem}+\alpha\tau$ is task arithmetic with one task vector and $\lambda=\alpha$. So claim 1 can be stated as "a scaled task vector of the fact-update fine-tune (lambda 0.25/0.5) does not carry the new values". Task arithmetic itself makes no claim about fact updates.

### 1.2 Model soups (Wortsman et al., ICML 2022)

**Bibliographic data:** "Model soups: averaging weights of multiple fine-tuned models improves accuracy without increasing inference time". PMLR 162:23965-23998 (ICML 2022). arXiv:2203.05482 v3.

**What I read (arXiv HTML v3):** Abstract; §1 recipe paragraph; §2 method (Table 2, uniform and greedy soup definitions); §5 Scope and limitations.

**What it does:** Averages the weights of several models fine-tuned from the same pre-trained model with different hyperparameters (uniform soup), or adds models greedily only if held-out accuracy improves (greedy soup).

**Quotes:**
- Abstract: "averaging the weights of multiple models fine-tuned with different hyperparameter configurations often improves accuracy and robustness ... The resulting ViT-G model, which attains 90.94% top-1 accuracy on ImageNet, achieved a new state of the art."
- §1: "Greedy soups avoid adding in models which may lie in a different basin of the error landscape, which could happen if, for example, models are fine-tuned with high learning rates."
- §5: limitations are applicability (smaller gains for an ImageNet-22k pre-trained model) and calibration ("model soups do not have the same effect").

**Relation:** All soup ingredients are fine-tuned on the same task; our two models are trained on different (conflicting) facts. Background only.

### 1.3 TIES-Merging (Yadav et al., NeurIPS 2023)

**Bibliographic data:** "TIES-Merging: Resolving Interference When Merging Models". NeurIPS 36 (2023), pp. 7093-7115, DOI 10.52202/075280-0310 (proceedings page). OpenReview "NeurIPS 2023 poster". arXiv:2306.01708 v2.

**What I read (arXiv HTML v2):** Abstract; §1; §3 (sign-conflict analysis paragraph); §4 (Trim / Elect / Disjoint Merge); §8 Conclusion; Appendix A Limitations.

**What it does:** Merges task vectors in three steps: keep only the top-k% largest-magnitude changes per task, elect a per-parameter sign by total magnitude, and average only the values that agree with the elected sign.

**Quotes:**
- §4: "Trim: ... keeping the top-$k\%$ values according to their magnitude ... Elect: ... we choose the sign with the highest total magnitude across all relevant models ... Disjoint Merge: ... compute a disjoint mean by only keeping the parameter values from the models whose signs are the same as the aggregated elected sign".
- App. A: "merging individual-task models to create a multitask still lags behind the simultaneous multitask training."

**Relation:** Mild support (merging is weaker than joint training) but on multitask NLP/vision, not fact updates.

### 1.4 DARE (Yu et al., ICML 2024)

**Bibliographic data:** "Language Models are Super Mario: Absorbing Abilities from Homologous Models as a Free Lunch". PMLR 235:57755-57775 (ICML 2024). arXiv:2311.03099 v3.

**What I read (arXiv HTML v3):** Abstract; §1 findings list; §3 Eq. (1); the passage on when DARE fails (delta ranges of WizardCoder vs Llama-2).

**What it does:** Randomly drops a fraction p of delta parameters (fine-tuned minus pre-trained) and rescales the rest by 1/(1-p), then merges the sparsified deltas of several models.

**Quotes:**
- §1: "SFT delta parameters usually stay within 0.002 ... However, once models undergo continuous pre-training, the delta parameters can rapidly reach around 0.03, making DARE infeasible. ... This finding further confirms that SFT primarily unlocks the abilities of pre-trained LMs, rather than introducing new capabilities."
- Later: "DARE can work well when the absolute values of SFT delta parameters are relatively small (e.g., within 0.002). Otherwise, DARE may fail."

**Relation:** Tangential. If we ever try DARE on the fact-update fine-tune, its own stated limit (large deltas) may apply. We did not measure delta ranges (as far as this check knows).

### 1.5 WikiBigEdit (Thede et al., ICML 2025) -- most important for claim 1

**Bibliographic data:** "WikiBigEdit: Understanding the Limits of Lifelong Knowledge Editing in LLMs". Lukas Thede, Karsten Roth, Matthias Bethge, Zeynep Akata, Thomas Hartvigsen. PMLR 267:59326-59354 (ICML 2025). OpenReview "ICML 2025 poster". arXiv:2503.05683 (v2, 21 Sep 2025; comment "published at ICML 2025"). The dblp/CoRR record on OpenReview carries the title without the "WikiBigEdit:" prefix.

**What I read:** arXiv HTML v2: Abstract; §1; §3 (pipeline, Table 2); §4 (4.1-4.4, all); §5; Appendix C.1-C.5 (Table 5, LoRA-FT / LoRA-Merge definitions, rank and alpha ablations, Figs. 17-21 captions). PMLR PDF: checked that the 0.25 sentence, the alpha = 0.5 / 0.75 ablation, the LoRA-Merge paragraph, and the Table 5 rows (Llama-2-7b) are identical.

**What it does:** A benchmark of 502,382 QA pairs from Wikidata changes over 8 timesteps (Feb-Jul 2024); compares ROME, R-ROME, MEMIT, WISE against RAG and continual LoRA fine-tuning with and without interpolation merging on five 7-8B LLMs.

**How their merge is defined (App. C.4):** "After training the LoRA adapters $\Delta^b$ on the batch $U_b$, the adapted model weights $w_{adapted}$ are merged into the base model weights $w_{base}$, creating an interpolated model: $w_{merged}=\alpha w_{base}+(1-\alpha)w_{adapted}$" and "The merged weights $w_{merged}$ serve as the starting point for training LoRA adapters on the next batch $U_{b+1}$." §4.4: "after training of each timestep, current adapter weights are simply merged into preceding adapter weights using an interpolation weight of 0.25". The ablation compares alpha = 0.5 and alpha = 0.75 on the base. **(our inference)** 0.25 is the weight on the newly trained weights, i.e. alpha = 0.75 on the base; this is the same as our alpha = 0.25 convention if our alpha is the weight on the fine-tuned model.

**Statements about merging (all positive for merging):**
- §1: "even when evaluated around knowledge editing desiderata, standard approaches such as retrieval augmentation or continual finetuning with model merging can perform better."
- §4.1: "with interpolation-based model merging (LoRA-Merge) ... consistent gains are observed across all evaluation axes."
- §4.4: "While LoRA-Merge initially shows lower performance on shorter update sequences, it demonstrates superior stability as updates accumulate; and begins to notably outperform simple continual finetuning ... after approximately 100K edits on all evaluation sets ... LoRA-Merge shows at most marginal evidence of catastrophic forgetting, and in parts even exhibits positive backward transfer".
- App. C.4: "higher weight given to the adapted model ($\alpha=0.5$) leads to stronger initial adaptation but results in performance decay over time. Conversely, prioritizing the base model ($\alpha=0.75$) provides more stable performance across timesteps."
- **I found no statement that merging fails to insert or retain edits.**

**Numbers (App. C.2, Table 5; mean over the 8 timesteps weighted by size; "Update" = accuracy on the trained edit questions):**

| Model | Pre-Update | LoRA-FT | LoRA-Merge | RAG |
|---|---|---|---|---|
| Llama-2-7b | 49.90 | 63.07 | 67.36 | 96.17 |
| Llama-3-8b | 46.87 | 62.84 | 64.84 | 99.18 |
| Mistral-7b | 48.83 | 29.21 | 61.84 | 99.25 |
| Gemma-7b | 40.61 | 57.38 | 60.13 | 95.06 |
| xGen-7b | 40.80 | 51.53 | 62.38 | 95.98 |

Rephrase for LoRA-Merge: 54.87-62.01; Mhop: 44.64-50.29 (pre-update 34.87-44.29).

**Caveats for comparing with our numbers:**
- Pre-update accuracy on the edit questions is already 40.61-49.90, while Table 2 says 80-85% of edits are "Unsolved" by the studied LLMs. So their accuracy metric is not exact match on the new value, or the two numbers use different criteria. The metric is not defined in the sections I read (they build on EasyEdit). **UNVERIFIED** which metric Table 5 uses.
- Whether LoRA-Merge is evaluated before or after the merge at each timestep is not stated in what I read (**UNVERIFIED**; the setup suggests after).
- Their edits are "updated or newly added information" (§3.1), not only replacements of an existing value.

**Relation to claim 1: CONTRAST.** A reviewer can cite WikiBigEdit as "interpolation merging works for knowledge updates at scale". In their setting, LoRA-Merge raises Update accuracy by 13.0-21.6 points over pre-update (Table 5). Differences we can state honestly (each verified above): (1) they merge after every one of 8 timesteps and continue LoRA training from the merged weights, (2) they fine-tune 7-8B models with rank-4 LoRA for 10 epochs per timestep, (3) their metric's pre-update baseline is about 41-50%, (4) they report averages over additions and modifications. Our claim (as described in the brief I was given) is about one interpolation of the fact-update fine-tune with the original memory, scored on whether the new value is produced on edited MQuAKE cases. Suggested wording: "Interpolation helps retain earlier updates in continual fine-tuning (Thede et al., 2025), but in our setting a single interpolation does not carry the new value of a changed fact." Do not write that prior work shows merging fails for knowledge updates; this paper says the opposite for its setting.

---

## 2. Knowledge editing

### 2.1 ROME (Meng et al., NeurIPS 2022)

**Bibliographic data:** "Locating and Editing Factual Associations in GPT". Kevin Meng, David Bau, Alex Andonian, Yonatan Belinkov. NeurIPS 35 (2022), pp. 17359-17372, DOI 10.52202/068431-1262. arXiv:2202.05262 v5.

**What I read (arXiv HTML v5):** Abstract; §1; §3 intro and §3.1 heading/figure caption; §3.7 Limitations.

**One sentence:** Uses causal tracing to locate mid-layer MLP computations that mediate factual recall, then inserts a new (subject, relation, object) association with a rank-one update to one MLP layer.
- §3.7: "it only edits a single fact at a time, and it is not intended as a practical method for large-scale model training."

### 2.2 MEMIT (Meng et al., ICLR 2023)

**Bibliographic data:** "Mass-Editing Memory in a Transformer". Kevin Meng, Arnab Sen Sharma, Alex Andonian, Yonatan Belinkov, David Bau. ICLR 2023, OpenReview MkbcAHIYgyS, venue "ICLR 2023 notable top 25%". arXiv:2210.07229 v2 (the arXiv comment does not state the venue).

**What I read (arXiv HTML v2):** Abstract; §2 direct model editing paragraph; §4.1 (critical path); §5.2.1 heading and Table 1 caption; §6 Discussion.

**One sentence:** Extends ROME to write thousands of associations at once by spreading the update over a range of critical MLP layers.
- Abstract: "it can scale up to thousands of associations for GPT-J (6B) and GPT-NeoX (20B)"; §5.2.1 edits 10,000 zsRE facts.

### 2.3 GRACE (Hartvigsen et al., NeurIPS 2023)

**Bibliographic data:** "Aging with GRACE: Lifelong Model Editing with Discrete Key-Value Adaptors". Tom Hartvigsen, Swami Sankaranarayanan, Hamid Palangi, Yoon Kim, Marzyeh Ghassemi. NeurIPS 36 (2023), pp. 47934-47959, DOI 10.52202/075280-2079. arXiv:2211.11031 v5 (comment "Accepted to NeurIPS 2023").

**What I read (arXiv HTML v5):** Abstract; §1; §2.2 (codebook, deferral mechanism, codebook maintenance, training values, sequential inputs); §5 Limitations.

**Side memory / routing (verified):** A GRACE Adaptor wraps one layer and holds a codebook of keys (cached activations from the previous layer), values (trained by backprop, "100 gradient descent steps"), and a deferral radius per key. Eq. (1): the layer outputs the retrieved value if the nearest key is within its radius, otherwise the unedited layer output. "GRACE edits a model by adding an Adaptor to a chosen layer, while never changing its weights." On conflicting labels it "Split[s] these keys by first decreasing the influence radius".
- §5: "Another limitation of GRACE-style edits is implication: Behaviors are edited in isolation. For example, if we edit a model's knowledge of the latest pandemic in the U.S. from Swine Flu to COVID, its knowledge of the second-to-last pandemic will not be updated."
- WISE (App. B.1) reports GRACE generalization collapses on decoder-only LLMs; WISE Table 2, ZsRE, LLaMA-2-7B, T=1000: GRACE Rel. 0.93, Gen. 0.08.

### 2.4 WISE (Wang et al., NeurIPS 2024)

**Bibliographic data:** "WISE: Rethinking the Knowledge Memory for Lifelong Model Editing of Large Language Models". Peng Wang, Zexi Li, Ningyu Zhang, Ziwen Xu, Yunzhi Yao, Yong Jiang, Pengjun Xie, Fei Huang, Huajun Chen. NeurIPS 37 (2024), pp. 53764-53797, DOI 10.52202/079017-1703. arXiv:2405.14768 v3.

**What I read (arXiv HTML v3):** Abstract; §2.3 (side memory, routing, knowledge sharding and merging, WISE-Retrieve); §3.2 main-results paragraph and Table 2; §4 Model Merging paragraph; §5 Limitations; Appendix B.1, B.2 (Table 11), B.5 (Table 13).

**Side memory / routing (verified):** The side memory is a copy of one FFN value matrix ("we copy a value matrix as side memory and edit the side memory instead of the original matrix (main memory)"), at a mid-to-late layer. A routing score $\|\mathcal{A}(x)(W_{v'}-W_v)\|_2$ is trained with a margin loss; at inference the side memory is used if the score exceeds the smallest score seen on edits (Eq. 6). Edits are split into k shards trained under random gradient masks and then merged with TIES (Eq. 8). WISE-Retrieve keeps several side memories and picks the top-1 by activation score.
- Table 2 (ZsRE, LLaMA-2-7B, T=1000): WISE Rel. 0.77, Gen. 0.72, Loc. 1.00.

**Evidence that linear merging loses edits (App. B.2, Table 11, ZsRE, LLaMA-2-7B, 100 edits, merging 2 MLPs each trained on 50 edits):**

| Merge | Rel. | Gen. | Loc. |
|---|---|---|---|
| Linear | .63 | .61 | .93 |
| Slerp | .62 | .64 | .91 |
| Dare | .68 | .63 | .92 |
| Dare_Ties | .67 | .63 | .83 |
| Ties | .85 | .81 | .94 |
| Sign | .80 | .76 | .97 |

Quote: "ignoring the direction of parameter updates (Linear, Slerp, Dare) leads to a significant decline in editing performance, underscoring the importance of addressing knowledge conflicts in overlapping parameters." The weights used for "Linear" are not given ("a simple weighted average").

**Relation:** Partial support for claim 1: plain weighted averaging of two edited copies loses about a third of edits relative to TIES. But it merges two edit shards with each other, not an edited model with the unedited original, and reliability stays at 0.63, far above our 2.4-5.3%. WikiBigEdit (§4.2) reports that WISE "converg[es] to pre-update knowledge levels" within the first 10K updates.

### 2.5 AlphaEdit (Fang et al., ICLR 2025)

**Bibliographic data:** "AlphaEdit: Null-Space Constrained Knowledge Editing for Language Models". Junfeng Fang, Houcheng Jiang, Kun Wang, Yunshan Ma, Jie Shi, Xiang Wang, Xiangnan He, Tat-Seng Chua. ICLR 2025 (Oral), OpenReview HvSytvg3Jh; arXiv:2410.02355 v4 (journal-ref "ICLR 2025 Oral"). Note: arXiv metadata writes the fifth author as "Jie, Shi"; OpenReview writes "Jie Shi". The .bib follows OpenReview.

**What I read (arXiv HTML v4):** Abstract; §1 (problem paragraph); §3.1 null space; experimental setup sentence; Appendix C.7 (Tables 4-5).

**One sentence:** A locate-then-edit method that projects the weight perturbation onto the null space of the keys of preserved knowledge, so preserved outputs are unchanged; it "boosts the performance of most locating-then-editing methods by an average of 36.7%".
- Main setting: "2,000 samples are randomly drawn from the dataset for updates, with 100 samples per edit".
- App. C.7, Table 5, MQuAKE multi-hop: GPT-J MEMIT 3.35 / RECT 3.77 / AlphaEdit 5.03; GPT2-XL AlphaEdit 5.00; with CoT AlphaEdit 9.14 (GPT-J), 9.25 (GPT2-XL). The text says "scores of 9.14 and 9.75", but 9.75 does not appear in the table (internal inconsistency). Units are not stated (**UNVERIFIED**, presumably %). Different models and setup from ours; do not put side by side with our 2.4-5.3%.

---

## 3. Recurrent state and other memories (appendix)

### 3.1 PICASO (Liu et al., ICLR 2025)

**Bibliographic data:** "PICASO: Permutation-Invariant Context Composition with State Space Models". Tian Yu Liu, Alessandro Achille, Matthew Trager, Aditya Golatkar, Luca Zancato, Stefano Soatto. ICLR 2025, OpenReview 88TC1AWV27 "ICLR 2025 Poster". arXiv:2502.17605 v2 (comment "Published in The Thirteenth International Conference on Learning Representations, ICLR 2025").

**What I read (arXiv HTML v2):** the whole paper: Abstract; §1-§7; Appendices A-E.

**How states are composed:**
- Each context is processed separately from a zero state and stored as a state plus its accumulated decay matrix ("by simply storing an additional weight matrix along with each context"). For one SSM layer, Proposition 1 (Eq. 3): $x(\bm{u})=x(\bm{u}_n)+\sum_{i=1}^{n-1}A(\bm{u}_n)\cdots A(\bm{u}_{i+1})\,x(\bm{u}_i)$, which "exactly equates to the result of concatenation in a single-layer model". CASO applies this to multi-layer SSMs, "for which Equation 3 does not hold exactly".
- Permutation invariance (Eq. 4): $x^{PICASO}=\frac{1}{|G|}\sum_{\pi\in G}x^{CASO}(\bm{u}_{\pi(1)},\ldots,\bm{u}_{\pi(n)})$, with $G=S_n$ (PICASO-S) or the cyclic group $C_n$ (PICASO-R). The result is a linear combination $\sum_i W_i x(\bm{u}_i)$.
- Efficiency assumptions: Prop. 2 (PICASO-S, $O(n^3)$) assumes "the matrices $A(\bm{u}_i)$ commute (e.g., are diagonal)"; Prop. 3 (PICASO-R, $O(n)$) additionally assumes the $A_i$ are invertible. "in Mamba-style models, the matrices $A(\cdot)$ are diagonal." The last $m_{conv}$ (usually 4) input tokens per layer are averaged across contexts.
- §4: averaging independent states ("Soup", Pióro et al. 2024) "performs significantly weaker than averaging CASO states".

**Fine-tuning step:** §5 defines $\mathcal{L}_{BPTC}(\theta)=\sum L_{CE}(f_\theta(\bm{u}_i,x^{PICASO}(S_i)),u_i)$ (gradients pass through the composition) and BP2C (stop-gradient on the composed state). It trains the model parameters $\theta$ to predict the continuation given a composed initial state and the query. §6.1: HuggingFace trainer "with default hyperparameters", 1 epoch, k in {0..10} contexts sampled per batch on WikiText. §1: "less than a day of fine-tuning on a single A100 GPU". §7 lists "parameter-efficient fine-tuning methods such as adapters" as future work, so **(our inference)** the reported fine-tuning updates the full model. App. B.4: no loss on HellaSwag/PIQA/ARC/WinoGrande/OBQA after fine-tuning.

**Headline numbers (verified):**
- §1: "PICASO achieves 91% of the performance gain from combining the raw tokens of multiple contexts, while offering a 5.4x speed-up over concatenation." §6.3.1 gives the source: zero-shot on WikiText, average improvement over no-context baseline across 1-10 retrieved segments is 10.1% for PICASO-R vs 11.1% for concatenation (Soup 8.5%, CASO 9.2%, PIConcat 12.0%). Metric: log-perplexity of the continuation.
- MSMARCO (Table 1, loss, lower is better): base model Concat 1.42, PICASO-R 1.52, Soup 2.04, Naive 2.42; after BPTC on MSMARCO, PICASO-R 0.65 = Concat 0.65.
- Model: Mamba-2 2.7B only. Up to 10 segments in most experiments; App. B.2 composes up to 50 segments (PICASO stays better than no retrieval while concatenation blows up past the training context).
- §7: "PICASO is also currently limited to architectures based on SSM layers."

**Relation to appendix:** PICASO evaluates next-segment loss and QA answer loss, not per-document fact recall, not order-sensitive recall of an early document, and not deletion. Our appendix tests a regime PICASO does not report (RWKV-7, a non-diagonal transition, 20 notes, recall of a middle fact, retroactive deletion). **(our inference)** The single-layer composition identity (Eq. 3) does not need diagonal A, but PICASO's fast permutation-averaging formulas do (Prop. 2-3), and RWKV-7's transition is not diagonal (see 3.3). Our wording "composing per-document transitions read independently (as in PICASO)" matches Eq. 3 (CASO); if we did not average over permutations, call it CASO-style composition from PICASO rather than PICASO.

### 3.2 Log-Linear Attention (Guo et al., ICLR 2026)

**Bibliographic data:** "Log-Linear Attention". Han Guo, Songlin Yang, Tarushii Goel, Eric P. Xing, Tri Dao, Yoon Kim. ICLR 2026, OpenReview mOJgZWkXKW "ICLR 2026 Poster"; also iclr.cc/virtual/2026/poster/10007581 and ML Anthology. arXiv:2506.04761 v3 (1 Mar 2026).

**What I read (arXiv HTML v3):** Abstract; §1 (first paragraphs); §3 intro, §3.1-3.4.

**Fenwick-tree hidden states (verified):** "Log-linear attention replaces the fixed-size hidden state with a logarithmically growing set of hidden states." §3.1: the prefix is partitioned "into buckets of exponentially increasing size via a Fenwick-tree decomposition ... recent tokens are retained at high resolution, while more distant tokens are summarized more coarsely"; each bucket keeps its own state $S_t^{(\ell)}$, and the output is $o_t=\sum_\ell \lambda_t^{(\ell)} q_t^\top S_t^{(\ell)}$ with input-dependent weights $\lambda$. §3.2: $O(\log T)$ decoding memory; §3.3: $O(T\log T)$ training. Applied to Mamba-2 and Gated DeltaNet (§3.4).

**Relation:** An architectural alternative to one fixed state: keeps separate states for separate spans, which is the kind of separation our composition result suggests is needed. It does not study composition of independently computed states or deletion.

### 3.3 RWKV-7 "Goose" (Peng et al., COLM 2025)

**Bibliographic data:** 'RWKV-7 "Goose" with Expressive Dynamic State Evolution'. Bo Peng, Ruichong Zhang, Daniel Goldstein, Eric Alcaide, Xingjian Du, Haowen Hou, Jiaju Lin, Jiaxing Liu, Janna Lu, William Merrill, Guangyu Song, Kaifeng Tan, Saiteja Utpala, Nathan Wilce, Johan S. Wind, Tianyi Wu, Daniel Wuttke, Christian Zhou-Zheng. arXiv:2503.14456 v2. Venue: OpenReview record ayB1PACN5j has venue "COLM 2025" (venueid colmweb.org/COLM/2025/Conference). The booktitle string in the .bib ("Second Conference on Language Modeling") is my formatting; the venue itself is verified.

**What I read (arXiv HTML v2):** Abstract; §1; §2 (Delta Rule, Concurrent Work); §3 architecture overview; §4.1 WKV state evolution (Eqs. 15-19); §6 pre-trained models; §7.3 associative recall; §7.5 long context.

**State update (verified, Eq. 17, per head):** $\bm{wkv}_t=\bm{wkv}_{t-1}\left(\mathrm{diag}(w_t)-\hat\kappa_t^T(a_t\odot\hat\kappa_t)\right)+v_t^T\tilde{k}_t$, with $\bm{wkv}_0=0$ and $\hat\kappa_t=\kappa_t/\|\kappa_t\|_2$. §3: "a diagonal plus rank one update rule". Eq. 19 calls the transition $G_t$ "a scaled approximation" of a Householder matrix with eigenvalues in $[-1,1]$; $w_t$ is "in-context weight decay" and $a_t$ the vector-valued "in-context learning rate". §3: "RWKV-7, however, has a non-diagonal and input-dependent transition matrix".
- §6: RWKV7-World3-2.9B was converted from an RWKV-6 World v2.1 checkpoint and trained on 3.1T more tokens (5.6T total).
- §7.5: "The larger RWKV7-World3-2.9B extends perfect retrieval up to 35000 tokens" on pass-key retrieval (single key, sequential reading).

**Relation:** Gives the state form our appendix composes. **(our inference)** Because $G_t$ is non-diagonal, per-document transitions are full matrices per head and do not commute, so PICASO's permutation-averaging shortcuts (Prop. 2-3) do not apply as written. The pass-key result is for sequential reading of one context, so it does not contradict our finding that independently read documents composed afterwards lose earlier documents.

### 3.4 Larimar (Das et al., ICML 2024)

**Bibliographic data:** "Larimar: Large Language Models with Episodic Memory Control". Payel Das, Subhajit Chaudhury, Elliot Nelson, Igor Melnyk, Sarathkrishna Swaminathan, Sihui Dai, Aurelie Lozano, Georgios Kollias, Vijil Chenthamarakshan, Jiri Navratil, Soham Dan, Pin-Yu Chen. PMLR 235:10109-10126 (ICML 2024). arXiv:2403.11901 v4.

**What I read (arXiv HTML v4):** Abstract; §2 (model, training, memory inference); §3 (write/read, sequential writing and forgetting, Eqs. 2-6); §4 scope detector; §5.1-5.5.

**What it does:** An encoder (BERT-large) writes episodes into a $K\times C$ memory matrix (Kanerva-machine style, trained jointly with a GPT-2-large or GPT-J decoder); the memory read-out conditions the decoder. Writes are one-shot least-squares updates via pseudo-inverses, with no gradient step.

**One-shot write and selective forgetting (verified):** Eq. 4: $M_i=M_{i-1}+\alpha_i C_i^{-1}W_i^\top(Z_i-W_iM_{i-1})$; "When writing new encodings to memory, we use $\alpha_i=1$. When forgetting ... we use $\alpha_i=-1$"; with $\alpha_i=-1$ the memory "is the least-squares solution with $Z_{i_{forget}}$ removed from the data" (Eq. 6).

**Numbers we might cite:**
- Abstract: "speed-ups of 8-10x depending on the base LLM". §5.1 says "4-10x times faster compared to ROME ... and GRACE" (the paper gives two ranges).
- Table 2 (CounterFact single edits, GPT-J base): Larimar-6B edit success 99.6, paraphrase 88.4, neighborhood 80.4; ROME 99.9 / 99.1 / 78.9.
- Table 3 (ZsRE sequential, 1000 edits, edit retention rate): GRACE 0.93, Larimar-1.3B 0.97, Larimar-6B 0.92, MEND 0.27.
- Table 4 (selective forgetting, K = 512; recall of the forgotten fact / mean recall of the others): Larimar-6B, N = K: CounterFact 0.0 / 0.993, ZsRE 0.03 / 0.86. N = 2K: 0.03 / 0.71 and 0.04 / 0.50. Llama2-13B 6-shot ICL baseline (N = 20): 0.75 / 0.77 and 0.68 / 0.73.
- §5.4 batch editing: "rewrite accuracy is near 100% for up to 512 edits ... and then drops to 82% for 1024 edits."

**Relation:** Contrast for the appendix deletion result: a linear least-squares memory supports exact removal of one written item, which composition of RWKV-7 states lacked in our test (29% agreement). Larimar needs a memory and decoder trained for this purpose, and its recall drops past the memory size K.

### 3.5 Memory Layers at Scale (Berges et al., ICML 2025)

**Bibliographic data:** "Memory Layers at Scale". Vincent-Pierre Berges, Barlas Oguz, Daniel Haziza, Wen-tau Yih, Luke Zettlemoyer, Gargi Ghosh. PMLR 267:3831-3842 (ICML 2025). arXiv:2412.09764 v2 (Dec 2024). **The venue year is 2025**; "Berges et al. 2024" refers to the arXiv version.

**What I read (arXiv HTML v2):** Abstract; §1; §4.1-4.2 (baselines, benchmarks); §5.1-5.3 results paragraphs; §6 Implications and shortcomings.

**Main claim (verified):** "Memory layers use a trainable key-value lookup mechanism to add extra parameters to a model without increasing FLOPs. ... language models augmented with our improved memory layer outperform dense models with more than twice the computation budget, as well as mixture-of-expert models when matched for both compute and parameters. We find gains are especially pronounced for factual tasks." Up to 128B memory parameters, 1T tokens, base models up to 8B. §1: "memory layers improve the factual accuracy of language models by over 100% as measured by factual QA benchmarks". The memory layer replaces the FFN of one or more layers.
- §6 is a hope, not a result: "we hope that new learning methods can be developed ... enabling less forgetting, fewer hallucinations, and continual learning."

**Relation:** Background for "parametric key-value memory inside the model"; it does not test fact updates or deletion.

---

## 4. What this means for our text

1. **Claim 1 has a direct counterexample in the literature that we must cite:** WikiBigEdit (ICML 2025) finds interpolation merging (weight 0.25 on the new weights) is the best same-inference-cost method on 500K real Wikidata updates and raises update accuracy 13.0-21.6 points above pre-update. We should state the differences (repeated merge + continued training; their metric baseline about 41-50%; their averages include new additions) and narrow claim 1 to our setting (one interpolation with the original memory, new value of a changed fact, our scoring rule).
2. **Support we can cite:** WISE App. B.2: linear / Slerp / DARE merging of edit shards lose edits relative to TIES (Rel. .63 vs .85), "ignoring the direction of parameter updates ... leads to a significant decline in editing performance". TIES App. A: merged models lag multitask training. Neither is the same experiment as ours.
3. **Framing:** our interpolation equals a task vector scaled by alpha (Ilharco et al. §2). This lets us say "scaled task vector" precisely, and cite task arithmetic/soups as the methods we test rather than as evidence.
4. **Appendix:** describe the composition as PICASO's Eq. 3 (CASO) applied to RWKV-7, and say which variant (with or without permutation averaging). State that PICASO reports loss on WikiText/MSMARCO with Mamba-2 (diagonal A), up to 10-50 segments, and no deletion test. Contrast deletion with Larimar's exact least-squares forgetting (Table 4), and point to log-linear attention as a multi-state alternative.

## 5. UNVERIFIED / open items

- WikiBigEdit: the definition of "accuracy" in Table 5 (exact match vs token-level), and whether LoRA-Merge is evaluated after merging. Not in the sections I read.
- Task arithmetic author list for the ICLR version (6 on OpenReview, 7 on arXiv v3).
- AlphaEdit MQuAKE units and the "9.75" in the text.
- RWKV-7: the COLM 2025 camera-ready may differ from arXiv v2; I read only arXiv v2.
- Log-Linear Attention: I did not see the ICLR camera-ready PDF; I read arXiv v3.
