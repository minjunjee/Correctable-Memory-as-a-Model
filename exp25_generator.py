"""실험 25 (리뷰와 Limitations 대응): 학습 질문을 만드는 모델을 바꾸면 결과가 달라지나.
설계와 결과 전 기준은 docs/exp25-generator.md. 실험 20, 22 ~ 24와 같은 문장 2,000개, 같은 학습 설정(질문 + 문장 글, 6 epoch).

  H6 : Claude Haiku 5.5가 실험 17 v3.18과 같은 지시문(정답 없이, 문장의 서로 다른 사실 6개)으로 질문과 답을 쓴다.
       거르기도 같다(답은 문장에 글자 그대로, 질문에 답 없음, 답 60자 이하, HoH 질문과 낱말 겹침 0.7 미만, 3쌍 이상).
       비교 대상은 같은 지시문의 Qwen3.5-9B(실험 22 U6, 두 seed 평균 46.8%).

사용:
  python exp25_generator.py gen          # Message Batches API로 질문 생성 (venv_memo의 python을 부른다, .env의 키를 환경에 올린 뒤)
  python exp25_generator.py train --seed 0
"""
import argparse, json, os, subprocess, sys, time
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(ROOT, "runs", "exp25")
sys.path.insert(0, ROOT)
from exp20_targets import select, jl   # noqa: E402
from exp17_hoh import whole, jacc   # noqa: E402
from exp23_targeting import same_ans   # noqa: E402

VPY = os.path.join(ROOT, "venv_memo", "bin", "python")
MODEL = "claude-haiku-5-5"


def prompt(fact, n=6):   # exp17_hoh.qa_prompt_unaware와 같은 글
    return (f"Sentence: {fact}\n\n"
            f"Write {n} questions, each about a different fact stated in the sentence, with its short answer copied exactly from the sentence. "
            "Each question must name the subject explicitly, must be understandable without the sentence, and must not contain its answer.\n"
            'Output one JSON object and nothing else, like {"qa": [{"q": "...", "a": "..."}, ...]}.')


def stage_gen(args):
    sel, _ = select()
    os.makedirs(RUN, exist_ok=True)
    fin, fout = os.path.join(RUN, "req.jsonl"), os.path.join(RUN, "resp.jsonl")
    with open(fin, "w") as f:
        for i, x in enumerate(sel):
            f.write(json.dumps({"id": f"s{i}", "params": {"model": MODEL, "max_tokens": 800, "thinking": {"type": "disabled"},
                                                         "messages": [{"role": "user", "content": prompt(x["t"])}]}}, ensure_ascii=False) + "\n")
    t0 = time.time()
    subprocess.run([VPY, os.path.join(ROOT, "claude_batch.py"), fin, fout], check=True)
    resp = {r["id"]: r for r in jl(fout)}
    out, tin, tout, err = {}, 0, 0, 0
    for i, x in enumerate(sel):
        r = resp.get(f"s{i}", {})
        tin += r.get("in", 0); tout += r.get("out", 0); err += bool(r.get("error"))
        o = r.get("text", "")
        a, b = o.find("{"), o.rfind("}")
        try:
            pairs = [(str(d["q"]).strip(), str(d["a"]).strip()) for d in json.loads(o[a:b + 1])["qa"] if isinstance(d, dict)]
        except Exception:
            continue
        pairs = [(q, aa) for q, aa in pairs if q and aa and len(aa) <= 60 and whole(x["t"], aa) and not whole(q, aa) and jacc(q, x["test_q"]) < 0.7]
        pairs = list(dict(pairs).items())
        if len(pairs) >= 3:
            out[x["t"]] = {"text": x["t"], "amap": dict(pairs[:6])}
    with open(os.path.join(RUN, "qa_H6.jsonl"), "w") as f:
        for x in sel:
            f.write(json.dumps(out.get(x["t"], {"text": x["t"], "amap": {}}), ensure_ascii=False) + "\n")
    tg = [sum(1 for v in out.get(x["t"], {}).get("amap", {}).values() if same_ans(v, x["A"])) for x in sel]
    print("끝", json.dumps({"got": len(out), "errors": err, "in_tokens": tin, "out_tokens": tout, "sec": round(time.time() - t0),
                            "q_per_sentence": round(sum(len(out.get(x["t"], {}).get("amap", {})) for x in sel) / len(sel), 2),
                            "coverage": round(100 * sum(t > 0 for t in tg) / len(sel), 1), "targeted_per_sentence": round(sum(tg) / len(sel), 2)}), flush=True)


def stage_train(args):
    import exp17_hoh as H
    sel, _ = select()
    Q = {r["text"]: (r.get("amap") or {}) for r in jl(os.path.join(RUN, "qa_H6.jsonl"))}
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
    acc = [whole(p, x["A"]) for p, x in zip(ans, sel)]
    tg = [sum(1 for v in (Q.get(x["t"]) or {}).values() if same_ans(v, x["A"])) for x in sel]
    out = {"cond": "H6", "seed": args.seed, "n": len(sel), "trained": len(ts), "examples": ex, "tokens": tk, "flops": fl, "train_sec": round(tt),
           "test_q_acc": round(100 * sum(acc) / len(acc), 2),
           "q_per_sentence": round(sum(len(Q.get(x["t"]) or {}) for x in sel) / len(sel), 2),
           "coverage": round(100 * sum(t > 0 for t in tg) / len(sel), 1), "targeted_per_sentence": round(sum(tg) / len(sel), 2)}
    json.dump(out, open(os.path.join(RUN, f"H6_s{args.seed}.json"), "w"), indent=1)
    with open(os.path.join(RUN, f"preds_H6_s{args.seed}.jsonl"), "w") as f:
        for x, p in zip(sel, ans):
            f.write(json.dumps({"t": x["t"], "q": x["test_q"], "A": x["A"], "pred": p}, ensure_ascii=False) + "\n")
    print("끝", json.dumps(out, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["gen", "train"])
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    {"gen": stage_gen, "train": stage_train}[a.stage](a)
