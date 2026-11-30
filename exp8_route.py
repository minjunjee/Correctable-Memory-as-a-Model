#!/usr/bin/env python
"""실험 8: 질문이 오면 weight로 답할지 저장소를 읽을지를 모델의 확신으로 정한다.

질문마다 두 가지 답을 만든다. 문장 없이 낸 답과 그 답의 확신(낸 token들의 평균 log 확률), 그리고 저장소에서
BM25로 5문장을 꺼내 읽고 낸 답. 확신이 문턱 이상이면 앞의 답을, 아니면 뒤의 답을 쓴다. 문턱은 앞 100문항 쪽에서 정한다.
단계: run --ckpt <M1|corr_replay> (shard) -> report.  CMM_SUITE=v2로 돌린다.
설계와 판정 기준은 docs/exp8-routing.md에 있다.
"""
import argparse, collections, json, os, random, re, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np
import torch

from exp1_wake_write import ROOT, RUN as RUN1, f1, jl, norm, prompt_for, wjl
from exp3_sleep import line
from exp4_correct import SUITE, load_all, load_slm

RUN = os.path.join(ROOT, "runs", "exp8" if SUITE == "v1" else f"exp8_{SUITE}")
tk = lambda s: re.findall(r"[a-z0-9]+", s.lower())


def questions(ckpt):
    """(key, split, kind, question, gold, 채점 방식)의 목록. corr_replay에서는 고친 사실의 정답이 새 값이다."""
    items = jl(os.path.join(RUN1, "items.jsonl"))
    sel, corr = load_all()
    after = ckpt != "M1"
    out = []
    for it in items:
        n = it["ans_notes"][0]
        if n not in sel or sel[n]["group"] not in "AB":
            continue
        if n in corr and after:      # 고친 문장에 딸린 MuSiQue 질문은 정답이 달라졌으므로 뺀다
            continue
        out.append((f"mq/{it['iid']}", it["split"], "mq_" + sel[n]["group"], it["question"], it["answer"], "contains"))
    rng = random.Random(8)
    pool = collections.defaultdict(list)
    for n, r in sorted(sel.items()):
        if r["group"] not in "AB":
            continue
        for k, f in enumerate(r["facts"]):
            fixed = n in corr and corr[n]["k"] == k
            kind = "gen_fixed" if fixed else "gen_" + r["group"]
            if fixed and not after:
                kind = "gen_A"
            gold = corr[n]["new"] if (fixed and after) else f["a"]
            pool[(kind, r["split"])].append((f"gen/{n}/{k}", r["split"], kind, f["qs"][f["held"]], gold, "f1"))
    for (kind, split), v in sorted(pool.items()):
        cap = 400 if split == "test" else 150
        out += rng.sample(v, min(cap, len(v)))
    return out


@torch.no_grad()
def answer(model, tok, prompt):
    enc = tok(prompt, return_tensors="pt", add_special_tokens=False).to("cuda")
    g = model.generate(**enc, max_new_tokens=20, do_sample=False, output_scores=True, return_dict_in_generate=True,
                       pad_token_id=tok.pad_token_id)
    seq = g.sequences[0, enc["input_ids"].shape[1]:]
    lp = [torch.log_softmax(s[0].float(), -1)[t].item() for s, t in zip(g.scores, seq)]
    keep = [l for l, t in zip(lp, seq.tolist()) if t not in tok.all_special_ids] or lp[:1]
    text = tok.decode(seq, skip_special_tokens=True).strip().split("\n")[0].strip()
    return text, float(np.mean(keep)), float(keep[0])


