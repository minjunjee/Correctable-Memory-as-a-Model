"""실험 33: HoH-QA 채점 규칙(정답의 낱말이 모두 예측에 들어 있으면 맞음)을 Claude Haiku 5.5 판정과 견준다 (리뷰 대응, 12월 4일).
시험용 예측에서 600개를 뽑는다: 세 체계(독자 혼자, 정답 보고 만든 기억 + 근거 확인, 정답 없이 만든 기억 + 근거 확인, 각 seed 0)
x 세 종류(들어온 달의 바뀐 사실은 새 값, 아직 안 바뀐 사실은 옛 값, 바뀌지 않은 사실은 그 값) x 66 ~ 67개, 무작위(seed 0).
Haiku에게 질문, 기준 답, 모델 답을 주고 같은 답인지 yes/no로 묻는다. 결과 results/exp33_scoring.json.
사용: python exp33_scoring_check.py make  ->  venv_memo/bin/python claude_batch.py <req> <res>  ->  python exp33_scoring_check.py score
"""
import json, os, random, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp17_hoh import whole, jl, wjl

R = os.path.join(ROOT, "runs")
D = os.path.join(R, "exp33")
SYSTEMS = [("reader alone", "exp17", "read_append_r9B_test"),
           ("targeted + check", "exp17", "ft_s0.5_test_readappend_seed0_test_agree_r9B"),
           ("untargeted + check", "exp17u", "ft_s0.5_test_readappend_seed0_test_agree_r9B")]
SYS = ("You grade short answers to questions. Given a question, a reference answer and a model answer, decide whether the model answer "
       "gives the reference answer: the same entity, number, date or value, possibly with extra words or a different but equivalent wording. "
       "If the model answer gives a different value, or gives the reference together with a conflicting value, it does not. "
       "Reply with exactly one word: yes or no.")


def make():
    facts = {f["id"]: f for f in jl(os.path.join(R, "exp17", "facts.jsonl"))}
    rng = random.Random(0)
    items = []
    for name, folder, pfx in SYSTEMS:
        pool = {"new": [], "old": [], "fill": []}
        for m in range(1, 7):
            for d in jl(os.path.join(R, folder, f"preds_{pfx}_m{m}.jsonl")):
                f = facts[d["id"]]
                if f["kind"] == "filler":
                    pool["fill"].append((m, d, f, f["a"]))
                elif f["month"] == m:
                    pool["new"].append((m, d, f, f["a"]))
                elif f["month"] > m:
                    pool["old"].append((m, d, f, f["a_old"]))
        for kind, xs in pool.items():
            for m, d, f, gold in rng.sample(xs, 67 if kind != "fill" else 66):
                items.append({"id": f"x{len(items)}", "system": name, "kind": kind, "month": m, "q": f["q"], "gold": gold,
                              "pred": d["pred"], "contain": whole(d["pred"], gold)})
    os.makedirs(D, exist_ok=True)
    wjl(os.path.join(D, "items.jsonl"), items)
    req = [{"id": x["id"], "params": {"model": "claude-haiku-5-5", "max_tokens": 5, "system": SYS, "thinking": {"type": "disabled"},
                                      "messages": [{"role": "user", "content": f"Question: {x['q']}\nReference answer: {x['gold']}\nModel answer: {x['pred']}"}]}}
           for x in items]
    wjl(os.path.join(D, "req.jsonl"), req)
    print("items", len(items))


def score():
    items = {x["id"]: x for x in jl(os.path.join(D, "items.jsonl"))}
    res = {r["id"]: r for r in jl(os.path.join(D, "res.jsonl"))}
    rows = []
    for i, x in items.items():
        t = (res.get(i, {}).get("text") or "").strip().lower()
        if t.startswith("yes") or t.startswith("no"):
            rows.append((x, t.startswith("yes")))
    out = {"n": len(rows), "n_items": len(items)}

    def stat(rs):
        a = sum(c == j for x, j in rs for c in [x["contain"]])
        tp = sum(x["contain"] and j for x, j in rs); fp = sum(x["contain"] and not j for x, j in rs); fn = sum((not x["contain"]) and j for x, j in rs)
        return {"n": len(rs), "agree": round(100 * a / max(1, len(rs)), 1), "contain_rate": round(100 * sum(x["contain"] for x, _ in rs) / max(1, len(rs)), 1),
                "judge_rate": round(100 * sum(j for _, j in rs) / max(1, len(rs)), 1), "false_pos": fp, "false_neg": fn, "true_pos": tp}
    out["all"] = stat(rows)
    for key in ("system", "kind"):
        for v in sorted({x[key] for x, _ in rows}):
            out[f"{key}={v}"] = stat([(x, j) for x, j in rows if x[key] == v])
    out["disagreements"] = [{"system": x["system"], "kind": x["kind"], "q": x["q"], "gold": x["gold"], "pred": x["pred"], "contain": x["contain"], "judge": j}
                            for x, j in rows if x["contain"] != j]
    json.dump(out, open(os.path.join(ROOT, "results", "exp33_scoring.json"), "w"), indent=1, ensure_ascii=False)
    for k, v in out.items():
        if k not in ("disagreements",):
            print(k, v)


if __name__ == "__main__":
    {"make": make, "score": score}[sys.argv[1]]()
