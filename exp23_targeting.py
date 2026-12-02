"""실험 23 (리뷰 대응): 실험 20과 같은 문장 2,000개, 같은 학습 설정(질문 6개 + 문장 글, 6 epoch). docs/exp23-targeting.md.
  A6  : 속성 이름만 안다. 9B가 시험 질문에서 "무엇을 묻는 속성인지"만 짧은 이름으로 뽑고(개체와 답은 빼고), 그 이름과 문장만 보고
        그 속성을 묻는 질문 6개와 답을 쓴다. 값(정답)은 생성기에 주지 않는다.
  T50 : 개체 사이 전이. 무작위 절반(1,000문장)은 겨눈 말바꿈 6개(k=6), 나머지 절반은 다른 속성 질문 6개(k=0).
        k=0 절반의 정답률이 순수 k=0(9.0%)보다 오르면 꺼내는 법이 다른 개체로 옮겨 간다.
사용:
  python exp23_targeting.py attr      # A6의 속성 이름과 질문 생성 (9B)
  python exp23_targeting.py train --cond A6|T50 --seed 0
"""
import argparse, json, os, random, re, sys, time
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "runs", "exp23")
sys.path.insert(0, ROOT)
from exp20_targets import select, whole, toks, ART, jl, qa_for   # noqa: E402


def jacc(a, b):
    A, B = toks(a), toks(b)
    return len(A & B) / max(1, len(A | B))


def same_ans(x, y):
    X, Y = toks(x) - ART, toks(y) - ART
    return bool(X) and X == Y


def p_attr(tok, q):
    u = (f"Question: {q}\n\nName the attribute this question asks about, as a short generic phrase that does not mention the entity "
         "or any possible answer (for example \"current football club\", \"year of death\", \"population\").\n"
         'Output one JSON object and nothing else, like {"attribute": "..."}.')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)


def p_q(tok, sent, attr):
    u = (f"Sentence: {sent}\nAttribute: {attr}\n\n"
         "Write 6 differently worded questions that ask for this attribute of the subject of the sentence, with the short answer copied "
         "exactly from the sentence (the shortest phrase, usually one to four words). Each question must name the subject explicitly, "
         "must be understandable without the sentence, and must not contain the answer.\n"
         'Output one JSON object and nothing else, like {"qa": [{"q": "...", "a": "..."}, ...]}.')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)


def stage_attr(args):
    from exp2_sleep import GEN, load
    from exp16_evolving import gen_batches
    sel, _ = select()
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    t0 = time.time()
    outs = gen_batches(tok, model, [p_attr(tok, x["test_q"]) for x in sel], 60)
    attrs = {}
    for x, o in zip(sel, outs):
        i, j = o.find("{"), o.rfind("}")
        try:
            a = str(json.loads(o[i:j + 1])["attribute"]).strip()
        except Exception:
            a = ""
        if a and not whole(a, x["A"]):   # 속성 이름에 답이 들어가면 쓰지 않는다
            attrs[x["t"]] = a
    print("attr", len(attrs), "/", len(sel), round(time.time() - t0), flush=True)
    out = {}
    for attempt in range(3):
        todo = [x for x in sel if x["t"] in attrs and x["t"] not in out]
        if not todo:
            break
        res = gen_batches(tok, model, [p_q(tok, x["t"], attrs[x["t"]]) for x in todo], 400, sample=attempt > 0)
        for x, o in zip(todo, res):
            i, j = o.find("{"), o.rfind("}")
            try:
                pairs = [(d["q"].strip(), d["a"].strip()) for d in json.loads(o[i:j + 1])["qa"] if isinstance(d, dict)]
            except Exception:
                continue
            pairs = [(q, a) for q, a in pairs if q and a and len(a) <= 60 and whole(x["t"], a) and not whole(q, a) and jacc(q, x["test_q"]) < 0.7]
            pairs = list(dict(pairs).items())
            if len(pairs) >= 3:
                out[x["t"]] = {"text": x["t"], "attr": attrs[x["t"]], "amap": dict(pairs[:6])}
        print("gen", attempt, len(out), round(time.time() - t0), flush=True)
    os.makedirs(RUN, exist_ok=True)
    with open(os.path.join(RUN, "qa_A6.jsonl"), "w") as f:
        for x in sel:
            f.write(json.dumps(out.get(x["t"], {"text": x["t"], "attr": attrs.get(x["t"], ""), "amap": {}}), ensure_ascii=False) + "\n")
    print("끝", round(time.time() - t0))


def stage_train(args):
    import exp17_hoh as H
    sel, _ = select()
    a = SimpleNamespace(seed=args.seed, lr=2e-5, bs=16, max_tokens=6144, epochs=6, reader=None, memory=None)
    mem = H.Mem(a)
    mem.qa = {}
    half = set(random.Random(23).sample(range(len(sel)), len(sel) // 2))
    group = {}
    if args.cond == "A6":
        Q = {r["text"]: (r.get("amap") or {}) for r in jl(os.path.join(RUN, "qa_A6.jsonl"))}
    for i, x in enumerate(sel):
        if args.cond == "A6":
            am = Q.get(x["t"]) or {}
            if not am:
                continue
            mem.qa[x["t"]] = {"text": x["t"], "a": next(iter(am.values())), "qs": list(am), "amap": am}
            group[x["t"]] = "A6"
        else:
            c = "k6" if i in half else "k0"
            qs, am = qa_for(x, c)
            mem.qa[x["t"]] = {"text": x["t"], "a": x["A"], "qs": qs, "amap": am}
            group[x["t"]] = c
    ts = [x["t"] for x in sel if x["t"] in mem.qa]
    build = lambda: mem.closed(ts) + [mem.text1(t) for t in ts]
    t0 = time.time()
    ex, tk, fl = mem.fit(build, a.epochs)
    tt = time.time() - t0
    ans, _ = mem.ask([x["test_q"] for x in sel])
    acc = {}
    for x, p in zip(sel, ans):
        acc.setdefault(group.get(x["t"], "none"), []).append(whole(p, x["A"]))
    out = {"cond": args.cond, "seed": args.seed, "n": len(sel), "trained": len(ts), "examples": ex, "tokens": tk, "flops": fl, "train_sec": round(tt),
           "test_q_acc_all": round(100 * sum(whole(p, x["A"]) for p, x in zip(ans, sel)) / len(sel), 2),
           "by_group": {g: {"n": len(v), "acc": round(100 * sum(v) / len(v), 2)} for g, v in acc.items()}}
    if args.cond == "A6":
        tg = [sum(1 for v in (mem.qa[x["t"]]["amap"].values()) if same_ans(v, x["A"])) for x in sel if x["t"] in mem.qa]
        out["targeted_per_sentence"] = round(sum(tg) / len(tg), 2)
        out["coverage"] = round(100 * sum(1 for t in tg if t > 0) / len(sel), 1)
    os.makedirs(RUN, exist_ok=True)
    json.dump(out, open(os.path.join(RUN, f"{args.cond}_s{args.seed}.json"), "w"), indent=1)
    print("끝", json.dumps(out, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["attr", "train"])
    ap.add_argument("--cond", default="A6", choices=["A6", "T50"])
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    {"attr": stage_attr, "train": stage_train}[a.stage](a)
