"""실험 21 결과 모으기: runs/exp15/eval_*.json에서 실험 21 행과 비교 행을 모아 results/exp21_robust.json을 쓰고,
바뀐 단계에서 새 값과 옛 값을 말한 비율(바뀐 답 사례의 바뀐 단계 1,986개 전부, exp15_mquake.hit)도 계산한다."""
import json, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp15_mquake import hit
RUN = os.path.join(ROOT, "runs", "exp15")
E = {}
for l in open(os.path.join(RUN, "edits.jsonl")):
    e = json.loads(l); E[e["cloze"].strip()] = e


def changed_hops(name):
    p = os.path.join(RUN, f"hops_{name}.jsonl")
    if not os.path.exists(p):
        return None
    n = new = old = 0
    for l in open(p):
        t = json.loads(l)
        if t["kind"] != "edited":
            continue
        for h in t["hops"]:
            cz = h["cloze"].strip()
            if cz in E:
                n += 1; new += hit(h["pred"], h["gold"]); old += hit(h["pred"], [E[cz]["old"]])
    return {"n": n, "new": round(100 * new / n, 1), "old": round(100 * old / n, 1)}


rows = ["world", "world-read", "world-read-follow", "base-read", "merge_a0.25", "merge_a0.5", "merge_ta", "merge_ties", "merge_dare",
        "mergeft_a0.25", "mergeft_a0.5", "mergeft_a0.6", "mergeft_a0.7", "mergeft_a0.8", "mergeft_a0.9", "ft", "ours"]
res = {}
for r in rows:
    p = os.path.join(RUN, f"eval_{r}.json")
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    res[r] = {"multihop_edited": round(100 * d["multihop_edited"], 1), "multihop_unedited": round(100 * d["multihop_unedited"], 1),
              "hop_edited": round(100 * d["hop_edited"], 1), "hop_unedited": round(100 * d["hop_unedited"], 1), "changed_hops": changed_hops(r)}
os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
json.dump(res, open(os.path.join(ROOT, "results", "exp21_robust.json"), "w"), ensure_ascii=False, indent=1)
for k, v in res.items():
    print(k, v)
