#!/usr/bin/env python
"""실험 2: 잠 한 번, 그리고 내보내는 기준.

단계: pick(문장 고르기와 반 나누기) -> genqa(9B가 질문과 답 만들기, shard) -> train(0.8B fine-tuning, lr마다)
      -> eval(문장 없이 묻기, shard) -> surprise(문장을 다시 읽혀 surprise 재기) -> report
설계와 판정 기준은 docs/exp2-first-sleep.md에 있다.
"""
import argparse, collections, json, math, os, random, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np
import torch

from exp1_wake_write import ROOT, RUN as RUN1, f1, generate, jl, norm, prompt_for, wjl

RUN = os.path.join(ROOT, "runs", "exp2")
CKPT = os.path.join(ROOT, "ckpt", "exp2")
SLM, GEN, NQA = "Qwen/Qwen3.5-0.8B", "Qwen/Qwen3.5-9B", 5


def load(mid, dtype=torch.bfloat16):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(mid)
    model = AutoModelForCausalLM.from_pretrained(mid, dtype=dtype, device_map="cuda")
    return tok, model


def load_slm(ckpt):
    tok, model = load(SLM)
    if ckpt != "base":
        sd = torch.load(os.path.join(CKPT, ckpt + ".pt"), map_location="cuda")
        model.load_state_dict(sd)
    return tok, model.eval()


# ---------- pick ----------
def stage_pick(args):
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    items = jl(os.path.join(RUN1, "items.jsonl"))
    rng = random.Random(0)
    fact = collections.OrderedDict()
    for it in items:
        fact.setdefault(it["ans_notes"][0], []).append(it)
    all_ans = {j for it in items for j in it["ans_notes"]}
    cand = [n["nid"] for n in notes if n["nid"] not in all_ans and n["n_tok"] >= 12]
    filler = rng.sample(cand, len(fact))
    rows = []
    for nid, its in fact.items():
        split = "test" if any(i["split"] == "test" for i in its) else "dev"
        rows.append({"nid": nid, "kind": "fact", "split": split, "iids": [i["iid"] for i in its]})
    n_test = sum(r["split"] == "test" for r in rows)
    for k, nid in enumerate(filler):
        rows.append({"nid": nid, "kind": "filler", "split": "test" if k < n_test else "dev", "iids": []})
    strata = collections.defaultdict(list)
    for r in rows:
        strata[(r["kind"], r["split"])].append(r)
    for key in sorted(strata):
        rs = strata[key]
        rng.shuffle(rs)
        for k, r in enumerate(rs):
            r["group"] = "A" if k % 2 == 0 else "B"
    rows.sort(key=lambda r: r["nid"])
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, "sel.jsonl"), rows)
    print(json.dumps({f"{k[0]}_{k[1]}_{g}": sum(r["group"] == g for r in v) for k, v in sorted(strata.items()) for g in "AB"}))


# ---------- genqa ----------
def qa_prompt(tok, n):
    u = (f"Passage title: {n['title']}\nSentence: {n['text']}\n\n"
         f"Write {NQA} different question-answer pairs about facts stated in this sentence.\n"
         "Rules:\n"
         "- Each question must be understandable without seeing the sentence: name the people, places and things "
         "explicitly, and never write \"this sentence\", \"the passage\" or pronouns such as \"he\" or \"it\".\n"
         "- Each answer must be as short as possible (at most 6 words) and copied from the sentence.\n"
         "- Ask about different facts or phrase the questions differently.\n"
         "Output exactly one JSON object per line, like {\"q\": \"...\", \"a\": \"...\"}, and nothing else.")
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


def parse_qa(text, note):
    src = norm(note["title"] + " " + note["text"])
    out, seen = [], set()
    for line in text.splitlines():
        a, b = line.find("{"), line.rfind("}")
        if a < 0 or b <= a:
            continue
        try:
            d = json.loads(line[a:b + 1])
        except Exception:
            continue
        q, ans = d.get("q"), d.get("a")
        if not isinstance(q, str) or not isinstance(ans, str) or not q.strip() or not norm(ans):
            continue
        if norm(ans) not in src or norm(q) in seen:
            continue
        seen.add(norm(q))
        out.append({"q": q.strip(), "a": ans.strip()})
    return out[:NQA]


