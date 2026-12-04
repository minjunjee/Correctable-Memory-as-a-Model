"""실험 32 집계: MQuAKE 복습, 선형 α = 0.5, TIES를 갱신 seed 0(기존), 1, 2로. 여러 단계 정답률, 단계 정답률, 바뀐 단계의 새 값 / 옛 값.
판정 기준은 docs/exp32-mquake-seeds.md(결과 전). 결과 results/exp32_mquake_seeds.json."""
import json, os, statistics, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp15_mquake import hit, jl

RUN = os.path.join(ROOT, "runs", "exp15")
E = {e["cloze"].strip(): e for e in jl(os.path.join(RUN, "edits.jsonl"))}
ROWS = {"Replay": ["ours", "ours_s1", "ours_s2"], "Linear 0.5": ["merge_a0.5", "merge_a0.5_s1", "merge_a0.5_s2"],
        "TIES": ["merge_ties", "merge_ties_s1", "merge_ties_s2"],
        "Task arithmetic": ["merge_ta", "merge_ta_s1", "merge_ta_s2"], "DARE": ["merge_dare", "merge_dare_s1", "merge_dare_s2"]}


def changed(name):
    n = new = old = 0
    for t in jl(os.path.join(RUN, f"hops_{name}.jsonl")):
        if t["kind"] != "edited":
            continue
        for h in t["hops"]:
            cz = h["cloze"].strip()
            if cz in E:
                n += 1; new += hit(h["pred"], h["gold"]); old += hit(h["pred"], [E[cz]["old"]])
    return 100 * new / n, 100 * old / n


out = {}
for row, names in ROWS.items():
    per = []
    for nm in names:
        p = os.path.join(RUN, f"eval_{nm}.json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        nw, od = changed(nm)
        per.append({"name": nm, "multihop_edited": 100 * d.get("multihop_edited", float("nan")), "multihop_unedited": 100 * d.get("multihop_unedited", float("nan")),
                    "hop_edited": 100 * d["hop_edited"], "hop_unedited": 100 * d["hop_unedited"], "changed_new": nw, "changed_old": od})
    if not per:
        continue
    keys = [k for k in per[0] if k != "name"]
    out[row] = {"seeds": len(per), "per_seed": per,
                "mean": {k: round(statistics.mean(x[k] for x in per), 1) for k in keys},
                "min": {k: round(min(x[k] for x in per), 1) for k in keys}, "max": {k: round(max(x[k] for x in per), 1) for k in keys}}
    print(row, out[row]["seeds"], {k: (out[row]["mean"][k], out[row]["min"][k], out[row]["max"][k]) for k in keys}, flush=True)
if all(r in out and out[r]["seeds"] == 3 for r in ("Replay", "Linear 0.5", "TIES")):
    rep, merges = out["Replay"], [out["Linear 0.5"], out["TIES"]]
    c1 = rep["min"]["hop_edited"] > max(m["max"]["hop_edited"] for m in merges)
    c2 = min(m["min"]["changed_old"] for m in merges) > rep["max"]["changed_old"]
    out["verdict"] = {"replay_hop_edited_above_merges": c1, "merges_old_above_replay": c2, "holds": c1 and c2}
    print("판정", out["verdict"])
if all(r in out and out[r]["seeds"] == 3 for r in ("Task arithmetic", "DARE")):
    out["verdict_b"] = {"ta_dare_edited_multihop_all_le_10": all(x["multihop_edited"] <= 10 for r in ("Task arithmetic", "DARE") for x in out[r]["per_seed"])}
    print("보강 판정", out["verdict_b"])
json.dump(out, open(os.path.join(ROOT, "results", "exp32_mquake_seeds.json"), "w"), indent=1, ensure_ascii=False)
