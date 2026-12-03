"""실험 29: 선택형 결합기의 상한(오라클 라우터). 문항마다 9B 독자의 답과 기억 혼자의 답 가운데 맞는 쪽을 안다고 할 때의 정답률.
독자 답과 기억 답 둘 중 하나를 고르는 규칙(근거 확인, ClashEval, 확신 문턱, 표 7의 후보 대부분)은 이 값을 넘을 수 없다.
새 답을 지어내는 결합기(독자에게 기억 답을 보여 주고 다시 생성하기 등)는 이 상한에 묶이지 않는다.
시험용 질문, 갱신 seed 0, 1, 2 평균. 결과 results/exp29_router_ceiling.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp17_v35 as V

D = os.path.dirname(os.path.abspath(__file__))
READER = "read_append_r9B_test"
CONFIGS = [  # (표 이름, 폴더, 기억 예측 접두어 틀, 실제 체계의 접두어 틀)
    ("Targeted, 6 (oracle)", "exp17", "ft_s0.5_test_readappend_seed{s}_test", "ft_s0.5_test_readappend_seed{s}_test_agree_r9B"),
    ("Untargeted, 6", "exp17u", "ft_s0.5_test_readappend_seed{s}_test", "ft_s0.5_test_readappend_seed{s}_test_agree_r9B"),
    ("+ change-span updates", "exp17d", "ft_s0.5_test_readappend_seed{s}_test", "ft_s0.5_test_readappend_seed{s}_test_agree_r9B"),
    ("+ twice the budget (with threshold)", "exp17d", "ft_s1_test_readappend_seed{s}_test", "ft_s1_test_readappend_seed{s}_test_agree_r9Bp90"),
    ("Untargeted, 12, (i)+(ii)", "exp17u12d", "ft_s0.5_test_readappend_seed{s}_test", "ft_s0.5_test_readappend_seed{s}_test_agree_r9Bp95"),
    ("Crossed: targeted initial, untargeted updates", "exp17xtu", "ft_s0.5_test_readappend_seed{s}_test", "ft_s0.5_test_readappend_seed{s}_test_agree_r9B"),
    ("Crossed: untargeted initial, targeted updates", "exp17xut", "ft_s0.5_test_readappend_seed{s}_test", "ft_s0.5_test_readappend_seed{s}_test_agree_r9B"),
]


def per_month(pfx):
    """(id, 달) -> 맞음 여부. 새 답(arr), 옛 답 유지(pend), 바뀌지 않은 사실(fill)."""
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
    """키별 값 -> arr, ret(= pend와 fill 평균, pend와 fill은 문항마다 달 평균 뒤 문항 평균)."""
    agg = {}
    for (k, i, m), v in c.items():
        agg.setdefault(k, {}).setdefault(i, []).append(float(v))
    mean = {k: 100 * sum(sum(x) / len(x) for x in d.values()) / len(d) for k, d in agg.items()}
    return {"arr": mean["arr"], "ret": (mean["pend"] + mean["fill"]) / 2}


res = {}
for name, folder, mpfx, spfx in CONFIGS:
    V.R = os.path.join(D, "runs", folder)
    V.facts.clear(); V.facts.update({json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(V.R, "facts.jsonl"))})
    rd = per_month(READER)
    rows = {"reader": [], "memory": [], "union": [], "reader_only": [], "memory_only": [], "system": []}
    for s in (0, 1, 2):
        mm, sy = per_month(mpfx.format(s=s)), per_month(spfx.format(s=s))
        if not (rd and mm and sy):
            continue
        keys = [k for k in rd if k in mm]
        rows["reader"].append(summarize({k: rd[k] for k in keys}))
        rows["memory"].append(summarize({k: mm[k] for k in keys}))
        rows["union"].append(summarize({k: rd[k] or mm[k] for k in keys}))
        rows["system"].append(summarize({k: sy[k] for k in keys if k in sy}))
        n_arr = sum(1 for k in keys if k[0] == "arr")
        rows["reader_only"].append(100 * sum(1 for k in keys if k[0] == "arr" and rd[k] and not mm[k]) / n_arr)
        rows["memory_only"].append(100 * sum(1 for k in keys if k[0] == "arr" and mm[k] and not rd[k]) / n_arr)
    if not rows["union"]:
        print(name, "결과 없음"); continue
    avg = lambda L: {k: round(sum(x[k] for x in L) / len(L), 1) for k in L[0]}
    res[name] = {"seeds": len(rows["union"]), "reader": avg(rows["reader"]), "memory_alone": avg(rows["memory"]),
                 "router_ceiling": avg(rows["union"]), "actual_system": avg(rows["system"]),
                 "new_reader_only_correct": round(sum(rows["reader_only"]) / len(rows["reader_only"]), 1),
                 "new_memory_only_correct": round(sum(rows["memory_only"]) / len(rows["memory_only"]), 1)}
    print(name, res[name], flush=True)
json.dump(res, open(os.path.join(D, "results", "exp29_router_ceiling.json"), "w"), indent=1, ensure_ascii=False)
