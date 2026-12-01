"""실험 17 v3.8 개발용 판정: 작은 처음 기억, 여섯 달, 개발용 질문 (docs/exp17-hoh.md의 "v3.8 후보 H").

쓰는 법: CUDA_VISIBLE_DEVICES=... python exp17_dev6.py
각 기억에 규칙(agree)을 쓰고, 들어온 달의 새 답, 여섯 달 뒤 바뀐 사실 전체의 새 답, 유지(모든 달)를 적고, 후보 H를 복습 없이 고치기와 짝지어 견준다.
"""
import os, subprocess, sys
import json as _json
import exp17_v35 as V
DUMP = []   # 대시보드용: (꼬리표 붙은 이름, 요약)

V.R = os.path.join(V.R, "small")
MEMS = [("ft_s0.5_m6_readappend", "(paper) 복습 없이 고치기"), ("ftpast_rho0.25_s0.5_m6_readappend", "(ours 후보 H) 지난 변경 복습 ρ=0.25"),
        ("ftpast_rho0.5_s0.5_m6_readappend", "(ours 후보 H) 지난 변경 복습 ρ=0.5"), ("mix_s0.5_m6_readappend", "(paper) Mix-review (참고)")]
rows = {}
for n, lab in MEMS:
    if not os.path.exists(os.path.join(V.R, f"stream_{n}.json")):
        print("아직 없음:", n)
        continue
    if not os.path.exists(os.path.join(V.R, f"preds_{n}_dev_agree_m6.jsonl")):
        subprocess.run([sys.executable, "exp17_agree.py", n, "--months", "6", "--split", "dev"], check=True, stdout=subprocess.DEVNULL)
    for suf, lab2 in [("dev", "혼자"), ("dev_read_append", "+ 읽기"), ("dev_agree", "+ 규칙")]:
        v = V.scores(f"{n}_{suf}")
        if v:
            rows[(n, suf)] = v
            s = V.summ(v)
            DUMP.append({'label': f'{lab} {lab2}', **s})
            print(f"{lab:32s} {lab2:6s} 새 답 {s['new']:5.1f}  6달 뒤 전체 {s['new_all_last']:5.1f}  옛 답 {s['old']:5.1f}  유지 {s['ret']:5.1f}  무리별 {s['new_last_by_cohort']}")
base = rows.get(("ft_s0.5_m6_readappend", "dev_agree"))
for n, lab in MEMS[1:3]:
    v = rows.get((n, "dev_agree"))
    if base and v:
        d = V.boot(v, base)
        ok = d["new_all_last"][1] > 0 and d["new"][0] >= -2 and d["ret"][0] >= -1
        print(f"{lab} + 규칙 대 복습 없이 고치기 + 규칙: 6달 뒤 전체 {d['new_all_last']}, 들어온 달 {d['new']}, 유지 {d['ret']} -> {'남음' if ok else '탈락'}")

_json.dump(DUMP, open(os.path.join(V.R, 'dev6_h.json'), 'w'), ensure_ascii=False, indent=1)
