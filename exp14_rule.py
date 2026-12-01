#!/usr/bin/env python
"""실험 14: 외운 모델과 읽는 모델의 답을 고르는 규칙을 설계용 문항으로 견준다 (GPU 없이).

exp14_hops.py(사실 하나를 묻는 하위 질문 600개)와 exp14_direct.py(여러 단계 질문 500개)가 저장해 둔 답을 읽는다.
규칙마다 두 시험의 정답률과 그 평균을 낸다. 판정용 실행에 쓸 규칙은 이 평균이 가장 높은 것으로 정한다.

  외운 답만                         : 외운 모델의 답을 그대로 쓴다
  읽기 먼저                         : 읽는 모델이 답하면 그 답, 모른다고 하면 외운 답 (serve_memory.py의 readfb)
  외운 답 먼저(문턱 t)              : 외운 답의 token 평균 log 확률이 t 이상이면 외운 답, 아니면 읽는 모델의 답, 읽는 모델도 모르면 외운 답

사용: python exp14_rule.py --mem all1_wrapper [--mem all1_bare ...]
"""
import argparse, json, os

import numpy as np

from exp1_wake_write import ROOT, jl, norm

RUN = os.path.join(ROOT, "runs", "exp14")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mem", nargs="+", required=True)
    ap.add_argument("--readers", nargs="*", default=["rdr_read", "rdrb_read"])
    args = ap.parse_args()
    H, D = jl(os.path.join(RUN, "hops_dev.jsonl")), jl(os.path.join(RUN, "direct_dev.jsonl"))
    okh = lambda r, k: norm(r["a"]) in norm(r[k]["text"])
    okd = lambda r, k: any(norm(a) in norm(r[k]["text"]) for a in r["answers"])
    idk = lambda r, k: "don't know" in r[k]["text"].lower()
    res = {}

    def line(name, fh, fd):
        h, d = float(np.mean([fh(r) for r in H])), float(np.mean([fd(r) for r in D]))
        res[name] = {"hop": h, "direct": d, "mean": (h + d) / 2}
        print(f"  {name}: 사실 하나 {100 * h:.1f} | 여러 단계 {100 * d:.1f} | 평균 {50 * (h + d):.1f}")

    for mem in args.mem:
        if mem not in H[0] or mem not in D[0]:
            print(mem, "의 답이 아직 없다")
            continue
        print(mem, f"(모른다고 한 비율: 사실 하나 {100 * np.mean([idk(r, mem) for r in H]):.1f}%, 여러 단계 {100 * np.mean([idk(r, mem) for r in D]):.1f}%)")
        line(f"{mem} | 외운 답만", lambda r: okh(r, mem), lambda r: okd(r, mem))
        for rd in args.readers:
            line(f"{mem} | {rd} 먼저", lambda r: okh(r, mem) if idk(r, rd) else okh(r, rd), lambda r: okd(r, mem) if idk(r, rd) else okd(r, rd))
            for t in (-0.02, -0.05, -0.1, -0.15, -0.22, -0.3, -0.4, -0.5, -0.7):
                pick = lambda r, ok: ok(r, mem) if (r[mem]["mean"] >= t or idk(r, rd)) else ok(r, rd)
                line(f"{mem} | 외운 답 먼저(문턱 {t}), 아니면 {rd}", lambda r: pick(r, okh), lambda r: pick(r, okd))
    best = sorted(res.items(), key=lambda x: -x[1]["mean"])[:5]
    print("평균이 높은 순:")
    for k, v in best:
        print(f"  {50 * 2 * v['mean']:.1f}  {k}")
    json.dump(res, open(os.path.join(ROOT, "results", "exp14_rule_dev.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
