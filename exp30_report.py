"""실험 30 집계: 기억의 답을 보여 준 9B 독자(hint)를 근거 확인 규칙, 독자 혼자, 선택형 상한(실험 29)과 견준다.
seed 0, 1, 2 평균. 차이는 문항 단위 paired bootstrap 95% 구간(exp17_v35.boot). 결과 results/exp30_hint.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp17_v35 as V

D = os.path.dirname(os.path.abspath(__file__))
CONFIGS = [  # (이름, 폴더, 기억 접두어, 근거 확인 규칙 꼬리)
    ("Untargeted, 6", "exp17u", "ft_s0.5_test_readappend_seed{s}", "_test_agree_r9B"),
    ("Untargeted, 12, (i)+(ii)", "exp17u12d", "ft_s0.5_test_readappend_seed{s}", "_test_agree_r9Bp95"),
    ("+ twice the budget (with threshold)", "exp17d", "ft_s1_test_readappend_seed{s}", "_test_agree_r9Bp90"),
    ("Targeted, 6 (oracle)", "exp17", "ft_s0.5_test_readappend_seed{s}", "_test_agree_r9B"),
]
ceil = json.load(open(os.path.join(D, "results", "exp29_router_ceiling.json")))
ceil_key = {"+ twice the budget (with threshold)": "+ twice the budget (with threshold)"}
out = {"date_filter_no_memory": {"new": 76.6, "ret": 76.7}}
for name, folder, mp, agree in CONFIGS:
    V.R = os.path.join(D, "runs", folder)
    V.facts.clear()
    V.facts.update({json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(V.R, "facts.jsonl"))})
    hint = V.avg_seeds([V.scores(mp.format(s=s) + "_test_hint_r9B") for s in (0, 1, 2)])
    chk = V.avg_seeds([V.scores(mp.format(s=s) + agree) for s in (0, 1, 2)])
    rd = V.scores("read_append_r9B_test")
    if not hint:
        print(name, "아직 없음"); continue
    h, n = hint
    row = {"seeds": n, "hint": V.summ(h), "evidence_check": V.summ(chk[0]), "reader_alone": V.summ(rd),
           "router_ceiling_new": ceil.get(name, {}).get("router_ceiling", {}).get("arr"),
           "hint_minus_check": V.boot(h, chk[0]), "hint_minus_reader": V.boot(h, rd)}
    out[name] = row
    print(name, {k: (v["new"], v["ret"]) if isinstance(v, dict) and "new" in v else v for k, v in row.items() if k in ("hint", "evidence_check", "reader_alone")},
          "상한", row["router_ceiling_new"], "hint−check", row["hint_minus_check"]["new"], row["hint_minus_check"]["ret"], flush=True)
non_oracle = [k for k in out if k not in ("date_filter_no_memory", "Targeted, 6 (oracle)")]
if len(non_oracle) == 3:
    reach = [k for k in non_oracle if out[k]["hint"]["new"] >= 76.6 and out[k]["hint"]["ret"] >= 77.4 - 1]
    out["verdict"] = "기억의 답을 보여 주는 결합기도 날짜 필터에 닿지 않는다" if all(out[k]["hint"]["new"] < 76.6 for k in non_oracle) else \
        ("정답 없는 기억도 독자에게 보여 주면 날짜 필터 이상: " + ", ".join(reach) if reach else "새 값은 76.6 이상인 구성이 있으나 유지가 1점 넘게 떨어짐")
    print("판정:", out["verdict"])
json.dump(out, open(os.path.join(D, "results", "exp30_hint.json"), "w"), indent=1, ensure_ascii=False)
