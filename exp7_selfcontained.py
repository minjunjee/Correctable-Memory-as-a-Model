#!/usr/bin/env python
"""실험 7: 학습 질문이 문장 없이도 뜻이 통하게 고쳐 쓴다.

실험 3의 실패 사례를 보니 9B 모델이 만든 질문 가운데 대상을 이름으로 밝히지 않은 것이 많았다
("Who is the musician?" -> Steve Hillage). 9B 모델에게 제목과 문장을 보여 주고 질문을 고쳐 쓰게 한다.
단계: rewrite(shard) -> train. 학습과 평가는 exp3_sleep.py의 것을 그대로 쓰고, 질문만 고쳐 쓴 것으로 바꾼다.
"""
import argparse, json, os, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import torch

import exp3_sleep as e3
from exp1_wake_write import ROOT, RUN as RUN1, jl, norm, wjl
from exp2_sleep import GEN, load

RUN = os.path.join(ROOT, "runs", "exp7")
_orig_load_sel = e3.load_sel


def rw_prompt(tok, n, q, a):
    u = (f"Passage title: {n['title']}\nSentence: {n['text']}\nQuestion: {q}\nAnswer: {a}\n\n"
         "Rewrite the question so that a reader who has NOT seen the sentence knows exactly what is being asked. "
         "Replace vague phrases such as \"the musician\", \"the song\", \"this church\" or \"the river\" with the specific "
         "names from the title or the sentence. Do not put the answer into the question. If the question is already "
         "specific, repeat it unchanged.\n"
         "Output one JSON object and nothing else: {\"q\": \"...\"}")
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


@torch.no_grad()
def stage_rewrite(args):
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    sel = _orig_load_sel()
    jobs = [(nid, k, j, q, f["a"]) for nid, r in sorted(sel.items()) if r["group"] in args.groups
            for k, f in enumerate(r["facts"]) for j, q in enumerate(f["qs"])][args.shard::args.nshard]
    order = sorted(range(len(jobs)), key=lambda i: notes[jobs[i][0]]["n_tok"])
    out, t0 = [], time.time()
    os.makedirs(RUN, exist_ok=True)
    for s in range(0, len(order), 64):
        idx = order[s:s + 64]
        enc = tok([rw_prompt(tok, notes[jobs[i][0]], jobs[i][3], jobs[i][4]) for i in idx], return_tensors="pt",
                  padding=True, add_special_tokens=False).to("cuda")
        y = model.generate(**enc, max_new_tokens=70, do_sample=False, pad_token_id=tok.pad_token_id)
        for jj, i in enumerate(idx):
            nid, k, j, q, a = jobs[i]
            text = tok.decode(y[jj, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            new = q
            lo, hi = text.find("{"), text.rfind("}")
            try:
                cand = json.loads(text[lo:hi + 1])["q"].strip()
                if cand and norm(a) not in norm(cand):
                    new = cand
            except Exception:
                pass
            out.append({"nid": nid, "k": k, "j": j, "old": q, "q": new})
        if (s // 64) % 10 == 0:
            wjl(os.path.join(RUN, f"rw_{args.shard}.jsonl"), out)
            print(f"rewrite shard {args.shard}: {len(out)}/{len(jobs)} {time.time() - t0:.0f}s", flush=True)
    wjl(os.path.join(RUN, f"rw_{args.shard}.jsonl"), out)
    print("rewrite done", sum(r["old"] != r["q"] for r in out), "changed of", len(out), flush=True)


def patched_load_sel():
    sel = _orig_load_sel()
    n = 0
    for f in sorted(os.listdir(RUN)):
        if f.startswith("rw_"):
            for r in jl(os.path.join(RUN, f)):
                sel[r["nid"]]["facts"][r["k"]]["qs"][r["j"]] = r["q"]
                n += 1
    print("questions replaced:", n, flush=True)
    return sel


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["rewrite", "train"])
    ap.add_argument("--groups", default="AC")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    ap.add_argument("--row", default="qasc_read_text")
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--epochs", type=int, default=6)
    a = ap.parse_args()
    if a.stage == "rewrite":
        stage_rewrite(a)
    else:
        e3.load_sel = patched_load_sel
        e3.stage_train(a)
