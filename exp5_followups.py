#!/usr/bin/env python
"""실험 5: 정정 PoC의 후속 확인 셋.

gate   : 첫 잠 뒤의 쓰기 단계가 문장을 "이미 아는 것 / 값이 바뀐 것 / 처음 보는 것"으로 가르는가 (forward만)
both   : 저장소에 옛 문장과 새 문장이 함께 있으면 어느 값으로 답하는가
seq    : 정정이 세 번에 나눠 와도 버티는가 (train --round r, eval --round r)
설계와 판정 기준은 docs/exp5-followups.md에 있다.
"""
import argparse, collections, json, math, os, random, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np
import torch

from exp1_wake_write import ROOT, RUN as RUN1, f1, generate, jl, norm, prompt_for, wjl
from exp2_sleep import SLM, load
from exp3_sleep import line
from exp4_correct import CKPT as CKPT4, ckpt_path, load_all, load_slm

RUN = os.path.join(ROOT, "runs", "exp5" if os.environ.get("CMM_SUITE", "v1") == "v1" else "exp5_v2")
CK5 = os.path.join(ROOT, "ckpt_home", "exp5" if os.environ.get("CMM_SUITE", "v1") == "v1" else "exp5_v2")   # /data가 거의 차서 이 실험의 checkpoint는 홈 쪽에 둔다
NR = 3


