#!/usr/bin/env python
"""실험 10: 기억에 하위 질문을 차례로 물어 MuSiQue 2~4단계 질문에 답한다 (기준선).

하위 질문은 MuSiQue의 정답 분해에서 가져오되, 앞 단계의 답 자리에는 정답이 아니라 기억이 낸 답을 넣는다.
  wake_only : 잠 전 모델이 저장소에서 BM25로 5문장을 꺼내 읽고 답한다
  wake_gold : 잠 전 모델에 근거 문단을 바로 준다 (꺼내기가 완벽할 때의 값)
  sleep_only: 첫 잠 모델이 문장 없이 답한다
  wheel     : 첫 잠 모델이 실험 8의 규칙으로 weight와 저장소 가운데 고른다
판정 기준은 없다. 뒤에 큰 LLM과 Square read를 넣을 때 견줄 기준선이다.  CMM_SUITE=v2로 돌린다.
"""
import argparse, collections, json, os, random, re

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np

from exp1_wake_write import N_Q, N_DEV, ROOT, RUN as RUN1, SEED, jl, norm, prompt_for, wjl
from exp3_sleep import line
from exp4_correct import load_slm
from exp8_route import answer, tk

RUN = os.path.join(ROOT, "runs", "exp10")
TAU = -0.018   # 실험 8에서 첫 잠 모델에 대해 앞 100문항 쪽으로 정한 문턱 (답의 첫 token의 log 확률)


def stage_run(args):
    from rank_bm25 import BM25Okapi
    rows = jl(os.path.join(ROOT, "data", "musique", "musique_ans_v1.0_dev.jsonl"))
    pick = random.Random(SEED).sample(range(len(rows)), N_Q)
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    docs = [line(n) for n in notes]
    bm = BM25Okapi([tk(d) for d in docs])
    tok, model = load_slm(args.model)
    qs = list(range(N_DEV, N_Q))[args.shard::args.nshard]
    systems = ["wake_only", "wake_gold"] if args.model == "base" else ["sleep_only", "wheel"]
    out = []
    for qi in qs:
        r = rows[pick[qi]]
        para = {p["idx"]: p for p in r["paragraphs"]}
        golds = [norm(r["answer"])] + [norm(a) for a in r.get("answer_aliases", [])]
        for sysname in systems:
            answers, hops_ok, from_w = [], [], 0
            for s in r["question_decomposition"]:
                q = re.sub(r"#(\d+)", lambda m: answers[int(m.group(1)) - 1] if int(m.group(1)) <= len(answers) else "", s["question"])
                if " >> " in q:
                    subj, rel = q.split(" >> ", 1)
                    q = f"What is the {rel.strip()} of {subj.strip()}?"
                if sysname == "wake_gold":
                    p = para[s["paragraph_support_idx"]]
                    a, _, _ = answer(model, tok, prompt_for(tok, q, [f"{p['title']}: {p['paragraph_text']}"]))
                elif sysname == "sleep_only":
                    a, _, _ = answer(model, tok, prompt_for(tok, q, []))
                else:
                    use_w = False
                    if sysname == "wheel":
                        a, _, c1 = answer(model, tok, prompt_for(tok, q, []))
                        use_w = c1 >= TAU
                        from_w += use_w
                    if not use_w:
                        top = np.argsort(-bm.get_scores(tk(q)))[:5].tolist()
                        a, _, _ = answer(model, tok, prompt_for(tok, q, [docs[j] for j in top]))
                answers.append(a)
                hops_ok.append(norm(s["answer"]) in norm(a))
            out.append({"qi": qi, "n_hops": len(answers), "system": sysname, "answers": answers, "hops_ok": hops_ok,
                        "final_ok": any(g and g in norm(answers[-1]) for g in golds), "from_weights": from_w})
        wjl(os.path.join(RUN, f"run_{args.model}_{args.shard}.jsonl"), out)
    print("run done", flush=True)


def stage_report(args):
    rows = []
    for f in os.listdir(RUN):
        if f.startswith("run_"):
            rows += jl(os.path.join(RUN, f))
    res = collections.OrderedDict()
    for sysname in ["wake_gold", "wake_only", "sleep_only", "wheel"]:
        sub = [r for r in rows if r["system"] == sysname]
        if not sub:
            continue
        d = {"n": len(sub), "final": float(np.mean([r["final_ok"] for r in sub])),
             "per_hop": float(np.mean([h for r in sub for h in r["hops_ok"]])),
             "queries_per_question": float(np.mean([r["n_hops"] for r in sub])),
             "share_from_weights": float(np.sum([r["from_weights"] for r in sub]) / np.sum([r["n_hops"] for r in sub]))}
        for k in (2, 3, 4):
            s = [r for r in sub if r["n_hops"] == k]
            d[f"final_{k}hop"] = [float(np.mean([r["final_ok"] for r in s])), len(s)]
        res[sysname] = d
    json.dump(res, open(os.path.join(ROOT, "results", "exp10.json"), "w"), indent=1)
    for k, v in res.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["run", "report"])
    ap.add_argument("--model", default="M1")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    a = ap.parse_args()
    os.makedirs(RUN, exist_ok=True)
    {"run": stage_run, "report": stage_report}[a.stage](a)
