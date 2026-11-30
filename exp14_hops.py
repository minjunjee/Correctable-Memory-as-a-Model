#!/usr/bin/env python
"""실험 14의 한 단계 시험: MuSiQue의 정답 하위 질문을 기억에 하나씩 묻는다 (묻는 큰 LLM 없이).

MeMo가 쓴 1,000문항은 HippoRAG의 musique.json과 같고, 거기에 문항마다 정답 하위 질문과 답이 있다.
"#1" 같은 자리는 앞 단계의 정답으로 채운다. 그러면 사실 하나를 묻는 질문이 된다.
외운 답과 저장소에서 읽은 답을 모두 저장해 두고, 둘을 고르는 규칙은 GPU 없이 뒤에서 견준다.

단계: run --split <dev|test> [--ckpt ...] -> report --split <dev|test>
  dev  : 홀수 번째 문항의 하위 질문 (규칙을 정하는 데 쓴다)
  test : 짝수 번째 문항의 하위 질문
"""
import argparse, json, os, random, re

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np
import torch

from exp1_wake_write import ROOT, jl, norm, wjl
from exp2_sleep import SLM
from exp14_memo_musique import MEMO15, MEMO_WRAP, RUN

SRC = os.path.join(ROOT, "data", "memo", "hipporag_musique.json")


def hops(split):
    d = json.load(open(SRC, encoding="utf-8"))
    out = []
    for qi, x in enumerate(d):
        if (qi % 2 == 1) != (split == "dev"):
            continue
        ans = []
        for k, h in enumerate(x["question_decomposition"]):
            q = h["question"]
            for j, a in enumerate(ans):
                q = q.replace(f"#{j + 1}", a)
            if ">>" in q:   # "A >> B" 꼴은 "What is the B of A?"로 푼다
                a_, b_ = [t.strip() for t in q.split(">>", 1)]
                q = f"What is the {b_} of {a_}?"
            out.append({"qid": x["id"], "hop": k, "n_hops": len(x["question_decomposition"]), "q": " ".join(q.split()), "a": h["answer"]})
            ans.append(h["answer"])
    return out


