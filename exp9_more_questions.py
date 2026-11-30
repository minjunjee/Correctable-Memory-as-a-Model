#!/usr/bin/env python
"""실험 9: 사실마다 학습 질문의 표현을 2개에서 6개로 늘린다.

잔 문장의 사실마다 9B 모델이 고쳐 쓴 학습 질문 하나를 보고, 대상의 이름을 그대로 둔 채 표현이 서로 다른 질문 넷을 더 쓴다.
단계: gen(shard) -> 학습은 exp6_selfreplay.py train --row qa6_readk_text --epochs 4, 평가는 exp3_sleep.py eval --only mq.
설계와 판정 기준은 docs/exp9-more-questions.md에 있다.
"""
import argparse, json, os, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import torch

from exp1_wake_write import ROOT, RUN as RUN1, jl, norm, wjl
from exp2_sleep import GEN, load
from exp7_selfcontained import patched_load_sel

RUN = os.path.join(ROOT, "runs", "exp9")


def prompt(tok, n, q, a, prev=()):
    old = ("Questions already written:\n" + "\n".join(f"- {x}" for x in prev) + "\n\n") if prev else ""
    u = (f"Passage title: {n['title']}\nSentence: {n['text']}\nQuestion: {q}\nAnswer: {a}\n\n" + old +
         "Write four more questions that ask for the same answer. Make them as different from each other"
         + (" and from the questions already written" if prev else "") + " as you can: "
         "change the sentence structure, the question word and the vocabulary. Each question must name its subject "
         "explicitly (use the names from the title or the sentence) so that it can be understood without the sentence, "
         "and must not contain the answer.\n"
         "Output a JSON list with exactly four strings and nothing else.")
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


@torch.no_grad()
def stage_gen(args):
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel = patched_load_sel()
    jobs = []
    for nid, r in sorted(sel.items()):
        if r["group"] != "A":
            continue
        for k, f in enumerate(r["facts"]):
            tr = [q for j, q in enumerate(f["qs"]) if j != f["held"]]
            jobs.append((nid, k, tr[0], f["a"], [norm(q) for q in f["qs"]]))
    if args.round == 2:   # 둘째 묶음: 첫 묶음에서 만든 넷과도 달라야 한다
        prev = {}
        for fn in os.listdir(RUN):
            if fn.startswith("more_"):
                for r in jl(os.path.join(RUN, fn)):
                    prev[(r["nid"], r["k"])] = r["qs"]
        jobs = [(nid, k, q, a, have + [norm(x) for x in prev.get((nid, k), [])], prev.get((nid, k), [])) for nid, k, q, a, have in jobs]
    else:
        jobs = [j + ([],) for j in jobs]
    jobs = jobs[args.shard::args.nshard]
    order = sorted(range(len(jobs)), key=lambda i: notes[jobs[i][0]]["n_tok"])
    out, t0 = [], time.time()
    os.makedirs(RUN, exist_ok=True)
    for s in range(0, len(order), 48):
        idx = order[s:s + 48]
        enc = tok([prompt(tok, notes[jobs[i][0]], jobs[i][2], jobs[i][3], jobs[i][5]) for i in idx], return_tensors="pt",
                  padding=True, add_special_tokens=False).to("cuda")
        y = model.generate(**enc, max_new_tokens=220, do_sample=False, pad_token_id=tok.pad_token_id)
        for jj, i in enumerate(idx):
            nid, k, q, a, have, _ = jobs[i]
            text = tok.decode(y[jj, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            lo, hi = text.find("["), text.rfind("]")
            qs = []
            try:
                for x in json.loads(text[lo:hi + 1]):
                    if isinstance(x, str) and x.strip() and norm(a) not in norm(x) and norm(x) not in have + [norm(z) for z in qs]:
                        qs.append(x.strip())
            except Exception:
                pass
            out.append({"nid": nid, "k": k, "qs": qs[:4]})
    wjl(os.path.join(RUN, f"more{'' if args.round == 1 else '2'}_{args.shard}.jsonl"), out)
    print("gen done", sum(len(r["qs"]) for r in out), "questions for", len(out), "facts", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["gen"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    ap.add_argument("--round", type=int, default=1)
    stage_gen(ap.parse_args())
