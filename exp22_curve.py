"""실험 22, 23의 표(논문 표 4)에서, 실험 20의 곡선(겨눈 질문 k개일 때의 정답률)을 각 방법의 문장별 겨눈 질문 수 분포에 걸어
정답률을 예측하고 실제와 비교한다. 학습은 하지 않는다. 출력 results/exp22_curve.json.
겨눈 질문은 두 가지로 센다: same(답의 낱말 집합이 시험 답과 같음, 표 4의 Aim과 같은 정의), contains(답에 시험 답의 낱말이 모두 있음, 논문 5절 셋째 문단의 정의)."""
import json, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp20_targets import select, whole, jl   # noqa: E402
from exp22_exhaustive import qsets, same_ans   # noqa: E402

R = json.load(open(os.path.join(ROOT, "results", "exp20_targets.json")))
curve = {k: R[f"k{k}"]["test_q_acc"] for k in (0, 1, 2, 4, 6)}
curve[3] = (curve[2] + curve[4]) / 2
curve[5] = (curve[4] + curve[6]) / 2
f = lambda k: curve[min(k, 6)]

sel, _ = select()
a6 = {r["text"]: (r.get("amap") or {}) for r in jl(os.path.join(ROOT, "runs", "exp23", "qa_A6.jsonl"))}
measured = {"U6": 47.4, "U12": 50.5, "F": 63.1, "A6": 67.8}
out = {"curve": curve, "rows": {}}
for c in ("U6", "U12", "F", "A6"):
    Q = a6 if c == "A6" else qsets(c)
    res = {}
    for kind, fn in (("same", same_ans), ("contains", lambda v, A: whole(v, A))):
        ks = [sum(1 for v in (Q.get(x["t"]) or {}).values() if fn(v, x["A"])) for x in sel]
        res[kind] = {"pred": round(sum(f(k) for k in ks) / len(ks), 1), "mean_k": round(sum(ks) / len(ks), 2),
                     "share_k0": round(100 * sum(k == 0 for k in ks) / len(ks), 1)}
    res["measured"] = measured[c]
    out["rows"][c] = res
    print(c, json.dumps(res, ensure_ascii=False))
json.dump(out, open(os.path.join(ROOT, "results", "exp22_curve.json"), "w"), ensure_ascii=False, indent=1)
