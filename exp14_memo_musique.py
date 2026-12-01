#!/usr/bin/env python
"""실험 14: MeMo가 쓴 MuSiQue 문항 1,000개와 문서 5,296개에서, 공개된 MeMo 기억 모델과 우리 방법을 같은 조건으로 잰다.

MeMo의 문항, 문서, 학습을 마친 모델은 Hugging Face의 Glow-AI/MeMo에서 받는다 (docs/prior-numbers.md 7절).
단계: prep -> run --row <행> [--n 200] -> report
행: noctx(묻는 9B가 혼자 답함), memo15(공개된 MeMo 1.5B 기억에 묻는다), store08(문단을 저장해 두고 0.8B가 찾아 읽는다),
    store9(같은 저장소를 9B가 읽는다)
설계와 판정 기준은 docs/exp14-memo-musique.md에 있다.
"""
import argparse, json, os, re, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np
import torch

from exp1_wake_write import ROOT, f1, jl, norm, wjl
from exp2_sleep import GEN, SLM

RUN = os.path.join(ROOT, "runs", "exp14")
DATA = os.path.join(ROOT, "data", "memo")
MEMO15 = "Glow-AI/QWEN2.5-1.5b_instruct-MSQ1000_step1-5_with_N_neg_batchsize256_best_epoch"

EXEC_SYS = (
    "You answer a question by asking a memory system that has read a set of documents. Use the memory's answers, not "
    "your own knowledge.\n"
    "Ask for one fact at a time, as a short question that names its subject explicitly. Each question asks for exactly "
    "one property of one named thing: never put two steps into one question. Use the memory's last answer as the "
    "subject of the next question, and keep asking until every step of the question is covered. If the memory says it "
    "does not know, ask the same thing in a different way.\n"
    "Reply with exactly one line: `ASK: <question>` to ask the memory, or `FINAL: <answer>` when the memory's answers "
    "are enough. The final answer is a short phrase.\n\n"
    "Example\nQuestion: In which country is the university where the director of Solaris studied?\n"
    "ASK: Who is the director of Solaris?\nMemory: Andrei Tarkovsky\n"
    "ASK: Which university did Andrei Tarkovsky study at?\nMemory: Gerasimov Institute of Cinematography\n"
    "ASK: In which country is Gerasimov Institute of Cinematography located?\nMemory: Russia\nFINAL: Russia")
# MeMo가 기억 모델에 물을 때 붙이는 글 (공개 코드 data_synthesis_pipeline/model_utils.py에서 그대로 옮김, MIT License)
MEMO_WRAP = ('Answer this question: {q}\n\n    IMPORTANT: Only provide an answer if you are highly confident. If you have any doubt, '
             'it\'s better to say "I don\'t know" than to guess incorrectly.\n\n    Return Strict JSON:\n    {{\n'
             '        "answer": "<your answer or \'I don\'t know\'>",\n        "reasoning": "<your thought process>"\n    }}\n    ')


def load(mid, offline=True):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    if offline:
        os.environ["HF_HUB_OFFLINE"] = "1"
    tok = AutoTokenizer.from_pretrained(mid)
    model = AutoModelForCausalLM.from_pretrained(mid, dtype=torch.bfloat16, device_map="cuda").eval()
    return tok, model