def stage_run(args):
    from rank_bm25 import BM25Okapi
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel, corr = load_all()
    after = args.ckpt != "M1"
    docs = [line(n) for n in notes]
    dead = set()
    if after:   # 정정 뒤의 저장소: 새 문장을 더하고 옛 문장은 대체 표시로 뺀다
        docs += [f"{notes[n]['title']}: {corr[n]['new_text']}" for n in sorted(corr)]
        dead = set(corr)
    bm = BM25Okapi([tk(d) for d in docs])
    tok, model = load_slm(args.ckpt)
    qs = questions(args.ckpt)[args.shard::args.nshard]
    os.makedirs(RUN, exist_ok=True)
    out, t0 = [], time.time()
    for i, (key, split, kind, q, gold, how) in enumerate(qs):
        closed, conf, conf1 = answer(model, tok, prompt_for(tok, q, []))
        sc = bm.get_scores(tk(q))
        for d in dead:
            sc[d] = -1e9
        top = np.argsort(-sc)[:5].tolist()
        store, _, _ = answer(model, tok, prompt_for(tok, q, [docs[j] for j in top]))
        out.append({"key": key, "split": split, "kind": kind, "gold": gold, "how": how,
                    "closed": closed, "conf": conf, "conf1": conf1, "store": store})
        if i % 200 == 199:
            wjl(os.path.join(RUN, f"run_{args.ckpt}_{args.shard}.jsonl"), out)
            print(f"run {args.ckpt} shard {args.shard}: {i + 1}/{len(qs)} {time.time() - t0:.0f}s", flush=True)
    wjl(os.path.join(RUN, f"run_{args.ckpt}_{args.shard}.jsonl"), out)
    print("run done", flush=True)


def stage_report(args):
    res = {}
    for ckpt in ("M1", "corr_replay"):
        rows = []
        for f in os.listdir(RUN) if os.path.isdir(RUN) else []:
            if re.fullmatch(rf"run_{ckpt}_\d+\.jsonl", f):
                rows += jl(os.path.join(RUN, f))
        if not rows:
            continue
        ok = lambda r, p: (norm(r["gold"]) in norm(p)) if r["how"] == "contains" else (f1(p, r["gold"]) >= 0.5)
        for r in rows:
            r["c_ok"], r["s_ok"] = float(ok(r, r["closed"])), float(ok(r, r["store"]))
        dev = [r for r in rows if r["split"] == "dev"]
        test = [r for r in rows if r["split"] == "test"]
        best = None
        for key in ("conf", "conf1"):
            for t in np.quantile([r[key] for r in dev], np.linspace(0, 1, 101)):
                acc = np.mean([r["c_ok"] if r[key] >= t else r["s_ok"] for r in dev])
                if best is None or acc > best[0]:
                    best = (float(acc), float(t), key)
        _, t, key = best
        rng = np.random.RandomState(0)

        def stat(v):
            v = np.asarray(v, float)
            b = [v[rng.randint(0, len(v), len(v))].mean() for _ in range(2000)]
            return [float(v.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5)), len(v)]

        r_ = {"rule": f"{key} >= {t:.3f} -> weights, else store", "dev_routed_acc": best[0], "sets": {}}
        kinds = sorted({r["kind"] for r in test}) + ["all"]
        for kind in kinds:
            sub = [r for r in test if kind == "all" or r["kind"] == kind]
            routed = [r["c_ok"] if r[key] >= t else r["s_ok"] for r in sub]
            r_["sets"][kind] = {"weights_only": stat([r["c_ok"] for r in sub]), "store_only": stat([r["s_ok"] for r in sub]),
                                "routed": stat(routed), "either": stat([max(r["c_ok"], r["s_ok"]) for r in sub]),
                                "share_answered_from_weights": float(np.mean([r[key] >= t for r in sub])),
                                "routed_minus_best_single": stat(np.array(routed) - np.array(
                                    [r["c_ok"] for r in sub] if np.mean([r["c_ok"] for r in sub]) >= np.mean([r["s_ok"] for r in sub])
                                    else [r["s_ok"] for r in sub]))}
        res[ckpt] = r_
    json.dump(res, open(os.path.join(ROOT, "results", f"exp8{'' if SUITE == 'v1' else '_' + SUITE}.json"), "w"), indent=1)
    pct = lambda s: f"{100 * s[0]:.1f} [{100 * s[1]:.1f}, {100 * s[2]:.1f}]"
    for ckpt, r_ in res.items():
        print("==", ckpt, r_["rule"], "dev routed %.1f" % (100 * r_["dev_routed_acc"]))
        for kind, s in r_["sets"].items():
            print(f"  {kind:10s} n={s['routed'][3]:4d} weights {pct(s['weights_only'])} | store {pct(s['store_only'])} | routed {pct(s['routed'])} "
                  f"| either {pct(s['either'])} | from weights {100 * s['share_answered_from_weights']:.0f}% | routed-best {pct(s['routed_minus_best_single'])}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["run", "report"])
    ap.add_argument("--ckpt", default="M1")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    a = ap.parse_args()
    {"run": stage_run, "report": stage_report}[a.stage](a)
