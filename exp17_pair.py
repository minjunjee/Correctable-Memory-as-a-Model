"""실험 17: 두 행의 예측을 질문끼리 짝지어 견준다 (paired bootstrap, 95% 구간).

쓰는 법: python exp17_pair.py A B [--sub small] [--months 2] [--ret last|all]
A, B에 쉼표로 여러 이름(seed마다 하나)을 주면 질문마다 seed 평균을 낸 뒤 짝짓는다.
A, B는 예측 파일 이름의 앞부분이다. 예: conf_s0.5_dated_readappend_dev_read_append, mix_s0.5_readappend_dev, read_append_dated_dev
그 뒤에 _m1.jsonl, _m2.jsonl을 붙여 읽는다(학습 전 모델이 읽는 행은 preds_ 뒤에 그대로 붙인다).

재는 것
- 새 답: 들어온 달의 바뀐 사실(개발용)에서 새 답이 낱말 단위로 들어 있는 비율, 달마다 구한 뒤 평균
- 옛 답: 같은 질문에서 새 답 없이 옛 답만 들어 있는 비율
- 유지(--ret last): 마지막 달에 "아직 안 바뀐 사실의 옛 값"과 "바뀌지 않은 사실"의 평균
- 유지(--ret all, 정식 판정용): 질문마다 해당하는 모든 달의 평균을 낸 뒤, "아직 안 바뀐 사실의 옛 값"(1 ~ 마지막 전 달)과 "바뀌지 않은 사실"(모든 달)의 평균
"""
import argparse, json, os, random
from exp17_hoh import whole

ap = argparse.ArgumentParser()
ap.add_argument("a"); ap.add_argument("b")
ap.add_argument("--sub", default="small")
ap.add_argument("--months", type=int, default=2)
ap.add_argument("--n", type=int, default=10000)
ap.add_argument("--ret", default="last", choices=["last", "all"])
args = ap.parse_args()

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", "exp17")
facts = {}
for l in open(os.path.join(R, "facts.jsonl")):
    f = json.loads(l)
    facts[f["id"]] = f


def load(pfx, m):
    p = os.path.join(R, args.sub, f"preds_{pfx}_m{m}.jsonl")
    return {d["id"]: d["pred"] for d in map(json.loads, open(p))}


def vecs1(pfx):
    """질문 id마다 0/1 점수. arr[m], old[m]: 들어온 달 m의 새 답과 옛 답. pend, fill: 유지 (질문마다 해당 달들의 평균)."""
    out = {"arr": {}, "old": {}}
    pend, fill = {}, {}
    for m in range(1, args.months + 1):
        P = load(pfx, m)
        ids = sorted(i for i in P if facts[i]["kind"] == "update" and facts[i]["month"] == m)
        out["arr"][m] = {i: float(whole(P[i], facts[i]["a"])) for i in ids}
        out["old"][m] = {i: float(whole(P[i], facts[i]["a_old"]) and not whole(P[i], facts[i]["a"])) for i in ids}
        if args.ret == "all" or m == args.months:
            for i in P:
                if facts[i]["kind"] == "update" and facts[i]["month"] > m:
                    pend.setdefault(i, []).append(whole(P[i], facts[i]["a_old"]))
                elif facts[i]["kind"] == "filler":
                    fill.setdefault(i, []).append(whole(P[i], facts[i]["a"]))
    out["pend"] = {i: sum(v) / len(v) for i, v in pend.items()}
    out["fill"] = {i: sum(v) / len(v) for i, v in fill.items()}
    return out


def vecs(pfxs):
    """쉼표로 준 여러 이름(seed)을 질문마다 평균한다."""
    vs = [vecs1(p) for p in pfxs.split(",")]
    avg = lambda ds: {i: sum(d[i] for d in ds) / len(ds) for i in ds[0]}
    return {"arr": {m: avg([v["arr"][m] for v in vs]) for m in vs[0]["arr"]}, "old": {m: avg([v["old"][m] for v in vs]) for m in vs[0]["old"]},
            "pend": avg([v["pend"] for v in vs]), "fill": avg([v["fill"] for v in vs])}


A, B = vecs(args.a), vecs(args.b)
rng = random.Random(0)


def diff_ci(groups):
    """groups: [(가중치, [(a 점수, b 점수), ...])]. 각 무리 안에서 질문을 다시 뽑아 가중 평균의 차이 분포를 만든다."""
    def stat(gs):
        return sum(w * sum(a - b for a, b in xs) / len(xs) for w, xs in gs)
    obs = stat(groups)
    bs = []
    for _ in range(args.n):
        bs.append(stat([(w, [xs[rng.randrange(len(xs))] for _ in xs]) for w, xs in groups]))
    bs.sort()
    return 100 * obs, 100 * bs[int(0.025 * args.n)], 100 * bs[int(0.975 * args.n)]


def pairs(ka, kb):
    ids = sorted(set(ka) & set(kb))
    return [(ka[i], kb[i]) for i in ids]


M = args.months
mean = lambda d: 100 * sum(d.values()) / len(d)
for key, lab in [("arr", "들어온 달의 새 답"), ("old", "들어온 달의 옛 답 (새 답 없이 옛 답만)")]:
    va = sum(mean(A[key][m]) for m in range(1, M + 1)) / M
    vb = sum(mean(B[key][m]) for m in range(1, M + 1)) / M
    d, lo, hi = diff_ci([(1 / M, pairs(A[key][m], B[key][m])) for m in range(1, M + 1)])
    print(f"{lab}: A {va:.1f}  B {vb:.1f}  A - B {d:+.1f} ({lo:+.1f} ~ {hi:+.1f})")
va = (mean(A["pend"]) + mean(A["fill"])) / 2
vb = (mean(B["pend"]) + mean(B["fill"])) / 2
d, lo, hi = diff_ci([(0.5, pairs(A["pend"], B["pend"])), (0.5, pairs(A["fill"], B["fill"]))])
print(f"유지 ({'마지막 달' if args.ret == 'last' else '모든 달'}): A {va:.1f}  B {vb:.1f}  A - B {d:+.1f} ({lo:+.1f} ~ {hi:+.1f})")
