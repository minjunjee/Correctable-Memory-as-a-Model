#!/usr/bin/env python
"""실험 14의 보조 분석: 32B가 MeMo의 절차에서 실제로 던진 질문에 우리 기억이 어떻게 답하는가.

한 단계 시험(exp14_hops.py)은 MuSiQue의 정답 하위 질문을 썼다. 그런데 논문의 절차에서 32B가 던지는 질문은 그와 다르다.
"Who are people that ...?"처럼 여럿을 묻거나, 두 단계를 한 문장에 담아 묻는다.
이 script는 MeMo 1.5B 재현 실행에 저장된 질문을 그대로 꺼내 우리 쪽 모델에 물어 본다.
이 질문들에는 정답이 없다. 그래서 정답률 대신 두 가지를 본다.
  - 그 문항의 근거 문단이 BM25 상위 k개 안에 들어왔는가 (찾기가 됐는지의 근사)
  - 읽는 모델이 "모른다"고 했는가

단계: run [--read 이름=ckpt ...] -> report
  질문은 홀수 번째 문항(설계용)에서 나온 것만 쓴다. 짝수 번째 500문항은 판정용이라 건드리지 않는다.
"""
import argparse, json, os, random

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np
import torch

from exp1_wake_write import ROOT, jl, wjl
from exp2_sleep import SLM
from exp14_memo_musique import RUN

OUT = os.path.join(RUN, "protoq_dev.jsonl")


def collect(paths, n):
    """재현 실행의 기록에서 (문항, 단계 종류, 질문)을 꺼낸다. 같은 문항의 같은 질문은 한 번만 쓴다."""
    items = jl(os.path.join(RUN, "items.jsonl"))
    dev = {it["qid"]: it for i, it in enumerate(items) if i % 2 == 1}
    seen, rows = set(), []
    for p in paths:
        for x in json.load(open(p, encoding="utf-8")):
            if x["question_no"] not in dev:
                continue
            it = dev[x["question_no"]]
            groups = [("grounding", x.get("grounding_sm_responses") or [])]
            groups += [("entity", r) for t in x.get("entity_phase_history") or [] for r in [t.get("sm_responses") or []]]
            groups += [("answer", r) for t in x.get("answer_phase_history") or [] for r in [t.get("sm_responses") or []]]
            for phase, rs in groups:
                for r in rs:
                    q = " ".join(str(r.get("question", "")).split())
                    if not q or (it["qid"], q) in seen:
                        continue
                    seen.add((it["qid"], q))
                    rows.append({"qid": it["qid"], "phase": phase, "q": q, "memo15": r.get("answer", ""), "evidence": it["evidence"]})
    random.Random(0).shuffle(rows)
    return rows[:n] if n else rows


def stage_run(args):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from exp13_factcons import BM25
    from exp14_hops import gen
    from exp14_train import read_user
    if os.path.exists(OUT):
        rows = jl(OUT)
    else:
        rows = collect([os.path.join(RUN, "repro", "memo15", f"memo15_q1000_run{r}.json") for r in (1, 2)], args.n)
    docs = [d["text"] for d in jl(os.path.join(RUN, "docs.jsonl"))]
    bm = BM25(docs)
    top = bm.top([r["q"] for r in rows], 10).tolist()
    for r, idx in zip(rows, top):
        r["top"] = idx
    wjl(OUT, rows)
    tok = AutoTokenizer.from_pretrained(SLM)
    chat = lambda u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True)
    for name, ckpt in [x.split("=") for x in args.read]:
        model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
        if ckpt != "base":
            model.load_state_dict(torch.load(ckpt, map_location="cuda"))
        for k in args.k:
            if ckpt == "base":   # 학습하지 않은 0.8B는 실험 13의 store 행과 같은 글로 묻는다
                ps = [chat("Notes:\n" + "\n".join(f"- {docs[i]}" for i in r["top"][:k]) + f"\n\nQuestion: {r['q']}\nAnswer with a short phrase only.") for r in rows]
            else:
                ps = [chat(read_user([docs[i] for i in r["top"][:k]], r["q"])) for r in rows]
            res = gen(model, tok, ps, 96, bs=8)
            for r, (t, f, m) in zip(rows, res):
                r[f"{name}_k{k}"] = {"text": t, "first": f, "mean": m}
            wjl(OUT, rows)
            print("done", name, k, "모른다고 한 비율", round(float(np.mean(["don't know" in r[f"{name}_k{k}"]["text"].lower() for r in rows])), 3), flush=True)
        del model
        torch.cuda.empty_cache()


def stage_report(args):
    rows = jl(OUT)
    print("질문", len(rows), "| 단계별", {p: sum(r["phase"] == p for r in rows) for p in ("grounding", "entity", "answer")})
    res = {"n": len(rows), "found": {}, "idk": {}}
    for k in (1, 3, 5, 10):
        f = [any(e in r["top"][:k] for e in r["evidence"]) for r in rows]
        res["found"][k] = float(np.mean(f))
        print(f"  그 문항의 근거 문단이 상위 {k}개 안에 하나라도 있음: {100 * np.mean(f):.1f}%  "
              + " ".join(f"{p} {100 * np.mean([x for x, r in zip(f, rows) if r['phase'] == p]):.1f}" for p in ("grounding", "entity", "answer")))
    keys = [k for k in rows[0] if isinstance(rows[0][k], dict) and "text" in rows[0][k]]
    for key in keys:
        k = int(key.rsplit("_k", 1)[1])
        idk = np.array(["don't know" in r[key]["text"].lower() for r in rows])
        f = np.array([any(e in r["top"][:k] for e in r["evidence"]) for r in rows])
        res["idk"][key] = {"all": float(idk.mean()), "found": float(idk[f].mean()), "not_found": float(idk[~f].mean()),
                           **{p: float(idk[[r["phase"] == p for r in rows]].mean()) for p in ("grounding", "entity", "answer")}}
        print(f"  {key}: 모른다고 한 비율 {100 * idk.mean():.1f}% | 근거 문단이 들어왔을 때 {100 * idk[f].mean():.1f}%, 안 들어왔을 때 {100 * idk[~f].mean():.1f}% | "
              + " ".join(f"{p} {100 * res['idk'][key][p]:.1f}" for p in ("grounding", "entity", "answer")))
    json.dump(res, open(os.path.join(ROOT, "results", "exp14_protoq_dev.json"), "w"), indent=1)
    if args.show:
        rng = random.Random(1)
        for r in rng.sample(rows, args.show):
            f = any(e in r["top"][:3] for e in r["evidence"])
            print(f"\n[{r['phase']}] {r['q']}\n   근거 문단이 상위 3개 안에: {f}\n   MeMo 1.5B: {r['memo15'][:160]}")
            for key in keys:
                print(f"   {key}: {r[key]['text'][:160]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["run", "report"])
    ap.add_argument("--n", type=int, default=1500)
    ap.add_argument("--k", type=int, nargs="*", default=[3])
    ap.add_argument("--read", nargs="*", default=[])
    ap.add_argument("--show", type=int, default=0)
    args = ap.parse_args()
    {"run": stage_run, "report": stage_report}[args.stage](args)
