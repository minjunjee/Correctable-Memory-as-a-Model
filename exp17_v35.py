"""실험 17 v3.5 정식 판정 (docs/exp17-hoh.md의 "v3.5 정식 판정 계획"과 그 보충 절에 결과 전에 적은 기준).

정식 처음 기억, 배수 0.5, 여섯 달, 시험용 질문, seed 0 ~ 2, 옛 문장이 남은 저장소에서 BM25 5개.
먼저 규칙들의 예측을 만든다: CUDA_VISIBLE_DEVICES=... python exp17_v35.py rules
그다음 판정: python exp17_v35.py judge  (runs/exp17/v35_summary.json을 쓴다)

재는 것
- 새 답: 들어온 달의 바뀐 사실에서 새 답이 낱말 단위로 들어 있는가 (여섯 달의 900개 질문, 질문마다 seed 평균)
- 옛 답: 같은 질문에서 새 답 없이 옛 답만
- 유지: 질문마다 해당 달들의 평균을 낸 뒤, 아직 안 바뀐 사실의 옛 값(1 ~ 5달)과 바뀌지 않은 사실(1 ~ 6달)의 평균
"""
import json, os, random, subprocess, sys
from exp17_hoh import whole

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", "exp17" + os.environ.get("EXP17_SUFFIX", ""))
M, SEEDS = 6, (0, 1, 2)
MEMS = [("mix", "Mix-review (ρ = 0.5)"), ("ft", "복습 없이 고치기"), ("uniform", "고르게 다시 학습 (MeMo식)"),
        ("mixr_rho0.25", "Mix-review (ρ = 0.25)"), ("mixr_rho0.75", "Mix-review (ρ = 0.75)")]
RULES = ["agree", "clash", "clashcal"]


def name(mem, s):
    return f"{mem}_s0.5_test_readappend_seed{s}"


def have(mem, s):
    return os.path.exists(os.path.join(R, f"stream_{name(mem, s)}.json"))


def stage_rules():
    for mem, _ in MEMS:
        for s in SEEDS:
            if not have(mem, s):
                continue
            for rule in RULES:
                if os.path.exists(os.path.join(R, f"preds_{name(mem, s)}_test_{rule}_m{M}.jsonl")):
                    continue
                subprocess.run([sys.executable, "exp17_agree.py", name(mem, s), "--full", "--split", "test", "--months", str(M), "--rule", rule], check=True)


facts = {}
for l in open(os.path.join(R, "facts.jsonl")):
    f = json.loads(l)
    facts[f["id"]] = f


def scores(pfx):
    """질문 id마다 새 답, 옛 답, 유지 점수."""
    arr, old, pend, fill, sofar = {}, {}, {}, {}, {}
    for m in range(1, M + 1):
        p = os.path.join(R, f"preds_{pfx}_m{m}.jsonl")
        if not os.path.exists(p):
            return None
        for d in map(json.loads, open(p)):
            f, a = facts[d["id"]], d["pred"]
            if f["kind"] == "filler":
                fill.setdefault(d["id"], []).append(whole(a, f["a"]))
            elif f["month"] == m:
                arr[d["id"]] = float(whole(a, f["a"]))
                old[d["id"]] = float(whole(a, f["a_old"]) and not whole(a, f["a"]))
            elif f["month"] > m:
                pend.setdefault(d["id"], []).append(whole(a, f["a_old"]))
            if m == M and f["kind"] == "update" and f["month"] <= M:   # 마지막 달에 바뀐 사실 전체 (앞 달에 고친 것을 잊었는지)
                sofar[d["id"]] = float(whole(a, f["a"]))
    mean = lambda d: {i: sum(v) / len(v) for i, v in d.items()}
    return {"arr": arr, "old": old, "pend": mean(pend), "fill": mean(fill), "sofar": sofar}


def avg_seeds(ss):
    ss = [s for s in ss if s]
    if not ss:
        return None
    return {k: {i: sum(s[k][i] for s in ss) / len(ss) for i in ss[0][k]} for k in ss[0]}, len(ss)


def summ(v):
    m = lambda d: 100 * sum(d.values()) / len(d)
    coh = {c: round(100 * sum(x for i, x in v["sofar"].items() if facts[i]["month"] == c) / max(1, sum(1 for i in v["sofar"] if facts[i]["month"] == c)), 1) for c in range(1, M + 1)}
    return {"new": round(m(v["arr"]), 1), "old": round(m(v["old"]), 1), "ret": round((m(v["pend"]) + m(v["fill"])) / 2, 1),
            "new_all_last": round(m(v["sofar"]), 1), "new_last_by_cohort": coh}


