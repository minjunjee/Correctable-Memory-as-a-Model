"""실험 35 집계: Qwen2.5-1.5B 기억으로 HoH 전체 체계(갱신 seed 0). 0.8B 같은 행(seed 0만)과 나란히 놓는다.
판정 기준은 docs/exp35-q25-hoh.md(결과 전). 결과 results/exp35_q25_hoh.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp17_v35 as V

D = os.path.dirname(os.path.abspath(__file__))
P = "ft_s0.5_test_readappend_seed0"
ARMS = [("t", "Targeted", "exp17q25t", "exp17"), ("u", "Untargeted", "exp17q25u", "exp17u"), ("a", "Attribute name", "exp17q25a", "exp17a"),
        ("xtu", "Targeted initial, untargeted updates", "exp17q25xtu", "exp17xtu"), ("xut", "Untargeted initial, targeted updates", "exp17q25xut", "exp17xut")]


def load(folder):
    V.R = os.path.join(D, "runs", folder)
    V.facts.clear()
    V.facts.update({json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(V.R, "facts.jsonl"))})


def row(folder):
    load(folder)
    chk, alone = V.scores(P + "_test_agree_r9B"), V.scores(P + "_test")
    if not chk:
        return None
    r = {"check": V.summ(chk), "alone": V.summ(alone)}
    k0 = os.path.join(V.R, "train_k0.json")
    if os.path.exists(k0):
        e = json.load(open(k0))["eval"]["dev"]
        r["known_dev"] = [round(100 * e["pending_old"], 1), round(100 * e["filler"], 1)]
    return r


out = {}
for key, name, f25, f08 in ARMS:
    r25, r08 = row(f25), row(f08)
    if not r25:
        print(name, "아직 없음"); continue
    out[key] = {"name": name, "q25_seed0": r25, "q08_seed0": r08}
    print(f"{name:40s} 1.5B check {r25['check']['new']} / {r25['check']['ret']} alone {r25['alone']['new']} / {r25['alone']['ret']} known {r25.get('known_dev')} | 0.8B check {r08['check']['new']} / {r08['check']['ret']}", flush=True)
v = {}
if "t" in out and "u" in out:
    t, u = out["t"]["q25_seed0"]["check"], out["u"]["q25_seed0"]["check"]
    v["gap_new_t_minus_u"] = round(t["new"] - u["new"], 1)
    v["c1_gap_ge_15"] = t["new"] - u["new"] >= 15
    load("exp17q25t"); tt = V.scores(P + "_test_agree_r9B"); load("exp17q25u"); uu = V.scores(P + "_test_agree_r9B")
    v["t_minus_u_ci"] = V.boot(tt, uu)
if all(k in out for k in ("t", "u", "xtu", "xut")):
    g = lambda k: out[k]["q25_seed0"]["check"]
    v["c2a_xtu_new_below_u"] = g("xtu")["new"] < g("u")["new"]
    v["c2b_ret_follows_initial"] = abs(g("xtu")["ret"] - g("t")["ret"]) <= 2 and abs(g("xut")["ret"] - g("u")["ret"]) <= 2
out["verdict"] = v
print("판정", v)
json.dump(out, open(os.path.join(D, "results", "exp35_q25_hoh.json"), "w"), indent=1, ensure_ascii=False)
