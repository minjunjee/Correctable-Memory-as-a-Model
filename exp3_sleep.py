#!/usr/bin/env python
"""실험 3: 잠에 읽기와 글의 재생을 넣기.

단계: pick(읽기 재생용 문장 뽑기) -> genqa(사실마다 표현이 다른 질문 셋) -> train --row <이름>
      -> eval --ckpt <이름>(shard) -> surprise --ckpt <이름> -> report
설계와 판정 기준은 docs/exp3-sleep-with-replay.md에 있다.
"""
import argparse, collections, json, math, os, random, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np
import torch

from exp1_wake_write import ROOT, RUN as RUN1, f1, generate, jl, norm, prompt_for, wjl
from exp2_sleep import RUN as RUN2, GEN, SLM, auc, load

RUN = os.path.join(ROOT, "runs", "exp3")
CKPT = os.path.join(ROOT, "ckpt", "exp3")
ROWS = {"qa": (1, 0, 0), "qa_read": (1, 1, 0), "qa_read_text": (1, 1, 1), "read_text": (0, 1, 1),
        "qa_readk_text": (1, 1, 1), "qa_selfread_text": (1, 1, 1),   # 이 둘은 실험 6(exp6_selfreplay.py)의 잠이다
        "qasc_read_text": (1, 1, 1), "final": (1, 1, 1), "final_readk": (1, 1, 1), "qa6_readk_text": (1, 1, 1), "qa10_readk_text": (1, 1, 1), "cov_readk_text": (1, 1, 1),
        "final_readk_s1": (1, 1, 1), "final_readk_s2": (1, 1, 1)}      # final_readk를 seed만 바꿔 반복한 것             # 실험 7(exp7_selfcontained.py)과 마지막 조합
NC = 400


def load_slm(ckpt):
    tok, model = load(SLM)
    if ckpt != "base":
        model.load_state_dict(torch.load(os.path.join(CKPT, ckpt + ".pt"), map_location="cuda"))
    return tok, model.eval()


def line(n):
    return f"{n['title']}: {n['text']}"


# ---------- pick ----------
def stage_pick(args):
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    items = jl(os.path.join(RUN1, "items.jsonl"))
    sel = jl(os.path.join(RUN2, "sel.jsonl"))
    used = {r["nid"] for r in sel} | {j for it in items for j in it["ans_notes"]}
    cand = [n["nid"] for n in notes if n["nid"] not in used and n["n_tok"] >= 12]
    extra = random.Random(3).sample(cand, NC)
    rows = [dict(r) for r in sel] + [{"nid": i, "kind": "replay", "split": "train", "group": "C", "iids": []} for i in extra]
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, "sel.jsonl"), rows)
    print(collections.Counter(r["group"] for r in rows))


# ---------- genqa ----------
# 9B 모델에게 "사실마다 질문 셋"을 한 번에 쓰게 하면 형식을 자주 어겼다(1,570문장 중 698개가 쓸 수 없었다).
# 그래서 두 단계로 나눈다. 사실은 실험 2 방식의 질문·답 쌍에서 답이 서로 다른 것을 4개까지 고르고,
# 질문마다 바꿔 쓴 표현 둘을 따로 만들게 한다.
def para_prompt(tok, q, a):
    u = (f"Question: {q}\nAnswer: {a}\n\n"
         "Rewrite the question in two clearly different wordings. Both rewrites must keep the same meaning, keep every "
         "name that appears in the question, and have the same answer.\n"
         "Output a JSON list with exactly two strings and nothing else.")
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


def parse_para(text, q):
    a, b = text.find("["), text.rfind("]")
    if a < 0 or b <= a:
        return None
    try:
        v = json.loads(text[a:b + 1])
    except Exception:
        return None
    v = [x.strip() for x in v if isinstance(x, str) and x.strip()]
    v = [x for x in dict.fromkeys(v) if norm(x) != norm(q)]
    return v[:2] if len(v) >= 2 else None