def boot(a, b, n=10000, seed=0):
    """새 답 차이, 유지 차이, 마지막 달 전체 새 답 차이의 95% 구간 (질문을 다시 뽑음, numpy)."""
    import numpy as np
    rng = np.random.default_rng(seed)
    out = {}
    for key, groups in [("new", [("arr", 1.0)]), ("ret", [("pend", 0.5), ("fill", 0.5)]), ("new_all_last", [("sofar", 1.0)])]:
        obs, bs = 0.0, np.zeros(n)
        for k, w in groups:
            ids = sorted(set(a[k]) & set(b[k]))
            d = np.array([a[k][i] - b[k][i] for i in ids])
            obs += w * d.mean()
            for c in range(0, n, 2000):
                idx = rng.integers(0, len(d), size=(min(2000, n - c), len(d)))
                bs[c:c + idx.shape[0]] += w * d[idx].mean(1)
        bs.sort()
        out[key] = [round(float(100 * obs), 1), round(float(100 * bs[int(0.025 * n)]), 1), round(float(100 * bs[int(0.975 * n)]), 1)]
    return out


def hull_at(points, x):
    """(paper) 점들의 위쪽 외곽을 x에서 읽는다. x가 모든 점보다 오른쪽이면 가장 오른쪽 점의 유지, 왼쪽이면 가장 왼쪽 점의 유지."""
    pts = sorted(points)
    hull = []
    for p in pts:   # 위쪽 볼록 껍질 (x 증가 순)
        while len(hull) >= 2 and (hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0]) >= 0:
            hull.pop()
        hull.append(p)
    if x <= hull[0][0]:
        return hull[0][1]
    if x >= hull[-1][0]:
        return hull[-1][1]
    for (a, ya), (b, yb) in zip(hull, hull[1:]):
        if a <= x <= b:
            return ya + (yb - ya) * (x - a) / (b - a)


PRE35 = {"ft|test_agree", "mix|test_agree"}   # 결과 전에 판정 대상으로 적은 (ours) 행. 나머지 규칙 행은 참고로만 적는다 (04:25 독립 검토)


def stage_judge():
    rows = {}   # 키 -> (꼬리표, 이름, 질문별 점수, seed 수)
    missing = []
    for st, lab in [("append", "학습 전 0.8B + 읽기 (옛 문장이 남은 저장소)"), ("current", "학습 전 0.8B + 읽기 (지금 유효한 문장만, 참고)")]:
        v = scores(f"read_{st}_test")
        if v:
            rows[f"read_{st}"] = ("paper", lab, v, 1)
        else:
            missing.append(f"read_{st}")
    for mem, lab in MEMS:
        for suf, kind, lab2 in [("test", "paper", "기억 혼자"), ("test_read_append", "paper", "기억 + 읽기"),
                                ("test_agree", "ours", "근거 확인 규칙"), ("test_clash", "paper", "ClashEval 확률 비교 규칙"),
                                ("test_clashcal", "paper", "ClashEval 보정 규칙")]:
            k = f"{mem}|{suf}"
            if kind == "ours" and k not in PRE35:
                kind = "ref"
            r = avg_seeds([scores(f"{name(mem, s)}_{suf}") for s in SEEDS if have(mem, s)])
            if r:
                rows[k] = (kind, f"{lab}: {lab2}", r[0], r[1])
            if not r or r[1] < len(SEEDS):
                missing.append(f"{k} (seed {r[1] if r else 0}개)")
    out = {"rows": {}, "decisions": {}, "missing": missing}
    for k, (kind, lab, v, n) in rows.items():
        out["rows"][k] = {"tag": kind, "label": lab, "seeds": n, **summ(v)}
    paper = {k: v for k, v in rows.items() if v[0] == "paper"}
    pts = [(out["rows"][k]["new"], out["rows"][k]["ret"]) for k in paper]
    for k, (kind, lab, v, n) in rows.items():
        if kind != "ours":
            continue
        s = out["rows"][k]
        diffs = {pk: boot(v, pv[2]) for pk, pv in paper.items()}
        c1 = all(d["new"][1] > 0 for d in diffs.values())
        line = hull_at(pts, s["new"]) if pts else None
        c2 = line is not None and s["ret"] > line + 1
        best = max(paper, key=lambda pk: out["rows"][pk]["ret"])
        verdict = ("남음" if (c1 and c2) else "탈락") if not missing else "미완 (빠진 행이 있어 판정하지 않음)"
        out["decisions"][k] = {"label": lab, "기준1_새답이_모든_paper보다_높고_구간>0": c1, "기준2_맞바꿈선보다_1점넘게_위": c2,
                               "선의_유지": None if line is None else round(line, 1), "판정": verdict,
                               "paper_대비_차이": diffs, "유지가_가장_높은_paper": [best, diffs[best]["ret"]]}
    json.dump(out, open(os.path.join(R, "v35_summary.json"), "w"), ensure_ascii=False, indent=1)
    for k, r in out["rows"].items():
        print(f"{r['tag']:5s} {r['label'][:48]:48s} seed {r['seeds']}  새 답 {r['new']:5.1f}  옛 답 {r['old']:5.1f}  유지 {r['ret']:5.1f}  6달 뒤 바뀐 사실 전체 {r['new_all_last']:5.1f}  무리별 {r['new_last_by_cohort']}")
    if missing:
        print("빠진 행:", missing)
    for k, d in out["decisions"].items():
        print(d["label"], d["판정"], "기준1", d["기준1_새답이_모든_paper보다_높고_구간>0"], "기준2", d["기준2_맞바꿈선보다_1점넘게_위"], "선", d["선의_유지"], "유지 최고 paper 대비", d["유지가_가장_높은_paper"])


