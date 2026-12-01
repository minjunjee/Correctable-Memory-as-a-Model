#!/usr/bin/env python
"""실험 15: 평가에서 기억 모델이 쓴 추론 FLOPs를 행마다 센다 (12월 1일 22시, 사용자: 모든 지표에 FLOPs를 같이 적는다).

묻는 모델(Claude Haiku 5.5)이 나눠 물은 질문 하나하나에 기억 모델이 답한 기록(chains_<이름>.jsonl)을 읽는다.
질문마다 기억 모델에 들어간 프롬프트 길이(저장소를 읽는 행은 BM25로 찾은 문장 5개 포함)와 답 길이로 forward FLOPs를 계산한다.
forward FLOPs = ex_flops(프롬프트 + 답) / 3 (ex_flops는 학습 FLOPs라 forward의 3배다).
묻는 모델의 비용은 모든 행에 같으므로 세지 않는다.

사용: python exp15_infer_cost.py            -> runs/exp15/infer_<이름>.json
"""
import glob, json, os, sys

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
from transformers import AutoTokenizer

from exp1_wake_write import jl, prompt_for
from exp2_sleep import SLM
from exp15_mquake import RUN, ex_flops


def main():
    tok = AutoTokenizer.from_pretrained(SLM)
    edits = {e["cloze"]: e for e in jl(os.path.join(RUN, "edits.jsonl"))}
    store = [edits[f["cloze"]]["text"] if f["cloze"] in edits else f["text"] for f in jl(os.path.join(RUN, "facts.jsonl"))]
    bm = None
    names = sorted(os.path.basename(p)[7:-6] for p in glob.glob(os.path.join(RUN, "chains_*.jsonl")))
    names = [n for n in names if not n.endswith("-n8")] if len(sys.argv) < 2 else sys.argv[1:]
    for name in names:
        out_p = os.path.join(RUN, f"infer_{name}.json")
        src = os.path.join(RUN, f"chains_{name}.jsonl")
        if os.path.exists(out_p) and os.path.getmtime(out_p) > os.path.getmtime(src):
            continue
        read = name.endswith("-read")
        qs, ans = [], []
        for c in jl(src):
            for h in c["hops"]:
                qs.append(h["q"])
                ans.append(h.get("a") or "")
        if read and bm is None:
            from exp13_factcons import BM25
            bm = BM25(store)
        ctx = bm.top(qs, 5).tolist() if read else [[] for _ in qs]
        pl = [len(tok(prompt_for(tok, q, [store[i] for i in ix]), add_special_tokens=False)["input_ids"]) for q, ix in zip(qs, ctx)]
        al = [len(tok(a, add_special_tokens=False)["input_ids"]) + 1 for a in ans]
        fl = [ex_flops(p + a) / 3 for p, a in zip(pl, al)]
        r = {"name": name, "read": read, "queries": len(qs), "prompt_tokens_mean": round(sum(pl) / len(pl), 1),
             "answer_tokens_mean": round(sum(al) / len(al), 1), "flops_per_query": sum(fl) / len(fl), "flops_total": sum(fl)}
        json.dump(r, open(out_p, "w"), indent=1)
        print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
