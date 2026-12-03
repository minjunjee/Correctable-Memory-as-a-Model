"""실험 20: 같은 기억, 같은 학습량에서 시험 속성을 겨눈 학습 질문 수만 바꾸면 기억이 그 사실을 아는 비율이 어떻게 바뀌나.
설계와 결과 전 기준은 docs/exp20-targeted-questions.md.

사용:
  python exp20_targets.py train --cond k0|k1|k2|k4|k6|rep6 --seed 0
  python exp20_targets.py report
"""
import argparse, collections, json, math, os, random, re, sys, time
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "runs", "exp20")
sys.path.insert(0, ROOT)
N_SENT = 2000
N_Q = 6
ART = {"the", "a", "an"}


def jl(p):
    return [json.loads(l) for l in open(p)]


def toks(s):
    return set(re.findall(r"[a-z0-9]+", s.lower()))


def whole(pred, ans):
    t = toks(ans)
    return bool(t) and t <= toks(pred)


def untargeted(ga, A):
    """정답 없이 만든 질문의 답 ga가 시험 정답 A와 겹치지 않는가 (어느 쪽도 다른 쪽의 낱말을 다 담지 않는다)."""
    G, T = toks(ga) - ART, toks(A) - ART
    return bool(G) and bool(T) and not (T <= G) and not (G <= T)


def select():
    """학습용 사실(filler, train) 가운데, 정답을 보여 주고 만든 질문(겨눈 질문)이 6개 있고 정답 없이 만든 질문 가운데
    시험 속성과 겹치지 않고 질문에 시험 정답이 들어 있지 않은 것이 6개 이상인 문장 2,000개."""
    facts = jl(os.path.join(ROOT, "runs", "exp17", "facts.jsonl"))
    aw = {r["text"]: r for r in jl(os.path.join(ROOT, "runs", "exp17", "qa.jsonl"))}
    un = {r["text"]: r for r in jl(os.path.join(ROOT, "runs", "exp17u12", "qa.jsonl"))}
    pool = []
    for f in facts:
        if f["kind"] != "filler" or f["split"] != "train":
            continue
        t, A = f["ev"], f["a"]
        tq = [q for q in (aw.get(t) or {}).get("qs", []) if not whole(q, A)]
        uq = [(q, a) for q, a in ((un.get(t) or {}).get("amap") or {}).items() if untargeted(a, A) and not whole(q, A)]
        if len(tq) >= N_Q and len(uq) >= N_Q:
            pool.append({"t": t, "A": A, "test_q": f["q"], "tq": tq[:N_Q], "uq": uq[:N_Q]})
    rng = random.Random(20)
    sel = rng.sample(pool, N_SENT)
    for i, x in enumerate(sel):   # 조건마다 같은 질문을 고르게 문장마다 고정된 순서를 정한다 (학습 seed와 무관)
        r = random.Random(1000 + i)
        r.shuffle(x["tq"])
        r.shuffle(x["uq"])
    return sel, len(pool)


def qa_for(x, cond):
    if cond == "rep6":
        qs = [x["tq"][0]] * N_Q
        return qs, {x["tq"][0]: x["A"]}
    k = int(cond[1:])
    qs = x["tq"][:k] + [q for q, _ in x["uq"][:N_Q - k]]
    amap = {q: x["A"] for q in x["tq"][:k]}
    amap.update({q: a for q, a in x["uq"][:N_Q - k]})
    return qs, amap