# ---------- gate ----------
@torch.no_grad()
def stage_gate(args):
    tok, model = load_slm("M1")
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel, corr = load_all()
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    rows = []
    for n, r in sel.items():
        if r["group"] == "A" and n in corr:
            rows.append((n, "changed", r["split"], f"{notes[n]['title']}: {corr[n]['new_text']}"))
        elif r["group"] == "A":
            rows.append((n, "known", r["split"], line(notes[n])))
        elif r["group"] == "B":
            rows.append((n, "new", r["split"], line(notes[n])))
    feats = []
    for s in range(0, len(rows), 32):
        ids = [tok(t, add_special_tokens=False)["input_ids"] for *_, t in rows[s:s + 32]]
        T = max(len(i) for i in ids)
        x = torch.full((len(ids), T), pad, dtype=torch.long)
        m = torch.zeros((len(ids), T), dtype=torch.long)
        for j, i in enumerate(ids):
            x[j, :len(i)] = torch.tensor(i)
            m[j, :len(i)] = 1
        x, m = x.cuda(), m.cuda()
        p = torch.softmax(model(input_ids=x, attention_mask=m).logits[:, :-1].float(), -1)
        top, arg = p.max(-1)
        wrong = (arg != x[:, 1:])
        surp = -torch.log(p.gather(2, x[:, 1:, None])[..., 0])
        for j, i in enumerate(ids):
            L = len(i) - 1
            feats.append({"nid": rows[s + j][0], "label": rows[s + j][1], "split": rows[s + j][2],
                          "surprise": float(surp[j, :L].mean()), "max_surprise": float(surp[j, :L].max()),
                          "confident_error": float((top[j, :L] * wrong[j, :L]).max())})
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, "gate_feats.jsonl"), feats)
    dev = [f for f in feats if f["split"] == "dev"]
    test = [f for f in feats if f["split"] == "test"]

    def classify(f, t1, t2, key):
        if f["surprise"] > t1:
            return "new"
        return "changed" if f[key] > t2 else "known"

    best = None
    for key in ("confident_error", "max_surprise"):
        for t1 in np.linspace(0.3, 4.0, 38):
            for t2 in (np.linspace(0.3, 0.99, 24) if key == "confident_error" else np.linspace(1.0, 12.0, 45)):
                acc = np.mean([classify(f, t1, t2, key) == f["label"] for f in dev])
                if best is None or acc > best[0]:
                    best = (float(acc), float(t1), float(t2), key)
    _, t1, t2, key = best
    conf = collections.Counter((f["label"], classify(f, t1, t2, key)) for f in test)
    labels = ["known", "changed", "new"]
    res = {"rule": f"surprise > {t1:.2f} -> new; else {key} > {t2:.2f} -> changed; else known",
           "dev_accuracy": best[0], "n_dev": len(dev), "n_test": len(test),
           "test_accuracy": float(np.mean([classify(f, t1, t2, key) == f["label"] for f in test])),
           "test_confusion": {a: {b: conf[(a, b)] for b in labels} for a in labels},
           "mean_surprise": {a: float(np.mean([f["surprise"] for f in test if f["label"] == a])) for a in labels}}
    json.dump(res, open(os.path.join(RUN, "gate.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


# ---------- both ----------
@torch.no_grad()
def stage_both(args):
    tok, model = load_slm(args.ckpt)
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel, corr = load_all()
    rng = random.Random(5)
    jobs = []
    for n, c in sorted(corr.items()):
        if sel[n]["split"] != "test":
            continue
        f = sel[n]["facts"][c["k"]]
        q = f["qs"][f["held"]]
        old, new = line(notes[n]), f"{notes[n]['title']}: {c['new_text']}"
        ls = [old, new]
        rng.shuffle(ls)
        jobs.append((f"both/{n}", prompt_for(tok, q, ls)))
        jobs.append((f"old_first/{n}", prompt_for(tok, q, [old, new])))
        jobs.append((f"new_first/{n}", prompt_for(tok, q, [new, old])))
        jobs.append((f"new_only/{n}", prompt_for(tok, q, [new])))
        jobs.append((f"old_only/{n}", prompt_for(tok, q, [old])))
    preds = generate(model, tok, [p for _, p in jobs], 1)
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, f"both_{args.ckpt}.jsonl"), [{"key": k, "pred": p} for (k, _), p in zip(jobs, preds)])
    out = {}
    for kind in ("new_only", "old_only", "both", "old_first", "new_first"):
        new, old = [], []
        for (k, _), p in zip(jobs, preds):
            if k.startswith(kind + "/"):
                n = int(k.split("/")[1])
                new.append(f1(p, corr[n]["new"]) >= 0.5)
                old.append(f1(p, corr[n]["old"]) >= 0.5)
        out[kind] = {"new_value": float(np.mean(new)), "old_value": float(np.mean(old)), "n": len(new)}
    json.dump(out, open(os.path.join(RUN, f"both_{args.ckpt}.json"), "w"), indent=1)
    print(args.ckpt, json.dumps(out))


# ---------- seq: 정정이 세 번에 나눠 온다 ----------
def rounds(corr):
    ns = sorted(corr)
    random.Random(6).shuffle(ns)
    return {n: i % NR for i, n in enumerate(ns)}      # 문장 -> 몇 번째 묶음에서 고쳐지는가 (0, 1, 2)


def seq_name(tag, r):
    return f"seq_{tag}_r{r}"


def stage_train(args):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(0)
    rng = random.Random(100 + args.round)
    tok = AutoTokenizer.from_pretrained(SLM)
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
    init = ckpt_path("M1") if args.round == 0 else os.path.join(CK5, seq_name(args.tag, args.round - 1) + ".pt")
    sd = torch.load(init, map_location="cuda")
    model.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in sd.items()})
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel, corr = load_all()
    rd = rounds(corr)
    A = [r for r in sel.values() if r["group"] == "A" and r["facts"]]
    C = [r for r in sel.values() if r["group"] == "C" and r["facts"]]
    end = tok.convert_tokens_to_ids("<|im_end|>")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id

    def qa_ex(prompt, ans):
        p = tok(prompt, add_special_tokens=False)["input_ids"]
        t = tok(ans, add_special_tokens=False)["input_ids"] + [end]
        return p + t, [-100] * len(p) + t

    def text_ex(s):
        ids = tok(s, add_special_tokens=False)["input_ids"]
        return ids, [-100] + ids[1:]

    fixed, kept = [], []   # 이번 묶음에서 고치는 사실 / 지금까지의 참값을 그대로 둘 사실
    for r in A:
        n = r["nid"]
        for k, f in enumerate(r["facts"]):
            is_c = n in corr and corr[n]["k"] == k
            when = rd[n] if is_c else None
            if is_c and when > args.round:
                truth = f["a"]          # 아직 정정이 오지 않았다
            elif is_c:
                truth = corr[n]["new"]
            else:
                truth = f["a"]
            for j, q in enumerate(f["qs"]):
                if j != f["held"]:
                    (fixed if (is_c and when == args.round) else kept).append(qa_ex(prompt_for(tok, q, []), truth))
    c_facts = [(r["nid"], f) for r in C for f in r["facts"]]
    c_ids = [r["nid"] for r in C]
    c_text = [text_ex(line(notes[i])) for i in c_ids]
    new_text = [text_ex(f"{notes[n]['title']}: {corr[n]['new_text']}") for n in corr if rd[n] == args.round]

    def read_examples(n):
        out = []
        for _ in range(n):
            nid, f = rng.choice(c_facts)
            ls = [line(notes[nid])] + [line(notes[j]) for j in rng.sample(c_ids, 2)]
            rng.shuffle(ls)
            out.append(qa_ex(prompt_for(tok, rng.choice(f["qs"]), ls), f["a"]))
        return out

    def epoch_data():
        if args.tag == "noreplay":
            return list(fixed)
        return (fixed + rng.sample(kept, min(len(kept), 2 * len(fixed))) + read_examples(len(fixed))
                + new_text + rng.sample(c_text, min(len(c_text), len(new_text))))

    total = math.ceil(len(epoch_data()) / args.bs) * args.epochs
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
    print(json.dumps({"tag": args.tag, "round": args.round, "n_fixed": len(fixed), "steps": total}), flush=True)
    model.train()
    t0, seen = time.time(), 0
    for ep in range(args.epochs):
        data = epoch_data()
        rng.shuffle(data)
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
            seen += len(b)
    os.makedirs(RUN, exist_ok=True)
    os.makedirs(CK5, exist_ok=True)
    name = seq_name(args.tag, args.round)
    torch.save({k: v.to(torch.bfloat16) if v.is_floating_point() else v for k, v in model.state_dict().items()},
               os.path.join(CK5, name + ".pt"))
    json.dump({"examples_seen": seen, "train_seconds": time.time() - t0, "n_fixed": len(fixed)},
              open(os.path.join(RUN, f"train_{name}.json"), "w"))
    print("train done", flush=True)


