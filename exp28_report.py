"""실험 28 집계: 처음 기억(T/U) x 달마다 갱신 질문(T/U) 2x2.
TT = runs/exp17, UU = runs/exp17u (기존), TU = runs/exp17xtu, UT = runs/exp17xut.
값: 새 값 정확도(arr), 옛 값만(old), 유지 = (pend + fill) / 2. 갱신 seed 0, 1, 2 평균.
판정 기준은 docs/exp28-hoh-crossing.md (결과 전에 적음)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp17_v35 as V

D = os.path.dirname(os.path.abspath(__file__))
ARMS = {"TT": "exp17", "UU": "exp17u", "TU": "exp17xtu", "UT": "exp17xut"}
out = {}
for arm, folder in ARMS.items():
    V.R = os.path.join(D, "runs", folder)
    r = V.avg_seeds([V.scores(f"ft_s0.5_test_readappend_seed{s}_test_agree_r9B") for s in (0, 1, 2)])
    if not r:
        print(arm, "결과 없음"); continue
    d, n = r
    m = {k: 100 * sum(v.values()) / len(v) for k, v in d.items()}
    m["ret"] = (m["pend"] + m["fill"]) / 2
    out[arm] = {k: round(v, 2) for k, v in m.items()} | {"seeds": n}
    a = V.avg_seeds([V.scores(f"ft_s0.5_test_readappend_seed{s}_test") for s in (0, 1, 2)])   # 기억 혼자(노트 없이)
    if a:
        am = {k: 100 * sum(v.values()) / len(v) for k, v in a[0].items()}
        out[arm]["alone"] = {"arr": round(am["arr"], 2), "old": round(am["old"], 2), "ret": round((am["pend"] + am["fill"]) / 2, 2)}
    print(arm, out[arm])

if len(out) == 4:
    tt, uu, tu, ut = (out[a] for a in ("TT", "UU", "TU", "UT"))
    gap_new = tt["arr"] - uu["arr"]; gap_ret = tt["ret"] - uu["ret"]
    # 격차를 두 몫으로: 처음 기억을 T로 바꿀 때(UU->TU, UT->TT 평균)와 갱신 질문을 T로 바꿀 때(UU->UT, TU->TT 평균)
    def split(key):
        init = ((tu[key] - uu[key]) + (tt[key] - ut[key])) / 2
        upd = ((ut[key] - uu[key]) + (tt[key] - tu[key])) / 2
        return round(init, 2), round(upd, 2)
    out["gap"] = {"new": round(gap_new, 2), "ret": round(gap_ret, 2),
                  "new_from_initial_memory": split("arr")[0], "new_from_update_questions": split("arr")[1],
                  "ret_from_initial_memory": split("ret")[0], "ret_from_update_questions": split("ret")[1]}
    crit_new = abs(ut["arr"] - tt["arr"]) <= 5 and abs(tu["arr"] - uu["arr"]) <= 5
    crit_ret = abs(tu["ret"] - tt["ret"]) <= 2 and abs(ut["ret"] - uu["ret"]) <= 2
    out["verdict"] = {"new_value_set_by_update_questions": crit_new, "retention_set_by_initial_memory": crit_ret}
    print(out["gap"]); print(out["verdict"])
    json.dump(out, open(os.path.join(D, "results", "exp28_crossing.json"), "w"), indent=1, ensure_ascii=False)