@torch.no_grad()
def stage_genqa(args):
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel = jl(os.path.join(RUN, "sel.jsonl"))[args.shard::args.nshard]
    path = os.path.join(RUN, f"qa_{args.shard}.jsonl")
    done = {r["nid"]: r for r in jl(path)} if os.path.exists(path) else {}
    todo = [r["nid"] for r in sel if r["nid"] not in done]
    todo.sort(key=lambda i: notes[i]["n_tok"])
    t0 = time.time()
    for s in range(0, len(todo), args.bs):
        ids = todo[s:s + args.bs]
        enc = tok([qa_prompt(tok, notes[i]) for i in ids], return_tensors="pt", padding=True,
                  add_special_tokens=False).to("cuda")
        y = model.generate(**enc, max_new_tokens=300, do_sample=False, pad_token_id=tok.pad_token_id)
        for j, i in enumerate(ids):
            text = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            done[i] = {"nid": i, "qas": parse_qa(text, notes[i]), "raw": text}
        wjl(path, list(done.values()))
        print(f"genqa shard {args.shard}: {s + len(ids)}/{len(todo)} {time.time() - t0:.0f}s", flush=True)
    print("genqa done", flush=True)


def load_qa():
    """문장마다 질문 목록과, 잔 문장에서 빼 둘 질문의 번호."""
    sel = {r["nid"]: r for r in jl(os.path.join(RUN, "sel.jsonl"))}
    qa = {}
    for f in sorted(os.listdir(RUN)):
        if f.startswith("qa_") and f.endswith(".jsonl"):
            for r in jl(os.path.join(RUN, f)):
                qa[r["nid"]] = r["qas"]
    for nid, r in sel.items():
        qs = qa.get(nid, [])
        r["qas"] = qs
        r["held"] = random.Random(nid).randrange(len(qs)) if len(qs) >= 3 else None
    return sel


# ---------- train ----------
def chat(tok, q):
    return prompt_for(tok, q, [])


def stage_train(args):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(0)
    random.seed(0)
    tok = AutoTokenizer.from_pretrained(SLM)
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
    sel = load_qa()
    items = jl(os.path.join(RUN1, "items.jsonl"))
    pairs = []
    for nid, r in sel.items():
        if r["group"] == "A" and r["held"] is not None:
            pairs += [(q["q"], q["a"]) for k, q in enumerate(r["qas"]) if k != r["held"]]
    dev = [it for it in items if it["split"] == "dev" and sel.get(it["ans_notes"][0], {}).get("group") == "A"
           and sel[it["ans_notes"][0]]["held"] is not None]
    end = tok.convert_tokens_to_ids("<|im_end|>")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    data = []
    for q, a in pairs:
        p = tok(chat(tok, q), add_special_tokens=False)["input_ids"]
        t = tok(a, add_special_tokens=False)["input_ids"] + [end]
        data.append((p + t, [-100] * len(p) + t))
    steps_per = math.ceil(len(data) / args.bs)
    total = steps_per * args.epochs
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
    log = {"lr": args.lr, "n_pairs": len(data), "n_dev_items": len(dev), "epochs": []}
    os.makedirs(CKPT, exist_ok=True)
    best = -1.0

    def dev_acc():
        model.eval()
        with torch.autocast("cuda", dtype=torch.bfloat16):
            preds = generate(model, tok, [chat(tok, it["question"]) for it in dev], 1)
        tok.padding_side = "right"
        model.train()
        return float(np.mean([norm(it["answer"]) in norm(p) for it, p in zip(dev, preds)]))

    print(f"pairs {len(data)} dev items {len(dev)} steps {total}", flush=True)
    model.train()
    step, t0 = 0, time.time()
    for ep in range(1, args.epochs + 1):
        order = list(range(len(data)))
        random.shuffle(order)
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
            step += 1
        rec = {"epoch": ep, "train_loss": tot / len(data), "sec": time.time() - t0}
        if ep % 2 == 0:
            rec["dev_acc"] = dev_acc()
            if rec["dev_acc"] > best:
                best = rec["dev_acc"]
                torch.save({k: v.to(torch.bfloat16) if v.is_floating_point() else v
                            for k, v in model.state_dict().items()}, os.path.join(CKPT, args.tag + ".pt"))
                log["best_epoch"], log["best_dev_acc"] = ep, best
        log["epochs"].append(rec)
        print(json.dumps(rec), flush=True)
        json.dump(log, open(os.path.join(RUN, f"train_{args.tag}.json"), "w"), indent=1)
    print("train done", json.dumps({k: v for k, v in log.items() if k != "epochs"}), flush=True)


