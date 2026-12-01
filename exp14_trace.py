#!/usr/bin/env python
"""실험 14의 보조 분석: 논문 조건의 실행 기록에서, 정답이 기억의 답에 나왔는지와 최종 정답 여부를 문항별로 센다 (GPU 없이).

  기억의 답 어디에든 최종 정답 문자열이 있었는가 (첫 물음에서 / 전체에서)
  있었을 때와 없었을 때 각각 정답 처리된 비율
이 둘로, 점수 차이가 "기억이 답을 내놓지 못해서"인지 "내놓았는데 묻는 모델이 못 써서"인지를 가른다.
사용: python exp14_trace.py <이름>_q<문항 수>_run<번호> ...   (runs/exp14/repro/<이름>/ 아래의 실행. 앞에 local:을 붙이면 repro_local 아래의 임시 채점)
"""
import json, os, re, sys

import numpy as np

from exp1_wake_write import ROOT, jl, norm

RUN = os.path.join(ROOT, "runs", "exp14")


def load(tag):
    sub = "repro"
    if tag.startswith("local:"):   # 채점 모델만 32B로 바꾼 임시 채점의 결과 (runs/exp14/repro_local)
        sub, tag = "repro_local", tag[len("local:"):]
    name = re.match(r"(.+)_q\d+_run\d+$", tag).group(1)
    base = os.path.join(RUN, sub, name, tag)
    tr = json.load(open(base + ".json", encoding="utf-8"))
    sm = json.load(open(base + "deepeval_summary.json", encoding="utf-8"))["logged_output"]
    ok = {r["input"]: float(r["score"]) >= 0.5 for r in sm}   # 질문 글로 맞춘다
    return tr, ok


def main():
    items = jl(os.path.join(RUN, "items.jsonl"))
    even = {it["qid"] for i, it in enumerate(items) if i % 2 == 0}
    gold = {it["qid"]: [norm(a) for a in it["answers"]] for it in items}
    out = {}
    for tag in sys.argv[1:]:
        tr, ok = load(tag)
        rows = []
        for x in tr:
            if x["question_no"] not in even:
                continue
            g = gold[x["question_no"]]
            has = lambda rs: any(a and a in norm(str(r.get("answer", ""))) for r in rs or [] for a in g)
            rows.append({"ok": bool(ok.get(x["question"], False)), "g0": has(x.get("grounding_sm_responses")), "any": has(x.get("all_sm_responses")),
                         "n": len(x.get("all_sm_responses") or [])})
        f = lambda v: 100 * float(np.mean(v)) if len(v) else float("nan")
        res = {"n": len(rows), "acc": f([r["ok"] for r in rows]), "gold_in_first": f([r["g0"] for r in rows]), "gold_in_any": f([r["any"] for r in rows]),
               "acc_if_any": f([r["ok"] for r in rows if r["any"]]), "acc_if_none": f([r["ok"] for r in rows if not r["any"]]),
               "acc_if_first": f([r["ok"] for r in rows if r["g0"]]), "asks": float(np.mean([r["n"] for r in rows]))}
        out[tag] = res
        print(f"{tag} (짝수 번째 {res['n']}문항): 정답률 {res['acc']:.1f} | 기억의 답에 정답이 나온 문항: 첫 물음에서 {res['gold_in_first']:.1f}, 어디서든 {res['gold_in_any']:.1f} | "
              f"나왔을 때 정답률 {res['acc_if_any']:.1f}, 안 나왔을 때 {res['acc_if_none']:.1f} | 문항당 물은 횟수 {res['asks']:.1f}")
    json.dump(out, open(os.path.join(ROOT, "results", "exp14_trace.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