def stage_train(args):
    import exp17_hoh as H
    sel, npool = select()
    a = SimpleNamespace(seed=args.seed, lr=2e-5, bs=16, max_tokens=args.max_tokens, epochs=6, reader=None, memory=args.memory)
    mem = H.Mem(a)
    mem.qa = {}
    for x in sel:
        qs, amap = qa_for(x, args.cond)
        mem.qa[x["t"]] = {"text": x["t"], "a": x["A"], "qs": qs, "amap": amap}
    ts = [x["t"] for x in sel]
    # 학습 자료: 문장마다 질문·답 6개(문서 없이 답하기)와 문장 글 1개. 실험 17의 처음 기억에서 읽기 예시만 뺀 것이다
    build = lambda: mem.closed(ts) + [mem.text1(t) for t in ts]
    t0 = time.time()
    ex, tk, fl = mem.fit(build, a.epochs)
    tt = time.time() - t0
    ans, _ = mem.ask([x["test_q"] for x in sel])
    acc = [whole(p, x["A"]) for p, x in zip(ans, sel)]
    # 같은 기억이 학습한 겨누지 않은 질문 하나씩(있으면)을 맞히는가: 외운 양이 조건마다 다른지 본다
    trained_u = [(x, x["uq"][0]) for x in sel if args.cond != "rep6" and int(args.cond[1:]) < N_Q]
    au, _ = mem.ask([q for _, (q, _) in trained_u]) if trained_u else ([], 0)
    acc_u = [whole(p, ga) for p, (_, (_, ga)) in zip(au, trained_u)]
    # 겨눈 질문 가운데 학습한 것 하나를 맞히는가 (학습한 질문 자체)
    trained_t = [x for x in sel if args.cond == "rep6" or int(args.cond[1:]) > 0]
    at, _ = mem.ask([x["tq"][0] for x in trained_t]) if trained_t else ([], 0)
    acc_t = [whole(p, x["A"]) for p, x in zip(at, trained_t)]
    out = {"cond": args.cond, "seed": args.seed, "n": len(sel), "pool": npool, "examples": ex, "tokens": tk, "flops": fl, "train_sec": round(tt),
           "test_q_acc": round(100 * sum(acc) / len(acc), 2),
           "trained_untargeted_acc": round(100 * sum(acc_u) / len(acc_u), 2) if acc_u else None,
           "trained_targeted_acc": round(100 * sum(acc_t) / len(acc_t), 2) if acc_t else None}
    os.makedirs(RUN, exist_ok=True)
    pfx = {None: "", "Qwen/Qwen3.5-2B": "m2b_", "Qwen/Qwen3.5-4B": "m4b_", "Qwen/Qwen2.5-1.5B-Instruct": "q25_", "Qwen/Qwen2.5-7B-Instruct": "q7b_"}.get(args.memory, "mx_")   # v5.2, v5.3: 다른 기억 모델은 이름 앞에 붙여 따로 둔다
    out["memory"] = args.memory or "Qwen/Qwen3.5-0.8B"
    out["max_tokens"] = args.max_tokens
    json.dump(out, open(os.path.join(RUN, f"{pfx}{args.cond}_s{args.seed}.json"), "w"), indent=1)
    with open(os.path.join(RUN, f"preds_{pfx}{args.cond}_s{args.seed}.jsonl"), "w") as f:
        for x, p in zip(sel, ans):
            f.write(json.dumps({"t": x["t"], "q": x["test_q"], "A": x["A"], "pred": p}, ensure_ascii=False) + "\n")
    print("끝", json.dumps(out, ensure_ascii=False), flush=True)


def stage_report(args):
    rows = collections.defaultdict(list)
    meta = {}
    for fn in sorted(os.listdir(RUN)):
        if fn.endswith(".json"):
            d = json.load(open(os.path.join(RUN, fn)))
            key = next((p + d["cond"] for p in ("m2b_", "m4b_", "q25_", "q7b_") if fn.startswith(p)), d["cond"])
            rows[key].append(d)
            meta = {"n": d["n"], "pool": d["pool"]}
    res = {"meta": meta}
    for c in ("k0", "k1", "k2", "k4", "k6", "rep6") + tuple(p + x for p in ("m2b_", "m4b_", "q25_", "q7b_") for x in ("k0", "k1", "k2", "k4", "k6", "rep6")):
        if c not in rows:
            continue
        xs = rows[c]
        f = lambda k: [d[k] for d in xs if d.get(k) is not None]
        mean = lambda v: round(sum(v) / len(v), 2) if v else None
        res[c] = {"seeds": len(xs), "test_q_acc": mean(f("test_q_acc")), "per_seed": f("test_q_acc"),
                  "trained_untargeted_acc": mean(f("trained_untargeted_acc")), "trained_targeted_acc": mean(f("trained_targeted_acc")),
                  "flops": mean(f("flops")), "examples": mean(f("examples"))}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", "exp20_targets.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["train", "report", "select"])
    ap.add_argument("--cond", default="k6", choices=["k0", "k1", "k2", "k4", "k6", "rep6"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--memory", default=None)   # v5.2: 예 Qwen/Qwen3.5-2B
    ap.add_argument("--max_tokens", type=int, default=6144)   # v5.3: 4B는 메모리 때문에 batch 하나의 token 상한을 줄인다
    a = ap.parse_args()
    if a.stage == "select":
        s, n = select()
        print("후보 문장", n, "고른 문장", len(s))
        print(json.dumps(s[0], ensure_ascii=False)[:1200])
    else:
        {"train": stage_train, "report": stage_report}[a.stage](a)
