"""실험 20의 차이(k = 6 대 k = 1, k = 6 대 같은 질문 6번)에 문장 단위 paired bootstrap 95% 구간을 붙인다.
문장마다 두 seed의 정답 여부를 평균한 뒤, 같은 문장 표본을 두 조건에 함께 다시 뽑는다(10,000번). 출력 results/exp20_ci.json."""
import json, os, random, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp20_targets import whole

def acc(cond):
    per = {}
    for s in (0, 1):
        p = os.path.join(ROOT, "runs", "exp20", f"preds_{cond}_s{s}.jsonl")
        for r in map(json.loads, open(p)):
            per.setdefault(r["t"], []).append(1.0 if whole(r["pred"], r["A"]) else 0.0)
    return {t: sum(v) / len(v) for t, v in per.items()}

def ci(a, b, B=10000, seed=0):
    ts = sorted(set(a) & set(b))
    d = [a[t] - b[t] for t in ts]
    rng = random.Random(seed)
    n = len(d)
    bs = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return round(100 * sum(d) / n, 1), round(100 * bs[int(0.025 * B)], 1), round(100 * bs[int(0.975 * B)], 1), n

out = {}
for pfx, name in (("", "0.8B"), ("m2b_", "2B"), ("m4b_", "4B"), ("q25_", "Qwen2.5-1.5B"), ("q7b_", "Qwen2.5-7B")):
    k1, k6, rep = acc(pfx + "k1"), acc(pfx + "k6"), acc(pfx + "rep6")
    out[name] = {"k6_minus_k1": ci(k6, k1), "k6_minus_rep6": ci(k6, rep), "rep6_minus_k1": ci(rep, k1)}
    print(name, out[name], flush=True)
json.dump(out, open(os.path.join(ROOT, "results", "exp20_ci.json"), "w"), indent=1)
