"""실험 17 v3.10 후보 J 개발용 판정 (docs/exp17-hoh.md의 "v3.10 후보 J").

기억 혼자의 답이 날짜 없는 쪽지에 있으면 그 답, 없으면 9B가 날짜 붙은 같은 쪽지를 읽은 답.
작은 처음 기억, 여섯 달, 개발용. 쓰는 법: CUDA_VISIBLE_DEVICES=... python exp17_dev6_j.py
"""
import os, subprocess, sys
import json as _json
import exp17_v35 as V
DUMP = []   # 대시보드용: (꼬리표 붙은 이름, 요약)

V.R = os.path.join(V.R, "small")
MEM = "ft_s0.5_m6_readappend"
# 규칙의 근거 확인은 날짜 없는 쪽지(같은 BM25 결과)로 하고, 대신 쓰는 답만 날짜 붙은 읽기에서 가져온다
if not os.path.exists(os.path.join(V.R, f"preds_{MEM}_dev_agree_r9Bdated_m6.jsonl")):
    subprocess.run([sys.executable, "exp17_agree.py", MEM, "--months", "6", "--split", "dev", "--read_pfx", "read_append_dated_r9B_dev", "--out_tag", "_r9Bdated"],
                   check=True, stdout=subprocess.DEVNULL)
rows = {}
for pfx, lab in [("read_append_r9B_dev", "(paper) 9B + 읽기"), ("read_append_dated_r9B_dev", "(paper) 9B + 날짜 붙은 쪽지 읽기"),
                 (f"{MEM}_dev_agree_r9B", "(ours) 규칙 + 9B 읽기 (정식 후보)"), (f"{MEM}_dev_agree_r9Bdated", "(ours 후보 J) 규칙 + 9B 날짜 붙은 읽기")]:
    v = V.scores(pfx)
    rows[pfx] = v
    s = V.summ(v)
    DUMP.append({'label': lab, **s})
    print(f"{lab:36s} 새 답 {s['new']:5.1f}  6달 뒤 전체 {s['new_all_last']:5.1f}  옛 답 {s['old']:5.1f}  유지 {s['ret']:5.1f}")
J, O, D = rows[f"{MEM}_dev_agree_r9Bdated"], rows[f"{MEM}_dev_agree_r9B"], rows["read_append_dated_r9B_dev"]
d = V.boot(J, O)
up = [k for k in ("new", "new_all_last") if d[k][1] > 0]
ok = bool(up) and all(d[k][0] >= -1 for k in ("new", "new_all_last") if k not in up) and d["ret"][0] >= -1
print(f"후보 J 대 정식 후보: 들어온 달 {d['new']}, 6달 뒤 전체 {d['new_all_last']}, 유지 {d['ret']} -> {'남음' if ok else '탈락'}")
print("후보 J 대 9B + 날짜 읽기:", V.boot(J, D))

_json.dump(DUMP, open(os.path.join(V.R, 'dev6_j.json'), 'w'), ensure_ascii=False, indent=1)
