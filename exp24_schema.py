"""실험 24 (리뷰 대응): 물을 필드의 목록(schema)만 알고, 이 문장에서 어느 필드를 물을지는 모를 때.
설계와 결과 전 기준은 docs/exp24-schema.md. 실험 20, 22, 23과 같은 문장 2,000개, 같은 학습 설정(질문 + 문장 글, 6 epoch).

  S6 : 9B가 다른 문장들(학습용 사실 가운데 이 2,000개가 아닌 것)의 HoH 질문에서 속성 이름을 뽑고, 가장 자주 나온 50개를
       목록으로 만든다. 문장마다 이 목록 전체와 문장만 보여 주고, 목록에 있는 종류의 사실을 묻는 질문 6개와 답을 쓰게 한다.
       시험 질문도, 시험 속성의 이름도 생성기에 주지 않는다.

사용:
  python exp24_schema.py schema     # 속성 이름 뽑기, 목록 만들기, 질문 생성 (9B)
  python exp24_schema.py train --seed 0
"""
import argparse, collections, json, os, re, sys, time
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "runs", "exp24")
sys.path.insert(0, ROOT)
from exp20_targets import select, whole, jl   # noqa: E402
from exp23_targeting import p_attr, jacc, same_ans   # noqa: E402

TOPK = 50


def norm(a):
    a = re.sub(r"[^a-z0-9 ]+", " ", a.lower())
    a = re.sub(r"^(the|a|an) ", "", a.strip())
    return re.sub(r"\s+", " ", a).strip()


def p_schema(tok, sent, kinds):
    u = (f"Sentence: {sent}\n\nUsers of this memory ask about facts of these kinds: {', '.join(kinds)}.\n\n"
         "Write 6 differently worded questions about facts of these kinds that the sentence states, each with its short answer copied "
         "exactly from the sentence (the shortest phrase, usually one to four words). Each question must name the subject explicitly, "
         "must be understandable without the sentence, and must not contain the answer.\n"
         'Output one JSON object and nothing else, like {"qa": [{"q": "...", "a": "..."}, ...]}.')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)


def parse_json(o, key):
    i, j = o.find("{"), o.rfind("}")
    try:
        return json.loads(o[i:j + 1])[key]
    except Exception:
        return None


