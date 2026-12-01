"""실험 17 v3.11 정식 판정: 예산 곡선과 읽는 모델의 크기 (docs/exp17-hoh.md의 "v3.11 정식 판정 계획", 결과 전에 적음).

쓰는 법: CUDA_VISIBLE_DEVICES=... python exp17_v311.py   (규칙 예측을 만든 뒤 판정, runs/exp17/v311_summary.json)
"""
import json, os, subprocess, sys
import exp17_v35 as V

R, M, SEEDS = V.R, V.M, V.SEEDS


def nm(mem, sc, s):
    return f"{mem}_s{sc:g}_test_readappend_seed{s}"


def have(mem, sc, s):
    return os.path.exists(os.path.join(R, f"stream_{nm(mem, sc, s)}.json"))


def rule(n, kind, read_pfx, tag):
    if not os.path.exists(os.path.join(R, f"preds_{n}_test_{kind}{tag}_m{M}.jsonl")):
        subprocess.run([sys.executable, "exp17_agree.py", n, "--full", "--split", "test", "--months", str(M), "--rule", kind,
                        "--read_pfx", read_pfx, "--out_tag", tag], check=True, stdout=subprocess.DEVNULL)


def seeds_avg(pfxs):
    r = V.avg_seeds([V.scores(p) for p in pfxs])
    if not r or r[1] < len(SEEDS):
        return None
    return r[0]


out = {"budget": {}, "reader": {}}
# 1) 예산 곡선
for mem, sc in [("ft", 0.25), ("ft", 0.5), ("ft", 1), ("mix", 1)]:
    if not all(have(mem, sc, s) for s in SEEDS):
        print("아직 없음:", mem, sc)
        continue
    for s in SEEDS:
        rule(nm(mem, sc, s), "agree", "read_append_dated_r9B_test", "_r9Bdated")
        rule(nm(mem, sc, s), "clashcal", "read_append_r9B_test", "_r9B")
rows = {}
for mem, sc, suf, lab in [("mix", 1, "test", "(paper) Mix-review 배수 1 기억 혼자"), ("mix", 1, "test_read_append", "(paper) Mix-review 배수 1 기억 + 0.8B 읽기"),
                          ("mix", 1, "test_clashcal_r9B", "(paper) Mix-review 배수 1 기억 + 9B 읽기, ClashEval 보정"),
                          ("mix", 1, "test_agree_r9Bdated", "(참고) Mix-review 배수 1 기억 + 후보 J 체계"),
                          ("ft", 0.25, "test_agree_r9Bdated", "(ours) 후보 J 체계, 복습 없이 고친 기억 배수 0.25"),
                          ("ft", 0.5, "test_agree_r9Bdated", "(ours) 후보 J 체계, 복습 없이 고친 기억 배수 0.5"),
                          ("ft", 1, "test_agree_r9Bdated", "(ours) 후보 J 체계, 복습 없이 고친 기억 배수 1"),
                          ("ft", 0.25, "test", "(paper) 복습 없이 고친 기억 배수 0.25 혼자"), ("ft", 1, "test", "(paper) 복습 없이 고친 기억 배수 1 혼자")]:
    if not all(have(mem, sc, s) for s in SEEDS):
        continue
    v = seeds_avg([f"{nm(mem, sc, s)}_{suf}" for s in SEEDS])
    if v:
        d = json.load(open(os.path.join(R, f"stream_{nm(mem, sc, 0)}.json")))
        rows[(mem, sc, suf)] = v
        out["budget"][f"{mem}|{sc:g}|{suf}"] = {"label": lab, "flops": sum(r["flops"] for r in d["per_month"]), "examples": sum(r["examples"] for r in d["per_month"]), **V.summ(v)}
def per_q(d, k):
    rs = [r for r in d["per_month"] if r["month"] >= 1 and k in r]
    return sum(r[k]["eval_flops"] / (r[k]["n"].get("sofar_new", 0) + r[k]["n"].get("pending_old", 0) + r[k]["n"].get("filler", 0)) for r in rs) / len(rs) if rs else 0


