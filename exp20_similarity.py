"""리뷰 R3c 대응 분석: 실험 20의 k 곡선이 "시험 질문과 의미가 가까운 학습 질문이 하나라도 있을 확률"로 설명되는가.
문장마다 시험 질문과 그 조건에서 학습한 겨눈 질문들의 최대 cosine(Qwen3-Embedding-4B, 질문끼리 같은 지시문)을 구하고,
같은 유사도 구간 안에서 조건별 정답률(seed 0, 1 평균)을 견준다. 결과: results/exp20_similarity.json"""
import json, os, sys
import numpy as np
import torch
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp20_targets import select, whole, toks
import exp17_dense as D

INSTR = "Instruct: Given a question, retrieve questions that ask for the same information\nQuery: "


def main():
    sel, _ = select()
    texts = []
    for x in sel:
        texts.append(INSTR + x["test_q"])
        texts.extend(INSTR + q for q in x["tq"])
    E = D.embed(texts, bs=64).cpu().numpy()
    n = len(sel)
    sims = np.zeros((n, 6)); jac = np.zeros((n, 6))
    for i, x in enumerate(sel):
        base = i * 7
        sims[i] = E[base + 1: base + 7] @ E[base]
        for j, q in enumerate(x["tq"]):
            A, B = toks(q), toks(x["test_q"]); jac[i, j] = len(A & B) / max(1, len(A | B))
    conds = {"k1": [0], "k2": [0, 1], "k4": [0, 1, 2, 3], "k6": list(range(6)), "rep6": [0]}
    acc = {}
    for c in conds:
        v = []
        for s in (0, 1):
            P = [json.loads(l) for l in open(os.path.join(ROOT, "runs", "exp20", f"preds_{c}_s{s}.jsonl"))]
            assert [p["t"] for p in P] == [x["t"] for x in sel]
            v.append([whole(p["pred"], p["A"]) for p in P])
        acc[c] = np.mean(np.array(v, dtype=float), axis=0)
    res = {"n": n, "maxsim_mean": {}, "jaccard_max_mean": {}, "bins": {}, "bins_jaccard": {}}
    edges = [0.0, 0.80, 0.85, 0.90, 1.01]
    for c, idx in conds.items():
        ms = sims[:, idx].max(1); mj = jac[:, idx].max(1)
        res["maxsim_mean"][c] = round(float(ms.mean()), 3)
        res["jaccard_max_mean"][c] = round(float(mj.mean()), 3)
        res["bins"][c] = []
        for lo, hi in zip(edges[:-1], edges[1:]):
            m = (ms >= lo) & (ms < hi)
            res["bins"][c].append({"range": [lo, hi], "n": int(m.sum()), "acc": round(100 * float(acc[c][m].mean()), 1) if m.sum() else None})
        res["bins_jaccard"][c] = []
        for lo, hi in [(0, 0.3), (0.3, 0.5), (0.5, 0.71)]:
            m = (mj >= lo) & (mj < hi)
            res["bins_jaccard"][c].append({"range": [lo, hi], "n": int(m.sum()), "acc": round(100 * float(acc[c][m].mean()), 1) if m.sum() else None})
    # 같은 질문 하나(tq0)만 공유하는 k1과 rep6: 유사도가 같으므로 차이는 되풀이의 몫. k6에서 tq0보다 더 가까운 질문이 없는 문장만 따로 본다
    only0 = sims[:, 0] >= sims[:, 1:].max(1)
    res["k6_where_first_is_closest"] = {"n": int(only0.sum()), "k6": round(100 * float(acc["k6"][only0].mean()), 1),
                                        "k1": round(100 * float(acc["k1"][only0].mean()), 1), "rep6": round(100 * float(acc["rep6"][only0].mean()), 1)}
    json.dump(res, open(os.path.join(ROOT, "results", "exp20_similarity.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
