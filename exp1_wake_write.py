#!/usr/bin/env python
"""실험 1: 깨어 있는 쓰기만으로 한 단계 질문에 답하는가 (학습 없음).

단계: prep(문항과 문장 만들기) -> wake(쓰기 forward, surprise와 주소) -> query(질문 주소)
      -> retrieve(꺼내기 평가와 설정 고르기) -> answer(답 생성, 조건을 shard로 나눔) -> report(표)
설계와 판정 기준은 docs/exp1-wake-write.md에 있다.
"""
import argparse, collections, json, os, random, re, string, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np
import torch

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "runs", "exp1")
MID = "Qwen/Qwen3.5-0.8B"
LAYERS = [6, 10, 14, 18, 22]
N_Q, N_DEV, SEED = 300, 100, 0
RHOS = [0.1, 0.25, 0.5]
RULES = ["top", "rand", "bot"]
K = 5


# ---------- 공통 ----------
def norm(s):
    s = s.lower()
    s = "".join(ch for ch in s if ch not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def f1(pred, gold):
    p, g = norm(pred).split(), norm(gold).split()
    if not p or not g:
        return float(p == g)
    common = collections.Counter(p) & collections.Counter(g)
    n = sum(common.values())
    if n == 0:
        return 0.0
    pr, rc = n / len(p), n / len(g)
    return 2 * pr * rc / (pr + rc)


def jl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def wjl(path, rows):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(path + ".tmp", path)


def load_model():
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MID)
    model = AutoModelForCausalLM.from_pretrained(MID, dtype=torch.bfloat16, device_map="cuda").eval()
    return tok, model


# ---------- prep ----------
def split_sents(text):
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"\'(\[])', text)
    spans, pos = [], 0
    for p in parts:
        a = text.find(p, pos)
        b = a + len(p)
        if b > a:
            spans.append((a, b))
        pos = b
    return spans


def stage_prep(args):
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MID)
    rows = jl(os.path.join(ROOT, "data", "musique", "musique_ans_v1.0_dev.jsonl"))
    pick = random.Random(SEED).sample(range(len(rows)), N_Q)
    paras, pkey, items = [], {}, []
    for qi, ri in enumerate(pick):
        r = rows[ri]
        local = {}
        for p in r["paragraphs"]:
            key = (p["title"], p["paragraph_text"])
            if key not in pkey:
                pkey[key] = len(paras)
                paras.append({"pid": len(paras), "title": p["title"], "text": p["paragraph_text"]})
            local[p["idx"]] = pkey[key]
        answers = [s["answer"] for s in r["question_decomposition"]]
        for j, s in enumerate(r["question_decomposition"]):
            q = re.sub(r"#(\d+)", lambda m: answers[int(m.group(1)) - 1], s["question"])
            if " >> " in q:
                subj, rel = q.split(" >> ", 1)
                q = f"What is the {rel.strip()} of {subj.strip()}?"
            items.append({"iid": len(items), "qi": qi, "split": "dev" if qi < N_DEV else "test",
                          "hop": j + 1, "n_hops": len(answers), "question": q, "raw": s["question"],
                          "answer": s["answer"], "pid": local[s["paragraph_support_idx"]],
                          "full_question": r["question"]})
    # 문장(항목) 만들기
    notes = []
    for p in paras:
        head = p["title"] + "\n"
        full = head + p["text"]
        enc = tok(full, add_special_tokens=False, return_offsets_mapping=True)
        ids, offs = enc["input_ids"][:512], enc["offset_mapping"][:512]
        p["n_tok"] = len(ids)
        segs = []
        for a, b in split_sents(p["text"]):
            a, b = a + len(head), b + len(head)
            ti = [t for t, (s, e) in enumerate(offs) if s >= a and s < b]
            if ti:
                segs.append([ti[0], ti[-1] + 1])
        merged = []
        for s in segs:  # 8 token보다 짧은 문장은 앞 문장에 붙인다
            if merged and (s[1] - s[0] < 8 or merged[-1][1] - merged[-1][0] < 8):
                merged[-1][1] = s[1]
            else:
                merged.append(s)
        final = []
        for a, b in merged:  # 64 token보다 긴 문장은 48 token씩 자른다
            if b - a > 64:
                for c in range(a, b, 48):
                    final.append((c, min(b, c + 48)))
            else:
                final.append((a, b))
        for a, b in final:
            if a == 0:
                a = 1
            if b <= a:
                continue
            text = full[offs[a][0]:offs[b - 1][1]].strip()
            notes.append({"nid": len(notes), "pid": p["pid"], "title": p["title"], "text": text,
                          "a": a, "b": b, "n_tok": b - a})
    by_pid = collections.defaultdict(list)
    for n in notes:
        by_pid[n["pid"]].append(n)
    kept = []
    for it in items:
        gold = norm(it["answer"])
        ans = [n["nid"] for n in by_pid[it["pid"]] if gold and gold in norm(n["text"])]
        if ans:
            it["ans_notes"] = ans
            kept.append(it)
    for i, it in enumerate(kept):
        it["iid"] = i
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, "paras.jsonl"), paras)
    wjl(os.path.join(RUN, "notes.jsonl"), notes)
    wjl(os.path.join(RUN, "items.jsonl"), kept)
    info = {"n_questions": N_Q, "n_paras": len(paras), "n_notes": len(notes),
            "n_items_all": len(items), "n_items_kept": len(kept),
            "n_items_dev": sum(i["split"] == "dev" for i in kept),
            "n_items_test": sum(i["split"] == "test" for i in kept),
            "corpus_tokens": int(sum(p["n_tok"] for p in paras)),
            "note_tokens": int(sum(n["n_tok"] for n in notes))}
    json.dump(info, open(os.path.join(RUN, "prep.json"), "w"), indent=1)
    print(json.dumps(info))


