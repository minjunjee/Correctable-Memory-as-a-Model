#!/usr/bin/env python
"""실험 5의 넷째: 새 문장을 저장소에서 찾아 꺼내서 답해도 정정이 통하는가.

저장소는 실험 1의 문장 전부(18,091개)에 고친 새 문장을 더한 것이다. 질문으로 BM25 상위 5개를 꺼내 prompt에 넣는다.
supersede: 고친 사실의 옛 문장을 저장소에서 뺀 경우.  keep_old: 옛 문장을 그대로 둔 경우.
결과를 본 뒤에 더한 확인이라 판정 기준은 없다. 숫자만 적는다.
"""
import json, os, re, sys

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np
import torch
from rank_bm25 import BM25Okapi

from exp1_wake_write import ROOT, RUN as RUN1, f1, generate, jl, prompt_for
from exp3_sleep import line
from exp4_correct import load_all, load_slm

tk = lambda s: re.findall(r"[a-z0-9]+", s.lower())


@torch.no_grad()
def main(ckpt):
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel, corr = load_all()
    test = [n for n in sorted(corr) if sel[n]["split"] == "test"]
    docs = [line(n) for n in notes] + [f"{notes[n]['title']}: {corr[n]['new_text']}" for n in sorted(corr)]
    new_idx = {n: len(notes) + i for i, n in enumerate(sorted(corr))}
    bm = BM25Okapi([tk(d) for d in docs])
    tok, model = load_slm(ckpt)
    out = {}
    for mode in ("supersede", "keep_old"):
        dead = set(corr) if mode == "supersede" else set()
        prompts, hit = [], []
        for n in test:
            f = sel[n]["facts"][corr[n]["k"]]
            q = f["qs"][f["held"]]
            sc = bm.get_scores(tk(q))
            for d in dead:
                sc[d] = -1e9
            top = np.argsort(-sc)[:5].tolist()
            hit.append(new_idx[n] in top)
            prompts.append(prompt_for(tok, q, [docs[i] for i in top]))
        preds = generate(model, tok, prompts, 1)
        out[mode] = {"new_sentence_retrieved": float(np.mean(hit)),
                     "new_value": float(np.mean([f1(p, corr[n]["new"]) >= 0.5 for p, n in zip(preds, test)])),
                     "old_value": float(np.mean([f1(p, corr[n]["old"]) >= 0.5 for p, n in zip(preds, test)])),
                     "new_value_when_retrieved": float(np.mean([f1(p, corr[n]["new"]) >= 0.5 for p, n, h in zip(preds, test, hit) if h])),
                     "n": len(test)}
    suite = os.environ.get("CMM_SUITE", "v1")
    json.dump(out, open(os.path.join(ROOT, "results", f"exp5_store_{ckpt}{'' if suite == 'v1' else '_' + suite}.json"), "w"), indent=1)
    print(ckpt, json.dumps(out), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