# ---------- eval ----------
@torch.no_grad()
def stage_eval(args):
    tok, model = load_slm(args.ckpt)
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    items = jl(os.path.join(RUN1, "items.jsonl"))
    sel = load_qa()
    line = lambda n: f"{n['title']}: {n['text']}"
    jobs = []
    for it in items:
        jobs.append((f"mq_closed/{it['iid']}", chat(tok, it["question"])))
        jobs.append((f"mq_note/{it['iid']}", prompt_for(tok, it["question"], [line(notes[it["ans_notes"][0]])])))
    for nid, r in sorted(sel.items()):
        for k, q in enumerate(r["qas"]):
            jobs.append((f"gen/{nid}/{k}", chat(tok, q["q"])))
    if args.only:
        jobs = [j for j in jobs if j[0].startswith(args.only)]
    jobs = jobs[args.shard::args.nshard]
    path = os.path.join(RUN, f"preds_{args.ckpt}_{args.shard}.jsonl")
    out, t0 = [], time.time()
    for s in range(0, len(jobs), 500):
        chunk = jobs[s:s + 500]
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
    sel = jl(os.path.join(RUN, "sel.jsonl"))
    want = collections.defaultdict(list)
    for r in sel:
        want[notes[r["nid"]]["pid"]].append(notes[r["nid"]])
    pids = sorted(want, key=lambda p: paras[p]["n_tok"])
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    res = {}
    for s in range(0, len(pids), 32):
        idx = pids[s:s + 32]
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
                seg = st[j, n["a"]:n["b"]]
                res[n["nid"]] = {"mean": seg.mean().item(), "max": seg.max().item()}
    json.dump(res, open(os.path.join(RUN, f"surp_{args.ckpt}.json"), "w"))
    print("surprise done", len(res), flush=True)