@torch.no_grad()
def gen(model, tok, prompts, max_new, bs=32):
    """답, 첫 token의 log 확률, 답 token들의 평균 log 확률."""
    tok.padding_side = "left"
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    end = tok.convert_tokens_to_ids("<|im_end|>")
    res = [None] * len(prompts)
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    for s in range(0, len(order), bs):
        idx = order[s:s + bs]
        enc = tok([prompts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        g = model.generate(**enc, max_new_tokens=max_new, do_sample=False, pad_token_id=pad, eos_token_id=[end, tok.eos_token_id],
                           output_scores=True, return_dict_in_generate=True)
        seqs = g.sequences[:, enc["input_ids"].shape[1]:]
        lp = torch.stack([torch.log_softmax(sc.float(), -1).gather(1, seqs[:, t:t + 1]).squeeze(1) for t, sc in enumerate(g.scores)], 1)
        keep = (seqs != pad) & (seqs != tok.eos_token_id) & (seqs != end)
        keep[:, 0] = True
        mean = (lp * keep).sum(1) / keep.sum(1)
        for j, i in enumerate(idx):
            res[i] = (tok.decode(seqs[j], skip_special_tokens=True).strip(), float(lp[j, 0]), float(mean[j]))
    return res


def stage_run(args):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from exp13_factcons import BM25
    items = hops(args.split)
    if args.n and args.n < len(items):
        random.Random(0).shuffle(items)
        items = items[:args.n]
    out_path = os.path.join(RUN, f"hops_{args.split}.jsonl")
    old = {(r["qid"], r["hop"]): r for r in jl(out_path)} if os.path.exists(out_path) else {}
    rows = [{**it, **{k: v for k, v in old.get((it["qid"], it["hop"]), {}).items() if k not in it}} for it in items]
    chat = lambda tok, u: tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True)

    def put(name, res):
        for r, (t, f, m) in zip(rows, res):
            r[name] = {"text": t, "first": f, "mean": m}
        wjl(out_path, rows)
        print("done", name, "정답이 답 안에 있음", round(float(np.mean([norm(r["a"]) in norm(r[name]["text"]) for r in rows])), 3), flush=True)

    tok = AutoTokenizer.from_pretrained(SLM)
    if "store" in args.rows:
        docs = [d["text"] for d in jl(os.path.join(RUN, "docs.jsonl"))]
        bm = BM25(docs)
        base = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
        top = bm.top([r["q"] for r in rows], args.k)
        ps = [chat(tok, "Notes:\n" + "\n".join(f"- {docs[i]}" for i in idx) + f"\n\nQuestion: {r['q']}\nAnswer with a short phrase only.")
              for r, idx in zip(rows, top)]
        put("store", gen(base, tok, ps, 48, bs=8))
        del base
        torch.cuda.empty_cache()
    for name, ckpt in [x.split("=") for x in args.ckpt]:   # 예: single=ckpt/exp14/memo08_single_ep3.pt
        model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
        model.load_state_dict(torch.load(ckpt, map_location="cuda"))
        put(f"{name}_bare", gen(model, tok, [chat(tok, r["q"]) for r in rows], 96))
        put(f"{name}_wrapper", gen(model, tok, [chat(tok, MEMO_WRAP.format(q=r["q"])) for r in rows], 96))
        del model
        torch.cuda.empty_cache()
    for name, ckpt in [x.split("=") for x in args.read]:   # 읽도록 학습한 모델: 문단을 찾아 읽을 때와 문단 없이 물을 때
        from exp14_train import read_user
        docs = [d["text"] for d in jl(os.path.join(RUN, "docs.jsonl"))]
        bm = BM25(docs)
        model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
        model.load_state_dict(torch.load(ckpt, map_location="cuda"))
        top = bm.top([r["q"] for r in rows], args.k)
        put(f"{name}_read", gen(model, tok, [chat(tok, read_user([docs[i] for i in idx], r["q"])) for r, idx in zip(rows, top.tolist())], 96, bs=8))
        put(f"{name}_closed", gen(model, tok, [chat(tok, r["q"]) for r in rows], 96))
        del model, bm
        torch.cuda.empty_cache()
    if "memo15" in args.rows:
        os.environ["HF_HUB_OFFLINE"] = "1"
        tokm = AutoTokenizer.from_pretrained(MEMO15)
        mm = AutoModelForCausalLM.from_pretrained(MEMO15, dtype=torch.bfloat16, device_map="cuda").eval()
        res = []
        tokm.padding_side = "left"
        ps = [chat(tokm, MEMO_WRAP.format(q=r["q"])) for r in rows]
        for s in range(0, len(ps), 32):   # Qwen2.5는 기본 설정으로 멈춘다
            enc = tokm(ps[s:s + 32], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            with torch.no_grad():
                y = mm.generate(**enc, max_new_tokens=96, do_sample=False)
            res += [(tokm.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip(), 0.0, 0.0) for j in range(len(y))]
        put("memo15", res)


def stage_report(args):
    rows = jl(os.path.join(RUN, f"hops_{args.split}.jsonl"))
    ok = lambda r, k: norm(r["a"]) in norm(r[k]["text"])
    keys = [k for k in rows[0] if isinstance(rows[0][k], dict) and "text" in rows[0][k]]
    res = {"n": len(rows), "rows": {k: float(np.mean([ok(r, k) for r in rows])) for k in keys}}
    print(args.split, "하위 질문", len(rows))
    for k in keys:
        idk = float(np.mean(["don't know" in r[k]["text"].lower() for r in rows]))
        print(f"  {k}: {100 * res['rows'][k]:.1f}%  (모른다고 한 비율 {100 * idk:.1f}%)")
    # 읽는 모델이 모른다고 하면 외운 모델의 답을 쓰는 규칙 (serve_memory.py의 readfb)
    for rd in [k for k in keys if k.endswith("_read")]:
        idk = np.array(["don't know" in r[rd]["text"].lower() for r in rows])
        for mem in [k for k in keys if k.endswith("_bare")]:
            v = float(np.mean([ok(r, mem) if d else ok(r, rd) for r, d in zip(rows, idk)]))
            res["rows"][f"{rd}+{mem}"] = v
            print(f"  {rd}가 모른다고 하면({100 * idk.mean():.1f}%) {mem}의 답: {100 * v:.1f}%  | 읽은 답만 본 정답률(모른다고 하지 않은 것 가운데) "
                  f"{100 * np.mean([ok(r, rd) for r, d in zip(rows, idk) if not d]):.1f}%, 모른다고 한 것 가운데 외운 답이 맞은 비율 "
                  f"{100 * np.mean([ok(r, mem) for r, d in zip(rows, idk) if d]) if idk.any() else 0:.1f}%")
    mems = [k for k in keys if k.endswith("_bare") or k.endswith("_wrapper")]
    if args.brief:
        mems = []
    if "store" in keys:
        for m in mems:
            either = float(np.mean([ok(r, m) or ok(r, "store") for r in rows]))
            best = {}
            for rule in ("reader_first", "mem_first_mean", "mem_first_first"):
                for tau in [-3, -2, -1.5, -1.0, -0.7, -0.5, -0.36, -0.22, -0.105, -0.05, -0.02, -0.01]:
                    if rule == "reader_first":
                        v = [ok(r, "store") if r["store"]["first"] >= tau else ok(r, m) for r in rows]
                    else:
                        c = "mean" if rule.endswith("mean") else "first"
                        v = [ok(r, m) if r[m][c] >= tau else ok(r, "store") for r in rows]
                    best[(rule, tau)] = float(np.mean(v))
            top = sorted(best.items(), key=lambda x: -x[1])[:4]
            res[f"hybrid_{m}"] = {"either": either, "best": [[r, t, a] for (r, t), a in top],
                                  "all": {f"{r}@{t}": a for (r, t), a in best.items()}}
            print(f"  {m} + store: 둘 중 하나라도 맞음 {100 * either:.1f}% | 규칙별 최고:", [(r, t, round(100 * a, 1)) for (r, t), a in top])
    json.dump(res, open(os.path.join(ROOT, "results", f"exp14_hops_{args.split}.json"), "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["run", "report"])
    ap.add_argument("--split", default="dev")
    ap.add_argument("--n", type=int, default=600)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--rows", nargs="*", default=["store", "memo15"])
    ap.add_argument("--ckpt", nargs="*", default=[])
    ap.add_argument("--read", nargs="*", default=[])
    ap.add_argument("--brief", action="store_true")
    args = ap.parse_args()
    {"run": stage_run, "report": stage_report}[args.stage](args)
