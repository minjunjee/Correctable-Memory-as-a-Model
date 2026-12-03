"""실험 27 결과 모으기: 행마다 여러 단계 정답률과 단계 정답률, 바뀐 단계의 새 값/옛 값, 그리고 θ0 + 읽기 대 학습 전 모델 + 읽기의
바뀐 답 사례 paired bootstrap 95% 구간(2,000번). 결과 results/exp27_q25.json."""
import collections, json, os, random, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp15_mquake import hit, jl
RUN = os.path.join(ROOT, "runs", "exp15_q25")
tests = jl(os.path.join(RUN, "tests.jsonl"))
E = {e["cloze"].strip(): e for e in jl(os.path.join(RUN, "edits.jsonl"))}


def case_ok(name):
    ok = collections.defaultdict(lambda: False)
    for c in jl(os.path.join(RUN, f"chains_{name}.jsonl")):
        ok[c["t"]] = ok[c["t"]] or hit(c["final"], tests[c["t"]]["gold"])
    return {ti: ok[ti] for ti, t in enumerate(tests) if t["kind"] == "edited"}


def changed(name):
    n = new = old = 0
    for t in jl(os.path.join(RUN, f"hops_{name}.jsonl")):
        if t["kind"] != "edited":
            continue
        for h in t["hops"]:
            cz = h["cloze"].strip()
            if cz in E:
                n += 1; new += hit(h["pred"], h["gold"]); old += hit(h["pred"], [E[cz]["old"]])
    return {"n": n, "new": round(100 * new / n, 1), "old": round(100 * old / n, 1)}


res = {}
for name in ("world", "base-read", "world-read", "merge_a0.5", "merge_a0.7", "merge_a0.8", "merge_ta", "merge_ties", "merge_dare", "ours"):
    d = json.load(open(os.path.join(RUN, f"eval_{name}.json")))
    res[name] = {k: round(100 * d[k], 1) for k in ("multihop_edited", "multihop_unedited", "hop_edited", "hop_unedited")}
    res[name]["changed_hops"] = changed(name)
    t = json.load(open(os.path.join(RUN, f"train_{name.split('-')[0]}.json"))) if os.path.exists(os.path.join(RUN, f"train_{name.split('-')[0]}.json")) else {}
    res[name]["examples"] = t.get("examples")
    print(name, res[name], flush=True)
a, b = case_ok("world-read"), case_ok("base-read")
ts = sorted(a)
d = [float(a[t]) - float(b[t]) for t in ts]
rng = random.Random(0)
bs = sorted(sum(d[rng.randrange(len(d))] for _ in range(len(d))) / len(d) for _ in range(2000))
res["world-read_minus_base-read_edited"] = [round(100 * sum(d) / len(d), 1), round(100 * bs[50], 1), round(100 * bs[1949], 1)]
print("diff", res["world-read_minus_base-read_edited"])
json.dump(res, open(os.path.join(ROOT, "results", "exp27_q25.json"), "w"), indent=1)
