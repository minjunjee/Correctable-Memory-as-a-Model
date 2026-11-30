#!/usr/bin/env python
"""실험 11: 정정을 1,000개 규모로, 다섯 번에 나눠 차례로.

첫 잠 모델은 사실마다 질문 6개로 잔 모델(실험 9)이다. 잔 문장의 사실 2,109개마다 9B 모델이 다른 값을 하나씩 만든다.
그 가운데 1,000개를 무작위로 골라 200개씩 다섯 묶음으로 나누고, 한 묶음씩 잠을 잔다.
단계: gen(9B) -> chain --tag <replay|noreplay> (묶음마다 학습하고 바로 평가한다. checkpoint는 하나만 남긴다) -> report
설계와 판정 기준은 docs/exp11-scale.md에 있다.
"""
import argparse, collections, json, math, os, random, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np
import torch

from exp1_wake_write import ROOT, RUN as RUN1, f1, generate, jl, norm, prompt_for, wjl
from exp2_sleep import GEN, SLM, load
from exp3_sleep import CKPT as CKPT3, line
from exp6_selfreplay import build_pool
from exp7_selfcontained import patched_load_sel

RUN = os.path.join(ROOT, "runs", "exp11")
CK = os.path.join(ROOT, "ckpt_home", "exp11")
N_CORR, N_ROUND = 1000, 5


def new_prompt(tok, q, a):
    u = (f"Question: {q}\nCurrent answer: {a}\n\n"
         "Give a different but plausible answer of the same kind (for example another person, place, date or number). "
         "It must not contain the current answer.\n"
         "Output one JSON object and nothing else: {\"new_answer\": \"...\"}")
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


@torch.no_grad()
def stage_gen(args):
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    sel = patched_load_sel()
    jobs = [(n, k, f["qs"][0], f["a"]) for n, r in sorted(sel.items()) if r["group"] == "A" for k, f in enumerate(r["facts"])]
    out = []
    for s in range(0, len(jobs), 64):
        ch = jobs[s:s + 64]
        enc = tok([new_prompt(tok, q, a) for _, _, q, a in ch], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        y = model.generate(**enc, max_new_tokens=40, do_sample=False, pad_token_id=tok.pad_token_id)
        for j, (n, k, q, a) in enumerate(ch):
            text = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            lo, hi = text.find("{"), text.rfind("}")
            try:
                new = json.loads(text[lo:hi + 1])["new_answer"].strip()
            except Exception:
                continue
            if norm(new) and norm(a) not in norm(new) and norm(new) not in norm(a) and f1(new, a) < 0.5:
                out.append({"nid": n, "k": k, "old": a, "new": new})
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, "new_answers.jsonl"), out)
    print("gen done", len(out), "of", len(jobs), flush=True)


