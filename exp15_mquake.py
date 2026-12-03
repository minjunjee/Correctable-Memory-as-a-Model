#!/usr/bin/env python
"""실험 15: MQuAKE-Remastered에서, 외운 사실이 바뀔 때 기억 모델을 어떻게 고치는 것이 나은가.

벤치마크. MQuAKE-Remastered(ICLR 2025)의 CF-6334, 편집 1,000개 설정. 원래 MQuAKE(EMNLP 2023)의 오류를 고친 판이다.
사례마다 여러 단계 질문 3개, 단계별 정답 사슬(single_hops, new_single_hops), 바뀐 사실(requested_rewrite)이 있다.
공식 나눔을 그대로 쓴다: 편집 1,000개 설정에서 편집되는 사례(train_edited, test_edited)의 사실을 바꾸고,
test_edited 1,000개는 바뀐 답(new_answer)으로, test_unedited 2,010개는 원래 답(answer)으로 채점한다.

절차.
  1) 세상 사실 F0: 모든 사례의 원래 단계 사실과, 편집 뒤 사슬에 나오지만 편집이 아닌 실제 사실. 문장 = cloze + 답.
  2) 기억 모델이 F0을 외운다 (world). 이것이 "고치기 전" 모델이다.
  3) 편집 E가 들어온다. 고치는 방식마다 모델을 하나씩 만든다 (train --mode ...).
  4) 같은 묻는 모델(Claude Haiku 5.5)이 여러 단계 질문을 한 단계씩 나눠 기억에 묻고, 최종 답을 채점한다 (eval).
     묻는 모델 없이 정답 사슬의 단계 질문을 기억에 바로 묻는 단계별 정답률도 같이 잰다.

단계:
  prep                      : 사실, 편집, 시험 문항을 만든다
  genqa                     : 9B가 사실마다 학습용 질문 6개를 만든다 (실험 13과 같은 지시문)
  train --mode world        : 학습 전 0.8B에서 F0을 외운다
  train --mode retrain      : 학습 전 0.8B에서 편집 뒤의 사실 F1을 처음부터 외운다 (MeMo식으로 다시 외우기)
  train --mode ft           : world 모델에서 바뀐 사실만 이어서 학습한다 (복습 없음)
  train --mode ours         : world 모델에서 바뀐 사실을 복습과 함께 학습한다 (실험 13의 나눠 외우기와 같은 방식)
  train --mode samecost     : world 모델에서 F1 전체를 ours와 같은 수의 예시만큼 이어서 학습한다
  seq --mode ours|samecost|ft : (v1.6) 바뀐 사실이 10번에 나눠 들어올 때 world 모델에서 번마다 고친다
  eval --model <이름>       : 단계별 정답률과, 묻는 모델이 나눠 묻는 여러 단계 정답률
"""
import argparse, collections, json, math, os, random, re, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np

from exp1_wake_write import ROOT, jl, norm, prompt_for, wjl

# 실험 27 (12월 3일): EXP15_SUFFIX와 EXP15_MEMORY로 다른 기억 모델(예: Qwen/Qwen2.5-1.5B-Instruct)을 별도 폴더(runs/exp15<접미>, ckpt/exp15<접미>)에서 돌린다.
# 입력(facts, edits, tests, qa)은 그 폴더에 원래 폴더의 파일을 symlink로 둔다. 설정하지 않으면 예전과 같다.
SUF15 = os.environ.get("EXP15_SUFFIX", "")
MEM15 = os.environ.get("EXP15_MEMORY")
FSCALE15 = float(os.environ.get("EXP15_FSCALE", "1"))   # 다른 기억의 학습 FLOPs: 0.8B 식에 매개변수 비를 곱해 어림
RUN = os.path.join(ROOT, "runs", "exp15" + SUF15)
CKPT = os.path.join(ROOT, "ckpt", "exp15" + SUF15)
RES = os.path.join(ROOT, "results")


# ---------------------------------------------------------------- 학습 FLOPs (12월 1일 21시, 사용자 지적으로 비용 단위를 FLOPs로 바꿈)
N_MM = 752_393_024   # Qwen3.5-0.8B의 행렬 곱 parameter (embedding 2.54억 개는 출력층과 공유되어 출력층 행렬 곱으로 한 번 센다)


def ex_flops(T):
    """길이 T 토큰인 학습 예시 하나의 학습 FLOPs (forward + backward = forward의 3배).
    행렬 곱 6·N·T, full attention 6층(query 8 head x 256)의 QK^T와 AV (causal이라 평균 문맥 T/2),
    linear attention(gated delta rule) 18층 x 16 head의 state 계산(d_k = d_v = 128, 64토큰 chunk 안의 계산 포함)."""
    full = 3 * 6 * 2 * T * T * 2048
    lin = 3 * 18 * 16 * T * (6 * 128 * 128 + 4 * min(T, 64) * 128)
    return (6 * N_MM * T + full + lin) * FSCALE15


def hit(pred, answers):
    return any(norm(a) and norm(a) in norm(pred) for a in answers)


def aliases(x):
    """별칭 목록. 원본에는 list로 들어 있기도 하고, numpy 배열을 글로 적은 "['a' 'b']" 꼴로 들어 있기도 하다."""
    if x is None:
        return []
    if hasattr(x, "tolist"):
        x = x.tolist()
    if isinstance(x, (list, tuple)):
        return [str(a) for a in x]
    s = str(x).strip()
    if s.startswith("["):
        return [a or b for a, b in re.findall(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"", s)]
    return [s] if s else []