def stage_rules9():
    """v3.7: 0.8B 기억 혼자의 답과 9B 읽기의 답을 합친다."""
    for mem in ("ft", "mix"):
        for s in SEEDS:
            if not have(mem, s):
                continue
            for rule in ("agree", "clashcal"):
                if os.path.exists(os.path.join(R, f"preds_{name(mem, s)}_test_{rule}_r9B_m{M}.jsonl")):
                    continue
                subprocess.run([sys.executable, "exp17_agree.py", name(mem, s), "--full", "--split", "test", "--months", str(M), "--rule", rule,
                                "--read_pfx", "read_append_r9B_test", "--out_tag", "_r9B"], check=True)
    # 대조 (12월 2일 04:25 독립 검토): 9B 혼자의 답에 같은 규칙. 학습한 0.8B 기억이 없어도 규칙만으로 되는지 본다
    if os.path.exists(os.path.join(R, f"preds_read_none_r9B_test_m{M}.jsonl")) and not os.path.exists(os.path.join(R, f"preds_read_none_r9B_test_agree_r9B_m{M}.jsonl")):
        subprocess.run([sys.executable, "exp17_agree.py", "read_none_r9B", "--full", "--split", "test", "--months", str(M), "--rule", "agree",
                        "--read_pfx", "read_append_r9B_test", "--out_tag", "_r9B"], check=True)


PRE37 = {"ft|test_agree_r9B"}


def stage_judge9():
    """v3.7 판정 (docs/exp17-hoh.md의 "v3.7 정식 판정 계획"과 04:2x의 보충)."""
    rows, missing = {}, []
    for pfx, kind, lab in [("read_append_r9B_test", "paper", "9B + 읽기 (옛 문장이 남은 저장소)"), ("read_append_dated_r9B_test", "paper", "9B + 날짜 붙은 쪽지 읽기"),
                           ("read_none_r9B_test", "paper", "9B 혼자 (쪽지 없이)"),
                           ("read_none_r9B_test_agree_r9B", "paper", "대조: 9B 혼자의 답에 같은 규칙 + 9B 읽기 (학습한 0.8B 기억 없음)"),
                           ("read_current_r9B_test", "ref", "9B + 깨끗한 저장소 읽기 (참고)")]:
        v = scores(pfx)
        if v:
            rows[pfx] = (kind, lab, v, 1)
        else:
            missing.append(pfx)
    for mem, lab in [("ft", "복습 없이 고친 0.8B 기억"), ("mix", "Mix-review 0.8B 기억")]:
        for suf, kind, lab2 in [("test", "paper", "혼자"), ("test_clashcal_r9B", "paper", "ClashEval 보정 (기억 혼자와 9B 읽기)"), ("test_agree_r9B", "ours", "근거 확인 규칙 + 9B 읽기")]:
            k = f"{mem}|{suf}"
            if kind == "ours" and k not in PRE37:
                kind = "ref"
            r = avg_seeds([scores(f"{name(mem, s)}_{suf}") for s in SEEDS if have(mem, s)])
            if r:
                rows[k] = (kind, f"{lab} {lab2}", r[0], r[1])
            if not r or r[1] < len(SEEDS):
                missing.append(f"{k} (seed {r[1] if r else 0}개)")
    out = {"rows": {k: {"tag": kind, "label": lab, "seeds": n, **summ(v)} for k, (kind, lab, v, n) in rows.items()}, "decisions": {}, "missing": missing}
    paper = {k: v for k, v in rows.items() if v[0] == "paper"}
    base = rows.get("read_append_r9B_test")
    for k, (kind, lab, v, n) in rows.items():
        if kind != "ours":
            continue
        diffs = {pk: boot(v, pv[2]) for pk, pv in list(paper.items()) + [(rk, rv) for rk, rv in rows.items() if rv[0] == "ref"]}
        c1 = all(diffs[pk]["new"][1] > 0 for pk in paper)
        c2 = base is not None and diffs["read_append_r9B_test"]["ret"][0] >= -1
        verdict = ("남음" if (c1 and c2) else "탈락") if not missing else "미완 (빠진 행이 있어 판정하지 않음)"
        out["decisions"][k] = {"label": lab, "기준1_새답이_모든_paper보다_높고_구간>0": c1, "기준2_유지가_9B읽기보다_1점넘게_낮지않음": c2,
                               "판정": verdict, "차이": diffs}
    json.dump(out, open(os.path.join(R, "v37_summary.json"), "w"), ensure_ascii=False, indent=1)
    for k, r in out["rows"].items():
        print(f"{r['tag']:5s} {r['label'][:52]:52s} seed {r['seeds']}  새 답 {r['new']:5.1f}  옛 답 {r['old']:5.1f}  유지 {r['ret']:5.1f}  6달 뒤 전체 {r['new_all_last']:5.1f}")
    if missing:
        print("빠진 행:", missing)
    for k, d in out["decisions"].items():
        print(d["label"], d["판정"], {pk: (x["new"], x["ret"]) for pk, x in d["차이"].items()})