def stage_prep(args):
    os.makedirs(RUN, exist_ok=True)
    qs = jl(os.path.join(DATA, "musique_questions_chunks_1000.jsonl"))
    neg = json.load(open(os.path.join(DATA, "musique_negative_N_doc_ids_per_query.json")))
    chunks = {r["docid"]: r for r in jl(os.path.join(DATA, "musique_corpus_chunks_1000.jsonl"))}
    print("문항", len(qs), "문단 전체", len(chunks), "neg 파일의 모양", type(neg).__name__, list(neg.items())[:1] if isinstance(neg, dict) else neg[:1])
    items, docs, seen = [], [], {}
    for q in qs:
        ev = [d["docid"] for d in q["evidence_docs"]]
        ng = neg[q["query_id"]] if isinstance(neg, dict) else None
        ng = [d["docid"] if isinstance(d, dict) else d for d in ng]
        ids = ev + ng
        for d in ids:
            t = chunks[d]["text"]
            if t not in seen:
                seen[t] = len(docs)
                docs.append({"did": len(docs), "text": t, "title": chunks[d].get("url") or chunks[d].get("title") or ""})
        items.append({"qid": q["query_id"], "q": q["question"], "answers": q["answers"], "hop": q["hop"],
                      "evidence": [seen[chunks[d]["text"]] for d in ev], "group": [seen[chunks[d]["text"]] for d in ids]})
    wjl(os.path.join(RUN, "items.jsonl"), items)
    wjl(os.path.join(RUN, "docs.jsonl"), docs)
    n_slots = sum(len(it["group"]) for it in items)
    print("문항", len(items), "문서 자리", n_slots, "서로 다른 문단", len(docs),
          "단계별", {h: sum(it["hop"] == h for it in items) for h in sorted({it["hop"] for it in items})})