# ---------- wake ----------
@torch.no_grad()
def stage_wake(args):
    tok, model = load_model()
    paras = jl(os.path.join(RUN, "paras.jsonl"))
    notes = jl(os.path.join(RUN, "notes.jsonl"))
    by_pid = collections.defaultdict(list)
    for n in notes:
        by_pid[n["pid"]].append(n)
    vec = np.zeros((len(notes), len(LAYERS), model.config.hidden_size), dtype=np.float16)
    surp = np.zeros(len(notes), dtype=np.float32)
    smax = np.zeros(len(notes), dtype=np.float32)
    encs = [tok(p["title"] + "\n" + p["text"], add_special_tokens=False)["input_ids"][:512] for p in paras]
    order = sorted(range(len(paras)), key=lambda i: len(encs[i]))
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    bs, n_tok, t_gpu = args.bs, 0, 0.0
    for s in range(0, len(order), bs):
        idx = order[s:s + bs]
        T = max(len(encs[i]) for i in idx)
        x = torch.full((len(idx), T), pad, dtype=torch.long)
        m = torch.zeros((len(idx), T), dtype=torch.long)
        for j, i in enumerate(idx):
            x[j, :len(encs[i])] = torch.tensor(encs[i])
            m[j, :len(encs[i])] = 1
        x, m = x.cuda(), m.cuda()
        torch.cuda.synchronize()
        t0 = time.time()
        out = model(input_ids=x, attention_mask=m, output_hidden_states=True)
        lp = torch.log_softmax(out.logits[:, :-1].float(), -1).gather(2, x[:, 1:, None])[..., 0]
        torch.cuda.synchronize()
        t_gpu += time.time() - t0
        n_tok += int(m.sum())
        s_tok = torch.zeros_like(x, dtype=torch.float32)
        s_tok[:, 1:] = -lp
        hs = [out.hidden_states[l].float() for l in LAYERS]
        for j, i in enumerate(idx):
            for n in by_pid[i]:
                a, b = n["a"], n["b"]
                surp[n["nid"]] = s_tok[j, a:b].mean().item()
                smax[n["nid"]] = s_tok[j, a:b].max().item()
                for li, h in enumerate(hs):
                    vec[n["nid"], li] = h[j, a:b].mean(0).cpu().numpy()
        del out, lp, hs
        if (s // bs) % 20 == 0:
            print(f"wake {s}/{len(order)} tokens {n_tok} gpu_s {t_gpu:.1f}", flush=True)
    np.save(os.path.join(RUN, "note_vec.npy"), vec)
    np.save(os.path.join(RUN, "note_surp.npy"), surp)
    np.save(os.path.join(RUN, "note_smax.npy"), smax)
    info = {"tokens": n_tok, "gpu_seconds": t_gpu, "gpu_seconds_per_1k_tokens": 1000 * t_gpu / n_tok,
            "batch": bs, "gpu": torch.cuda.get_device_name(0)}
    json.dump(info, open(os.path.join(RUN, "wake.json"), "w"), indent=1)
    print(json.dumps(info))
    # 질문 주소
    items = jl(os.path.join(RUN, "items.jsonl"))
    qm = np.zeros((len(items), len(LAYERS), model.config.hidden_size), dtype=np.float16)
    ql = np.zeros_like(qm)
    for s in range(0, len(items), 64):
        chunk = items[s:s + 64]
        ids = [tok(it["question"], add_special_tokens=False)["input_ids"] for it in chunk]
        T = max(len(i) for i in ids)
        x = torch.full((len(ids), T), pad, dtype=torch.long)
        m = torch.zeros((len(ids), T), dtype=torch.long)
        for j, i in enumerate(ids):
            x[j, :len(i)] = torch.tensor(i)
            m[j, :len(i)] = 1
        out = model(input_ids=x.cuda(), attention_mask=m.cuda(), output_hidden_states=True)
        for li, l in enumerate(LAYERS):
            h = out.hidden_states[l].float().cpu()
            for j, i in enumerate(ids):
                qm[s + j, li] = h[j, :len(i)].mean(0).numpy()
                ql[s + j, li] = h[j, len(i) - 1].numpy()
    np.save(os.path.join(RUN, "q_mean.npy"), qm)
    np.save(os.path.join(RUN, "q_last.npy"), ql)
    print("query vectors saved", qm.shape)


# ---------- 저장소 고르기와 꺼내기 ----------
def select_mask(rule, rho, surp, n_tok, seed=0):
    n = len(surp)
    if rho >= 1:
        return np.ones(n, dtype=bool)
    if rule == "top":
        order = np.argsort(-surp, kind="stable")
    elif rule == "bot":
        order = np.argsort(surp, kind="stable")
    else:
        order = np.random.RandomState(1000 + seed).permutation(n)
    cum = np.cumsum(n_tok[order])
    keep = order[: int(np.searchsorted(cum, rho * n_tok.sum(), side="left")) + 1]
    mask = np.zeros(n, dtype=bool)
    mask[keep] = True
    return mask


def own_scores(cfg):
    nv = np.load(os.path.join(RUN, "note_vec.npy"))[:, cfg["li"]].astype(np.float32)
    qv = np.load(os.path.join(RUN, "q_mean.npy" if cfg["qpool"] == "mean" else "q_last.npy"))[:, cfg["li"]].astype(np.float32)
    N, Q = torch.tensor(nv).cuda(), torch.tensor(qv).cuda()
    if cfg["center"]:
        mu = N.mean(0, keepdim=True)
        N, Q = N - mu, Q - (Q.mean(0, keepdim=True) if cfg["qpool"] == "last" else mu)
    N = torch.nn.functional.normalize(N, dim=-1)
    Q = torch.nn.functional.normalize(Q, dim=-1)
    return (Q @ N.T).cpu().numpy()


def bm25_scores(notes, items):
    from rank_bm25 import BM25Okapi
    tk = lambda s: re.findall(r"[a-z0-9]+", s.lower())
    bm = BM25Okapi([tk(n["title"] + " " + n["text"]) for n in notes])
    return np.stack([bm.get_scores(tk(it["question"])) for it in items]).astype(np.float32)


def topk(scores_row, mask, k):
    s = np.where(mask, scores_row, -1e9)
    idx = np.argpartition(-s, min(k, len(s) - 1))[:k]
    return idx[np.argsort(-s[idx])]


def stage_retrieve(args):
    notes = jl(os.path.join(RUN, "notes.jsonl"))
    items = jl(os.path.join(RUN, "items.jsonl"))
    surp = np.load(os.path.join(RUN, "note_surp.npy"))
    n_tok = np.array([n["n_tok"] for n in notes])
    dev = [i for i, it in enumerate(items) if it["split"] == "dev"]
    full = np.ones(len(notes), dtype=bool)

    def recall(scores, mask, idxs, k):
        hit = 0
        for i in idxs:
            got = set(topk(scores[i], mask, k).tolist())
            hit += bool(got & set(items[i]["ans_notes"]))
        return hit / max(1, len(idxs))

    table, best = [], None
    for li in range(len(LAYERS)):
        for qpool in ["mean", "last"]:
            for center in [0, 1]:
                cfg = {"li": li, "layer": LAYERS[li], "qpool": qpool, "center": center}
                sc = own_scores(cfg)
                r = {k: recall(sc, full, dev, k) for k in [1, 5, 20]}
                table.append({**cfg, **{f"dev_r@{k}": v for k, v in r.items()}})
                if best is None or r[5] > best[1]:
                    best = (cfg, r[5])
                print(json.dumps(table[-1]), flush=True)
    cfg = best[0]
    sc_own = own_scores(cfg)
    sc_bm = bm25_scores(notes, items)
    np.save(os.path.join(RUN, "scores_own.npy"), sc_own)
    np.save(os.path.join(RUN, "scores_bm25.npy"), sc_bm)
    out = {"chosen": cfg, "variants": table,
           "bm25_dev": {f"r@{k}": recall(sc_bm, full, dev, k) for k in [1, 5, 20]}}
    json.dump(out, open(os.path.join(RUN, "retrieve.json"), "w"), indent=1)
    print("chosen", json.dumps(cfg), "bm25 dev", json.dumps(out["bm25_dev"]))


# ---------- 답 생성 ----------
def conditions(rets=("own", "bm25")):
    c = ["closed", "gold_para", "gold_note"] + [f"full_{r}" for r in rets]
    for rho in RHOS:
        for rule in RULES:
            for ret in rets:
                c.append(f"{rule}_{rho}_{ret}")
    return c


def load_scores(rets):
    return {r: np.load(os.path.join(RUN, f"scores_{r}.npy")) for r in rets}


def prompt_for(tok, q, lines):
    ctx = ("Notes:\n" + "\n".join(f"- {l}" for l in lines) + "\n\n") if lines else ""
    u = ctx + f"Question: {q}\nAnswer with a short phrase only."
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True)


