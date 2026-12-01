You are a demanding ACL area chair and a careful native English editor. Below is the abstract of a draft paper, followed by a short description of the evidence behind it. Critique the abstract. Do not rewrite it as a whole; give targeted comments.

1. In one sentence, what do you think the paper claims? (If you cannot tell, say so: that is the most important feedback.)
2. Which sentences would a reviewer find unclear, unsupported, or overclaimed? Quote each one and explain why.
3. Logical flow: does each sentence follow from the one before? Point to any missing step.
4. Wording: give concrete rewrites (original -> suggestion) for awkward, vague or non-native phrasing. Keep all numbers unchanged.
5. What would an ACL reviewer expect in this abstract that is missing?

--- ABSTRACT (draft) ---

Memory-as-a-Model systems store a document collection in the weights of a small language model and let a larger, frozen LLM query it in natural language. Such a memory stays useful only while the facts it has memorized are current, yet these facts change. We study how to correct a memory model after part of what it memorized becomes outdated. A 0.8B-parameter memory model first memorizes 5,186 facts from MQuAKE-Remastered; 1,358 of them then change, and an LLM answers multi-hop questions by querying the memory one hop at a time. We compare update strategies at matched training FLOPs. Giving the outdated model the new documents to read does not work: it answers only 58.0% of the edited multi-hop cases, against 93.4% for an untrained model reading the same text, because the memorized old values override what it reads. Merging in a separately trained model, the update MeMo uses, barely installs the new values (at most 5.3%), and fine-tuning on the changed facts alone erases the unchanged ones (36.0%). Fine-tuning on the changed facts while replaying questions about unchanged facts answers 97.4% of both edited and unedited cases, on par with retraining from scratch (96.8% and 98.0%), at 28.5% of its training FLOPs. [TBD: one sentence on whether targeted correction beats continued training on the whole updated corpus at the same FLOPs when the budget is small, when corrections arrive in ten batches, and when only 4% of the facts change.] A memory model has to be corrected in its weights, and the correction can be cheap.

--- EVIDENCE BEHIND IT (for your judgment, not part of the abstract) ---

- Setting (from MeMo, "Memory as a Model"): a frozen large LLM answers questions by asking a small "memory" LM short sub-questions; the memory LM has memorized the documents by fine-tuning on generated question-answer pairs.
- Benchmark: MQuAKE-Remastered, CF-6334, official 1,000-edit split. 1,000 edited test cases (must answer with the new value) and 2,010 unedited test cases (must answer with the original value). Each case has 3 paraphrased multi-hop questions (2-4 hops); a case counts as correct if any of the 3 is answered correctly.
- Memory model: Qwen3.5-0.8B. Asking model: Claude Haiku 5.5, identical for all rows. Single seed so far; 95% intervals from a paired bootstrap over cases.
- "Same-cost" baseline: continue training the outdated model on a uniform sample of the whole updated fact set with the same training FLOPs as ours. With an earlier version matched on example count (35% of retraining FLOPs), it scored 96.4% edited / 97.4% unedited vs. ours 97.4% / 97.4%; the difference (+1.0, CI -0.2 to +2.1) is not significant. A FLOPs-and-data-matched version is being rerun now, which is why the TBD sentence exists.
- Merging: model trained on the changed facts only, averaged with the outdated model at weight 0.25 or 0.5: 2.4% and 5.3% edited.
