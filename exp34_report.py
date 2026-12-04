"""실험 34 집계: 속성 목록 질문 기억(runs/exp17l)을 표 4의 정답 보고(exp17), 정답 없이(exp17u)와 같은 방식으로 잰다.
근거 확인 규칙(새 값, 옛 값만, 유지), 기억 혼자, 선택형 상한, 기억 답을 본 9B 독자, Known(처음 기억이 개발용 질문을 아는 비율).
판정 기준은 docs/exp34-list-hoh.md(결과 전). 결과 results/exp31_attr.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp17_v35 as V

D = os.path.dirname(os.path.abspath(__file__))
MP = "ft_s0.5_test_readappend_seed{s}"

READER = "read_append_r9B_test"


def per_month(pfx):
    """(종류, id, 달) -> 맞음. 실험 29와 같은 계산."""
    out = {}
    for m in range(1, V.M + 1):
        p = os.path.join(V.R, f"preds_{pfx}_m{m}.jsonl")
        if not os.path.exists(p):
            return None
        for d in map(json.loads, open(p)):
            f, a = V.facts[d["id"]], d["pred"]
            if f["kind"] == "filler":
                out[("fill", d["id"], m)] = V.whole(a, f["a"])
            elif f["month"] == m:
                out[("arr", d["id"], m)] = V.whole(a, f["a"])
            elif f["month"] > m:
                out[("pend", d["id"], m)] = V.whole(a, f["a_old"])
    return out


def summarize(c):
    agg = {}
    for (k, i, m), v in c.items():
        agg.setdefault(k, {}).setdefault(i, []).append(float(v))
    mean = {k: 100 * sum(sum(x) / len(x) for x in d.values()) / len(d) for k, d in agg.items()}
    return {"arr": mean["arr"], "ret": (mean["pend"] + mean["fill"]) / 2}

out = {}
for name, folder in (("Targeted, 6 (oracle)", "exp17"), ("Untargeted, 6", "exp17u"), ("Attribute name, 6", "exp17a"), ("Attribute list, 6", "exp17l")):
    V.R = os.path.join(D, "runs", folder)
    V.facts.clear()
    V.facts.update({json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(V.R, "facts.jsonl"))})
    chk = V.avg_seeds([V.scores(MP.format(s=s) + "_test_agree_r9B") for s in (0, 1, 2)])
    alone = V.avg_seeds([V.scores(MP.format(s=s) + "_test") for s in (0, 1, 2)])
    hint = V.avg_seeds([V.scores(MP.format(s=s) + "_test_hint_r9B") for s in (0, 1, 2)])
    if not chk:
        print(name, "아직 없음"); continue
    row = {"seeds": chk[1], "check": V.summ(chk[0]), "alone": V.summ(alone[0]) if alone else None, "hint": V.summ(hint[0]) if hint else None}
    k0 = json.load(open(os.path.join(V.R, "train_k0.json")))["eval"]["dev"]
    row["known_dev"] = [round(100 * k0["pending_old"], 1), round(100 * k0["filler"], 1)]
    # 선택형 상한 (실험 29와 같은 계산)
    rd = per_month(READER)
    us = []
    for s in (0, 1, 2):
        mm = per_month(MP.format(s=s) + "_test")
        if rd and mm:
            keys = [k for k in rd if k in mm]
            us.append(summarize({k: rd[k] or mm[k] for k in keys}))
    row["router_ceiling"] = {k: round(sum(u[k] for u in us) / len(us), 1) for k in us[0]} if us else None
    out[name] = row
    print(name, "check", row["check"]["new"], row["check"]["old"], row["check"]["ret"], "alone", row["alone"] and (row["alone"]["new"], row["alone"]["ret"]),
          "hint", row["hint"] and (row["hint"]["new"], row["hint"]["ret"]), "ceil", row["router_ceiling"], "known", row["known_dev"], flush=True)
if "Attribute list, 6" in out:
    l, u = out["Attribute list, 6"]["check"], out["Untargeted, 6"]["check"]
    out["verdict"] = {"list_beats_untargeted_by_5 (new)": l["new"] - u["new"] >= 5, "new_minus_untargeted": round(l["new"] - u["new"], 1),
                      "helps_reader (new>47.1 and ret>=76.4)": l["new"] > 47.1 and l["ret"] >= 76.4}
    V.R = os.path.join(D, "runs", "exp17l")
    V.facts.clear(); V.facts.update({json.loads(x)["id"]: json.loads(x) for x in open(os.path.join(V.R, "facts.jsonl"))})
    lc = V.avg_seeds([V.scores(MP.format(s=s) + "_test_agree_r9B") for s in (0, 1, 2)])[0]
    out["list_minus_reader"] = V.boot(lc, V.scores("read_append_r9B_test"))
    V.R = os.path.join(D, "runs", "exp17u")
    uc = V.avg_seeds([V.scores(MP.format(s=s) + "_test_agree_r9B") for s in (0, 1, 2)])[0]
    out["list_minus_untargeted"] = V.boot(lc, uc)
    print(out["verdict"], out["list_minus_reader"]["new"], out["list_minus_reader"]["ret"], out["list_minus_untargeted"]["new"])
json.dump(out, open(os.path.join(D, "results", "exp34_list.json"), "w"), indent=1, ensure_ascii=False)
