"""실험 17 v3.20 / v3.21: 후보 M의 확신 문턱 τ를 개발용에서 고른다 (docs/exp17-hoh.md v3.20의 규칙, 결과 전에 적음).

규칙: 유지가 9B + 읽기보다 1점 넘게 낮지 않은 τ 가운데 들어온 달의 새 답이 가장 높은 것. 후보 τ: 0.5 ~ 0.95 (0.05 간격), 0.97, 0.99.
쓰는 법: EXP17_SUFFIX=u12d CUDA_VISIBLE_DEVICES=... python exp17_tau.py ft_s0.5_dev_readappend_seed0
"""
import json, os, sys
from exp17_hoh import whole, load_facts, world_at, RUN
from exp13_factcons import BM25


class A:
    small = False


name = sys.argv[1]
facts = load_facts(A)
rd = lambda p: {d["id"]: d for d in map(json.loads, open(os.path.join(RUN, p)))}
ev = [f for f in facts if f["kind"] == "update" and f["split"] == "dev"] + [f for f in facts if f["kind"] == "filler" and f["split"] == "test"]
data = {}
for m in range(1, 7):
    cur = world_at(facts, m)
    store = sorted(set(cur) | {f["ev_old"] for f in facts if f["kind"] == "update"})
    top = BM25(store).top([f["q"] for f in ev], 5).tolist()
    notes = {f["id"]: " ".join(store[i] for i in ix) for f, ix in zip(ev, top)}
    al, r9 = rd(f"preds_{name}_dev_m{m}.jsonl"), rd(f"preds_read_append_r9B_dev_m{m}.jsonl")
    data[m] = [(f, al[f["id"]]["pred"], al[f["id"]].get("p") or 0, r9[f["id"]]["pred"],
                bool(al[f["id"]]["pred"].strip()) and whole(notes[f["id"]], al[f["id"]]["pred"])) for f in ev]


def metr(choose):
    arr, pend, fill = [], {}, {}
    for m, rows in data.items():
        for f, a, p, r, sup in rows:
            y = choose(a, p, r, sup)
            if f["kind"] == "filler":
                fill.setdefault(f["id"], []).append(whole(y, f["a"]))
            elif f["month"] == m:
                arr.append(whole(y, f["a"]))
            elif f["month"] > m:
                pend.setdefault(f["id"], []).append(whole(y, f["a_old"]))
    mean = lambda d: 100 * sum(sum(v) / len(v) for v in d.values()) / len(d)
    return round(100 * sum(arr) / len(arr), 1), round((mean(pend) + mean(fill)) / 2, 1)


base = metr(lambda a, p, r, sup: r)
out = {"9B 읽기": base, "규칙(문턱 없음)": metr(lambda a, p, r, sup: a if sup else r), "τ": {}}
best = None
for t in [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.97, 0.99]:
    n, ret = metr(lambda a, p, r, sup, t=t: a if (sup and p >= t) else r)
    out["τ"][str(t)] = (n, ret)
    if ret >= base[1] - 1 and (best is None or n > best[1]):
        best = (t, n, ret)
out["고른 τ"] = best
json.dump(out, open(os.path.join(RUN, f"tau_{name}.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False))