@torch.no_grad()
def stage_genqa(args):
    from exp2_sleep import parse_qa, qa_prompt as qa_prompt2
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel = jl(os.path.join(RUN, "sel.jsonl"))[args.shard::args.nshard]
    old = {}
    for f in os.listdir(RUN2):
        if f.startswith("qa_") and f.endswith(".jsonl"):
            for r in jl(os.path.join(RUN2, f)):
                old[r["nid"]] = r["qas"]

    def gen(prompts, max_new, bs):
        outs = [None] * len(prompts)
        order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
        for s in range(0, len(order), bs):
            idx = order[s:s + bs]
            enc = tok([prompts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            y = model.generate(**enc, max_new_tokens=max_new, do_sample=False, pad_token_id=tok.pad_token_id)
            for j, i in enumerate(idx):
                outs[i] = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True)
        return outs

    t0 = time.time()
    need = [r["nid"] for r in sel if r["nid"] not in old]
    for i, text in zip(need, gen([qa_prompt2(tok, notes[i]) for i in need], 300, args.bs)):
        old[i] = parse_qa(text, notes[i])
    print(f"shard {args.shard}: new qa for {len(need)} notes {time.time() - t0:.0f}s", flush=True)
    facts = []
    for r in sel:
        seen = set()
        for qa in old.get(r["nid"], []):
            if norm(qa["a"]) in seen or len(seen) >= 4:
                continue
            seen.add(norm(qa["a"]))
            facts.append((r["nid"], qa["q"], qa["a"]))
    paras = gen([para_prompt(tok, q, a) for _, q, a in facts], 120, 64)
    out = collections.OrderedDict((r["nid"], {"nid": r["nid"], "facts": []}) for r in sel)
    bad = 0
    for (nid, q, a), text in zip(facts, paras):
        v = parse_para(text, q)
        if v is None:
            bad += 1
            continue
        out[nid]["facts"].append({"a": a, "qs": [q] + v})
    wjl(os.path.join(RUN, f"qa_{args.shard}.jsonl"), list(out.values()))
    print(f"shard {args.shard}: facts {len(facts)} unparsed {bad} {time.time() - t0:.0f}s", flush=True)
    print("genqa done", flush=True)


def load_sel():
    sel = {r["nid"]: r for r in jl(os.path.join(RUN, "sel.jsonl"))}
    for f in sorted(os.listdir(RUN)):
        if f.startswith("qa_") and f.endswith(".jsonl"):
            for r in jl(os.path.join(RUN, f)):
                sel[r["nid"]]["facts"] = r["facts"]
    for nid, r in sel.items():
        r.setdefault("facts", [])
        for k, fct in enumerate(r["facts"]):
            fct["held"] = random.Random(nid * 10 + k).randrange(3)
    return sel


# ---------- train ----------
def stage_train(args):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    use_qa, use_read, use_text = ROWS[args.row]
    torch.manual_seed(0)
    rng = random.Random(0)
    tok = AutoTokenizer.from_pretrained(SLM)
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    items = jl(os.path.join(RUN1, "items.jsonl"))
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
    c_facts = [(r["nid"], f) for r in C for f in r["facts"]]
    c_ids = [r["nid"] for r in C]
    n_read = len(closed) if use_qa else len(c_facts)

    def read_examples():
        out = []
        for _ in range(n_read):
            nid, f = rng.choice(c_facts)
            ls = [line(notes[nid])] + [line(notes[j]) for j in rng.sample(c_ids, 2)]
            rng.shuffle(ls)
            out.append(qa_ex(prompt_for(tok, rng.choice(f["qs"]), ls), f["a"]))
        return out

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

    n_per = (len(closed) if use_qa else 0) + (n_read if use_read else 0) + (len(text) if use_text else 0)
    total = math.ceil(n_per / args.bs) * args.epochs
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
    log = {"row": args.row, "lr": args.lr, "n_closed": len(closed) if use_qa else 0, "n_read": n_read if use_read else 0,
           "n_text": len(text) if use_text else 0, "epochs": []}
    print(json.dumps({k: v for k, v in log.items() if k != "epochs"}), "steps", total, "dev", len(devA), len(devB), flush=True)
    os.makedirs(CKPT, exist_ok=True)
    best, t0 = -1.0, time.time()
    model.train()
    for ep in range(1, args.epochs + 1):
        data = (closed if use_qa else []) + (read_examples() if use_read else []) + (text if use_text else [])
        order = list(range(len(data)))
        rng.shuffle(order)
        tot = 0.0
        for s in range(0, len(order), args.bs):
            b = [data[i] for i in order[s:s + args.bs]]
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
                            for k, v in model.state_dict().items()}, os.path.join(CKPT, args.row + ".pt"))
                log.update({"best_epoch": ep, "best_dev_score": best, "best_dev_closed_A": a, "best_dev_read_B": b_})
        log["epochs"].append(rec)
        print(json.dumps(rec), flush=True)
        json.dump(log, open(os.path.join(RUN, f"train_{args.row}.json"), "w"), indent=1)
    print("train done", json.dumps({k: v for k, v in log.items() if k != "epochs"}), flush=True)


