#!/usr/bin/env python
"""실험 6: 읽기 재생을 고친다.

실험 3의 읽기 재생은 두 가지가 시험과 달랐다. prompt에 문장을 늘 셋 넣었고(시험은 하나), 답은 9B 모델이 만든 것이었다.
readk     : 문장 수를 1, 3, 5로 섞는다. 답은 9B가 만든 것 그대로다.
selfread  : 문장 수를 1, 3, 5로 섞고, 답은 잠 전 모델이 같은 prompt에 낸 답으로 한다. 모델이 하던 대로 하게 하는 재생이다.
단계: pool -> selfans(shard) -> train --row <qa_readk_text|qa_selfread_text>. 평가는 exp3_sleep.py의 eval, surprise, report를 쓴다.
"""
import argparse, json, math, os, random, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np
import torch

from exp1_wake_write import RUN as RUN1, generate, jl, norm, prompt_for, wjl
from exp2_sleep import SLM, load
from exp3_sleep import CKPT, RUN, line, load_sel

NPOOL = 6000


def build_pool(loader=None):
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel = (loader or load_sel)()
    C = [r for r in sel.values() if r["group"] == "C" and r["facts"]]
    c_facts = [(r["nid"], f) for r in C for f in r["facts"]]
    c_ids = [r["nid"] for r in C]
    rng = random.Random(60)
    pool = []
    for i in range(NPOOL):
        nid, f = rng.choice(c_facts)
        k = rng.choice([1, 3, 5])
        ls = [line(notes[nid])] + [line(notes[j]) for j in rng.sample(c_ids, k - 1)]
        rng.shuffle(ls)
        pool.append({"i": i, "q": rng.choice(f["qs"]), "notes": ls, "a": f["a"]})
    return pool


@torch.no_grad()
def stage_selfans(args):
    tok, model = load(SLM)
    model.eval()
    pool = build_pool()[args.shard::args.nshard]
    preds = generate(model, tok, [prompt_for(tok, p["q"], p["notes"]) for p in pool], 1)
    wjl(os.path.join(RUN, f"selfans_{args.shard}.jsonl"), [{"i": p["i"], "pred": a} for p, a in zip(pool, preds)])
    print("selfans done", flush=True)


