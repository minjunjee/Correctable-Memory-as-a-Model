"""실험 19: 과거 질문 기록을 보고 만든 학습 질문이 시험이 물을 속성을 덮는가. 설계와 결과 전 기준은 docs/exp19-workload-questions.md.

사용:
  python exp19_workload.py gen --variant wa6|rand6|wa12     # 9B로 학습 질문 생성 (관문 문장 1,000개)
  python exp19_workload.py report
"""
import argparse, collections, json, os, random, re, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "runs", "exp19")
sys.path.insert(0, ROOT)


def jl(p):
    return [json.loads(l) for l in open(p)]


def wjl(p, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def toks(s):
    return set(re.findall(r"[a-z0-9]+", s.lower()))


def whole(pred, ans):
    t = toks(ans)
    return bool(t) and t <= toks(pred)


def jacc(a, b):
    A, B = toks(a), toks(b)
    return len(A & B) / max(1, len(A | B))


ART = {"the", "a", "an"}
V2 = False   # v2 지시문: 답을 짧은 구로 쓰라고 덧붙임 (첫 실행에서 9B가 절 전체를 답으로 복사해서)


def same_ans(x, y):
    """실험 17의 '시험 속성 포함' 계산과 같은 기준: 관사를 빼면 낱말 집합이 같다."""
    X, Y = toks(x) - ART, toks(y) - ART
    return bool(X) and X == Y


def split():
    facts = jl(os.path.join(ROOT, "runs", "exp17", "facts.jsonl"))
    tr = [f for f in facts if f["kind"] == "filler" and f["split"] == "train"]
    log = [f for i, f in enumerate(tr) if i % 2 == 0]
    rest = [f for i, f in enumerate(tr) if i % 2 == 1]
    rng = random.Random(19)
    gate = rng.sample(rest, 1000)
    return log, gate


def prompt(tok, fact, examples, n):
    ex = "\n".join(f"- {q}" for q in examples)
    u = (f"Here are questions that users actually asked about other, similar documents:\n{ex}\n\n"
         f"Sentence: {fact}\n\n"
         f"Write {n} questions that users are likely to ask about facts stated in this sentence, in the same style as the questions above, "
         "each with its short answer copied exactly from the sentence. Prefer the kinds of facts the users above asked about. "
         "Each question must name the subject explicitly, must be understandable without the sentence, and must not contain its answer.\n"
         + ("The answer must be the shortest phrase from the sentence that answers the question, usually one to four words "
            "(for example \"582\", \"Elisa Spiropali\", \"Rudeš\"), never a whole clause or sentence.\n" if V2 else "")
         + 'Output one JSON object and nothing else, like {"qa": [{"q": "...", "a": "..."}, ...]}.')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)


def stage_gen(args):
    from rank_bm25 import BM25Okapi
    from exp2_sleep import GEN, load
    from exp16_evolving import gen_batches
    log, gate = split()
    global V2
    V2 = args.variant.endswith("_v2")
    n = 12 if "12" in args.variant else 6
    tokd = [sorted(toks(f["q"])) for f in log]
    bm = BM25Okapi([list(t) for t in tokd])
    rng = random.Random(191)
    ex = {}
    for f in gate:
        if args.variant.startswith("rand"):
            cand = [x["q"] for x in rng.sample(log, 20) if x["title"] != f["title"]][:8]
        else:
            sc = bm.get_scores(sorted(toks(f["ev"])))
            order = sorted(range(len(log)), key=lambda i: -sc[i])
            cand = [log[i]["q"] for i in order[:40] if log[i]["title"] != f["title"]][:8]
        ex[f["ev"]] = cand
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    out = {}
    t0 = time.time()
    for attempt in range(3):
        todo = [f for f in gate if f["ev"] not in out]
        if not todo:
            break
        outs = gen_batches(tok, model, [prompt(tok, f["ev"], ex[f["ev"]], n) for f in todo], 400 if n <= 6 else 800, sample=attempt > 0)
        for f, o in zip(todo, outs):
            x, y = o.find("{"), o.rfind("}")
            try:
                pairs = [(d["q"].strip(), d["a"].strip()) for d in json.loads(o[x:y + 1])["qa"] if isinstance(d, dict)]
            except Exception:
                continue
            t = f["ev"]
            pairs = [(q, aa) for q, aa in pairs if q and aa and len(aa) <= 60 and whole(t, aa) and not whole(q, aa) and jacc(q, f["q"]) < 0.7]
            pairs = list(dict((q, aa) for q, aa in pairs).items())
            if len(pairs) >= 3:
                out[t] = {"text": t, "amap": dict(pairs[:n]), "examples": ex[t]}
        print("gen", args.variant, attempt, len(out), "/", len(gate), round(time.time() - t0), "s", flush=True)
    wjl(os.path.join(RUN, f"qa_{args.variant}.jsonl"), [out.get(f["ev"], {"text": f["ev"], "amap": {}, "examples": ex[f["ev"]]}) for f in gate])
    print("끝", round(time.time() - t0))


def stage_report(args):
    log, gate = split()
    ans = {f["ev"]: f["a"] for f in gate}
    res = {"n": len(gate)}
    srcs = {"unaware6": os.path.join(ROOT, "runs", "exp17u", "qa.jsonl"), "unaware12": os.path.join(ROOT, "runs", "exp17u12", "qa.jsonl")}
    for v in ("wa6", "rand6", "wa12", "wa6_v2", "rand6_v2", "wa12_v2"):
        srcs[v] = os.path.join(RUN, f"qa_{v}.jsonl")
    for v, p in srcs.items():
        if not os.path.exists(p):
            continue
        qa = {r["text"]: r for r in jl(p)}
        cov, lcov, nq, noq = [], [], [], 0
        for f in gate:
            r = qa.get(f["ev"])
            am = (r or {}).get("amap") or {}
            if not am:
                noq += 1
            cov.append(any(same_ans(a, ans[f["ev"]]) for a in am.values()))
            lcov.append(any(toks(ans[f["ev"]]) - ART <= toks(a) for a in am.values()))
            nq.append(len(am))
        res[v] = {"cover": round(100 * sum(cov) / len(cov), 1), "cover_lenient": round(100 * sum(lcov) / len(lcov), 1), "q_per_sentence": round(sum(nq) / len(nq), 2), "no_questions": noq}
    json.dump(res, open(os.path.join(ROOT, "results", "exp19_workload.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["gen", "report"])
    ap.add_argument("--variant", default="wa6", choices=["wa6", "rand6", "wa12", "wa6_v2", "rand6_v2", "wa12_v2"])
    a = ap.parse_args()
    {"gen": stage_gen, "report": stage_report}[a.stage](a)
