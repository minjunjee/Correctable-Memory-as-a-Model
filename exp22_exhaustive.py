"""실험 22: 물을 속성을 모를 때 문장의 사실마다 말바꿈을 여러 개 만들면 겨눈 질문만큼 외우나, 그리고 비용은. docs/exp22-exhaustive.md.
같은 문장 2,000개(exp20_targets.select). 조건:
  U6  : 정답 없이 6개 (실험 17의 runs/exp17u/qa.jsonl 그대로)
  U12 : 정답 없이 12개 요청 (runs/exp17u12/qa.jsonl 그대로, 문장당 평균 9.7개)
  F   : 사실 단위로 다 만들기. 9B가 문장의 사실을 모두 고르고 사실마다 말바꿈 질문 4개 (Mecklenburg 등 2024의 fact-based 생성과 같은 생각)
  (T6 : 겨눈 질문 6개 = 실험 20의 k6, 78.2%, 다시 돌리지 않음)
사용:
  python exp22_exhaustive.py gen            # F의 질문 생성 (9B)
  python exp22_exhaustive.py train --cond U6|U12|F --seed 0
  python exp22_exhaustive.py report
"""
import argparse, collections, json, os, random, re, sys, time
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "runs", "exp22")
sys.path.insert(0, ROOT)
from exp20_targets import select, whole, toks, ART, jl   # noqa: E402


def jacc(a, b):
    A, B = toks(a), toks(b)
    return len(A & B) / max(1, len(A | B))


def same_ans(x, y):
    X, Y = toks(x) - ART, toks(y) - ART
    return bool(X) and X == Y


def prompt_f(tok, sent):
    u = (f"Sentence: {sent}\n\n"
         "List every distinct fact stated in this sentence that a user could ask about. For each fact, give its short answer "
         "copied exactly from the sentence (the shortest phrase, usually one to four words) and write 4 differently worded questions "
         "whose answer is that answer. Each question must name the subject explicitly, must be understandable without the sentence, "
         "and must not contain its answer.\n"
         'Output one JSON object and nothing else, like {"facts": [{"a": "...", "qs": ["...", "...", "...", "..."]}, ...]}.')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)


def stage_gen(args):
    from exp2_sleep import GEN, load
    from exp16_evolving import gen_batches
    sel, _ = select()
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    out, t0 = {}, time.time()
    for attempt in range(3):
        todo = [x for x in sel if x["t"] not in out]
        if not todo:
            break
        outs = gen_batches(tok, model, [prompt_f(tok, x["t"]) for x in todo], 1400, sample=attempt > 0, bs=32)
        for x, o in zip(todo, outs):
            i, j = o.find("{"), o.rfind("}")
            try:
                facts = json.loads(o[i:j + 1])["facts"]
            except Exception:
                continue
            pairs = []
            for fct in facts:
                if not isinstance(fct, dict):
                    continue
                a = str(fct.get("a", "")).strip()
                if not a or len(a) > 60 or not whole(x["t"], a):
                    continue
                for q in fct.get("qs", [])[:4]:
                    q = str(q).strip()
                    if q and not whole(q, a) and jacc(q, x["test_q"]) < 0.7:   # 실험 17과 같은 거르기
                        pairs.append((q, a))
            pairs = list(dict(pairs).items())
            if len(pairs) >= 3:
                out[x["t"]] = {"text": x["t"], "amap": dict(pairs)}
        print("gen", attempt, len(out), "/", len(sel), round(time.time() - t0), "s", flush=True)
    os.makedirs(RUN, exist_ok=True)
    with open(os.path.join(RUN, "qa_F.jsonl"), "w") as f:
        for x in sel:
            f.write(json.dumps(out.get(x["t"], {"text": x["t"], "amap": {}}), ensure_ascii=False) + "\n")
    print("끝", round(time.time() - t0))


def qsets(cond):
    src = {"U6": os.path.join(ROOT, "runs", "exp17u", "qa.jsonl"), "U12": os.path.join(ROOT, "runs", "exp17u12", "qa.jsonl"),
           "F": os.path.join(RUN, "qa_F.jsonl")}[cond]
    return {r["text"]: (r.get("amap") or {}) for r in jl(src)}


def stage_train(args):
    import exp17_hoh as H
    sel, _ = select()
    Q = qsets(args.cond)
    a = SimpleNamespace(seed=args.seed, lr=2e-5, bs=16, max_tokens=6144, epochs=6, reader=None, memory=None)
    mem = H.Mem(a)
    mem.qa = {}
    stat = {"targeted": [], "covered": [], "nq": []}
    for x in sel:
        am = Q.get(x["t"]) or {}
        if not am:
            continue
        mem.qa[x["t"]] = {"text": x["t"], "a": next(iter(am.values())), "qs": list(am), "amap": am}
        tg = sum(1 for v in am.values() if same_ans(v, x["A"]))
        stat["targeted"].append(tg)
        stat["covered"].append(tg > 0)
        stat["nq"].append(len(am))
    ts = [x["t"] for x in sel if x["t"] in mem.qa]
    build = lambda: mem.closed(ts) + [mem.text1(t) for t in ts]
    t0 = time.time()
    ex, tk, fl = mem.fit(build, a.epochs)
    tt = time.time() - t0
    ans, _ = mem.ask([x["test_q"] for x in sel])
    acc = [whole(p, x["A"]) for p, x in zip(ans, sel)]   # 질문이 없는 문장도 분모에 넣는다 (틀림)
    mean = lambda v: round(sum(v) / len(v), 3) if v else None
    out = {"cond": args.cond, "seed": args.seed, "n": len(sel), "trained_sentences": len(ts), "examples": ex, "tokens": tk, "flops": fl, "train_sec": round(tt),
           "test_q_acc": round(100 * sum(acc) / len(acc), 2), "q_per_sentence": mean(stat["nq"]), "targeted_per_sentence": mean(stat["targeted"]),
           "coverage": round(100 * mean(stat["covered"]), 1)}
    os.makedirs(RUN, exist_ok=True)
    json.dump(out, open(os.path.join(RUN, f"{args.cond}_s{args.seed}.json"), "w"), indent=1)
    print("끝", json.dumps(out, ensure_ascii=False), flush=True)


def stage_report(args):
    res = {}
    for fn in sorted(os.listdir(RUN)):
        if fn.endswith(".json") and "_s" in fn:
            d = json.load(open(os.path.join(RUN, fn)))
            res[f"{d['cond']}_s{d['seed']}"] = d
    k6 = json.load(open(os.path.join(ROOT, "runs", "exp20", "k6_s0.json")))
    res["T6_s0 (exp20 k6)"] = {k: k6.get(k) for k in ("test_q_acc", "examples", "tokens", "flops")}
    json.dump(res, open(os.path.join(ROOT, "results", "exp22_exhaustive.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["gen", "train", "report"])
    ap.add_argument("--cond", default="F", choices=["U6", "U12", "F"])
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    {"gen": stage_gen, "train": stage_train, "report": stage_report}[a.stage](a)