d9 = json.load(open(os.path.join(R, "stream_read_append_r9B.json")))
f9 = per_q(d9, "test")
for key, r in out["budget"].items():   # 두 번째 검토: 추론 FLOPs 열 (질문당)
    mem, sc, suf = key.split("|")
    d = json.load(open(os.path.join(R, f"stream_{nm(mem, float(sc), 0)}.json")))
    a_, rd_ = per_q(d, "test"), per_q(d, "test_read_append")
    r["infer_flops_per_q"] = {"test": a_, "test_read_append": rd_}.get(suf, a_ + f9)
ours = rows.get(("ft", 0.5, "test_agree_r9Bdated"))
paper = {k: v for k, v in rows.items() if k[0] == "mix" and k[2] != "test_agree_r9Bdated"}
if ours and len(paper) == 3:
    dP = {f"{k[0]}|{k[1]:g}|{k[2]}": V.boot(ours, v) for k, v in paper.items()}
    best = max(paper, key=lambda k: V.summ(paper[k])["ret"])
    c1 = all(d["new"][1] > 0 for d in dP.values())
    c2 = dP[f"{best[0]}|{best[1]:g}|{best[2]}"]["ret"][0] >= -1
    out["budget_decision"] = {"판정": "남음" if (c1 and c2) else "탈락", "기준1": c1, "기준2": c2, "차이": dP}
    print("예산 곡선 판정:", out["budget_decision"]["판정"], {k: (d["new"], d["ret"]) for k, d in dP.items()})
else:   # 두 번째 검토: 빠진 행이 있으면 조용히 건너뛰지 않고 미완으로 적는다
    out["budget_decision"] = {"판정": "미완 (빠진 행이 있어 판정하지 않음)", "있는 paper 행": len(paper), "ours": bool(ours)}
    print("예산 곡선:", out["budget_decision"])
# 2) 읽는 모델의 크기
for rd in ("2B", "4B"):
    need = [f"read_append_r{rd}_test", f"read_append_dated_r{rd}_test", f"read_current_r{rd}_test"]
    if not all(os.path.exists(os.path.join(R, f"preds_{p}_m{M}.jsonl")) for p in need):
        print("아직 없음: 읽는 모델", rd)
        continue
    for s in SEEDS:
        rule(nm("ft", 0.5, s), "agree", f"read_append_dated_r{rd}_test", f"_r{rd}dated")
        rule(nm("ft", 0.5, s), "agree", f"read_append_r{rd}_test", f"_r{rd}")
        rule(nm("ft", 0.5, s), "clashcal", f"read_append_r{rd}_test", f"_r{rd}")
    P = {f"{rd} + 읽기": V.scores(need[0]), f"{rd} + 날짜 붙은 쪽지 읽기": V.scores(need[1]),
         "ClashEval 보정": seeds_avg([f"{nm('ft', 0.5, s)}_test_clashcal_r{rd}" for s in SEEDS])}
    Jv = seeds_avg([f"{nm('ft', 0.5, s)}_test_agree_r{rd}dated" for s in SEEDS])
    A = seeds_avg([f"{nm('ft', 0.5, s)}_test_agree_r{rd}" for s in SEEDS])
    C = V.scores(need[2])
    dP = {k: V.boot(Jv, v) for k, v in P.items()}
    c1 = all(d["new"][1] > 0 for d in dP.values())
    c2 = dP[f"{rd} + 읽기"]["ret"][0] >= -1
    out["reader"][rd] = {"rows": {**{k: V.summ(v) for k, v in P.items()}, "(ours) 근거 확인 규칙": V.summ(A), "(ours) 후보 J 체계": V.summ(Jv), "(참고) 깨끗한 저장소": V.summ(C)},
                         "판정": "남음" if (c1 and c2) else "탈락", "기준1": c1, "기준2": c2, "차이": dP, "깨끗한_저장소_대비": V.boot(Jv, C)}
    print(f"읽는 모델 {rd}:", out["reader"][rd]["판정"], {k: (r["new"], r["ret"], r["new_all_last"]) for k, r in out["reader"][rd]["rows"].items()})
json.dump(out, open(os.path.join(R, "v311_summary.json"), "w"), ensure_ascii=False, indent=1)
for k, r in out["budget"].items():
    print(f"{r['label'][:44]:44s} 학습 FLOPs {r['flops']:.2e} 예시 {r['examples']:,} 추론 FLOPs/질문 {r.get('infer_flops_per_q', 0):.2e} 새 답 {r['new']:5.1f} 유지 {r['ret']:5.1f} 6달 뒤 전체 {r['new_all_last']:5.1f}")
