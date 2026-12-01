"""실험 17 v3.9 개발용 판정: 9B가 읽고 0.8B 기억이 규칙으로 거드는 체계 (docs/exp17-hoh.md의 "v3.9 후보 I").

작은 처음 기억, 여섯 달, 개발용 질문. 쓰는 법: CUDA_VISIBLE_DEVICES=... python exp17_dev6_9b.py
"""
import json, os, subprocess, sys
import json as _json
import exp17_v35 as V
DUMP = []   # 대시보드용: (꼬리표 붙은 이름, 요약)

V.R = os.path.join(V.R, "small")
MEMS = [("ft_s0.5_m6_readappend", "(ours) 규칙 + 9B 읽기 + 복습 없이 고친 기억 (정식 후보)"),
        ("qaonly_s0.5_m6_readappend", "(ours 후보 I) 규칙 + 9B 읽기 + 바뀐 사실만 학습한 기억"),
        ("ftpast_rho0.25_s0.5_m6_readappend", "(참고) 규칙 + 9B 읽기 + 지난 변경 복습 ρ=0.25"),
        ("mix_s0.5_m6_readappend", "(참고) 규칙 + 9B 읽기 + Mix-review 기억")]
rows = {}
v9 = V.scores("read_append_r9B_dev")
if v9:
    rows["9B"] = v9
    s = V.summ(v9)
    DUMP.append({'label': '(paper) 9B + 읽기', **s})
    print(f"{'(paper) 9B + 읽기':52s} 새 답 {s['new']:5.1f}  6달 뒤 전체 {s['new_all_last']:5.1f}  옛 답 {s['old']:5.1f}  유지 {s['ret']:5.1f}")
for n, lab in MEMS:
    if not os.path.exists(os.path.join(V.R, f"stream_{n}.json")) or not v9:
        print("아직 없음:", n)
        continue
    if not os.path.exists(os.path.join(V.R, f"preds_{n}_dev_agree_r9B_m6.jsonl")):
        subprocess.run([sys.executable, "exp17_agree.py", n, "--months", "6", "--split", "dev", "--read_pfx", "read_append_r9B_dev", "--out_tag", "_r9B"],
                       check=True, stdout=subprocess.DEVNULL)
    for suf, lab2 in [("dev", "기억 혼자"), ("dev_agree_r9B", "")]:
        v = V.scores(f"{n}_{suf}")
        rows[(n, suf)] = v
        s = V.summ(v)
        d = json.load(open(os.path.join(V.R, f"stream_{n}.json")))
        fl = sum(r["flops"] for r in d["per_month"])
        ex = sum(r["examples"] for r in d["per_month"])
        DUMP.append({'label': lab if suf != 'dev' else {'qaonly': '(ours 후보 I) ', 'ftpast': '(ours 후보 H) '}.get(n.split('_')[0], '(paper) ') + lab.split(' + ')[-1] + ' 혼자', 'flops': fl, 'examples': ex, **s})
        print(f"{(lab if suf != 'dev' else lab.split(' + ')[-1] + ' 혼자')[:52]:52s} 새 답 {s['new']:5.1f}  6달 뒤 전체 {s['new_all_last']:5.1f}  옛 답 {s['old']:5.1f}  유지 {s['ret']:5.1f}  학습 FLOPs {fl:.3e}  예시 {ex:,}")
a, b = rows.get(("qaonly_s0.5_m6_readappend", "dev_agree_r9B")), rows.get(("ft_s0.5_m6_readappend", "dev_agree_r9B"))
if a and b:
    d = V.boot(a, b)
    up = [k for k in ("new", "new_all_last") if d[k][1] > 0]
    ok = bool(up) and all(d[k][0] >= -1 for k in ("new", "new_all_last") if k not in up) and d["ret"][0] >= -1
    print(f"후보 I 대 정식 후보: 들어온 달 {d['new']}, 6달 뒤 전체 {d['new_all_last']}, 유지 {d['ret']} -> {'남음' if ok else '탈락'}")

_json.dump(DUMP, open(os.path.join(V.R, 'dev6_i.json'), 'w'), ensure_ascii=False, indent=1)