# ---------------------------------------------------------------- prep
def stage_prep(args):
    import pandas as pd
    from huggingface_hub import hf_hub_download
    df = pd.read_parquet(hf_hub_download("henryzhongsc/MQuAKE-Remastered", "data/CF6334-00000-of-00001.parquet", repo_type="dataset"))
    k = str(args.edit_num)
    lab = {}
    for _, r in df.iterrows():
        v = r["split"][k]
        v = v.tolist() if hasattr(v, "tolist") else (eval(v) if isinstance(v, str) else v)
        lab[str(r["case_id"])] = set(v)
    cases = [r for _, r in df.iterrows() if lab[str(r["case_id"])] & {"train_edited", "test_edited", "test_unedited"}]
    edited = [r for r in cases if lab[str(r["case_id"])] & {"train_edited", "test_edited"}]
    # 편집: cloze -> 새 값
    edits = {}
    for r in edited:
        for e in r["requested_rewrite"]:
            cz = e["prompt"].format(e["subject"]).strip()
            if cz in edits and edits[cz]["new"] != e["target_new_str"]:
                print("서로 다른 편집이 같은 자리를 바꾼다:", cz, edits[cz]["new"], e["target_new_str"])
            edits[cz] = {"cloze": cz, "old": e["target_true_str"], "new": e["target_new_str"]}
    # 세상 사실: 원래 사슬의 사실 + 편집 뒤 사슬에 나오는 편집 아닌 사실
    world, clash = {}, 0
    def add(cz, a):
        nonlocal clash
        cz = cz.strip()
        if cz in world and norm(world[cz]) != norm(a):
            clash += 1
            return
        world[cz] = a
    for r in cases:
        for h in r["single_hops"]:
            add(h["cloze"], h["answer"])
    for r in edited:
        for h in r["new_single_hops"]:
            cz = h["cloze"].strip()
            if cz in edits and norm(edits[cz]["new"]) == norm(h["answer"]):
                continue
            add(cz, h["answer"])
    for cz, e in edits.items():   # 편집되는 자리의 원래 값이 세상 사실에 없으면 넣는다 (고치기 전에는 원래 값을 알아야 한다)
        if cz not in world:
            world[cz] = e["old"]
    facts = [{"i": i, "cloze": cz, "val": v, "text": f"{cz} {v}.", "edited": cz in edits} for i, (cz, v) in enumerate(sorted(world.items()))]
    new_facts = [{"cloze": cz, "val": e["new"], "text": f"{cz} {e['new']}.", "old": e["old"]} for cz, e in sorted(edits.items())]
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, "facts.jsonl"), facts)
    wjl(os.path.join(RUN, "edits.jsonl"), new_facts)
    tests = []
    for r in cases:
        L = lab[str(r["case_id"])]
        if "test_edited" in L:
            kind, gold, chain = "edited", [r["new_answer"]] + aliases(r["new_answer_alias"]), r["new_single_hops"]
        elif "test_unedited" in L:
            kind, gold, chain = "unedited", [r["answer"]] + aliases(r["answer_alias"]), r["single_hops"]
        else:
            continue
        tests.append({"case_id": str(r["case_id"]), "kind": kind, "questions": [str(q) for q in r["questions"]], "gold": [g for g in gold if g],
                      "hops": [{"q": h["question"], "cloze": h["cloze"].strip(), "gold": [h["answer"]] + aliases(h.get("answer_alias"))} for h in chain]})
    wjl(os.path.join(RUN, "tests.jsonl"), tests)
    c = collections.Counter(t["kind"] for t in tests)
    print(json.dumps({"cases": len(cases), "edited_cases": len(edited), "edits": len(edits), "world_facts": len(facts),
                      "world_facts_that_get_edited": sum(f["edited"] for f in facts), "clash_skipped": clash, "tests": dict(c),
                      "hops": dict(collections.Counter(len(t["hops"]) for t in tests))}, ensure_ascii=False))