@torch.no_grad()
def gen_batch(model, tok, prompts, max_new, bs=16):
    tok.padding_side = "left"
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    out = [None] * len(prompts)
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    for s in range(0, len(order), bs):
        idx = order[s:s + bs]
        enc = tok([prompts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        y = model.generate(**enc, max_new_tokens=max_new, do_sample=False, pad_token_id=pad)
        for j, i in enumerate(idx):
            out[i] = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()
    return out


def chain(ex_model, ex_tok, questions, ask_batch, max_hops=8):
    """묻는 모델이 한 단계씩 묻고, ask_batch가 기억의 답을 돌려준다. 여러 문항을 한 batch로 돌린다."""
    st = [{"msgs": [{"role": "system", "content": EXEC_SYS}, {"role": "user", "content": f"Question: {q}"}],
           "hops": [], "final": None, "done": False} for q in questions]
    for _ in range(max_hops):
        act = [i for i, x in enumerate(st) if not x["done"]]
        if not act:
            break
        ps = [ex_tok.apply_chat_template(st[i]["msgs"], tokenize=False, add_generation_prompt=True, enable_thinking=False) for i in act]
        outs = gen_batch(ex_model, ex_tok, ps, 48)
        subs = []
        for i, o in zip(act, outs):
            x = st[i]
            o = o.split("\n")[0].strip()
            if o.upper().startswith("FINAL"):
                x["final"] = o.split(":", 1)[1].strip() if ":" in o else o
                x["done"] = True
                continue
            sub = o.split(":", 1)[1].strip() if o.upper().startswith("ASK") and ":" in o else o
            if not sub or any(sub == h["q"] for h in x["hops"]):
                x["done"] = True
                continue
            subs.append((i, sub))
        if subs:
            ans = ask_batch([s for _, s in subs])
            for (i, sub), a in zip(subs, ans):
                st[i]["hops"].append({"q": sub, "a": a})
                st[i]["msgs"] += [{"role": "assistant", "content": f"ASK: {sub}"}, {"role": "user", "content": f"Memory: {a}"}]
    out = []
    for x in st:
        known = [h["a"] for h in x["hops"] if "don't know" not in h["a"].lower()]
        out.append((x["final"] if x["final"] is not None else (known[-1] if known else ""), x["hops"]))
    return out


def parse_memo(text):
    m = re.search(r'"answer"\s*:\s*"((?:[^"\\]|\\.)*)"', text)
    return (m.group(1) if m else text.split("\n")[0]).strip() or "I don't know"


def stage_run(args):
    from exp13_factcons import BM25
    items = jl(os.path.join(RUN, "items.jsonl"))
    docs = jl(os.path.join(RUN, "docs.jsonl"))
    if args.dev:                         # 설계용: 홀수 번째 문항 가운데 100개. 판정용 500개(짝수 번째)와 겹치지 않는다
        items = items[1::10]
    elif args.n and args.n < len(items):   # 단계 수의 비율이 유지되도록 일정한 간격으로 뽑는다
        step = len(items) / args.n
        items = [items[int(k * step)] for k in range(args.n)]
    row = args.row
    tok9, m9 = load(GEN)
    t0 = time.time()
    if row == "noctx":
        ps = [tok9.apply_chat_template([{"role": "user", "content": f"Question: {it['q']}\nAnswer with a short phrase only."}],
                                       tokenize=False, add_generation_prompt=True, enable_thinking=False) for it in items]
        res = [(o.split("\n")[0].strip(), []) for o in gen_batch(m9, tok9, ps, 32)]
    else:
        if row == "ours":                 # 우리 기억 모델을 serve_memory.py와 같은 코드로 부른다 (서버 없이)
            import serve_memory as SV
            ns = argparse.Namespace(ckpt=args.ckpt, mode=args.mode, k=args.k, tau=args.tau, tau_read=args.tau_read, rule=args.rule,
                                    conf=args.conf, mem_prompt=args.mem_prompt, max_new=128)
            eng = SV.Engine(ns)

            def ask(subs):
                out = []
                for s0 in range(0, len(subs), 16):
                    out += eng.answer([MEMO_WRAP.format(q=q) for q in subs[s0:s0 + 16]], 0.0, 128)
                return out
        elif row == "memo15":
            tokm, mm = load(MEMO15)

            def ask(subs):
                ps = [tokm.apply_chat_template([{"role": "user", "content": MEMO_WRAP.format(q=s)}], tokenize=False, add_generation_prompt=True) for s in subs]
                return [parse_memo(o) for o in gen_batch(mm, tokm, ps, 200)]
        else:
            bm = BM25([d["text"] for d in docs])
            rtok, rm = (tok9, m9) if row == "store9" else load(SLM)
            kw = {"enable_thinking": False} if row == "store9" else {}

            def ask(subs):
                top = bm.top(subs, args.k)
                ps = []
                for s, idx in zip(subs, top):
                    u = "Notes:\n" + "\n".join(f"- {docs[i]['text']}" for i in idx) + f"\n\nQuestion: {s}\nAnswer with a short phrase only."
                    ps.append(rtok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, **kw))
                return [o.split("\n")[0].strip() for o in gen_batch(rm, rtok, ps, 32, bs=8)]
        res = chain(m9, tok9, [it["q"] for it in items], ask)
    rows = []
    for it, (pred, hops) in zip(items, res):
        hit = any(norm(a) and norm(a) in norm(pred) for a in it["answers"])
        rows.append({"qid": it["qid"], "hop": it["hop"], "q": it["q"], "answers": it["answers"], "pred": pred, "hit": hit,
                     "f1": max(f1(pred, a) for a in it["answers"]), "hops": hops})
    tag = row if row != "ours" else args.tag
    name = f"preds_{tag}_{'dev' if args.dev else ''}{len(items)}.jsonl"
    row = tag
    wjl(os.path.join(RUN, name), rows)
    print("done", row, "문항", len(rows), "정답이 답 안에 있음", round(float(np.mean([r["hit"] for r in rows])), 3),
          "token F1", round(float(np.mean([r["f1"] for r in rows])), 3),
          "모른다고 한 단계의 비율", round(float(np.mean([("don't know" in h["a"].lower()) for r in rows for h in r["hops"]] or [0])), 3),
          "문항당 물은 횟수", round(float(np.mean([len(r["hops"]) for r in rows])), 2), "초", round(time.time() - t0), flush=True)


def stage_report(args):
    res = {}
    for f in sorted(os.listdir(RUN)):
        m = re.fullmatch(r"preds_(.+)_((?:dev)?\d+)\.jsonl", f)
        if not m:
            continue
        rows = jl(os.path.join(RUN, f))
        h = np.array([r["hit"] for r in rows], dtype=float)
        rng = np.random.default_rng(0)
        bs = h[rng.integers(0, len(h), (10000, len(h)))].mean(1)
        res[f"{m.group(1)}_{m.group(2)}"] = {"row": m.group(1), "n": len(rows), "acc": float(h.mean()), "lo": float(np.percentile(bs, 2.5)),
                                             "hi": float(np.percentile(bs, 97.5)), "f1": float(np.mean([r["f1"] for r in rows])),
                                             "by_hop": {k: float(np.mean([r["hit"] for r in rows if r["hop"] == k])) for k in sorted({r["hop"] for r in rows})}}
    json.dump(res, open(os.path.join(ROOT, "results", "exp14_memo_musique.json"), "w"), indent=1)
    # 논문과 같은 조건의 실행이 남긴 채점 요약을 모은다. repro는 논문과 같은 채점(Gemini), repro_local은 채점 모델만 32B로 바꾼 임시 채점이다.
    # 12월 1일 10:40 KST부터 OpenRouter의 잔액이 없어 Gemini 채점이 막혔고, 그 뒤의 행은 임시 채점만 있다.
    # repro_claude는 같은 답 기록을 Claude Haiku 5.5로 채점한 것이다 (judge_claude.py). 이것도 논문의 채점이 아니다.
    # hk는 묻는 모델을 Claude Haiku 5.5로 바꿔 돌린 행이다 (run_exp14_hk_batch.sh). 논문의 조건이 아니다.
    for sub, ref_key, out_name, label in [("repro", "memo15_q1000", "exp14_repro.json", "Gemini 채점"),
                                          ("repro_local", "memo15_q500", "exp14_repro_local.json", "32B 임시 채점"),
                                          ("repro_claude", "memo15_q500", "exp14_repro_claude.json", "Claude Haiku 5.5 채점"),
                                          ("hk", "memo15_q500", "exp14_hk.json", "Claude Haiku 5.5가 묻고 채점")]:
        rep, base = {}, os.path.join(RUN, sub)
        for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            for f in sorted(os.listdir(os.path.join(base, name))):
                m = re.fullmatch(rf"{re.escape(name)}_q(\d+)_run(\d+)deepeval_summary\.json", f)
                if not m:
                    continue
                d = json.load(open(os.path.join(base, name, f)))
                sm = d["summary"]
                run = {"acc": sm["overall_accuracy"], "n": sm["total_evaluated"], "by_hop": {k: v["accuracy"] for k, v in sm["hop_accuracy"].items()},
                       "scores": {x["input"]: x["score"] for x in d.get("logged_output", [])}}   # 질문 글로 맞춘다. 문항 번호는 한 개가 겹쳐 나온다
                tr_path = os.path.join(base, name, f.replace("deepeval_summary.json", ".json"))
                if sub in ("repro_local", "hk") and os.path.exists(tr_path):
                    # 채점 모델에 기대지 않는 확인: 최종 답에 정답 문자열이 글자로 들어 있는가
                    gold = {it["q"]: [norm(a) for a in it["answers"]] for it in jl(os.path.join(RUN, "items.jsonl"))}
                    run["em"] = {x["question"]: float(any(a and a in norm(str(x.get("model_final_response") or "")) for a in gold.get(x["question"], [])))
                                 for x in json.load(open(tr_path, encoding="utf-8")) if x is not None}
                rep.setdefault(f"{name}_q{m.group(1)}", {"name": name, "n_questions": int(m.group(1)), "runs": {}})["runs"][m.group(2)] = run
        for k, v in rep.items():
            accs = [r["acc"] for r in v["runs"].values()]
            v["mean"], v["std"] = float(np.mean(accs)), float(np.std(accs, ddof=1)) if len(accs) > 1 else None
            print(label, k, "반복", sorted(v["runs"]), "정답률", [round(100 * a, 2) for a in accs], "평균", round(100 * v["mean"], 2))
        # 500문항 행을 MeMo 1.5B의 같은 문항과 짝지어 견준다.
        # 문항마다 반복들의 평균 점수를 내고, 문항을 다시 뽑는 bootstrap으로 차이의 95% 구간을 구한다.
        ref = rep.get(ref_key)
        if ref:
            rng = np.random.default_rng(0)
            for k, v in rep.items():
                if v["n_questions"] != 500 or v is ref:
                    continue
                qs = sorted(set.intersection(*[set(r["scores"]) for r in v["runs"].values()], *[set(r["scores"]) for r in ref["runs"].values()]))
                ours = np.array([[float(r["scores"][q]) >= 0.5 for q in qs] for r in v["runs"].values()], dtype=float)
                memo = np.array([[float(r["scores"][q]) >= 0.5 for q in qs] for r in ref["runs"].values()], dtype=float)
                d = ours.mean(0) - memo.mean(0)
                bs = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
                v["vs_memo15"] = {"n": len(qs), "ours": float(ours.mean()), "ours_runs": ours.mean(1).tolist(), "memo15": float(memo.mean()),
                                  "memo15_runs": memo.mean(1).tolist(), "diff": float(d.mean()),
                                  "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5))}
                print(f"   {k}: 같은 {len(qs)}문항에서 {100 * ours.mean():.1f} (반복별 {[round(100 * x, 1) for x in ours.mean(1)]}) 대 MeMo 1.5B {100 * memo.mean():.1f} "
                      f"(반복별 {[round(100 * x, 1) for x in memo.mean(1)]}) | 차이 {100 * d.mean():+.1f} [{100 * np.percentile(bs, 2.5):+.1f}, {100 * np.percentile(bs, 97.5):+.1f}]")
                if all("em" in r for r in list(v["runs"].values()) + list(ref["runs"].values())):
                    qe = sorted(set.intersection(*[set(r["em"]) for r in v["runs"].values()], *[set(r["em"]) for r in ref["runs"].values()]))
                    oe = np.array([[r["em"][q] for q in qe] for r in v["runs"].values()])
                    me = np.array([[r["em"][q] for q in qe] for r in ref["runs"].values()])
                    de = oe.mean(0) - me.mean(0)
                    be = de[np.random.default_rng(1).integers(0, len(de), (10000, len(de)))].mean(1)   # 위의 구간이 바뀌지 않게 난수를 따로 쓴다
                    v["vs_memo15_em"] = {"ours": float(oe.mean()), "memo15": float(me.mean()), "diff": float(de.mean()),
                                         "lo": float(np.percentile(be, 2.5)), "hi": float(np.percentile(be, 97.5))}
                    print(f"      글자 맞춤으로: {100 * oe.mean():.1f} 대 {100 * me.mean():.1f} | 차이 {100 * de.mean():+.1f} [{100 * np.percentile(be, 2.5):+.1f}, {100 * np.percentile(be, 97.5):+.1f}]")
        json.dump(rep, open(os.path.join(ROOT, "results", out_name), "w"), indent=1)
    for k, v in res.items():
        print(k, f"{100 * v['acc']:.1f} [{100 * v['lo']:.1f}, {100 * v['hi']:.1f}]", "F1", round(v["f1"], 3), {a: round(100 * b, 1) for a, b in v["by_hop"].items()})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prep", "run", "report"])
    ap.add_argument("--row", default="memo15")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--dev", action="store_true")
    ap.add_argument("--ckpt", default="base")
    ap.add_argument("--tag", default="ours")
    ap.add_argument("--mode", default="wrapper")
    ap.add_argument("--rule", default="reader_first")
    ap.add_argument("--conf", default="first")
    ap.add_argument("--mem_prompt", default="wrapper")
    ap.add_argument("--tau", type=float, default=-0.05)
    ap.add_argument("--tau_read", type=float, default=-0.36)
    args = ap.parse_args()
    {"prep": stage_prep, "run": stage_run, "report": stage_report}[args.stage](args)
