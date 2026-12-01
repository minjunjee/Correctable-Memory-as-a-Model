"""실험 17 v3.13(재현, EXP17_SUFFIX=b)과 v3.16(처음 기억 seed 1, EXP17_SUFFIX=k1)의 판정. 기준은 docs/exp17-hoh.md의 두 계획(결과 전에 적음).

쓰는 법: EXP17_SUFFIX=b CUDA_VISIBLE_DEVICES=... python exp17_core.py
"""
import json, os, subprocess, sys
import exp17_v35 as V

R, M, SEEDS = V.R, V.M, V.SEEDS
SUF = os.environ.get("EXP17_SUFFIX", "")
nm = lambda mem, s: f"{mem}_s0.5_test_readappend_seed{s}"
missing = []


def rule(n, kind, read_pfx=None, tag="", extra=()):
    if not os.path.exists(os.path.join(R, f"preds_{n}_test_{kind}{tag}_m{M}.jsonl")):
        cmd = [sys.executable, "exp17_agree.py", n, "--full", "--split", "test", "--months", str(M), "--rule", kind, "--out_tag", tag] + list(extra)
        if read_pfx:
            cmd += ["--read_pfx", read_pfx]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, env=dict(os.environ))


def S(pfx):
    v = V.scores(pfx)
    if v is None:
        missing.append(pfx)
    return v


def SA(mem, suf):
    r = V.avg_seeds([V.scores(f"{nm(mem, s)}_{suf}") for s in SEEDS])
    if not r or r[1] < len(SEEDS):
        missing.append(f"{mem}|{suf} (seed {r[1] if r else 0}개)")
        return None
    return r[0]


have = all(os.path.exists(os.path.join(R, f"stream_{nm(m, s)}.json")) for m in ("ft", "mix") for s in SEEDS)
if have:
    for mem in ("ft", "mix"):
        for s in SEEDS:
            n = nm(mem, s)
            for kind in ("agree", "clash", "clashcal"):
                rule(n, kind)
            rule(n, "clashcal", "read_append_r9B_test", "_r9B")
            if os.path.exists(os.path.join(R, f"preds_read_append_dated_r9B_test_m{M}.jsonl")):
                rule(n, "clashcal", "read_append_dated_r9B_test", "_r9Bdated")   # 두 번째 검토: 날짜를 쓴 ClashEval
            if mem == "ft" and os.path.exists(os.path.join(R, f"preds_read_filtered_dated_r9B_test_m{M}.jsonl")):   # v3.17: 거른 저장소 위의 우리 규칙
                rule(n, "agree", "read_filtered_dated_r9B_test", "_r9Bfiltdated", ["--store", "filtered"])
                rule(n, "agree", "read_filtered_dated_r9B_test", "_r9BfiltdatedL", ["--store", "filtered", "--date_guard"])
            if mem == "ft":
                rule(n, "agree", "read_append_r9B_test", "_r9B")   # 날짜 없는 체계 (v3.7)
                rule(n, "agree", "read_append_dated_r9B_test", "_r9Bdated")
                rule(n, "agree", "read_append_dated_r9B_test", "_r9BdatedL", ["--date_guard"])
    if os.path.exists(os.path.join(R, f"preds_read_none_r9B_test_m{M}.jsonl")):
        rule("read_none_r9B", "agree", "read_append_r9B_test", "_r9B")
p8 = {"read_append": S("read_append_test"), "read_current": S("read_current_test")}
for mem in ("mix", "ft"):
    for suf in ("test", "test_read_append", "test_clash", "test_clashcal"):
        p8[f"{mem}|{suf}"] = SA(mem, suf)
p9 = {"9B 읽기": S("read_append_r9B_test"), "9B 날짜 읽기": S("read_append_dated_r9B_test"), "9B 혼자": S("read_none_r9B_test"),
      "9B 혼자 + 같은 규칙": S("read_none_r9B_test_agree_r9B"), "ft 혼자": SA("ft", "test"), "mix 혼자": SA("mix", "test"),
      "ClashEval 보정 + ft + 9B": SA("ft", "test_clashcal_r9B"), "ClashEval 보정 + mix + 9B": SA("mix", "test_clashcal_r9B"),
      # 12월 2일 06:3x 두 번째 검토 뒤, 재현 결과 전에 더함 (기준을 더 엄격하게)
      "ClashEval 보정 + ft + 9B 날짜 읽기": SA("ft", "test_clashcal_r9Bdated"),
      "9B + 날짜와 중복으로 거른 저장소": S("read_filtered_r9B_test"), "9B + 거른 저장소의 날짜 붙은 쪽지": S("read_filtered_dated_r9B_test")}