@torch.no_grad()
def generate(model, tok, prompts, bs):
    tok.padding_side = "left"
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    outs = [None] * len(prompts)
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    for s in range(0, len(order), bs):
        idx = order[s:s + bs]
        enc = tok([prompts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        y = model.generate(**enc, max_new_tokens=20, do_sample=False, pad_token_id=pad)
        for j, i in enumerate(idx):
            text = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()
            outs[i] = text.split("\n")[0].strip()
    return outs


def stage_answer(args):
    tok, model = load_model()
    notes = jl(os.path.join(RUN, "notes.jsonl"))
    paras = jl(os.path.join(RUN, "paras.jsonl"))
    items = jl(os.path.join(RUN, "items.jsonl"))
    surp = np.load(os.path.join(RUN, "note_surp.npy"))
    n_tok = np.array([n["n_tok"] for n in notes])
    sc = load_scores(args.rets)
    line = lambda n: f"{n['title']}: {n['text']}"
    # batch로 내도 답이 같은지 먼저 확인한다
    probe = [prompt_for(tok, it["question"], [line(notes[it["ans_notes"][0]])]) for it in items[:48]]
    t0 = time.time(); one = generate(model, tok, probe, 1); t1 = time.time() - t0
    many = generate(model, tok, probe, 16)
    mism = sum(a != b for a, b in zip(one, many))
    bs = args.bs if mism == 0 else 1
    print(f"batch check: mismatches {mism}/48, sec per answer at bs=1 {t1 / 48:.2f}, using bs={bs}", flush=True)
    os.makedirs(os.path.join(RUN, "preds"), exist_ok=True)
    conds = conditions(args.rets)[args.shard::args.nshard]
    for c in conds:
        path = os.path.join(RUN, "preds", c + ".jsonl")
        if os.path.exists(path) and len(jl(path)) == len(items):
            print("skip", c, flush=True)
            continue
        prompts, used = [], []
        mask = ret = None
        if c.startswith("full_"):
            ret, mask = c.split("_")[1], np.ones(len(notes), dtype=bool)
        elif c not in ("closed", "gold_para", "gold_note"):
            rule, rho, ret = c.split("_")
            mask = select_mask(rule, float(rho), surp, n_tok)
        for i, it in enumerate(items):
            if c == "closed":
                lines, ids = [], []
            elif c == "gold_para":
                p = paras[it["pid"]]
                lines, ids = [f"{p['title']}: {p['text']}"], []
            elif c == "gold_note":
                ids = [it["ans_notes"][0]]
                lines = [line(notes[ids[0]])]
            else:
                ids = topk(sc[ret][i], mask, K).tolist()
                lines = [line(notes[j]) for j in ids]
            prompts.append(prompt_for(tok, it["question"], lines))
            used.append(ids)
        t0 = time.time()
        preds = generate(model, tok, prompts, bs)
        wjl(path, [{"iid": it["iid"], "pred": p, "notes": u} for it, p, u in zip(items, preds, used)])
        print(f"done {c} {time.time() - t0:.0f}s", flush=True)


# ---------- 표 ----------
def stage_report(args):
    notes = jl(os.path.join(RUN, "notes.jsonl"))
    items = jl(os.path.join(RUN, "items.jsonl"))
    surp = np.load(os.path.join(RUN, "note_surp.npy"))
    n_tok = np.array([n["n_tok"] for n in notes])
    sc = load_scores(args.rets)
    test = [i for i, it in enumerate(items) if it["split"] == "test"]
    qis = sorted({items[i]["qi"] for i in test})
    by_q = collections.defaultdict(list)
    for i in test:
        by_q[items[i]["qi"]].append(i)
    rng = np.random.RandomState(0)
    boots = [np.concatenate([by_q[q] for q in rng.choice(qis, len(qis))]) for _ in range(args.boot)]

    def ci(v):  # v: 문항별 값(전체 길이 배열)
        m = float(np.mean(v[test]))
        b = [float(np.mean(v[x])) for x in boots]
        return m, float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))

    res = {"n_test_items": len(test), "n_test_questions": len(qis), "coverage": {}, "recall": {}, "answer": {}, "diff": {}}
    # 담긴 비율과 꺼낸 비율
    for rho in RHOS + [1.0]:
        for rule in (RULES if rho < 1 else ["full"]):
            seeds = range(5) if rule == "rand" else [0]
            rec = {r: [] for r in args.rets}
            covs = []
            for sd in seeds:
                mask = select_mask("top" if rule == "full" else rule, rho, surp, n_tok, sd)
                c = np.zeros(len(items)); r = {k: np.zeros(len(items)) for k in rec}
                for i in test:
                    c[i] = any(mask[j] for j in items[i]["ans_notes"])
                    for ret in rec:
                        got = set(topk(sc[ret][i], mask, K).tolist())
                        r[ret][i] = bool(got & set(items[i]["ans_notes"]))
                covs.append(c)
                for ret in rec:
                    rec[ret].append(r[ret])
            key = f"{rule}_{rho}"
            res["coverage"][key] = ci(np.mean(covs, 0))
            for ret in rec:
                res["recall"][f"{key}_{ret}"] = ci(np.mean(rec[ret], 0))
    # 정답률
    vals = {}
    for c in conditions(args.rets):
        path = os.path.join(RUN, "preds", c + ".jsonl")
        if not os.path.exists(path) or len(jl(path)) != len(items):
            continue
        pr = {r["iid"]: r["pred"] for r in jl(path)}
        inc = np.array([float(norm(it["answer"]) in norm(pr[it["iid"]])) for it in items])
        em = np.array([float(norm(it["answer"]) == norm(pr[it["iid"]])) for it in items])
        ff = np.array([f1(pr[it["iid"]], it["answer"]) for it in items])
        vals[c] = inc
        res["answer"][c] = {"contains": ci(inc), "em": ci(em), "f1": ci(ff)}
    for rho in RHOS:
        for ret in args.rets:
            for other in ["rand", "bot"]:
                a, b = f"top_{rho}_{ret}", f"{other}_{rho}_{ret}"
                if a in vals and b in vals:
                    res["diff"][f"{a}-minus-{b}"] = ci(vals[a] - vals[b])
    for extra in ["retrieve.json", "wake.json", "prep.json"]:
        p = os.path.join(RUN, extra)
        if os.path.exists(p):
            res[extra[:-5]] = json.load(open(p))
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", args.out), "w"), indent=1)
    pct = lambda t: f"{100 * t[0]:.1f} [{100 * t[1]:.1f}, {100 * t[2]:.1f}]"
    print(f"test items {len(test)} from {len(qis)} questions")
    print("-- coverage (answer sentence stored)")
    for k, v in res["coverage"].items():
        print(f"{k:14s} {pct(v)}")
    print("-- recall@5")
    for k, v in res["recall"].items():
        print(f"{k:18s} {pct(v)}")
    print("-- answer contains | em | f1")
    for k, v in res["answer"].items():
        print(f"{k:16s} {pct(v['contains'])} | {pct(v['em'])} | {pct(v['f1'])}")
    print("-- differences in contains (points)")
    for k, v in res["diff"].items():
        print(f"{k:34s} {pct(v)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prep", "wake", "retrieve", "answer", "report"])
    ap.add_argument("--bs", type=int, default=32)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--rets", default="own,bm25")
    ap.add_argument("--out", default="exp1.json")
    a = ap.parse_args()
    a.rets = a.rets.split(",")
    {"prep": stage_prep, "wake": stage_wake, "retrieve": stage_retrieve,
     "answer": stage_answer, "report": stage_report}[a.stage](a)