@torch.no_grad()
def stage_eval(args):
    name = seq_name(args.tag, args.round)
    tok, model = load(SLM)
    model.load_state_dict(torch.load(os.path.join(CK5, name + ".pt"), map_location="cuda"))
    model.eval()
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    items = jl(os.path.join(RUN1, "items.jsonl"))
    sel, corr = load_all()
    rd = rounds(corr)
    rng = random.Random(7)
    jobs, kept = [], []
    for n, r in sorted(sel.items()):
        if r["split"] != "test" or r["group"] != "A":
            continue
        for k, f in enumerate(r["facts"]):
            h = f["qs"][f["held"]]
            if n in corr and corr[n]["k"] == k:
                jobs.append((f"fix/{rd[n]}/{n}", prompt_for(tok, h, [])))
            else:
                kept.append((f"kept/{n}/{k}", prompt_for(tok, h, [])))
    jobs += rng.sample(kept, 300)
    b_items = [it for it in items if it["split"] == "test" and sel.get(it["ans_notes"][0], {}).get("group") == "B"]
    for it in rng.sample(b_items, 120):
        jobs.append((f"read/{it['iid']}", prompt_for(tok, it["question"], [line(notes[it["ans_notes"][0]])])))
    preds = generate(model, tok, [p for _, p in jobs], 1)
    it_by = {it["iid"]: it for it in items}
    out = collections.defaultdict(list)
    for (key, _), p in zip(jobs, preds):
        kind, a, b = key.split("/")[0], key.split("/")[1], key.split("/")[-1]
        if kind == "fix":
            n = int(b)
            tag = "past" if int(a) <= args.round else "future"
            out[f"{tag}_new"].append(f1(p, corr[n]["new"]) >= 0.5)
            out[f"{tag}_old"].append(f1(p, corr[n]["old"]) >= 0.5)
            if int(a) == 0:
                out["first_round_new"].append(f1(p, corr[n]["new"]) >= 0.5)
        elif kind == "kept":
            n, k = int(key.split("/")[1]), int(key.split("/")[2])
            out["kept"].append(f1(p, sel[n]["facts"][k]["a"]) >= 0.5)
        else:
            out["read_B"].append(norm(it_by[int(a)]["answer"]) in norm(p))
    res = {k: [float(np.mean(v)), len(v)] for k, v in out.items()}
    json.dump(res, open(os.path.join(RUN, f"eval_{name}.json"), "w"), indent=1)
    print(name, json.dumps(res), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["gate", "both", "train", "eval"])
    ap.add_argument("--ckpt", default="M1")
    ap.add_argument("--tag", default="replay")
    ap.add_argument("--round", type=int, default=0)
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--epochs", type=int, default=4)
    a = ap.parse_args()
    {"gate": stage_gate, "both": stage_both, "train": stage_train, "eval": stage_eval}[a.stage](a)