O8, J, L, C9 = SA("ft", "test_agree"), SA("ft", "test_agree_r9Bdated"), SA("ft", "test_agree_r9BdatedL"), S("read_current_r9B_test")
out = {"suffix": SUF, "missing": missing}
if missing:
    print("빠진 행이 있어 판정하지 않는다:", missing)
else:
    pts = [(V.summ(v)["new"], V.summ(v)["ret"]) for v in p8.values()]
    s8 = V.summ(O8)
    d8 = {k: V.boot(O8, v) for k, v in p8.items()}
    line = V.hull_at(pts, s8["new"])
    out["0.8B"] = {"ours": s8, "paper": {k: V.summ(v) for k, v in p8.items()}, "차이": d8, "선의_유지": round(line, 1),
                   "판정": "남음" if (all(d["new"][1] > 0 for d in d8.values()) and s8["ret"] > line + 1) else "탈락"}
    for nmk, v in (("J", J), ("L", L)):
        d9 = {k: V.boot(v, x) for k, x in p9.items()}
        ok = all(d["new"][1] > 0 for d in d9.values()) and d9["9B 읽기"]["ret"][0] >= -1
        out[nmk] = {"ours": V.summ(v), "차이": d9, "깨끗한_저장소_대비": V.boot(v, C9), "판정": "남음" if ok else "탈락"}
    # 날짜가 없는 체계 (v3.7 규칙): 날짜를 쓰지 않는 (paper) 행과만 견준다 (12월 2일 07:0x, 재현 결과 전에 더함)
    N7 = SA("ft", "test_agree_r9B")
    if N7:
        pn = {k: p9[k] for k in ("9B 읽기", "9B 혼자", "9B 혼자 + 같은 규칙", "ft 혼자", "mix 혼자", "ClashEval 보정 + ft + 9B", "ClashEval 보정 + mix + 9B")}
        dn = {k: V.boot(N7, v) for k, v in pn.items()}
        okn = all(d["new"][1] > 0 for d in dn.values()) and dn["9B 읽기"]["ret"][0] >= -1
        out["날짜없음"] = {"ours": V.summ(N7), "차이": dn, "판정": "남음" if okn else "탈락"}
        print("날짜 없는 체계 (v3.7 규칙):", out["날짜없음"]["판정"], out["날짜없음"]["ours"])
    Jf, Lf = SA("ft", "test_agree_r9Bfiltdated"), SA("ft", "test_agree_r9BfiltdatedL")
    if Jf and Lf:   # 거른 저장소 위의 우리 규칙: 기억이 저장소 관리 위에 더 얹는 이득 (v3.17 기준)
        for nmk, v in (("J_거른저장소", Jf), ("L_거른저장소", Lf)):
            d = {k: V.boot(v, p9[k]) for k in ("9B + 날짜와 중복으로 거른 저장소", "9B + 거른 저장소의 날짜 붙은 쪽지")}
            ok = all(x["new"][1] > 0 for x in d.values()) and d["9B + 날짜와 중복으로 거른 저장소"]["ret"][0] >= -1
            out[nmk] = {"ours": V.summ(v), "차이": d, "판정": "남음" if ok else "탈락"}
            print(nmk, out[nmk]["판정"], out[nmk]["ours"], {k: (x["new"], x["ret"]) for k, x in d.items()})
    out["9B paper"] = {k: V.summ(v) for k, v in p9.items()}
    out["9B 깨끗한 저장소"] = V.summ(C9)
    print("0.8B 체계:", out["0.8B"]["판정"], out["0.8B"]["ours"], "선", out["0.8B"]["선의_유지"])
    for k in ("J", "L"):
        print(k, out[k]["판정"], out[k]["ours"], "깨끗한 저장소 대비", out[k]["깨끗한_저장소_대비"])
    for k, v in out["9B paper"].items():
        print("  (paper)", k, v["new"], v["ret"])
json.dump(out, open(os.path.join(R, "core_summary.json"), "w"), ensure_ascii=False, indent=1)