# ---------- report ----------
def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    allv = np.concatenate([pos, neg])
    ranks = allv.argsort().argsort().astype(float) + 1
    # 같은 값은 평균 순위로
    for v in np.unique(allv):
        mk = allv == v
        ranks[mk] = ranks[mk].mean()
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def stage_report(args):
    items = jl(os.path.join(RUN1, "items.jsonl"))
    sel = load_qa()

    def preds(ckpt):
        d = {}
        for f in os.listdir(RUN):
            if f.startswith(f"preds_{ckpt}_"):
                for r in jl(os.path.join(RUN, f)):
                    d[r["key"]] = r["pred"]
        return d

    P = {"base": preds("base"), "sleep": preds(args.ckpt)}
    if not any(k.startswith("mq_") for k in P["base"]):  # 잠 전의 MuSiQue 답은 실험 1에서 가져온다
        for key, name in (("mq_closed", "closed"), ("mq_note", "gold_note")):
            for r in jl(os.path.join(RUN1, "preds", name + ".jsonl")):
                P["base"][f"{key}/{r['iid']}"] = r["pred"]
    S = {"base": json.load(open(os.path.join(RUN, "surp_base.json"))),
         "sleep": json.load(open(os.path.join(RUN, f"surp_{args.ckpt}.json")))}
    test = [it for it in items if it["split"] == "test" and it["ans_notes"][0] in sel
            and sel[it["ans_notes"][0]]["held"] is not None]
    grp = lambda it: sel[it["ans_notes"][0]]["group"]
    mq = lambda m, key, it: float(norm(it["answer"]) in norm(P[m][f"{key}/{it['iid']}"]))
    by_q = collections.defaultdict(list)
    for k, it in enumerate(test):
        by_q[it["qi"]].append(k)
    qis = sorted(by_q)
    rng = np.random.RandomState(0)
    boots = [np.concatenate([by_q[q] for q in rng.choice(qis, len(qis))]) for _ in range(args.boot)]

    def ci(fn):  # fn: 문항 번호 배열 -> 값
        m = fn(np.arange(len(test)))
        b = [fn(x) for x in boots]
        b = [v for v in b if v == v]
        return [m, float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]

    def mean_over(vals, mask):
        vals, mask = np.asarray(vals, float), np.asarray(mask, bool)
        return lambda x: float(vals[x][mask[x]].mean()) if mask[x].any() else float("nan")

    isA = np.array([grp(it) == "A" for it in test])
    res = {"ckpt": args.ckpt, "n_test_items": len(test), "n_A": int(isA.sum()), "n_B": int((~isA).sum())}
    # 1. 잠이 통하는가, 4. 읽기가 유지되는가
    for key in ("mq_closed", "mq_note"):
        for m in ("base", "sleep"):
            v = [mq(m, key, it) for it in test]
            res[f"{key}_{m}_A"] = ci(mean_over(v, isA))
            res[f"{key}_{m}_B"] = ci(mean_over(v, ~isA))
        d = np.array([mq("sleep", key, it) for it in test]) - np.array([mq("base", key, it) for it in test])
        res[f"{key}_gain_A"] = ci(mean_over(d, isA))
        res[f"{key}_gain_B"] = ci(mean_over(d, ~isA))
    # 만든 질문
    gen = {m: collections.defaultdict(list) for m in P}
    for nid, r in sel.items():
        if r["split"] != "test" or r["held"] is None:
            continue
        for k, q in enumerate(r["qas"]):
            kind = "B" if r["group"] == "B" else ("held" if k == r["held"] else "train")
            for m in P:
                if f"gen/{nid}/{k}" in P[m]:
                    gen[m][kind].append(float(f1(P[m][f"gen/{nid}/{k}"], q["a"]) >= 0.5))
    res["gen"] = {m: {k: [float(np.mean(v)), len(v)] for k, v in gen[m].items()} for m in gen}
    # 3. surprise가 잔 문장을 가르는가
    dA, dB = [], []
    for nid, r in sel.items():
        if r["split"] == "test" and r["held"] is not None and str(nid) in S["base"]:
            d = S["base"][str(nid)]["mean"] - S["sleep"][str(nid)]["mean"]
            (dA if r["group"] == "A" else dB).append(d)
    res["surprise_drop"] = {"A_mean": float(np.mean(dA)), "B_mean": float(np.mean(dB)), "auc": auc(dA, dB),
                            "n_A": len(dA), "n_B": len(dB)}
    # 2. 내보내는 기준
    corr = lambda nid, k: f1(P["sleep"][f"gen/{nid}/{k}"], sel[nid]["qas"][k]["a"]) >= 0.5
    A_notes = sorted({it["ans_notes"][0] for it in test if grp(it) == "A"})
    held = {n: corr(n, sel[n]["held"]) for n in A_notes}
    train = {n: all(corr(n, k) for k in range(len(sel[n]["qas"])) if k != sel[n]["held"]) for n in A_notes}
    drop = {n: S["base"][str(n)]["mean"] - S["sleep"][str(n)]["mean"] for n in A_notes}
    n_ev = sum(held.values())
    top = set(sorted(A_notes, key=lambda n: -drop[n])[:n_ev])
    rnd = set(np.random.RandomState(1).permutation(A_notes)[:n_ev].tolist())
    crit = {"held": held, "train": train, "surprise": {n: n in top for n in A_notes},
            "random": {n: n in rnd for n in A_notes}, "all": {n: True for n in A_notes}}
    closed = np.array([mq("sleep", "mq_closed", it) for it in test])
    read = np.array([mq("sleep", "mq_note", it) for it in test])
    res["evict"] = {}
    ev = {}
    for name, c in crit.items():
        e = np.array([grp(it) == "A" and c[it["ans_notes"][0]] for it in test])
        ev[name] = e
        kept = np.where(e, closed, read)
        res["evict"][name] = {"n_notes_evicted": int(sum(c.values())), "n_notes": len(A_notes),
                              "acc_of_evicted": ci(mean_over(closed, e)),
                              "acc_after_evict_A": ci(mean_over(kept, isA))}
    for other in ("train", "surprise", "random"):
        res["evict"][f"held-minus-{other}"] = ci(
            lambda x, a=ev["held"], b=ev[other]: (closed[x][a[x]].mean() - closed[x][b[x]].mean())
            if a[x].any() and b[x].any() else float("nan"))
    res["train_logs"] = {f[6:-5]: {k: v for k, v in json.load(open(os.path.join(RUN, f))).items() if k != "epochs"}
                         for f in sorted(os.listdir(RUN)) if f.startswith("train_")}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", "exp2.json"), "w"), indent=1)
    pct = lambda t: f"{100 * t[0]:.1f} [{100 * t[1]:.1f}, {100 * t[2]:.1f}]"
    print(f"test items {len(test)} (A {res['n_A']}, B {res['n_B']})")
    for k, v in res.items():
        if isinstance(v, list) and len(v) == 3:
            print(f"{k:22s} {pct(v)}")
    print("gen", json.dumps(res["gen"]))
    print("surprise", json.dumps(res["surprise_drop"]))
    for k, v in res["evict"].items():
        print("evict", k, pct(v) if isinstance(v, list) else
              f"evicted {v['n_notes_evicted']}/{v['n_notes']} acc_of_evicted {pct(v['acc_of_evicted'])} acc_after {pct(v['acc_after_evict_A'])}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["pick", "genqa", "train", "eval", "surprise", "report"])
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--tag", default="lr2e-5")
    ap.add_argument("--ckpt", default="base")
    ap.add_argument("--only", default="")
    ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args()
    {"pick": stage_pick, "genqa": stage_genqa, "train": stage_train, "eval": stage_eval,
     "surprise": stage_surprise, "report": stage_report}[a.stage](a)