# ---------------------------------------------------------------- genqa
def stage_genqa(args):
    import torch
    from exp2_sleep import GEN, load
    from exp13_factcons import fact_qa_prompt, parse_fact_qa
    rows = jl(os.path.join(RUN, "facts.jsonl")) + jl(os.path.join(RUN, "edits.jsonl"))
    texts = sorted({r["text"] for r in rows})
    out_path = os.path.join(RUN, "qa.jsonl")
    done = {r["text"]: r for r in jl(out_path)} if os.path.exists(out_path) else {}
    test_q = {norm(h["q"]) for t in jl(os.path.join(RUN, "tests.jsonl")) for h in t["hops"]}
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    t0 = time.time()
    todo = [t for t in texts if t not in done or not done[t]["qs"]]
    for attempt in range(3):
        todo = [t for t in texts if t not in done or not done[t]["qs"]]
        for s in range(0, len(todo), 48):
            part = todo[s:s + 48]
            enc = tok([fact_qa_prompt(tok, t) for t in part], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            kw = {"do_sample": False} if attempt == 0 else {"do_sample": True, "temperature": 0.7, "top_p": 0.9}
            with torch.no_grad():
                y = model.generate(**enc, max_new_tokens=260, pad_token_id=tok.pad_token_id,
                                   eos_token_id=[tok.convert_tokens_to_ids("<|im_end|>"), tok.eos_token_id], **kw)
            for j, t in enumerate(part):
                o = parse_fact_qa(tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True), t) or {"a": None, "qs": []}
                o["qs"] = [q for q in o["qs"] if norm(q) not in test_q]   # 시험의 단계 질문과 글이 같은 질문은 학습에 쓰지 않는다
                done[t] = {"text": t, **o}
            if (s // 48) % 10 == 0:
                print("genqa", attempt, s + len(part), "/", len(todo), "초", round(time.time() - t0), flush=True)
        wjl(out_path, list(done.values()))
    print("genqa done", len(done), "질문이 없는 사실", sum(1 for r in done.values() if not r["qs"]), "초", round(time.time() - t0), flush=True)


# ---------------------------------------------------------------- train
def stage_train(args):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from exp2_sleep import SLM
    SLM = MEM15 or SLM
    facts = jl(os.path.join(RUN, "facts.jsonl"))
    edits = jl(os.path.join(RUN, "edits.jsonl"))
    qa = {r["text"]: r for r in jl(os.path.join(RUN, "qa.jsonl"))}
    test_q = {norm(h["q"]) for t in jl(os.path.join(RUN, "tests.jsonl")) for h in t["hops"]}
    for r in qa.values():   # 시험의 단계 질문과 글이 같은 질문은 학습에 쓰지 않는다 (다른 편집 수의 질문 파일을 옮겨 쓴 경우에도)
        r["qs"] = [q for q in r["qs"] if norm(q) not in test_q]
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    tok = AutoTokenizer.from_pretrained(SLM)
    end = tok.convert_tokens_to_ids("<|im_end|>")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    if not args.count_only:
        model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
        if args.mode in ("ft", "ours", "samecost"):
            model.load_state_dict({k: v.float() for k, v in torch.load(os.path.join(CKPT, "world.pt"), map_location="cuda").items()})
    edited_cloze = {e["cloze"] for e in edits}
    old_texts = [f["text"] for f in facts]                                            # F0
    new_texts = [e["text"] for e in edits]                                            # 바뀐 사실
    kept_texts = [f["text"] for f in facts if f["cloze"] not in edited_cloze]         # 바뀌지 않은 사실
    f1_texts = kept_texts + new_texts                                                 # F1
    has = lambda ts: [t for t in ts if t in qa and qa[t]["qs"]]

    def qa_ex(prompt, ans):
        p = tok(prompt, add_special_tokens=False)["input_ids"]
        t = tok(ans, add_special_tokens=False)["input_ids"] + [end]
        return p + t, [-100] * len(p) + t

    closed = lambda ts: [qa_ex(prompt_for(tok, q, []), qa[t]["a"]) for t in ts for q in qa[t]["qs"]]

    def text_ex(ts):
        out = []
        for t in ts:
            ids = tok(t, add_special_tokens=False)["input_ids"]
            out.append((ids, [-100] + ids[1:]))
        return out

    def read_ex(pool, m):   # 읽기 예시: 근거 문장과 다른 문장 0, 2, 4개를 쪽지로 준다 (실험 13과 같다)
        out = []
        for _ in range(m):
            t = rng.choice(pool)
            ls = [t] + rng.sample(pool, min(len(pool), rng.choice([0, 2, 4])))
            rng.shuffle(ls)
            out.append(qa_ex(prompt_for(tok, rng.choice(qa[t]["qs"]), ls), qa[t]["a"]))
        return out

    def full(ts):
        ts = has(ts)
        return closed(ts) + read_ex(ts, sum(len(qa[t]["qs"]) for t in ts)) + text_ex(ts)

    if args.mode == "world":
        build, epochs = (lambda: full(old_texts)), args.epochs
    elif args.mode == "retrain":
        build, epochs = (lambda: full(f1_texts)), args.epochs
    elif args.mode == "ft":
        build, epochs = (lambda: full(new_texts)), args.epochs_fix
    elif args.mode == "ours":
        def build():
            nt = has(new_texts)
            nq = sum(len(qa[t]["qs"]) for t in nt)
            oc = closed(has(kept_texts))
            return closed(nt) + text_ex(nt) + read_ex(nt + has(kept_texts), nq) + rng.sample(oc, min(len(oc), int(args.replay * nq))) + \
                text_ex(rng.sample(has(kept_texts), min(len(has(kept_texts)), len(nt))))
        epochs = args.epochs_fix
    elif args.mode == "editonly":   # v1.1: 학습 전 0.8B에서 바뀐 사실만 외운 모델. world와 합치는 데 쓴다 (MeMo가 새 문서를 넣는 방식)
        build, epochs = (lambda: full(new_texts)), args.epochs
    elif args.mode == "samecost":   # ours와 같은 비용만큼 F1 전체에서 고르게 뽑아 이어서 학습한다
        src = json.load(open(os.path.join(RUN, f"train_{args.budget_from}.json")))
        if args.match == "mix":   # 12월 1일 22시, 사용자: 같은 FLOPs와 같은 데이터 양을 둘 다 맞춘다.
            # ours의 한 epoch와 같은 구성(질문·답, 쪽지 읽기, 문장 글)과 같은 개수를, 바뀐 뒤의 사실 전체에서 고르게 뽑는다.
            # 그래서 두 행은 예시 수가 같고 FLOPs도 거의 같으며, 다른 것은 "어떤 사실을 학습하나" 하나다.
            r_src = src.get("replay", 2.0)
            nt_ = has(new_texts)
            kept_ = has(kept_texts)
            nq_ = sum(len(qa[t]["qs"]) for t in nt_)
            n_oc = sum(len(qa[t]["qs"]) for t in kept_)
            n_c, n_r, n_t = nq_ + min(n_oc, int(r_src * nq_)), nq_, len(nt_) + min(len(kept_), len(nt_))
            allf = has(f1_texts)
            ac = closed(allf)
            def build():
                return rng.sample(ac, n_c) + read_ex(allf, n_r) + text_ex(rng.sample(allf, n_t))
            args.epochs_fix = src.get("epochs", args.epochs_fix)
            print("mix: 질문·답", n_c, "쪽지 읽기", n_r, "문장 글", n_t, "epoch", args.epochs_fix, flush=True)
        elif args.match in ("tokens", "flops"):   # 12월 1일 21시부터. 예전 행은 토큰과 FLOPs를 적지 않았으므로 count_only로 센 값을 쓴다
            key = args.match
            cf = os.path.join(RUN, f"tokens_{args.budget_from}.json")
            tb = src.get(key) or (json.load(open(cf)).get(key) if os.path.exists(cf) else None)
            if not tb:   # 맞출 행이 FLOPs를 적기 전 코드로 돌았으면, 그 행의 학습 자료를 다시 만들어 센다
                import subprocess, sys
                cmd = [sys.executable, os.path.abspath(__file__), "train", "--count_only", "--edit_num", str(args.edit_num), "--name", args.budget_from] + \
                      [x for k, v in [("--mode", src["mode"]), ("--replay", src.get("replay")), ("--epochs_fix", src.get("epochs")), ("--seed", src.get("seed"))] if v is not None for x in (k, str(v))]
                print("맞출 행의 FLOPs가 없어 다시 센다:", " ".join(cmd), flush=True)
                subprocess.run(cmd, check=True, env={**os.environ, "CUDA_VISIBLE_DEVICES": ""})
                tb = json.load(open(cf))[key]
            per = tb / args.epochs_fix
            cost = (lambda e: len(e[0])) if key == "tokens" else (lambda e: ex_flops(len(e[0])))
            def build():
                d = full(f1_texts)
                rng.shuffle(d)
                out, n = [], 0
                for e in d:
                    if n >= per:
                        break
                    out.append(e)
                    n += cost(e)
                return out
        else:                        # v1.0의 samecost: 예시 수로 맞춘다
            budget = src["examples"]
            def build():
                d = full(f1_texts)
                rng.shuffle(d)
                return d[:math.ceil(budget / args.epochs_fix)]
        epochs = args.epochs_fix
    else:
        raise SystemExit(args.mode)

    data0 = build()
    if args.count_only:   # 학습은 하지 않고, 학습과 같은 방식으로 자료와 묶음을 만들어 토큰을 센다 (FLOPs는 처리한 토큰 수에 비례)
        ex = tk = lt = pt = fl = 0
        for ep in range(epochs):
            data = data0 if ep == 0 else build()
            order = list(range(len(data)))
            rng.shuffle(order)
            for s0 in range(0, len(order), args.bs * 50):
                part = sorted(order[s0:s0 + args.bs * 50], key=lambda i: len(data[i][0]))
                for j in range(0, len(part), args.bs):
                    b = part[j:j + args.bs]
                    pt += len(b) * max(len(data[i][0]) for i in b)
            ex += len(data)
            tk += sum(len(x) for x, _ in data)
            fl += sum(ex_flops(len(x)) for x, _ in data)
            lt += sum(sum(1 for t in y if t != -100) for _, y in data)
        name = args.name or args.mode
        out = {"name": name, "examples": ex, "tokens": tk, "flops": fl, "loss_tokens": lt, "padded_tokens": pt, "epochs": epochs}
        json.dump(out, open(os.path.join(RUN, f"tokens_{name}.json"), "w"), indent=1)
        print("count done", json.dumps(out), flush=True)
        return
    steps = math.ceil(len(data0) / args.bs) * epochs
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / steps))))
    model.train()
    t0, seen, nstep, n_tok, n_pad, n_fl = time.time(), 0, 0, 0, 0, 0
    for ep in range(epochs):
        data = data0 if ep == 0 else build()
        # 길이가 비슷한 예시끼리 16개씩 묶는다. 실험 13은 무작위로 묶어 token의 절반이 padding이었다. 묶음의 순서는 다시 섞는다
        order = list(range(len(data)))
        rng.shuffle(order)
        batches = []
        for s in range(0, len(order), args.bs * 50):
            part = sorted(order[s:s + args.bs * 50], key=lambda i: len(data[i][0]))
            batches += [part[j:j + args.bs] for j in range(0, len(part), args.bs)]
        rng.shuffle(batches)
        tot = torch.zeros((), device="cuda")
        for b in batches:
            T = max(len(data[i][0]) for i in b)
            x = torch.full((len(b), T), pad, dtype=torch.long)
            y = torch.full((len(b), T), -100, dtype=torch.long)
            m = torch.zeros((len(b), T), dtype=torch.long)
            for j, i in enumerate(b):
                xi, yi = data[i]
                x[j, :len(xi)] = torch.tensor(xi)
                y[j, :len(yi)] = torch.tensor(yi)
                m[j, :len(xi)] = 1
                n_tok += len(xi)
                n_fl += ex_flops(len(xi))
            n_pad += len(b) * T
            with torch.autocast("cuda", dtype=torch.bfloat16):
                out = model(input_ids=x.cuda(non_blocking=True), attention_mask=m.cuda(non_blocking=True), labels=y.cuda(non_blocking=True))
            out.loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            tot += out.loss.detach() * len(b)
            nstep += 1
        seen += len(data)
        print(args.mode, "epoch", ep + 1, "loss", round(float(tot) / len(data), 4), "예시", len(data), "초", round(time.time() - t0), flush=True)
    os.makedirs(CKPT, exist_ok=True)
    name = args.name or args.mode
    torch.save({k: v.to(torch.bfloat16) for k, v in model.state_dict().items()}, os.path.join(CKPT, f"{name}.pt"))
    log = {"mode": args.mode, "name": name, "examples": seen, "tokens": n_tok, "flops": n_fl, "padded_tokens": n_pad, "sec": round(time.time() - t0), "epochs": epochs, "seed": args.seed,
           "replay": args.replay, "budget_from": args.budget_from if args.mode == "samecost" else None, "match": args.match if args.mode == "samecost" else None}
    json.dump(log, open(os.path.join(RUN, f"train_{name}.json"), "w"), indent=1)
    print("train done", json.dumps(log, ensure_ascii=False), flush=True)


