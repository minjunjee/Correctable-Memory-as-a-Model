#!/usr/bin/env python
"""실험 12: 문장마다 묻는 사실의 범위를 넓힌다.

실험 9의 분석에서 MuSiQue 질문의 71.5%만 잠에서 물은 사실을 물었다. 9B 모델에게 잔 문장마다 이미 있는 질문을 보여 주고,
그것들이 묻지 않은 사실을 8개까지 더 묻게 한다. 답이 같아도 묻는 관계가 다르면 새 사실로 친다.
단계: gen -> para -> 학습은 exp6_selfreplay.py train --row cov_readk_text --epochs 4, 평가는 exp3_sleep.py eval --only mq.
설계와 판정 기준은 docs/exp12-coverage.md에 있다.
"""
import argparse, json, os, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import torch

from exp1_wake_write import ROOT, RUN as RUN1, jl, norm, wjl
from exp2_sleep import GEN, load
from exp3_sleep import para_prompt, parse_para
from exp7_selfcontained import patched_load_sel

RUN = os.path.join(ROOT, "runs", "exp12")


def cov_prompt(tok, n, have):
    u = (f"Passage title: {n['title']}\nSentence: {n['text']}\n\nQuestions already written:\n"
         + "\n".join(f"- {q}" for q in have) +
         "\n\nWrite up to 8 more question-answer pairs about facts in the sentence that the questions above do NOT ask. "
         "Cover every relation the sentence states: who did what, what something is, where, when, which, how many, "
         "who or what it belongs to, and what it is related to. A name or date may be the answer to several questions "
         "if each question asks about a different relation.\n"
         "Rules:\n- Each question must name its subject explicitly (use the names from the title or the sentence) so that "
         "it can be understood without the sentence.\n- Each answer must be as short as possible (at most 6 words) and "
         "copied from the sentence or the title.\n"
         "Output exactly one JSON object per line, like {\"q\": \"...\", \"a\": \"...\"}, and nothing else.")
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


def gen(tok, model, prompts, max_new, bs):
    outs = [None] * len(prompts)
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    for s in range(0, len(order), bs):
        idx = order[s:s + bs]
        enc = tok([prompts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        y = model.generate(**enc, max_new_tokens=max_new, do_sample=False, pad_token_id=tok.pad_token_id)
        for j, i in enumerate(idx):
            outs[i] = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return outs


@torch.no_grad()
def main(args):
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel = patched_load_sel()
    A = [r for _, r in sorted(sel.items()) if r["group"] == "A" and r["facts"]][args.shard::args.nshard]
    t0 = time.time()
    texts = gen(tok, model, [cov_prompt(tok, notes[r["nid"]], [f["qs"][0] for f in r["facts"]]) for r in A], 420, 24)
    new = []
    for r, text in zip(A, texts):
        n = notes[r["nid"]]
        src = norm(n["title"] + " " + n["text"])
        seen = {norm(q) for f in r["facts"] for q in f["qs"]}
        for ln in text.splitlines():
            lo, hi = ln.find("{"), ln.rfind("}")
            try:
                d = json.loads(ln[lo:hi + 1])
                q, a = d["q"].strip(), d["a"].strip()
            except Exception:
                continue
            if not q or not norm(a) or norm(a) not in src or norm(a) in norm(q) or norm(q) in seen:
                continue
            seen.add(norm(q))
            new.append({"nid": r["nid"], "a": a, "q": q})
    print(f"shard {args.shard}: {len(new)} new pairs for {len(A)} sentences {time.time() - t0:.0f}s", flush=True)
    paras = gen(tok, model, [para_prompt(tok, x["q"], x["a"]) for x in new], 120, 64)
    out = []
    for x, text in zip(new, paras):
        v = parse_para(text, x["q"]) or []
        v = [p for p in v if norm(x["a"]) not in norm(p)]
        out.append({"nid": x["nid"], "a": x["a"], "qs": [x["q"]] + v})
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, f"cov_{args.shard}.jsonl"), out)
    print("cov done", len(out), "facts", sum(len(r["qs"]) for r in out), "questions", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    main(ap.parse_args())