def stage_schema(args):
    from exp2_sleep import GEN, load
    from exp16_evolving import gen_batches
    sel, _ = select()
    mine = {x["t"] for x in sel}
    facts = jl(os.path.join(ROOT, "runs", "exp17", "facts.jsonl"))
    log = [f["q"] for f in facts if f["kind"] == "filler" and f["split"] == "train" and f["ev"] not in mine]
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    t0 = time.time()
    outs = gen_batches(tok, model, [p_attr(tok, q) for q in log], 60)
    names = [norm(str(parse_json(o, "attribute") or "")) for o in outs]
    cnt = collections.Counter(n for n in names if n)
    kinds = [n for n, _ in cnt.most_common(TOPK)]
    covered_log = sum(cnt[n] for n in kinds) / max(1, sum(cnt.values()))
    # 진단: 2,000문장의 시험 속성 이름(실험 23에서 시험 질문으로 뽑은 것)이 목록에 글자 그대로 있는 비율. 생성에는 쓰지 않는다
    a6 = {r["text"]: norm(r.get("attr", "")) for r in jl(os.path.join(ROOT, "runs", "exp23", "qa_A6.jsonl"))}
    in_list = sum(1 for x in sel if a6.get(x["t"]) in set(kinds)) / len(sel)
    meta = {"log_questions": len(log), "distinct_names": len(cnt), "kinds": kinds, "log_share_in_top": round(100 * covered_log, 1),
            "test_attr_in_list_exact": round(100 * in_list, 1)}
    print("schema", json.dumps(meta, ensure_ascii=False), round(time.time() - t0), flush=True)
    out = {}
    for attempt in range(3):
        todo = [x for x in sel if x["t"] not in out]
        if not todo:
            break
        res = gen_batches(tok, model, [p_schema(tok, x["t"], kinds) for x in todo], 400, sample=attempt > 0)
        for x, o in zip(todo, res):
            qa = parse_json(o, "qa")
            if not isinstance(qa, list):
                continue
            pairs = [(str(d.get("q", "")).strip(), str(d.get("a", "")).strip()) for d in qa if isinstance(d, dict)]
            pairs = [(q, a) for q, a in pairs if q and a and len(a) <= 60 and whole(x["t"], a) and not whole(q, a) and jacc(q, x["test_q"]) < 0.7]
            pairs = list(dict(pairs).items())
            if len(pairs) >= 3:
                out[x["t"]] = {"text": x["t"], "amap": dict(pairs[:6])}
        print("gen", attempt, len(out), round(time.time() - t0), flush=True)
    os.makedirs(RUN, exist_ok=True)
    json.dump(meta, open(os.path.join(RUN, "schema.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(RUN, "qa_S6.jsonl"), "w") as f:
        for x in sel:
            f.write(json.dumps(out.get(x["t"], {"text": x["t"], "amap": {}}), ensure_ascii=False) + "\n")
    tg = [sum(1 for v in out.get(x["t"], {}).get("amap", {}).values() if same_ans(v, x["A"])) for x in sel]
    print("끝", json.dumps({"q_per_sentence": round(sum(len(out.get(x["t"], {}).get("amap", {})) for x in sel) / len(sel), 2),
                            "coverage": round(100 * sum(t > 0 for t in tg) / len(sel), 1), "targeted_per_sentence": round(sum(tg) / len(sel), 2)}), flush=True)


def stage_train(args):
    import exp17_hoh as H
    sel, _ = select()
    Q = {r["text"]: (r.get("amap") or {}) for r in jl(os.path.join(RUN, "qa_S6.jsonl"))}
    a = SimpleNamespace(seed=args.seed, lr=2e-5, bs=16, max_tokens=6144, epochs=6, reader=None, memory=None)
    mem = H.Mem(a)
    mem.qa = {}
    for x in sel:
        am = Q.get(x["t"]) or {}
        if am:
            mem.qa[x["t"]] = {"text": x["t"], "a": next(iter(am.values())), "qs": list(am), "amap": am}
    ts = [x["t"] for x in sel if x["t"] in mem.qa]
    build = lambda: mem.closed(ts) + [mem.text1(t) for t in ts]
    t0 = time.time()
    ex, tk, fl = mem.fit(build, a.epochs)
    tt = time.time() - t0
    ans, _ = mem.ask([x["test_q"] for x in sel])
    acc = [whole(p, x["A"]) for p, x in zip(ans, sel)]   # 질문이 없는 문장도 분모에 넣는다 (틀림)
    tg = [sum(1 for v in (Q.get(x["t"]) or {}).values() if same_ans(v, x["A"])) for x in sel]
    out = {"cond": "S6", "seed": args.seed, "n": len(sel), "trained": len(ts), "examples": ex, "tokens": tk, "flops": fl, "train_sec": round(tt),
           "test_q_acc": round(100 * sum(acc) / len(acc), 2),
           "q_per_sentence": round(sum(len(Q.get(x["t"]) or {}) for x in sel) / len(sel), 2),   # 분모는 2,000문장
           "coverage": round(100 * sum(t > 0 for t in tg) / len(sel), 1), "targeted_per_sentence": round(sum(tg) / len(sel), 2)}
    os.makedirs(RUN, exist_ok=True)
    json.dump(out, open(os.path.join(RUN, f"S6_s{args.seed}.json"), "w"), indent=1)
    with open(os.path.join(RUN, f"preds_S6_s{args.seed}.jsonl"), "w") as f:
        for x, p in zip(sel, ans):
            f.write(json.dumps({"t": x["t"], "q": x["test_q"], "A": x["A"], "pred": p}, ensure_ascii=False) + "\n")
    print("끝", json.dumps(out, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["schema", "train"])
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    {"schema": stage_schema, "train": stage_train}[a.stage](a)
