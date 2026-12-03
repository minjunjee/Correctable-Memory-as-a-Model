"""실험 26 결과 모으기: c마다 단계 정답률(바뀐 답 사례, 바뀌지 않은 사례)과 바뀐 단계의 새 값과 옛 값 비율. results/exp26_merge_norm.json에 더한다."""
import json, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp15_mquake import hit
RUN = os.path.join(ROOT, "runs", "exp15")
E = {json.loads(l)["cloze"].strip(): json.loads(l) for l in open(os.path.join(RUN, "edits.jsonl"))}


def changed(name):
    n = new = old = 0
    for l in open(os.path.join(RUN, f"hops_{name}.jsonl")):
        t = json.loads(l)
        if t["kind"] != "edited":
            continue
        for h in t["hops"]:
            cz = h["cloze"].strip()
            if cz in E:
                n += 1; new += hit(h["pred"], h["gold"]); old += hit(h["pred"], [E[cz]["old"]])
    return {"n": n, "new": round(100 * new / n, 1), "old": round(100 * old / n, 1)}


res = json.load(open(os.path.join(ROOT, "results", "exp26_merge_norm.json")))
rows = {}
for c, name in [(1.0, "merge_ta"), (1.25, "merge_ta_c1.25"), (1.5, "merge_ta_c1.5"), (1.75, "merge_ta_c1.75"), (2.155, "merge_ta_c2.155"), (3.0, "merge_ta_c3"), (4.0, "merge_ta_c4")]:
    p = os.path.join(RUN, f"eval_{name}.json")
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    rows[str(c)] = {"hop_edited": round(100 * d["hop_edited"], 1), "hop_unedited": round(100 * d["hop_unedited"], 1), "changed_hops": changed(name)}
    print(c, rows[str(c)], flush=True)
res["scaled_task_arithmetic"] = rows
lin = {}
for a, name in [(0.25, "merge_a0.25"), (0.5, "merge_a0.5"), (0.7, "merge_a0.7"), (0.8, "merge_a0.8"), (0.9, "merge_a0.9")]:
    p = os.path.join(RUN, f"eval_{name}.json")
    if os.path.exists(p) and os.path.exists(os.path.join(RUN, f"hops_{name}.jsonl")):
        d = json.load(open(p))
        lin[str(a)] = {"hop_edited": round(100 * d["hop_edited"], 1), "hop_unedited": round(100 * d["hop_unedited"], 1), "changed_hops": changed(name)}
        print("linear", a, lin[str(a)], flush=True)
res["linear_memo_style"] = lin
split = {}
for tag in ("embonly", "layonly"):
    name = f"merge_ta_c2.155_{tag}"
    p = os.path.join(RUN, f"eval_{name}.json")
    if os.path.exists(p):
        d = json.load(open(p))
        split[tag] = {"hop_edited": round(100 * d["hop_edited"], 1), "hop_unedited": round(100 * d["hop_unedited"], 1), "changed_hops": changed(name)}
        print("split", tag, split[tag], flush=True)
res["split_c2.155"] = split
e24 = {}
for name in ("e24_lin0.5", "e24_ta", "e24_ties"):
    p = os.path.join(RUN, f"eval_{name}.json")
    if os.path.exists(p):
        d = json.load(open(p))
        e24[name] = {"hop_edited": round(100 * d["hop_edited"], 1), "hop_unedited": round(100 * d["hop_unedited"], 1), "changed_hops": changed(name)}
        print("e24", name, e24[name], flush=True)
res["step_matched_merges"] = e24
json.dump(res, open(os.path.join(ROOT, "results", "exp26_merge_norm.json"), "w"), indent=1)