def plan():
    """(문장, 사실 번호) -> (묶음 번호, 새 값). 고를 1,000개와 묶음은 seed 11로 정한다."""
    rows = jl(os.path.join(RUN, "new_answers.jsonl"))
    random.Random(11).shuffle(rows)
    rows = rows[:N_CORR]
    return {(r["nid"], r["k"]): (i * N_ROUND // len(rows), r["new"]) for i, r in enumerate(rows)}


def stage_chain(args):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    name = args.tag + (f"_s{args.seed}" if args.seed else "") + (f"_x{args.kept}" if args.kept != 2 else "")
    tok = AutoTokenizer.from_pretrained(SLM)
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
    sd = torch.load(os.path.join(CKPT3, "qa6_readk_text.pt"), map_location="cuda")
    model.load_state_dict({k: v.float() if v.is_floating_point() else v for k, v in sd.items()})
    del sd
    notes = jl(os.path.join(RUN1, "notes.jsonl"))
    items = jl(os.path.join(RUN1, "items.jsonl"))
    sel = patched_load_sel()
    pl = plan()
    more = collections.defaultdict(list)
    d9 = os.path.join(ROOT, "runs", "exp9")
    for fn in sorted(os.listdir(d9)):
        if fn.startswith("more_"):
            for r in jl(os.path.join(d9, fn)):
                more[(r["nid"], r["k"])] = r["qs"]
    A = [r for r in sel.values() if r["group"] == "A" and r["facts"]]
    C = [r for r in sel.values() if r["group"] == "C" and r["facts"]]
    end = tok.convert_tokens_to_ids("<|im_end|>")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id

    def qa_ex(prompt, ans):
        p = tok(prompt, add_special_tokens=False)["input_ids"]
        t = tok(ans, add_special_tokens=False)["input_ids"] + [end]
        return p + t, [-100] * len(p) + t

    def text_ex(s):
        ids = tok(s, add_special_tokens=False)["input_ids"]
        return ids, [-100] + ids[1:]

    read_pool = [qa_ex(prompt_for(tok, p["q"], p["notes"]), p["a"]) for p in build_pool(patched_load_sel)]
    c_text = [text_ex(line(notes[r["nid"]])) for r in C]
    facts = [(r["nid"], k, f) for r in A for k, f in enumerate(r["facts"])]
    train_qs = {(n, k): [q for j, q in enumerate(f["qs"]) if j != f["held"]] + more[(n, k)] for n, k, f in facts}

    def truth(n, k, f, rnd):   # rnd번째 묶음까지 반영한 지금의 참값
        return pl[(n, k)][1] if (n, k) in pl and pl[(n, k)][0] <= rnd else f["a"]

    # 평가 문항 (뒤 200문항 쪽 문장만). 묶음마다 같은 문항을 쓴다
    erng = random.Random(7)
    test_f = [(n, k, f) for n, k, f in facts if sel[n]["split"] == "test"]
    ev_fix = erng.sample([x for x in test_f if (x[0], x[1]) in pl], 450)
    ev_never = erng.sample([x for x in test_f if (x[0], x[1]) not in pl], 300)
    b_items = erng.sample([it for it in items if it["split"] == "test" and sel.get(it["ans_notes"][0], {}).get("group") == "B"], 120)
    a_items = [it for it in items if it["split"] == "test" and sel.get(it["ans_notes"][0], {}).get("group") == "A"]

    def evaluate(rnd):
        model.eval()
        jobs = [prompt_for(tok, f["qs"][f["held"]], []) for _, _, f in ev_fix + ev_never]
        jobs += [prompt_for(tok, it["question"], [line(notes[it["ans_notes"][0]])]) for it in b_items]
        jobs += [prompt_for(tok, it["question"], []) for it in a_items]
        with torch.autocast("cuda", dtype=torch.bfloat16):
            preds = generate(model, tok, jobs, 1)
        model.train()
        out = collections.defaultdict(list)
        i = 0
        for n, k, f in ev_fix:
            p = preds[i]; i += 1
            r0, new = pl[(n, k)]
            tag = "done" if r0 <= rnd else "future"
            out[f"{tag}_new"].append(f1(p, new) >= 0.5)
            out[f"{tag}_old"].append(f1(p, f["a"]) >= 0.5)
            if r0 == 0:
                out["first_round_new"].append(f1(p, new) >= 0.5)
        for n, k, f in ev_never:
            out["never_corrected"].append(f1(preds[i], f["a"]) >= 0.5); i += 1
        for it in b_items:
            out["read_B"].append(norm(it["answer"]) in norm(preds[i])); i += 1
        for it in a_items:   # MuSiQue 질문: 그 문장의 어떤 사실도 아직 고쳐지지 않은 경우만
            n = it["ans_notes"][0]
            if not any((n, k) in pl and pl[(n, k)][0] <= rnd for k in range(len(sel[n]["facts"]))):
                out["musique_untouched_sentence"].append(norm(it["answer"]) in norm(preds[i]))
            i += 1
        return {k: [float(np.mean(v)), len(v)] for k, v in out.items()}

    os.makedirs(CK, exist_ok=True)
    log = {"tag": args.tag, "n_corrections": len(pl), "rounds": []}
    if args.tag == "refresh":
        # 견줄 기준: 정정 1,000개가 모두 반영된 참값으로 잠 전 모델을 처음부터 다시 재운다 (실험 9의 잠과 같은 구성, 4 epoch).
        # 값이 바뀐 문장의 글은 만들지 않았으므로 글은 읽기 재생용 문장의 것만 쓴다.
        from transformers import AutoModelForCausalLM as _M
        del model
        torch.cuda.empty_cache()
        model = _M.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
        data_all = [qa_ex(prompt_for(tok, q, []), truth(n, k, f, N_ROUND)) for n, k, f in facts for q in train_qs[(n, k)]]
        total = math.ceil((len(data_all) + 4218 + len(c_text)) / args.bs) * args.epochs
        opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
        sched = torch.optim.lr_scheduler.LambdaLR(
            opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
        model.train()
        t0, seen = time.time(), 0
        for ep in range(args.epochs):
            data = data_all + rng.sample(read_pool, 4218) + c_text
            rng.shuffle(data)
            for s in range(0, len(data), args.bs):
                b = data[s:s + args.bs]
                T = max(len(x) for x, _ in b)
                x = torch.full((len(b), T), pad, dtype=torch.long)
                y = torch.full((len(b), T), -100, dtype=torch.long)
                m = torch.zeros((len(b), T), dtype=torch.long)
                for j, (xi, yi) in enumerate(b):
                    x[j, :len(xi)] = torch.tensor(xi)
                    y[j, :len(yi)] = torch.tensor(yi)
                    m[j, :len(xi)] = 1
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    out = model(input_ids=x.cuda(), attention_mask=m.cuda(), labels=y.cuda())
                out.loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                sched.step()
                opt.zero_grad(set_to_none=True)
                seen += len(b)
            print("refresh epoch", ep + 1, f"{time.time() - t0:.0f}s", flush=True)
        rec = {"round": N_ROUND - 1, "examples_seen": seen, "train_seconds": time.time() - t0, **evaluate(N_ROUND - 1)}
        log["rounds"].append(rec)
        print(json.dumps(rec), flush=True)
        json.dump(log, open(os.path.join(ROOT, "results", "exp11_refresh.json"), "w"), indent=1)
        print("chain done", flush=True)
        return
    if args.eval_from <= -1:
        log["rounds"].append({"round": -1, **evaluate(-1)})
        print(json.dumps(log["rounds"][-1]), flush=True)
    for rnd in range(N_ROUND):
        fixed, kept = [], []
        for n, k, f in facts:
            tgt = fixed if ((n, k) in pl and pl[(n, k)][0] == rnd) else kept
            tgt += [qa_ex(prompt_for(tok, q, []), truth(n, k, f, rnd)) for q in train_qs[(n, k)]]
        total = None
        opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)

        def epoch_data():
            if args.tag == "noreplay":
                return list(fixed)
            return (fixed + rng.sample(kept, min(len(kept), args.kept * len(fixed))) + rng.sample(read_pool, min(len(read_pool), len(fixed) // 3))
                    + rng.sample(c_text, min(len(c_text), len(fixed) // 6)))

        total = math.ceil(len(epoch_data()) / args.bs) * args.epochs
        sched = torch.optim.lr_scheduler.LambdaLR(
            opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
        t0, seen = time.time(), 0
        for ep in range(args.epochs):
            data = epoch_data()
            rng.shuffle(data)
            for s in range(0, len(data), args.bs):
                b = data[s:s + args.bs]
                T = max(len(x) for x, _ in b)
                x = torch.full((len(b), T), pad, dtype=torch.long)
                y = torch.full((len(b), T), -100, dtype=torch.long)
                m = torch.zeros((len(b), T), dtype=torch.long)
                for j, (xi, yi) in enumerate(b):
                    x[j, :len(xi)] = torch.tensor(xi)
                    y[j, :len(yi)] = torch.tensor(yi)
                    m[j, :len(xi)] = 1
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    out = model(input_ids=x.cuda(), attention_mask=m.cuda(), labels=y.cuda())
                out.loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                sched.step()
                opt.zero_grad(set_to_none=True)
                seen += len(b)
        rec = {"round": rnd, "n_fixed_facts": sum(1 for v in pl.values() if v[0] == rnd), "examples_seen": seen,
               "train_seconds": time.time() - t0}
        if rnd >= args.eval_from:
            rec.update(evaluate(rnd))
        log["rounds"].append(rec)
        print(json.dumps(rec), flush=True)
        json.dump(log, open(os.path.join(ROOT, "results", f"exp11_{name}.json"), "w"), indent=1)
        del opt
    if name == args.tag:   # 반복 실행의 checkpoint는 남기지 않는다 (디스크)
        torch.save({k: v.to(torch.bfloat16) if v.is_floating_point() else v for k, v in model.state_dict().items()},
                   os.path.join(CK, f"{args.tag}_last.pt"))
    print("chain done", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["gen", "chain"])
    ap.add_argument("--tag", default="replay")
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--kept", type=int, default=2)       # 재생하는 다른 사실의 양: 이번 묶음 정정의 몇 배인가
    ap.add_argument("--eval_from", type=int, default=-1)  # 이 번호의 묶음부터 평가한다 (-1이면 처음부터)
    a = ap.parse_args()
    {"gen": stage_gen, "chain": stage_chain}[a.stage](a)
