#!/usr/bin/env python
"""실험 14의 보조 시험: 여러 단계 질문을 기억에 그대로 물었을 때 최종 정답이 답 안에 있는가 (묻는 큰 LLM 없이).

MeMo 1.5B가 맞힌 문항의 절반 넘게는, 32B가 첫 단계에서 던진 여러 단계 질문에 기억 모델이 바로 답한 데서 나온다
(docs/exp14-memo-musique.md). 이 script는 그 능력만 따로 잰다. MuSiQue의 원래 질문을 그대로 넣고, 답 안에 정답 문자열이 있는지 본다.
한 단계 시험(exp14_hops.py)과 짝이다. 그쪽은 사실 하나를 묻는 질문, 이쪽은 여러 사실을 이어야 하는 질문이다.

단계: run [--rows memo15] [--ckpt 이름=ckpt ...] [--read 이름=ckpt ...] -> report
  홀수 번째 문항(설계용) 500개만 쓴다.
"""
import argparse, json, os

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np
import torch

from exp1_wake_write import ROOT, jl, norm, wjl
from exp2_sleep import SLM
from exp14_memo_musique import MEMO15, MEMO_WRAP, RUN

OUT = os.path.join(RUN, "direct_dev.jsonl")


def stage_run(args):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from exp14_hops import gen
    items = [it for i, it in enumerate(jl(os.path.join(RUN, "items.jsonl"))) if i % 2 == 1]
    old = {r["qid"]: r for r in jl(OUT)} if os.path.exists(OUT) else {}
    rows = [{**it, **{k: v for k, v in old.get(it["qid"], {}).items() if k not in it}} for it in items]
    tok = AutoTokenizer.from_pretrained(SLM)
    chat = lambda t, u: t.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True)

    def put(name, res):
        for r, (t, f, m) in zip(rows, res):
            r[name] = {"text": t, "first": f, "mean": m}
        wjl(OUT, rows)
        print("done", name, "정답이 답 안에 있음", round(float(np.mean([any(norm(a) in norm(r[name]["text"]) for a in r["answers"]) for r in rows])), 3), flush=True)

    for name, ckpt in [x.split("=") for x in args.ckpt]:
        model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
        model.load_state_dict(torch.load(ckpt, map_location="cuda"))
        put(f"{name}_bare", gen(model, tok, [chat(tok, r["q"]) for r in rows], 128))
        put(f"{name}_wrapper", gen(model, tok, [chat(tok, MEMO_WRAP.format(q=r["q"])) for r in rows], 128))
        del model
        torch.cuda.empty_cache()
    for name, ckpt in [x.split("=") for x in args.read]:
        from exp13_factcons import BM25
        from exp14_train import read_user
        docs = [d["text"] for d in jl(os.path.join(RUN, "docs.jsonl"))]
        bm = BM25(docs)
        model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
        model.load_state_dict(torch.load(ckpt, map_location="cuda"))
        top = bm.top([r["q"] for r in rows], 3).tolist()
        put(f"{name}_read", gen(model, tok, [chat(tok, read_user([docs[i] for i in idx], r["q"])) for r, idx in zip(rows, top)], 128, bs=8))
        del model, bm
        torch.cuda.empty_cache()
    if "memo15" in args.rows:
        tokm = AutoTokenizer.from_pretrained(MEMO15)
        mm = AutoModelForCausalLM.from_pretrained(MEMO15, dtype=torch.bfloat16, device_map="cuda").eval()
        tokm.padding_side = "left"
        ps = [chat(tokm, MEMO_WRAP.format(q=r["q"])) for r in rows]
        res = []
        for s in range(0, len(ps), 32):
            enc = tokm(ps[s:s + 32], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            with torch.no_grad():
                y = mm.generate(**enc, max_new_tokens=128, do_sample=False)
            res += [(tokm.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip(), 0.0, 0.0) for j in range(len(y))]
        put("memo15", res)


def stage_report(args):
    rows = jl(OUT)
    ok = lambda r, k: any(norm(a) in norm(r[k]["text"]) for a in r["answers"])
    keys = [k for k in rows[0] if isinstance(rows[0][k], dict) and "text" in rows[0][k]]
    res = {"n": len(rows), "rows": {}}
    hops = ("2hop", "3hop", "4hop")
    print("설계용 문항", len(rows), {h: sum(r["hop"] == h for r in rows) for h in hops})

    def line(name, v):
        v = np.array(v)
        res["rows"][name] = {"all": float(v.mean()), **{h: float(v[[r["hop"] == h for r in rows]].mean()) for h in hops}}
        print(f"  {name}: {100 * v.mean():.1f}%  | " + " ".join(f"{h} {100 * res['rows'][name][h]:.1f}" for h in hops))

    for k in keys:
        line(k, [ok(r, k) for r in rows])
    for rd in [k for k in keys if k.endswith("_read")]:   # 읽는 모델이 모른다고 하면 외운 모델의 답을 쓴다
        idk = ["don't know" in r[rd]["text"].lower() for r in rows]
        print(f"  ({rd}가 모른다고 한 비율 {100 * np.mean(idk):.1f}%)")
        for mem in [k for k in keys if k.endswith("_bare") or k.endswith("_wrapper")]:
            line(f"{rd}+{mem}", [ok(r, mem) if d else ok(r, rd) for r, d in zip(rows, idk)])
    json.dump(res, open(os.path.join(ROOT, "results", "exp14_direct_dev.json"), "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["run", "report"])
    ap.add_argument("--rows", nargs="*", default=[])
    ap.add_argument("--ckpt", nargs="*", default=[])
    ap.add_argument("--read", nargs="*", default=[])
    args = ap.parse_args()
    {"run": stage_run, "report": stage_report}[args.stage](args)