def stage_judgeJ():
    """v3.10 정식 판정 (docs/exp17-hoh.md의 "후보 J의 개발용 결과와 정식 판정 계획")."""
    for s in SEEDS:
        if have("ft", s) and not os.path.exists(os.path.join(R, f"preds_{name('ft', s)}_test_agree_r9Bdated_m{M}.jsonl")):
            subprocess.run([sys.executable, "exp17_agree.py", name("ft", s), "--full", "--split", "test", "--months", str(M), "--rule", "agree",
                            "--read_pfx", "read_append_dated_r9B_test", "--out_tag", "_r9Bdated"], check=True)
    S7 = json.load(open(os.path.join(R, "v37_summary.json")))
    if S7.get("missing"):
        print("v3.7에 빠진 행이 있어 판정하지 않는다:", S7["missing"])
        return
    paper = {}
    for pfx in ("read_append_r9B_test", "read_append_dated_r9B_test", "read_none_r9B_test", "read_none_r9B_test_agree_r9B"):
        paper[pfx] = scores(pfx)
    for mem in ("ft", "mix"):
        for suf in ("test", "test_clashcal_r9B"):
            paper[f"{mem}|{suf}"] = avg_seeds([scores(f"{name(mem, s)}_{suf}") for s in SEEDS])[0]
    Jv, nJ = avg_seeds([scores(f"{name('ft', s)}_test_agree_r9Bdated") for s in SEEDS])
    O = avg_seeds([scores(f"{name('ft', s)}_test_agree_r9B") for s in SEEDS])[0]
    if nJ < len(SEEDS):
        print("후보 J의 seed가 모자라 판정하지 않는다")
        return
    dP = {k: boot(Jv, v) for k, v in paper.items()}
    dO = boot(Jv, O)
    c1 = all(d["new"][1] > 0 for d in dP.values())
    c2 = dO["new_all_last"][1] > 0 and dO["new"][0] >= -1
    c3 = dP["read_append_r9B_test"]["ret"][0] >= -1
    out = {"J": summ(Jv), "O": summ(O), "vs_paper": dP, "vs_O": dO, "기준1": c1, "기준2": c2, "기준3": c3, "판정": "남음" if (c1 and c2 and c3) else "탈락"}
    json.dump(out, open(os.path.join(R, "v310_summary.json"), "w"), ensure_ascii=False, indent=1)
    print("후보 J", out["J"]); print("v3.7 (ours)", out["O"])
    print("대 v3.7 (ours):", dO); print({k: (d["new"], d["ret"], d["new_all_last"]) for k, d in dP.items()})
    print("판정", out["판정"], "기준1", c1, "기준2", c2, "기준3", c3)