# ---------------------------------------------------------------- seq (v1.6)
def edit_batches(edits, tests, K, seed=1234):
    """편집을 K번에 나눈다. 한 사례의 사슬에 같이 나오는 편집은 같은 번에 넣는다. 나누는 순서는 모든 방식과 seed에 같다."""
    em = {e["cloze"]: i for i, e in enumerate(edits)}
    par = list(range(len(edits)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for t in tests:
        if t["kind"] == "edited":
            ids = [em[h["cloze"]] for h in t["hops"] if h["cloze"] in em]
            for a in ids[1:]:
                par[find(a)] = find(ids[0])
    comp = collections.defaultdict(list)
    for i in range(len(edits)):
        comp[find(i)].append(i)
    groups = list(comp.values())
    random.Random(seed).shuffle(groups)
    out, acc = [[] for _ in range(K)], 0
    for g in groups:
        out[min(K - 1, acc * K // len(edits))] += g
        acc += len(g)
    return out


def stage_seq(args):
    """v1.6: 바뀐 사실이 K번에 나눠 차례로 들어온다. world 모델에서 시작해 번마다 고친다.
    ours: 이번에 바뀐 사실 + 지금 유효한 다른 사실의 복습 (v1.0의 ours와 같은 구성)
    samecost: 지금 유효한 사실 전체에서, 그 번의 ours와 같은 구성과 개수(같은 데이터 양, 거의 같은 FLOPs)로 고르게 뽑아 학습 (--match mix, 기본)
    ft: 이번에 바뀐 사실만 학습 (복습 없음)
    번마다 기억에 단계 질문을 바로 물어(묻는 모델 없이) 지금까지 들어온 바뀐 사실, 첫 번에 들어온 것, 이번에 들어온 것, 바뀌지 않은 사실의 정답률을 적는다."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from exp2_sleep import SLM
    SLM = MEM15 or SLM
    facts = jl(os.path.join(RUN, "facts.jsonl"))
    edits = jl(os.path.join(RUN, "edits.jsonl"))
    tests = jl(os.path.join(RUN, "tests.jsonl"))
    qa = {r["text"]: r for r in jl(os.path.join(RUN, "qa.jsonl"))}
    test_q = {norm(h["q"]) for t in tests for h in t["hops"]}
    for r in qa.values():
        r["qs"] = [q for q in r["qs"] if norm(q) not in test_q]
    K = 2 if args.dry else args.steps
    batches = edit_batches(edits, tests, K)
    em = {e["cloze"]: i for i, e in enumerate(edits)}
    bof = {i: k for k, b in enumerate(batches) for i in b}
    tbatch = {}
    for ti, t in enumerate(tests):
        if t["kind"] == "edited":
            ks = [bof[em[h["cloze"]]] for h in t["hops"] if h["cloze"] in em]
            tbatch[ti] = max(ks) if ks else 0
    un_ids = [ti for ti, t in enumerate(tests) if t["kind"] != "edited"]
    random.Random(0).shuffle(un_ids)
    un_ids = un_ids[:64 if args.dry else 600]
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    tok = AutoTokenizer.from_pretrained(SLM)
    tok.padding_side = "left"
    end = tok.convert_tokens_to_ids("<|im_end|>")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
    model.load_state_dict({k: v.float() for k, v in torch.load(os.path.join(CKPT, "world.pt"), map_location="cuda").items()})
    has = lambda ts: [t for t in ts if t in qa and qa[t]["qs"]]
    cache = {}

    def qa_ex(prompt, ans):
        p = tok(prompt, add_special_tokens=False)["input_ids"]
        t = tok(ans, add_special_tokens=False)["input_ids"] + [end]
        return p + t, [-100] * len(p) + t

    def closed1(t, q):
        if (t, q) not in cache:
            cache[(t, q)] = qa_ex(prompt_for(tok, q, []), qa[t]["a"])
        return cache[(t, q)]

    def text1(t):
        if t not in cache:
            ids = tok(t, add_special_tokens=False)["input_ids"]
            cache[t] = (ids, [-100] + ids[1:])
        return cache[t]

    closed = lambda ts: [closed1(t, q) for t in ts for q in qa[t]["qs"]]
    text_ex = lambda ts: [text1(t) for t in ts]

    def read1(pool):   # 읽기 예시 하나: 근거 문장과 다른 문장 0, 2, 4개 (v1.0과 같다)
        t = rng.choice(pool)
        ls = [t] + rng.sample(pool, min(len(pool), rng.choice([0, 2, 4])))
        rng.shuffle(ls)
        return qa_ex(prompt_for(tok, rng.choice(qa[t]["qs"]), ls), qa[t]["a"])

    @torch.no_grad()
    def ask(qs):
        model.eval()
        ps = [prompt_for(tok, q, []) for q in qs]
        out = [None] * len(ps)
        order = sorted(range(len(ps)), key=lambda i: len(ps[i]))
        for s in range(0, len(order), 64):
            ids = order[s:s + 64]
            enc = tok([ps[i] for i in ids], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            with torch.autocast("cuda", dtype=torch.bfloat16):
                y = model.generate(**enc, max_new_tokens=32, do_sample=False, pad_token_id=pad, eos_token_id=[end, tok.eos_token_id])
            for j, i in enumerate(ids):
                out[i] = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip().split("\n")[0].strip()
        model.train()
        return out

    def fit(build, epochs):
        data0 = build()
        steps = math.ceil(len(data0) / args.bs) * epochs
        opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / steps))))
        model.train()
        seen, ntok, nfl = 0, 0, 0
        for ep in range(epochs):
            data = data0 if ep == 0 else build()
            order = list(range(len(data)))
            rng.shuffle(order)
            bl = []
            for s in range(0, len(order), args.bs * 50):
                part = sorted(order[s:s + args.bs * 50], key=lambda i: len(data[i][0]))
                bl += [part[j:j + args.bs] for j in range(0, len(part), args.bs)]
            rng.shuffle(bl)
            for b in bl:
                T = max(len(data[i][0]) for i in b)
                x = torch.full((len(b), T), pad, dtype=torch.long)
                y = torch.full((len(b), T), -100, dtype=torch.long)
                m = torch.zeros((len(b), T), dtype=torch.long)
                for j, i in enumerate(b):
                    xi, yi = data[i]
                    x[j, :len(xi)] = torch.tensor(xi)
                    y[j, :len(yi)] = torch.tensor(yi)
                    m[j, :len(xi)] = 1
                    ntok += len(xi)
                    nfl += ex_flops(len(xi))
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    out = model(input_ids=x.cuda(non_blocking=True), attention_mask=m.cuda(non_blocking=True), labels=y.cuda(non_blocking=True))
                out.loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                sched.step()
                opt.zero_grad(set_to_none=True)
            seen += len(data)
        return seen, ntok, nfl

    name = args.name or f"seq_{args.mode}"
    applied, log, total, total_tok, total_fl, t0 = set(), [], 0, 0, 0, time.time()
    epochs = 1 if args.dry else args.epochs_fix
    cap = (lambda d: d[:64]) if args.dry else (lambda d: d)
    for k in range(K):
        new_texts = [edits[i]["text"] for i in batches[k]]
        applied |= {edits[i]["cloze"] for i in batches[k]}
        cur = [edits[em[f["cloze"]]]["text"] if f["cloze"] in applied else f["text"] for f in facts]   # 지금 유효한 사실
        newset = set(new_texts)
        kept = has([t for t in cur if t not in newset])
        nt = has(new_texts)
        nq = sum(len(qa[t]["qs"]) for t in nt)
        n_oc = sum(len(qa[t]["qs"]) for t in kept)
        budget = 2 * nq + len(nt) + min(n_oc, int(args.replay * nq)) + min(len(kept), len(nt))   # 이 번의 ours 한 epoch 예시 수
        def ours_epoch():
            oc = closed(kept)
            return cap(closed(nt) + text_ex(nt) + [read1(nt + kept) for _ in range(nq)] + rng.sample(oc, min(len(oc), int(args.replay * nq))) +
                       text_ex(rng.sample(kept, min(len(kept), len(nt)))))
        if args.mode == "ours":
            build = ours_epoch
        elif args.mode == "ft":
            def build():
                return cap(closed(nt) + [read1(nt) for _ in range(nq)] + text_ex(nt))
        elif args.mode == "samecost" and args.match == "mix":   # 그 번의 ours와 같은 구성, 같은 개수를 지금 유효한 사실 전체에서 고르게 뽑는다
            allf = has(cur)
            ac = closed(allf)
            n_c, n_t = nq + min(n_oc, int(args.replay * nq)), len(nt) + min(len(kept), len(nt))

            def build():
                return cap(rng.sample(ac, n_c) + [read1(allf) for _ in range(nq)] + text_ex(rng.sample(allf, n_t)))
        elif args.mode == "samecost":
            allf = has(cur)
            slots = [("c", t, q) for t in allf for q in qa[t]["qs"]]
            slots += [("r", None, None)] * len(slots) + [("t", t, None) for t in allf]   # v1.0 samecost가 뽑던 full(F)와 같은 구성

            tb = sum(ex_flops(len(x)) for x, _ in ours_epoch())   # 이 번의 ours 한 epoch와 같은 FLOPs만큼 뽑는다

            def build():
                order = list(range(len(slots)))
                rng.shuffle(order)
                out, n = [], 0
                for i in order:
                    if n >= tb:
                        break
                    s_, t, q = slots[i]
                    e = closed1(t, q) if s_ == "c" else (text1(t) if s_ == "t" else read1(allf))
                    out.append(e)
                    n += ex_flops(len(e[0]))
                return cap(out)
        else:
            raise SystemExit(args.mode)
        ts = time.time()
        seen, ntok, nfl = fit(build, epochs)
        total += seen
        total_tok += ntok
        total_fl += nfl
        # 번마다 단계별 정답률
        sofar = [ti for ti, b in tbatch.items() if b <= k]
        items = [(ti, h) for ti in sofar + un_ids for h in tests[ti]["hops"]]
        if args.dry:
            items = items[:64]
        ans = ask([h["q"] for _, h in items])
        ok = collections.defaultdict(list)
        for (ti, h), a in zip(items, ans):
            c = hit(a, h["gold"])
            if ti in tbatch:
                ok["sofar"].append(c)
                if tbatch[ti] == 0:
                    ok["first"].append(c)
                if tbatch[ti] == k:
                    ok["now"].append(c)
            else:
                ok["unedited"].append(c)
        row = {"step": k + 1, "edits": len(batches[k]), "examples": seen, "tokens": ntok, "flops": nfl, "sec": round(time.time() - ts),
               **{f"hop_{n}": round(float(np.mean(v)), 4) for n, v in ok.items() if v}}
        log.append(row)
        print("seq", json.dumps(row, ensure_ascii=False), flush=True)
    os.makedirs(CKPT, exist_ok=True)
    if not args.dry:
        torch.save({k: v.to(torch.bfloat16) for k, v in model.state_dict().items()}, os.path.join(CKPT, f"{name}.pt"))
    res = {"mode": f"seq_{args.mode}", "name": name, "examples": total, "tokens": total_tok, "flops": total_fl, "sec": round(time.time() - t0), "steps": K, "epochs_per_step": epochs,
           "seed": args.seed, "replay": args.replay, "per_step": log, "dry": bool(args.dry)}
    json.dump(res, open(os.path.join(RUN, f"train_{name}{'-dry' if args.dry else ''}.json"), "w"), indent=1)
    print("seq done", json.dumps({k: v for k, v in res.items() if k != "per_step"}, ensure_ascii=False), flush=True)


# ---------------------------------------------------------------- eval
EXEC_SYS = None


def stage_eval(args):
    """단계별 정답률(묻는 모델 없이)과, Claude Haiku 5.5가 나눠 묻는 여러 단계 정답률."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from exp2_sleep import SLM
    SLM = MEM15 or SLM
    from exp13_factcons import EXEC_SYS as SYS
    tests = jl(os.path.join(RUN, "tests.jsonl"))
    if args.limit:
        random.Random(0).shuffle(tests)
        tests = tests[:args.limit]
    tok = AutoTokenizer.from_pretrained(SLM)
    tok.padding_side = "left"
    end = tok.convert_tokens_to_ids("<|im_end|>")
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
    if args.model != "base":
        model.load_state_dict(torch.load(os.path.join(CKPT, f"{args.model}.pt"), map_location="cuda"))
    store = None
    if args.read:   # 저장소에서 문장을 찾아 읽고 답한다. 저장소에는 지금 유효한 사실만 있다 (바뀐 사실은 새 값으로 바뀌어 있다)
        from exp13_factcons import BM25
        edits = {e["cloze"]: e for e in jl(os.path.join(RUN, "edits.jsonl"))}
        store = [edits[f["cloze"]]["text"] if f["cloze"] in edits else f["text"] for f in jl(os.path.join(RUN, "facts.jsonl"))]
        bm = BM25(store)

    def pf(q, lines):
        """v1.7 (실험 21): --follow_notes면 메모가 기억과 어긋날 때 메모를 따르라는 한 문장을 덧붙인다."""
        if not args.follow_notes:
            return prompt_for(tok, q, lines)
        ctx = "Notes:\n" + "\n".join(f"- {l}" for l in lines) + "\n\n"
        u = ctx + f"Question: {q}\nIf the notes disagree with what you remember, answer according to the notes. Answer with a short phrase only."
        return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True)

    @torch.no_grad()
    def memory(qs):
        if store is not None:
            idx = bm.top(qs, args.k).tolist()
            ps = [pf(q, [store[i] for i in ix]) for q, ix in zip(qs, idx)]
        else:
            ps = [prompt_for(tok, q, []) for q in qs]
        out = [None] * len(ps)
        order = sorted(range(len(ps)), key=lambda i: len(ps[i]))
        for s in range(0, len(order), 64):
            ids = order[s:s + 64]
            enc = tok([ps[i] for i in ids], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            y = model.generate(**enc, max_new_tokens=32, do_sample=False, pad_token_id=tok.pad_token_id, eos_token_id=[end, tok.eos_token_id])
            for j, i in enumerate(ids):
                out[i] = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip().split("\n")[0].strip()
        return out

    name = args.model + ("-read" if args.read else "") + ("-follow" if args.follow_notes else "") + (f"-n{args.limit}" if args.limit else "")
    res = {"model": args.model, "read": bool(args.read), "n_tests": len(tests)}
    # 1) 단계별: 정답 사슬의 단계 질문을 그대로 묻는다
    hq = [(ti, hi, h) for ti, t in enumerate(tests) for hi, h in enumerate(t["hops"])]
    ans = memory([h["q"] for _, _, h in hq])
    hop_ok = collections.defaultdict(list)
    for (ti, hi, h), a in zip(hq, ans):
        hop_ok[tests[ti]["kind"]].append(hit(a, h["gold"]))
        tests[ti]["hops"][hi]["pred"] = a
    for kind, v in hop_ok.items():
        res[f"hop_{kind}"] = float(np.mean(v))
    case_hop = collections.defaultdict(list)   # 사슬의 모든 단계를 맞힌 사례
    for t in tests:
        case_hop[t["kind"]].append(all(hit(h["pred"], h["gold"]) for h in t["hops"]))
    for kind, v in case_hop.items():
        res[f"chain_all_hops_{kind}"] = float(np.mean(v))
    print("단계별", {k: round(v, 3) for k, v in res.items() if k.startswith(("hop_", "chain_"))}, flush=True)
    # 2) 여러 단계: Claude Haiku 5.5가 질문을 나눠 기억에 묻는다. 모든 사슬을 한 걸음씩 같이 진행하고, 한 걸음의 물음을 묶음 하나로 보낸다
    if not args.no_chain:
        import subprocess, tempfile
        VPY = "/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model/venv_memo/bin/python"   # anthropic SDK가 있는 환경
        chains = [{"t": ti, "qi": qi, "q": q, "msgs": [{"role": "user", "content": f"Question: {q}"}], "hops": [], "final": None}
                  for ti, t in enumerate(tests) for qi, q in enumerate(t["questions"])]
        usage = collections.Counter()
        tmpd = tempfile.mkdtemp(prefix="exp15_", dir=RUN)
        for step in range(args.max_hops + 1):
            live = [c for c in chains if c["final"] is None]
            if not live:
                break
            if step == args.max_hops:   # 걸음을 다 쓰면 마지막 기억 답을 최종 답으로 본다 (실험 13과 같다)
                for c in live:
                    c["final"] = c["hops"][-1]["a"] if c["hops"] else ""
                break
            ids = [n for n, c in enumerate(chains) if c["final"] is None]
            fin, fout = os.path.join(tmpd, f"req{step}.jsonl"), os.path.join(tmpd, f"res{step}.jsonl")
            wjl(fin, [{"id": f"c{n}", "params": {"model": "claude-haiku-5-5", "max_tokens": 200, "system": SYS,
                                                   "thinking": {"type": "disabled"}, "output_config": {"effort": "low"},
                                                   "messages": chains[n]["msgs"]}} for n in ids])
            t0 = time.time()
            subprocess.run([VPY, os.path.join(ROOT, "claude_batch.py"), fin, fout], check=True)
            out = {}
            for r in jl(fout):
                usage["in"] += r.get("in", 0)
                usage["out"] += r.get("out", 0)
                usage["failed"] += int(bool(r.get("error")))
                out[r["id"]] = r["text"].strip()
            reqs = ids
            asks = []
            for n in ids:
                c = chains[n]
                o = out.get(f"c{n}", "").strip().split("\n")[0].strip()
                if not o:
                    c["final"] = c["hops"][-1]["a"] if c["hops"] else ""
                    continue
                if o.upper().startswith("FINAL"):
                    c["final"] = o.split(":", 1)[1].strip() if ":" in o else o
                    continue
                sub = o.split(":", 1)[1].strip() if o.upper().startswith("ASK") and ":" in o else o
                if any(sub == h["q"] for h in c["hops"]):   # 같은 질문을 되풀이하면 멈춘다
                    c["final"] = c["hops"][-1]["a"] if c["hops"] else ""
                    continue
                asks.append((n, sub))
            answers = memory([s for _, s in asks]) if asks else []
            for (n, sub), a in zip(asks, answers):
                c = chains[n]
                c["hops"].append({"q": sub, "a": a})
                c["msgs"] = c["msgs"] + [{"role": "assistant", "content": f"ASK: {sub}"}, {"role": "user", "content": f"Memory: {a}"}]
            print(f"걸음 {step + 1}: 묻는 모델 요청 {len(reqs)}개 ({time.time() - t0:.0f}초), 기억에 물음 {len(asks)}개", flush=True)
        case_ok = collections.defaultdict(lambda: False)
        q_ok = collections.defaultdict(list)
        for c in chains:
            t = tests[c["t"]]
            ok = hit(c["final"], t["gold"])
            case_ok[c["t"]] = case_ok[c["t"]] or ok
            q_ok[t["kind"]].append(ok)
        for kind in ("edited", "unedited"):
            v = [case_ok[ti] for ti, t in enumerate(tests) if t["kind"] == kind]
            if v:
                res[f"multihop_{kind}"] = float(np.mean(v))          # MQuAKE의 multi-hop accuracy: 세 질문 가운데 하나라도 맞으면 맞음
                res[f"multihop_{kind}_per_question"] = float(np.mean(q_ok[kind]))
        res["asker_usage"] = dict(usage)
        res["asker_cost_usd"] = usage["in"] / 1e6 * 0.05 + usage["out"] / 1e6 * 0.25   # 묶어 보낸 값 (절반)
        wjl(os.path.join(RUN, f"chains_{name}.jsonl"), [{k: v for k, v in c.items() if k != "msgs"} for c in chains])
    wjl(os.path.join(RUN, f"hops_{name}.jsonl"), tests)
    os.makedirs(RES, exist_ok=True)
    json.dump(res, open(os.path.join(RUN, f"eval_{name}.json"), "w"), indent=1)
    print("eval done", json.dumps(res, ensure_ascii=False), flush=True)


def stage_merge(args):
    """v1.1: world 모델과 editonly 모델의 weight를 섞는다. merge_a<알파> = (1-알파) * world + 알파 * editonly.
    MeMo는 새 문서로 따로 학습한 기억 모델을 원래 모델과 합친다. WikiBigEdit의 LoRA-Merge는 알파 0.25로 섞는다."""
    import torch
    a = torch.load(os.path.join(CKPT, "world.pt"), map_location="cpu")
    src = args.merge_src   # editonly: 학습 전 모델에서 따로 학습 (MeMo). ft: world에서 이어서 학습 (WikiBigEdit의 LoRA-Merge와 같은 계열)
    b = torch.load(os.path.join(CKPT, f"{src}.pt"), map_location="cpu")
    pre = "merge" if src == "editonly" else f"merge{src}"
    for alpha in args.alphas:
        m = {k: ((1 - alpha) * a[k].float() + alpha * b[k].float()).to(torch.bfloat16) for k in a}
        torch.save(m, os.path.join(CKPT, f"{pre}_a{alpha:g}.pt"))
        print("merged", src, alpha, flush=True)
    t = J_(os.path.join(RUN, f"train_{src}.json"))
    for alpha in args.alphas:
        json.dump({"mode": f"{pre}_a{alpha:g}", "examples": t["examples"], "sec": t["sec"], "alpha": alpha, "src": src},
                  open(os.path.join(RUN, f"train_{pre}_a{alpha:g}.json"), "w"), indent=1)


def J_(p):
    return json.load(open(p, encoding="utf-8"))


def stage_report(args):
    out = {}
    for f in sorted(os.listdir(RUN)):
        m = re.fullmatch(r"eval_(.+)\.json", f)
        if m:
            out[m.group(1)] = json.load(open(os.path.join(RUN, f)))
    for f in sorted(os.listdir(RUN)):
        m = re.fullmatch(r"train_(.+)\.json", f)
        if m:
            out.setdefault("_train", {})[m.group(1)] = json.load(open(os.path.join(RUN, f)))
    json.dump(out, open(os.path.join(RES, "exp15_mquake.json"), "w"), indent=1, ensure_ascii=False)
    for k, v in out.items():
        print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items() if not isinstance(b, dict)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prep", "genqa", "train", "seq", "merge", "eval", "report"])
    ap.add_argument("--alphas", type=float, nargs="*", default=[0.25, 0.5])
    ap.add_argument("--merge_src", default="editonly")
    ap.add_argument("--edit_num", type=int, default=1000)
    ap.add_argument("--mode", default="world")
    ap.add_argument("--model", default="world")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no_chain", action="store_true")
    ap.add_argument("--max_hops", type=int, default=6)
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--epochs_fix", type=int, default=4)
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--replay", type=float, default=2.0)     # ours: 새 질문 하나마다 섞는 복습 질문 수
    ap.add_argument("--name", default="")                     # 저장할 모델 이름 (기본은 --mode)
    ap.add_argument("--steps", type=int, default=10)          # seq: 바뀐 사실을 나눠 넣는 횟수
    ap.add_argument("--dry", action="store_true")             # seq: 2번, 예시 64개로 빨리 돌려 본다
    ap.add_argument("--count_only", action="store_true")      # train: 학습 없이 학습 자료의 토큰 수만 센다
    ap.add_argument("--match", default="mix", choices=["examples", "tokens", "flops", "mix"])   # samecost: 무엇을 맞추나. mix = FLOPs와 데이터 양을 둘 다 (12월 1일 22시부터 기본)
    ap.add_argument("--follow_notes", action="store_true")   # v1.7: 읽을 때 메모를 따르라는 지시
    ap.add_argument("--budget_from", default="ours")          # samecost: 같은 예시 수를 맞출 행
    args = ap.parse_args()
    if args.edit_num != 1000:   # 편집 수가 다르면 사례 묶음이 달라서 따로 둔다 (v1.2)
        RUN = os.path.join(RUN, f"e{args.edit_num}")
        CKPT = os.path.join(CKPT, f"e{args.edit_num}")
    {"prep": stage_prep, "genqa": stage_genqa, "train": stage_train, "seq": stage_seq, "merge": stage_merge, "eval": stage_eval, "report": stage_report}[args.stage](args)
