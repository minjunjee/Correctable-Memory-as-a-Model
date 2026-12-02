"""실험 17 v3.20 / v3.22 / v3.21 판정: 현실적 구성에서 후보 M(근거 확인 + 확신 문턱)을 날짜 없는 (paper) 행과 견준다.

쓰는 법: EXP17_SUFFIX=d python exp17_v322.py --scale 1 --tau 0.9      (v3.22)
         EXP17_SUFFIX=u12d python exp17_v322.py --scale 0.5 --tau <개발용에서 고른 값>   (v3.21)
기준(docs/exp17-hoh.md v3.20, 결과 전에 적음): 새 답이 날짜 없는 (paper) 행 모두보다 높고 구간 0 위, 유지가 9B + 읽기보다 1점 넘게 낮지 않음.
"""
import argparse, json, os, subprocess, sys
import exp17_v35 as V

ap = argparse.ArgumentParser()
ap.add_argument("--scale", type=float, default=0.5)
ap.add_argument("--tau", type=float, required=True)
args = ap.parse_args()
R, M, S = V.R, V.M, V.SEEDS
nm = lambda mem, s: f"{mem}_s{args.scale:g}_test_readappend_seed{s}"
tag = f"_r9Bp{int(round(args.tau * 100))}"
for s in S:
    for mem in ("ft", "mix"):
        n = nm(mem, s)
        if not os.path.exists(os.path.join(R, f"preds_{n}_test_clashcal_r9B_m{M}.jsonl")):
            subprocess.run([sys.executable, "exp17_agree.py", n, "--full", "--split", "test", "--months", str(M), "--rule", "clashcal",
                            "--read_pfx", "read_append_r9B_test", "--out_tag", "_r9B"], check=True, stdout=subprocess.DEVNULL)
    n = nm("ft", s)
    for t, extra in ((tag, ["--min_p", str(args.tau)]), ("_r9B", [])):
        if not os.path.exists(os.path.join(R, f"preds_{n}_test_agree{t}_m{M}.jsonl")):
            subprocess.run([sys.executable, "exp17_agree.py", n, "--full", "--split", "test", "--months", str(M), "--read_pfx", "read_append_r9B_test",
                            "--out_tag", t] + extra, check=True, stdout=subprocess.DEVNULL)
if not os.path.exists(os.path.join(R, f"preds_read_none_r9B_test_agree_r9B_m{M}.jsonl")):
    subprocess.run([sys.executable, "exp17_agree.py", "read_none_r9B", "--full", "--split", "test", "--months", str(M), "--read_pfx", "read_append_r9B_test",
                    "--out_tag", "_r9B"], check=True, stdout=subprocess.DEVNULL)
A = lambda mem, suf: V.avg_seeds([V.scores(f"{nm(mem, s)}_{suf}") for s in S])[0]
Mv, N7 = A("ft", f"test_agree{tag}"), A("ft", "test_agree_r9B")
pn = {"9B 읽기": V.scores("read_append_r9B_test"), "9B 혼자": V.scores("read_none_r9B_test"), "9B 혼자 + 같은 규칙": V.scores("read_none_r9B_test_agree_r9B"),
      "ft 혼자": A("ft", "test"), "mix 혼자": A("mix", "test"), "ClashEval 보정 + ft + 9B": A("ft", "test_clashcal_r9B"), "ClashEval 보정 + mix + 9B": A("mix", "test_clashcal_r9B")}
d = {k: V.boot(Mv, v) for k, v in pn.items()}
ok = all(x["new"][1] > 0 for x in d.values()) and d["9B 읽기"]["ret"][0] >= -1
d7 = {k: V.boot(N7, v) for k, v in pn.items()}
ok7 = all(x["new"][1] > 0 for x in d7.values()) and d7["9B 읽기"]["ret"][0] >= -1
out = {"scale": args.scale, "tau": args.tau, "M": V.summ(Mv), "M_판정": "남음" if ok else "탈락", "M_차이": d,
       "v37규칙": V.summ(N7), "v37규칙_판정": "남음" if ok7 else "탈락", "paper": {k: V.summ(v) for k, v in pn.items()}}
json.dump(out, open(os.path.join(R, f"v322_s{args.scale:g}_summary.json"), "w"), ensure_ascii=False, indent=1)
print("후보 M", out["M_판정"], out["M"], "| 9B 읽기 대비", d["9B 읽기"])
print("v3.7 규칙", out["v37규칙_판정"], out["v37규칙"])
for k, v in out["paper"].items():
    print("  (paper)", k, v["new"], v["ret"])