def stage_judgeL():
    """v3.15 판정 (docs/exp17-hoh.md "후보 L의 개발용 결과와 정식 판정 계획"). 12월 2일 06:01에 같은 계산을 대화형으로 돌렸고, 두 번째 검토의 지적으로 스크립트에 넣었다."""
    nm_ = lambda s: f"ft_s0.5_test_readappend_seed{s}"
    for s in SEEDS:
        if not os.path.exists(os.path.join(R, f"preds_{nm_(s)}_test_agree_r9BdatedL_m{M}.jsonl")):
            subprocess.run([sys.executable, "exp17_agree.py", nm_(s), "--full", "--split", "test", "--months", str(M), "--read_pfx", "read_append_dated_r9B_test",
                            "--out_tag", "_r9BdatedL", "--date_guard"], check=True, stdout=subprocess.DEVNULL)
    Lr = avg_seeds([scores(f"{nm_(s)}_test_agree_r9BdatedL") for s in SEEDS])
    Jv = avg_seeds([scores(f"{nm_(s)}_test_agree_r9Bdated") for s in SEEDS])[0]
    assert Lr and Lr[1] == len(SEEDS)
    L = Lr[0]
    paper = {k: scores(k) for k in ("read_append_r9B_test", "read_append_dated_r9B_test", "read_none_r9B_test", "read_none_r9B_test_agree_r9B")}
    for mem in ("ft", "mix"):
        for suf in ("test", "test_clashcal_r9B"):
            paper[f"{mem}|{suf}"] = avg_seeds([scores(f"{mem}_s0.5_test_readappend_seed{s}_{suf}") for s in SEEDS])[0]
    dP = {k: boot(L, v) for k, v in paper.items()}
    dJ = boot(L, Jv)
    c1 = all(d["new"][1] > 0 for d in dP.values())
    up = [k for k in ("new", "new_all_last") if dJ[k][1] > 0]
    c2 = bool(up) and all(dJ[k][0] >= -1 for k in ("new", "new_all_last") if k not in up)
    c3 = dJ["ret"][0] >= -1
    out = {"L": summ(L), "J": summ(Jv), "vs_J": dJ, "vs_paper": dP, "vs_clean": boot(L, scores("read_current_r9B_test")),
           "기준1": c1, "기준2": c2, "기준3": c3, "판정": "남음" if (c1 and c2 and c3) else "탈락",
           "주의": "후보 L은 시험용 seed 0의 오류 분석을 보고 만들었다. 처음 보는 자료로 한 판정은 v3.13, v3.16이다"}
    json.dump(out, open(os.path.join(R, "v315_summary.json"), "w"), ensure_ascii=False, indent=1)
    print(out["판정"], out["L"], dJ)


def stage_judge17():
    """v3.17 (docs/exp17-hoh.md "v3.17 계획"): 기억 없이 날짜와 중복으로 거른 저장소, 그 위의 우리 규칙."""
    nm_ = lambda s: f"ft_s0.5_test_readappend_seed{s}"
    A = lambda suf: avg_seeds([scores(f"{nm_(s)}_{suf}") for s in SEEDS])[0]
    F, FD = scores("read_filtered_r9B_test"), scores("read_filtered_dated_r9B_test")
    Jf, L = A("test_agree_r9Bfiltdated"), A("test_agree_r9BdatedL")
    d1 = {"9B + 거른 저장소": boot(Jf, F), "9B + 거른 저장소 날짜": boot(Jf, FD)}
    ok1 = all(d["new"][1] > 0 for d in d1.values()) and d1["9B + 거른 저장소"]["ret"][0] >= -1
    out = {"rows": {"9B + 거른 저장소": summ(F), "9B + 거른 저장소 날짜": summ(FD), "J 거른 저장소": summ(Jf), "규칙 + 거른 저장소": summ(A("test_agree_r9Bfilt")), "L 옛 문장 남은 저장소": summ(L)},
           "판정1_거른저장소위의규칙": "남음" if ok1 else "탈락", "차이1": d1, "차이2_L_대_거른저장소": {"9B + 거른 저장소": boot(L, F), "9B + 거른 저장소 날짜": boot(L, FD)}}
    json.dump(out, open(os.path.join(R, "v317_summary.json"), "w"), ensure_ascii=False, indent=1)
    print(out["판정1_거른저장소위의규칙"], {k: (v["new"], v["ret"], v["new_all_last"]) for k, v in out["rows"].items()})


if __name__ == "__main__":
    {"rules": stage_rules, "judge": stage_judge, "rules9": stage_rules9, "judge9": stage_judge9, "judgeJ": stage_judgeJ, "judgeL": stage_judgeL, "judge17": stage_judge17}[sys.argv[1]]()