# ---------- eval ----------
@torch.no_grad()
def stage_eval(args):
    tok, model = load_slm(args.ckpt)
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    items = jl(os.path.join(RUN1, "items.jsonl"))
    sel = load_sel()
    jobs = []
    for it in items:
        if it["ans_notes"][0] not in sel:
            continue
        jobs.append((f"mq_closed/{it['iid']}", prompt_for(tok, it["question"], [])))
        jobs.append((f"mq_note/{it['iid']}", prompt_for(tok, it["question"], [line(notes[it["ans_notes"][0]])])))
    for nid, r in sorted(sel.items()):
        if r["split"] != "test":
            continue
        for k, f in enumerate(r["facts"]):
            for j, q in enumerate(f["qs"]):
                if r["group"] == "A" or j == f["held"]:
                    jobs.append((f"gen/{nid}/{k}/{j}", prompt_for(tok, q, [])))
    if args.only:
        jobs = [j for j in jobs if j[0].startswith(args.only)]
    jobs = jobs[args.shard::args.nshard]
    path = os.path.join(RUN, f"preds_{args.ckpt}_{args.only}{args.shard}.jsonl")
    out, t0 = [], time.time()
    for s in range(0, len(jobs), 300):
        chunk = jobs[s:s + 300]
        preds = generate(model, tok, [p for _, p in chunk], 1)
        out += [{"key": k, "pred": p} for (k, _), p in zip(chunk, preds)]
        wjl(path, out)
        print(f"eval {args.ckpt} shard {args.shard}: {len(out)}/{len(jobs)} {time.time() - t0:.0f}s", flush=True)
    print("eval done", flush=True)


# ---------- surprise ----------
@torch.no_grad()
def stage_surprise(args):
    tok, model = load_slm(args.ckpt)
    paras = jl(os.path.join(RUN1, "paras.jsonl"))
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel = [r for r in jl(os.path.join(RUN, "sel.jsonl")) if r["group"] in "AB"]
    want = collections.defaultdict(list)
    for r in sel:
        want[notes[r["nid"]]["pid"]].append(notes[r["nid"]])
    pids = sorted(want, key=lambda p: paras[p]["n_tok"])
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    res = {}
    for s in range(0, len(pids), 16):
        idx = pids[s:s + 16]
        encs = [tok(paras[p]["title"] + "\n" + paras[p]["text"], add_special_tokens=False)["input_ids"][:512] for p in idx]
        T = max(len(e) for e in encs)
        x = torch.full((len(idx), T), pad, dtype=torch.long)
        m = torch.zeros((len(idx), T), dtype=torch.long)
        for j, e in enumerate(encs):
            x[j, :len(e)] = torch.tensor(e)
            m[j, :len(e)] = 1
        x, m = x.cuda(), m.cuda()
        out = model(input_ids=x, attention_mask=m)
        lp = torch.log_softmax(out.logits[:, :-1].float(), -1).gather(2, x[:, 1:, None])[..., 0]
        st = torch.zeros_like(x, dtype=torch.float32)
        st[:, 1:] = -lp
        for j, p in enumerate(idx):
            for n in want[p]:
                res[n["nid"]] = float(st[j, n["a"]:n["b"]].mean())
        del out, lp
    json.dump(res, open(os.path.join(RUN, f"surp_{args.ckpt}.json"), "w"))
    print("surprise done", len(res), flush=True)