def stage_train(args):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    out_name = args.row if args.seed == 0 else f"{args.row}_s{args.seed}"
    tok = AutoTokenizer.from_pretrained(SLM)
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    items = jl(os.path.join(RUN1, "items.jsonl"))
    patched = None
    if args.row in ("final", "final_readk", "qa6_readk_text", "qa10_readk_text", "cov_readk_text"):   # 잔 문장의 질문을 실험 7에서 고쳐 쓴 것으로 바꾼 조합
        from exp7_selfcontained import patched_load_sel as patched
        sel = patched()
    else:
        sel = load_sel()
    A = [r for r in sel.values() if r["group"] == "A" and r["facts"]]
    C = [r for r in sel.values() if r["group"] == "C" and r["facts"]]
    end = tok.convert_tokens_to_ids("<|im_end|>")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id

    def qa_ex(prompt, ans):
        p = tok(prompt, add_special_tokens=False)["input_ids"]
        t = tok(ans, add_special_tokens=False)["input_ids"] + [end]
        return p + t, [-100] * len(p) + t

    closed = [qa_ex(prompt_for(tok, q, []), f["a"]) for r in A for f in r["facts"]
              for k, q in enumerate(f["qs"]) if k != f["held"]]
    text = []
    for r in A + C:
        ids = tok(line(notes[r["nid"]]), add_special_tokens=False)["input_ids"]
        text.append((ids, [-100] + ids[1:]))
    # final: 읽기 재생은 자기 답. final_readk: 읽기 재생은 문장 수만 섞고 답은 9B의 것, 질문은 고쳐 쓴 것
    if args.row in ("qa6_readk_text", "qa10_readk_text", "cov_readk_text"):   # 실험 9: 사실마다 표현이 다른 질문을 넷(qa6, cov) 또는 여덟(qa10) 더 학습한다
        n0 = len(closed)
        exp9 = os.path.join(os.path.dirname(RUN), "exp9")
        for fn in sorted(os.listdir(exp9)):
            if fn.startswith("more_") or (args.row == "qa10_readk_text" and fn.startswith("more2_")):
                for r in jl(os.path.join(exp9, fn)):
                    closed += [qa_ex(prompt_for(tok, q, []), sel[r["nid"]]["facts"][r["k"]]["a"]) for q in r["qs"]]
        if args.row == "cov_readk_text":   # 실험 12: 잠에서 묻지 않던 사실을 더 묻는다
            exp12 = os.path.join(os.path.dirname(RUN), "exp12")
            for fn in sorted(os.listdir(exp12)):
                if fn.startswith("cov_"):
                    for r in jl(os.path.join(exp12, fn)):
                        closed += [qa_ex(prompt_for(tok, q, []), r["a"]) for q in r["qs"]]
        print("closed examples", n0, "->", len(closed), flush=True)
    pool = build_pool(patched if args.row in ("final_readk", "qa6_readk_text", "qa10_readk_text", "cov_readk_text") else None)
    if args.row in ("qa_selfread_text", "final"):
        own = {}
        for f in os.listdir(RUN):
            if f.startswith("selfans_"):
                for r in jl(os.path.join(RUN, f)):
                    own[r["i"]] = r["pred"]
        agree = np.mean([norm(p["a"]) in norm(own[p["i"]]) or norm(own[p["i"]]) in norm(p["a"]) for p in pool if own[p["i"]]])
        print("pool answers by the model itself; overlap with 9B answers %.3f" % agree, flush=True)
        read = [qa_ex(prompt_for(tok, p["q"], p["notes"]), own[p["i"]]) for p in pool if own[p["i"]].strip()]
    else:
        read = [qa_ex(prompt_for(tok, p["q"], p["notes"]), p["a"]) for p in pool]
    n_read = min(len(closed), 4218)   # 읽기 예시 수는 앞 실험들과 같게 둔다
    devA = [it for it in items if it["split"] == "dev" and sel.get(it["ans_notes"][0], {}).get("group") == "A"]
    devB = [it for it in items if it["split"] == "dev" and sel.get(it["ans_notes"][0], {}).get("group") == "B"]

    def dev_scores():
        model.eval()
        with torch.autocast("cuda", dtype=torch.bfloat16):
            pa = generate(model, tok, [prompt_for(tok, it["question"], []) for it in devA], 1)
            pb = generate(model, tok, [prompt_for(tok, it["question"], [line(notes[it["ans_notes"][0]])]) for it in devB], 1)
        model.train()
        acc = lambda its, ps: float(np.mean([norm(it["answer"]) in norm(p) for it, p in zip(its, ps)]))
        return acc(devA, pa), acc(devB, pb)

    total = math.ceil((len(closed) + n_read + len(text)) / args.bs) * args.epochs
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
    log = {"row": args.row, "lr": args.lr, "n_closed": len(closed), "n_read": n_read, "n_text": len(text), "epochs": []}
    print(json.dumps({k: v for k, v in log.items() if k != "epochs"}), "steps", total, flush=True)
    best, t0 = -1.0, time.time()
    model.train()
    for ep in range(1, args.epochs + 1):
        data = closed + rng.sample(read, min(len(read), n_read)) + text
        rng.shuffle(data)
        tot = 0.0
        for s in range(0, len(data), args.bs):
            b = data[s:s + args.bs]
            T = max(len(x) for x, _ in b)
            x = torch.full((len(b), T), pad, dtype=torch.long)
            y = torch.full((len(b), T), -100, dtype=torch.long)
            m = torch.zeros((len(b), T), dtype=torch.long)
            for j, (xi, yi) in enumerate(b):
                x[j, :len(xi)] = torch.tensor(xi)
                y[j, :len(yi)] = torch.tensor(yi)
                m[j, :len(xi)] = 1
            with torch.autocast("cuda", dtype=torch.bfloat16):
                out = model(input_ids=x.cuda(), attention_mask=m.cuda(), labels=y.cuda())
            out.loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            tot += out.loss.item() * len(b)
        rec = {"epoch": ep, "train_loss": tot / len(data), "sec": time.time() - t0}
        if ep % 2 == 0:
            a, b_ = dev_scores()
            rec.update({"dev_closed_A": a, "dev_read_B": b_, "dev_score": (a + b_) / 2})
            if rec["dev_score"] > best:
                best = rec["dev_score"]
                torch.save({k: v.to(torch.bfloat16) if v.is_floating_point() else v
                            for k, v in model.state_dict().items()}, os.path.join(CKPT, out_name + ".pt"))
                log.update({"best_epoch": ep, "best_dev_score": best, "best_dev_closed_A": a, "best_dev_read_B": b_})
        log["epochs"].append(rec)
        print(json.dumps(rec), flush=True)
        json.dump(log, open(os.path.join(RUN, f"train_{out_name}.json"), "w"), indent=1)
    print("train done", json.dumps({k: v for k, v in log.items() if k != "epochs"}), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["selfans", "train"])
    ap.add_argument("--row", default="qa_selfread_text")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    {"selfans": stage_selfans, "train": stage_train}[a.stage](a)