# ---------- report ----------
def stage_report(args):
    items = jl(os.path.join(RUN1, "items.jsonl"))
    sel = load_sel()
    base = {}
    for key, name in (("mq_closed", "closed"), ("mq_note", "gold_note")):
        for r in jl(os.path.join(RUN1, "preds", name + ".jsonl")):
            base[f"{key}/{r['iid']}"] = r["pred"]
    P = {"base": base}
    for row in ROWS:
        d = {}
        import re
        for f in os.listdir(RUN):
            if re.fullmatch(rf"preds_{row}_(mq)?\d+\.jsonl", f):   # qa가 qa_read의 파일까지 읽지 않도록 이름을 정확히 맞춘다
                for r in jl(os.path.join(RUN, f)):
                    d[r["key"]] = r["pred"]
        if d:
            P[row] = d
    S = {m: json.load(open(os.path.join(RUN, f"surp_{m}.json"))) for m in P if os.path.exists(os.path.join(RUN, f"surp_{m}.json"))}
    test = [it for it in items if it["split"] == "test" and it["ans_notes"][0] in sel]
    grp = np.array([sel[it["ans_notes"][0]]["group"] for it in test])
    isA, isB = grp == "A", grp == "B"
    by_q = collections.defaultdict(list)
    for k, it in enumerate(test):
        by_q[it["qi"]].append(k)
    qis = sorted(by_q)
    rng = np.random.RandomState(0)
    boots = [np.concatenate([by_q[q] for q in rng.choice(qis, len(qis))]) for _ in range(args.boot)]

    def ci(fn):
        b = [v for v in (fn(x) for x in boots) if v == v]
        if not b:
            return [float("nan")] * 3
        return [fn(np.arange(len(test))), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]

    def mo(vals, mask):
        vals = np.asarray(vals, float)
        return lambda x: float(vals[x][mask[x]].mean()) if mask[x].any() else float("nan")

    mq = lambda m, key: np.array([float(norm(it["answer"]) in norm(P[m][f"{key}/{it['iid']}"])) for it in test])
    res = {"n_test_items": len(test), "n_A": int(isA.sum()), "n_B": int(isB.sum()), "rows": {}}
    V = {m: {k: mq(m, k) for k in ("mq_closed", "mq_note")} for m in P}
    for m in P:
        r = {}
        for key in ("mq_closed", "mq_note"):
            r[f"{key}_A"] = ci(mo(V[m][key], isA))
            r[f"{key}_B"] = ci(mo(V[m][key], isB))
            if m != "base":
                r[f"{key}_gain_A"] = ci(mo(V[m][key] - V["base"][key], isA))
                r[f"{key}_gain_B"] = ci(mo(V[m][key] - V["base"][key], isB))
        if m != "base":
            g = collections.defaultdict(list)
            for nid, s in sel.items():
                if s["split"] != "test" or s["group"] not in "AB":
                    continue
                for k, f in enumerate(s["facts"]):
                    for j in range(3):
                        key = f"gen/{nid}/{k}/{j}"
                        if key in P[m]:
                            kind = "B" if s["group"] == "B" else ("held" if j == f["held"] else "train")
                            g[kind].append(float(f1(P[m][key], f["a"]) >= 0.5))
            r["gen"] = {k: [float(np.mean(v)), len(v)] for k, v in g.items()}
            if m in S and "base" in S:
                dA = [S["base"][str(n)] - S[m][str(n)] for n, s in sel.items() if s["split"] == "test" and s["group"] == "A"]
                dB = [S["base"][str(n)] - S[m][str(n)] for n, s in sel.items() if s["split"] == "test" and s["group"] == "B"]
                r["surprise"] = {"drop_A": float(np.mean(dA)), "drop_B": float(np.mean(dB)), "auc": auc(dA, dB)}
            # 빼 둔 질문이 굳었는지를 알려 주는가: MuSiQue 답과 겹치는 사실만
            held_ok, train_ok, has = np.zeros(len(test), bool), np.zeros(len(test), bool), np.zeros(len(test), bool)
            has_gen = any(k.startswith("gen/") for k in P[m])
            for i, it in enumerate(test):
                nid = it["ans_notes"][0]
                if sel[nid]["group"] != "A" or not has_gen:
                    continue
                cands = [(f1(f["a"], it["answer"]), k) for k, f in enumerate(sel[nid]["facts"])]
                cands = [c for c in cands if c[0] >= 0.5]
                if not cands:
                    continue
                k = max(cands)[1]
                f = sel[nid]["facts"][k]
                ok = lambda j: f1(P[m][f"gen/{nid}/{k}/{j}"], f["a"]) >= 0.5
                has[i] = True
                held_ok[i] = ok(f["held"])
                train_ok[i] = all(ok(j) for j in range(3) if j != f["held"])
            c = V[m]["mq_closed"]
            r["fact_level"] = {
                "n_matched": int(has.sum()),
                "n_held_ok": int((has & held_ok).sum()), "n_train_ok": int((has & train_ok).sum()),
                "acc_matched": ci(mo(c, has)),
                "acc_if_held_ok": ci(mo(c, has & held_ok)), "acc_if_held_wrong": ci(mo(c, has & ~held_ok)),
                "acc_if_train_ok": ci(mo(c, has & train_ok)),
                "held_ok_minus_wrong": ci(lambda x: (c[x][(has & held_ok)[x]].mean() - c[x][(has & ~held_ok)[x]].mean())
                                          if (has & held_ok)[x].any() and (has & ~held_ok)[x].any() else float("nan")),
                "held_ok_minus_train_ok": ci(lambda x: (c[x][(has & held_ok)[x]].mean() - c[x][(has & train_ok)[x]].mean())
                                             if (has & held_ok)[x].any() and (has & train_ok)[x].any() else float("nan")),
                "read_acc_matched": ci(mo(V[m]["mq_note"], has)),
            }
            lg = os.path.join(RUN, f"train_{m}.json")
            if os.path.exists(lg):
                r["train"] = {k: v for k, v in json.load(open(lg)).items() if k != "epochs"}
        res["rows"][m] = r
    for a, b in (("qa_read_text", "qa_read"), ("qa_read", "qa")):
        if a in V and b in V:
            res[f"closed_A_{a}-minus-{b}"] = ci(mo(V[a]["mq_closed"] - V[b]["mq_closed"], isA))
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", "exp3.json"), "w"), indent=1)
    pct = lambda t: f"{100 * t[0]:.1f} [{100 * t[1]:.1f}, {100 * t[2]:.1f}]"
    print(f"test items {len(test)} (A {res['n_A']}, B {res['n_B']})")
    for m, r in res["rows"].items():
        print("==", m)
        for k, v in r.items():
            if isinstance(v, list):
                print(f"  {k:20s} {pct(v)}")
        for k in ("gen", "surprise", "train"):
            if k in r:
                print(" ", k, json.dumps(r[k]))
        if "fact_level" in r:
            fl = r["fact_level"]
            print("  fact_level", {k: (pct(v) if isinstance(v, list) else v) for k, v in fl.items()})
    for k, v in res.items():
        if k.startswith("closed_A_"):
            print(k, pct(v))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["pick", "genqa", "train", "eval", "surprise", "report"])
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--row", default="qa")
    ap.add_argument("--ckpt", default="base")
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    {"pick": stage_pick, "genqa": stage_genqa, "train": stage_train, "eval": stage_eval,
     "surprise": stage_surprise, "report": stage_report}[a.stage](a)
