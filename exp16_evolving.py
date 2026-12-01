#!/usr/bin/env python
"""실험 16: EvolvingQA(NAACL 2024)의 실제 Wikipedia 변경이 달마다 들어올 때 기억 모델을 고치기.

설계와 판정 기준: docs/exp16-evolvingqa.md (12월 1일 22:45 KST, 결과 전).

흐름.
  처음 기억 K0 = unchanged 사실 10,000개 + 앞으로 바뀔 edited 사실 1,800개의 옛 값.
  3월부터 8월까지 여섯 달, 달마다 edited 300개(새 값)와 new 700개(새 사실)가 사실 문장으로 들어온다.
  모든 방법이 K0를 외운 같은 모델에서 시작하고, 달마다 같은 학습 FLOPs와 같은 예시 수(종류별 개수까지)로 고친다.
  매달 고친 뒤 기억에 시험 질문을 바로 묻는다(묻는 모델 없음).

단계:
  prep                       : 사실을 고르고 runs/exp16/facts.jsonl을 만든다
  stmt                       : 9B가 (질문, 답)을 사실 문장 하나로 바꾼다
  genqa                      : 9B가 문장마다 학습용 질문 6개를 만든다 (시험 질문과 같은 글은 뺀다)
  k0                         : 학습 전 0.8B가 K0를 외운다 (ckpt/exp16/k0.pt)
  stream --method M --budget B : 여섯 달 동안 고치며 매달 잰다. M = ft | mix | uniform. B = normal | tight
  rag                        : 학습 없이 지금 유효한 사실 문장에서 BM25로 5개를 찾아 읽고 답한다 (매달)
  retrain                    : 여섯 달 뒤 지금 유효한 사실 전체를 처음부터 외운다 (FLOPs 100%의 기준)
"""
import argparse, collections, csv, json, math, os, random, re, sys, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np

from exp1_wake_write import ROOT, jl, norm, prompt_for, wjl

RUN = os.path.join(ROOT, "runs", "exp16")
CKPT = os.path.join(ROOT, "ckpt", "exp16")
SRC = os.path.join(ROOT, "data", "ext", "evolvingqa", "data")
MONTHS = ["0203", "0304", "0405", "0506", "0607", "0708"]   # 파일 이름의 달. 0203은 2월에서 3월로 바뀐 것
N_UNCH, N_EDIT, N_NEW, N_UNCH_TEST = 10000, 300, 700, 1000
csv.field_size_limit(10 ** 9)


def hit(pred, ans):
    return bool(norm(ans)) and norm(ans) in norm(pred or "")


def rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8", errors="replace")))


# ---------------------------------------------------------------- prep
def stage_prep(args):
    rng = random.Random(0)
    facts, seen_q = [], set()
    ok = lambda q, a: q.strip() and a.strip() and len(a) <= 80 and norm(q) not in seen_q
    for m, mon in enumerate(MONTHS, start=1):
        ed = [r for r in rows(os.path.join(SRC, "edited", f"edited_{mon}.csv"))
              if ok(r["question"], r["answer2"]) and r["answer1"].strip() and len(r["answer1"]) <= 80
              and norm(r["answer1"]) and norm(r["answer2"]) and norm(r["answer1"]) not in norm(r["answer2"]) and norm(r["answer2"]) not in norm(r["answer1"])]
        rng.shuffle(ed)
        for r in ed[:N_EDIT]:
            seen_q.add(norm(r["question"]))
            facts.append({"id": f"e{m}_{len(facts)}", "kind": "edited", "month": m, "q": r["question"].strip(), "a_old": r["answer1"].strip(), "a": r["answer2"].strip()})
        nw = [r for r in rows(os.path.join(SRC, "new", f"new_{mon}.csv")) if ok(r["question"], r["answer"])]
        rng.shuffle(nw)
        for r in nw[:N_NEW]:
            seen_q.add(norm(r["question"]))
            facts.append({"id": f"n{m}_{len(facts)}", "kind": "new", "month": m, "q": r["question"].strip(), "a": r["answer"].strip()})
    un = [r for r in rows(os.path.join(SRC, "unchanged", "unchanged_train.csv")) if ok(r["question"], r["answer"])]
    rng.shuffle(un)
    for r in un:
        if sum(f["kind"] == "unchanged" for f in facts) >= N_UNCH:
            break
        if norm(r["question"]) in seen_q:
            continue
        seen_q.add(norm(r["question"]))
        facts.append({"id": f"u_{len(facts)}", "kind": "unchanged", "month": 0, "q": r["question"].strip(), "a": r["answer"].strip(), "title": r["title"]})
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, "facts.jsonl"), facts)
    print("prep", collections.Counter((f["kind"], f["month"]) for f in facts), flush=True)


# ---------------------------------------------------------------- 9B: 사실 문장과 학습용 질문
def stmt_prompt(tok, q, a):
    u = (f"Question: {q}\nAnswer: {a}\n\n"
         "Rewrite this question and its answer as one standalone declarative sentence that states the fact. "
         "Name the subject explicitly. Copy the answer text exactly as given. Do not add any other information.\n"
         'Output one JSON object and nothing else, like {"s": "<the sentence>"}.')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)


def gen_batches(tok, model, prompts, max_new, sample=False, bs=48):
    import torch
    out = [None] * len(prompts)
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    for s in range(0, len(order), bs):
        idx = order[s:s + bs]
        enc = tok([prompts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        kw = {"do_sample": True, "temperature": 0.7, "top_p": 0.9} if sample else {"do_sample": False}
        with torch.no_grad():
            y = model.generate(**enc, max_new_tokens=max_new, pad_token_id=tok.pad_token_id,
                               eos_token_id=[tok.convert_tokens_to_ids("<|im_end|>"), tok.eos_token_id], **kw)
        for j, i in enumerate(idx):
            out[i] = tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return out


def stage_stmt(args):
    from exp2_sleep import GEN, load
    facts = jl(os.path.join(RUN, "facts.jsonl"))
    jobs = [(i, "stmt", f["q"], f["a"]) for i, f in enumerate(facts)] + [(i, "stmt_old", f["q"], f["a_old"]) for i, f in enumerate(facts) if f["kind"] == "edited"]
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    t0, done = time.time(), {}
    for attempt in range(3):
        todo = [j for j in jobs if (j[0], j[1]) not in done]
        if not todo:
            break
        outs = gen_batches(tok, model, [stmt_prompt(tok, q, a) for _, _, q, a in todo], 96, sample=attempt > 0)
        for (i, key, q, a), o in zip(todo, outs):
            x, y = o.find("{"), o.rfind("}")
            try:
                s = json.loads(o[x:y + 1])["s"].strip()
            except Exception:
                continue
            if norm(a) in norm(s) and len(s) < 400:
                done[(i, key)] = s
        print("stmt", attempt, len(done), "/", len(jobs), "초", round(time.time() - t0), flush=True)
    miss = 0
    for (i, key, q, a) in jobs:   # 끝내 못 만든 것은 질문과 답을 이어 붙인 문장으로 둔다
        if (i, key) not in done:
            miss += 1
            done[(i, key)] = f"{q.rstrip('?')}? {a}."
        facts[i][key] = done[(i, key)]
    wjl(os.path.join(RUN, "facts.jsonl"), facts)
    print("stmt done", len(jobs), "이어 붙인 것", miss, "초", round(time.time() - t0), flush=True)


def stage_genqa(args):
    from exp2_sleep import GEN, load
    from exp13_factcons import fact_qa_prompt, parse_fact_qa
    facts = jl(os.path.join(RUN, "facts.jsonl"))
    items = {}
    for f in facts:
        items[f["stmt"]] = (f["a"], f["q"])
        if f["kind"] == "edited":
            items[f["stmt_old"]] = (f["a_old"], f["q"])
    texts = list(items)
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    t0, qa = time.time(), {}
    for attempt in range(3):
        todo = [t for t in texts if t not in qa]
        if not todo:
            break
        outs = gen_batches(tok, model, [fact_qa_prompt(tok, t) for t in todo], 260, sample=attempt > 0)
        for t, o in zip(todo, outs):
            a, tq = items[t]
            r = parse_fact_qa(o, t)
            if not r:
                continue
            qs = [q for q in r["qs"] if norm(q) != norm(tq) and norm(a) not in norm(q)]   # 시험 질문과 글이 같은 질문은 학습에 쓰지 않는다
            if len(qs) >= 3:
                qa[t] = {"text": t, "a": a, "qs": qs[:6]}
        print("genqa", attempt, len(qa), "/", len(texts), "초", round(time.time() - t0), flush=True)
    wjl(os.path.join(RUN, "qa.jsonl"), [qa.get(t, {"text": t, "a": items[t][0], "qs": []}) for t in texts])
    print("genqa done", len(texts), "질문이 없는 문장", sum(1 for t in texts if t not in qa), "초", round(time.time() - t0), flush=True)


def qa_prompt_known(tok, fact, a, n=6):
    """답을 알려 주고 질문만 만들게 한다. genqa의 지시문은 9B가 값을 스스로 고르는데, 우리가 아는 답과 다른 쪽을 고르면 질문이 걸러졌다."""
    u = (f"Sentence: {fact}\nAnswer: {a}\n\n"
         f"Write {n} differently worded questions whose answer is exactly the answer above. Each question must name the subject "
         "explicitly, must be understandable without the sentence, and must not contain the answer.\n"
         'Output one JSON object and nothing else, like {"qs": ["...", "..."]}.')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)


def stage_genqa2(args):
    """genqa에서 질문을 얻지 못한 문장만, 답을 알려 주는 지시문으로 다시 만든다. 끝나면 runs/exp16/qa_repaired를 만든다."""
    from exp2_sleep import GEN, load
    facts = jl(os.path.join(RUN, "facts.jsonl"))
    tq = {}
    for f in facts:
        tq[f["stmt"]] = f["q"]
        if f["kind"] == "edited":
            tq[f["stmt_old"]] = f["q"]
    rows_ = jl(os.path.join(RUN, "qa.jsonl"))
    todo_all = [r for r in rows_ if not r["qs"]]
    print("다시 만들 문장", len(todo_all), "/", len(rows_), flush=True)
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    t0 = time.time()
    for attempt in range(3):
        todo = [r for r in todo_all if not r["qs"]]
        if not todo:
            break
        outs = gen_batches(tok, model, [qa_prompt_known(tok, r["text"], r["a"]) for r in todo], 220, sample=attempt > 0)
        for r, o in zip(todo, outs):
            x, y = o.find("{"), o.rfind("}")
            try:
                qs = json.loads(o[x:y + 1])["qs"]
            except Exception:
                continue
            qs = [q.strip() for q in qs if isinstance(q, str) and q.strip() and norm(r["a"]) not in norm(q) and norm(q) != norm(tq.get(r["text"], ""))]
            qs = list(dict.fromkeys(qs))
            if len(qs) >= 3:
                r["qs"] = qs[:6]
        print("genqa2", attempt, sum(1 for r in todo_all if r["qs"]), "/", len(todo_all), "초", round(time.time() - t0), flush=True)
    wjl(os.path.join(RUN, "qa.jsonl"), rows_)
    open(os.path.join(RUN, "qa_repaired"), "w").write(time.strftime("%H:%M"))
    print("genqa2 done 질문이 없는 문장", sum(1 for r in rows_ if not r["qs"]), "/", len(rows_), "초", round(time.time() - t0), flush=True)


# ---------------------------------------------------------------- 학습과 재기 (실험 15와 같은 방식)
class Mem:
    def __init__(self, args, init=None):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from exp2_sleep import SLM
        self.args, self.torch = args, torch
        torch.manual_seed(args.seed)
        self.rng = random.Random(args.seed)
        self.tok = AutoTokenizer.from_pretrained(SLM)
        self.tok.padding_side = "left"
        self.end = self.tok.convert_tokens_to_ids("<|im_end|>")
        self.pad = self.tok.pad_token_id if self.tok.pad_token_id is not None else self.tok.eos_token_id
        self.model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
        if init:
            self.model.load_state_dict({k: v.float() for k, v in torch.load(init, map_location="cuda").items()})
        self.qa = {r["text"]: r for r in jl(os.path.join(RUN, "qa.jsonl"))}
        self.cache = {}
        self.flops = self.examples = self.tokens = 0

    def has(self, ts):
        return [t for t in ts if t in self.qa and self.qa[t]["qs"]]

    def qa_ex(self, prompt, ans):
        p = self.tok(prompt, add_special_tokens=False)["input_ids"]
        t = self.tok(ans, add_special_tokens=False)["input_ids"] + [self.end]
        return p + t, [-100] * len(p) + t

    def closed1(self, t, q):
        if (t, q) not in self.cache:
            self.cache[(t, q)] = self.qa_ex(prompt_for(self.tok, q, []), self.qa[t]["a"])
        return self.cache[(t, q)]

    def closed(self, ts):
        return [self.closed1(t, q) for t in ts for q in self.qa[t]["qs"]]

    def text1(self, t):
        if t not in self.cache:
            ids = self.tok(t, add_special_tokens=False)["input_ids"]
            self.cache[t] = (ids, [-100] + ids[1:])
        return self.cache[t]

    def read1(self, pool):   # 읽기 예시 하나: 근거 문장과 다른 문장 0, 2, 4개 (실험 13, 15와 같다)
        rng = self.rng
        t = rng.choice(pool)
        ls = [t] + rng.sample(pool, min(len(pool), rng.choice([0, 2, 4])))
        rng.shuffle(ls)
        return self.qa_ex(prompt_for(self.tok, rng.choice(self.qa[t]["qs"]), ls), self.qa[t]["a"])

    def full(self, ts):   # 사실을 처음 외울 때: 질문·답 전부, 같은 수의 읽기 예시, 문장 글
        ts = self.has(ts)
        nq = sum(len(self.qa[t]["qs"]) for t in ts)
        return self.closed(ts) + [self.read1(ts) for _ in range(nq)] + [self.text1(t) for t in ts]

    def fit(self, build, epochs):
        from exp15_mquake import ex_flops
        torch, args, rng = self.torch, self.args, self.rng
        data0 = build()
        steps = math.ceil(len(data0) / args.bs) * epochs
        opt = torch.optim.AdamW(self.model.parameters(), lr=args.lr, weight_decay=0.0)
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / steps))))
        self.model.train()
        self._t0 = time.time()
        ex = tk = fl = 0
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
                x = torch.full((len(b), T), self.pad, dtype=torch.long)
                y = torch.full((len(b), T), -100, dtype=torch.long)
                m = torch.zeros((len(b), T), dtype=torch.long)
                for j, i in enumerate(b):
                    xi, yi = data[i]
                    x[j, :len(xi)] = torch.tensor(xi)
                    y[j, :len(yi)] = torch.tensor(yi)
                    m[j, :len(xi)] = 1
                    tk += len(xi)
                    fl += ex_flops(len(xi))
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    out = self.model(input_ids=x.cuda(non_blocking=True), attention_mask=m.cuda(non_blocking=True), labels=y.cuda(non_blocking=True))
                out.loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                opt.step()
                sched.step()
                opt.zero_grad(set_to_none=True)
            ex += len(data)
            print("epoch", ep + 1, "/", epochs, "예시", len(data), "초", round(time.time() - self._t0), flush=True)
        self.examples += ex
        self.tokens += tk
        self.flops += fl
        return ex, tk, fl

    def ask(self, qs, notes=None, bs=64):
        from exp15_mquake import ex_flops
        torch = self.torch
        self.model.eval()
        ps = [prompt_for(self.tok, q, notes[i] if notes else []) for i, q in enumerate(qs)]
        out, fl = [None] * len(ps), 0
        order = sorted(range(len(ps)), key=lambda i: len(ps[i]))
        for s in range(0, len(order), bs):
            ids = order[s:s + bs]
            enc = self.tok([ps[i] for i in ids], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
                y = self.model.generate(**enc, max_new_tokens=24, do_sample=False, pad_token_id=self.pad, eos_token_id=[self.end, self.tok.eos_token_id])
            for j, i in enumerate(ids):
                g = y[j, enc["input_ids"].shape[1]:]
                out[i] = self.tok.decode(g, skip_special_tokens=True).strip().split("\n")[0].strip()
                fl += ex_flops(int(enc["attention_mask"][j].sum()) + len(g)) / 3   # forward만
        self.model.train()
        return out, fl


def load_facts(args):
    """--smoke이면 사실을 몇백 개로 줄여 코드가 끝까지 도는지만 본다 (결과는 runs/exp16/smoke에 따로 둔다)."""
    facts = jl(os.path.join(RUN, "facts.jsonl"))
    if not getattr(args, "smoke", False) and not getattr(args, "pilot", False):
        return facts
    keep, cnt = [], collections.Counter()
    for f in facts:
        k = (f["kind"], f["month"])
        if args.pilot:   # 사전 시험: 처음 기억 3,900개(바뀌지 않는 사실 3,000 + 석 달의 옛 값 900), 석 달
            lim = 3000 if f["kind"] == "unchanged" else (10 ** 6 if f["month"] <= 3 else 0)
        else:
            lim = 300 if f["kind"] == "unchanged" else (15 if f["month"] <= 2 else 0)
        if cnt[k] < lim:
            keep.append(f)
            cnt[k] += 1
    return keep


def tag_(args):
    return "smoke" if getattr(args, "smoke", False) else ("pilot" if getattr(args, "pilot", False) else "")


def n_months(args):
    return 2 if getattr(args, "smoke", False) else (3 if getattr(args, "pilot", False) else len(MONTHS))


def out_dir(args):
    d = os.path.join(RUN, tag_(args)) if tag_(args) else RUN
    os.makedirs(d, exist_ok=True)
    return d


def world_at(facts, m):
    """m달까지의 변경이 들어간 뒤 지금 유효한 사실 문장 (edited는 m달 이하면 새 값, 아니면 옛 값)."""
    cur = []
    for f in facts:
        if f["kind"] == "unchanged":
            cur.append(f["stmt"])
        elif f["kind"] == "edited":
            cur.append(f["stmt"] if f["month"] <= m else f["stmt_old"])
        elif f["month"] <= m:
            cur.append(f["stmt"])
    return cur


def evaluate(mem, facts, m, unch_test, notes_fn=None):
    """m달까지 들어온 edited, new 전부와 unchanged 1,000개에 시험 질문을 바로 묻는다."""
    ev = [f for f in facts if f["kind"] in ("edited", "new") and f["month"] <= m] + unch_test
    if m == 0:   # 고치기 전: K0가 외운 옛 값을 확인한다
        ev = [f for f in facts if f["kind"] == "edited"] + unch_test
    qs = [f["q"] for f in ev]
    ans, fl = mem.ask(qs, notes_fn(qs) if notes_fn else None)
    r = collections.defaultdict(list)
    for f, a in zip(ev, ans):
        if f["kind"] == "edited":
            if m == 0:
                r["edited_old_known"].append(hit(a, f["a_old"]))
            else:
                r["edited_new"].append(hit(a, f["a"]))
                r["edited_outdated"].append(hit(a, f["a_old"]) and not hit(a, f["a"]))
                r[f"edited_new_m{f['month']}"].append(hit(a, f["a"]))
        elif f["kind"] == "new":
            r["new"].append(hit(a, f["a"]))
        else:
            r["unchanged"].append(hit(a, f["a"]))
    out = {k: round(float(np.mean(v)), 4) for k, v in r.items()}
    out["n"] = {k: len(v) for k, v in r.items() if not k.startswith("edited_new_m")}
    out["eval_flops"] = fl
    preds = [{"id": f["id"], "kind": f["kind"], "month": f["month"], "pred": a} for f, a in zip(ev, ans)]
    return out, preds


def unch_test_set(facts):
    un = [f for f in facts if f["kind"] == "unchanged"]
    random.Random(1).shuffle(un)
    return un[:min(N_UNCH_TEST, len(un) // 3 if len(un) < 3 * N_UNCH_TEST else N_UNCH_TEST)]


def stage_k0(args):
    facts = load_facts(args)
    od = out_dir(args)
    ck = os.path.join(CKPT, tag_(args)) if tag_(args) else CKPT
    mem = Mem(args)
    k0 = world_at(facts, 0)
    t0 = time.time()
    ex, tk, fl = mem.fit(lambda: mem.full(k0), args.epochs)
    os.makedirs(ck, exist_ok=True)
    mem.torch.save({k: v.to(mem.torch.bfloat16) for k, v in mem.model.state_dict().items()}, os.path.join(ck, "k0.pt"))
    res, _ = evaluate(mem, facts, 0, unch_test_set(facts))
    log = {"name": "k0", "facts": len(k0), "examples": ex, "tokens": tk, "flops": fl, "sec": round(time.time() - t0), "epochs": args.epochs, "eval": res}
    json.dump(log, open(os.path.join(od, "train_k0.json"), "w"), indent=1)
    print("k0 done", json.dumps(log), flush=True)


BUDGET = {"normal": (2, 2.0), "tight": (1, 1.0)}   # (epoch, 복습 배수): Mix-review가 이 값으로 학습하는 양을 그 달의 예산으로 삼는다


def stage_stream(args):
    facts = load_facts(args)
    od = out_dir(args)
    unch = unch_test_set(facts)
    mem = Mem(args, os.path.join(CKPT, tag_(args), "k0.pt") if tag_(args) else os.path.join(CKPT, "k0.pt"))
    E, R = BUDGET[args.budget]
    name = args.name or f"{args.method}_{args.budget}" + (f"_s{args.seed}" if args.seed else "")
    log, t0 = [], time.time()
    for m in range(1, n_months(args) + 1):
        cur = world_at(facts, m)
        packet = mem.has([f["stmt"] for f in facts if f["kind"] in ("edited", "new") and f["month"] == m])
        pset = set(packet)
        kept = mem.has([t for t in cur if t not in pset])
        allf = mem.has(cur)
        nq = sum(len(mem.qa[t]["qs"]) for t in packet)
        n_c, n_r, n_t = nq + int(R * nq), nq, 2 * len(packet)   # 종류별 개수. 모든 방법이 같다
        if args.method == "mix":     # (paper) Mix-review: 이번 달 변경 + 다른 사실의 질문·답 복습
            def build():
                kc = mem.closed(kept)
                return (mem.closed(packet) + mem.rng.sample(kc, n_c - nq) + [mem.read1(packet + kept) for _ in range(n_r)] +
                        [mem.text1(t) for t in packet] + [mem.text1(t) for t in mem.rng.sample(kept, len(packet))])
        elif args.method == "ft":    # (paper) 복습 없이: 이번 달 변경만으로 같은 개수를 채운다
            def build():
                pc = mem.closed(packet)
                return ([pc[i % len(pc)] for i in range(n_c)] + [mem.read1(packet) for _ in range(n_r)] +
                        [mem.text1(packet[i % len(packet)]) for i in range(n_t)])
        elif args.method == "uniform":   # (paper) 고르게 다시 학습(MeMo식): 지금 유효한 사실 전체에서 같은 개수를 고르게 뽑는다
            def build():
                ac = mem.closed(allf)
                return mem.rng.sample(ac, n_c) + [mem.read1(allf) for _ in range(n_r)] + [mem.text1(t) for t in mem.rng.sample(allf, n_t)]
        else:
            raise SystemExit(args.method)
        ts = time.time()
        ex, tk, fl = mem.fit(build, E)
        res, preds = evaluate(mem, facts, m, unch)
        row = {"month": m, "examples": ex, "tokens": tk, "flops": fl, "sec": round(time.time() - ts), **res}
        log.append(row)
        wjl(os.path.join(od, f"preds_{name}_m{m}.jsonl"), preds)
        print("month", json.dumps({k: v for k, v in row.items() if not k.startswith("edited_new_m")}), flush=True)
    out = {"name": name, "method": args.method, "budget": args.budget, "seed": args.seed, "examples": mem.examples, "tokens": mem.tokens,
           "flops": mem.flops, "sec": round(time.time() - t0), "per_month": log}
    json.dump(out, open(os.path.join(od, f"stream_{name}.json"), "w"), indent=1)
    print("stream done", name, json.dumps({k: v for k, v in out.items() if k != "per_month"}), flush=True)


def stage_rag(args):
    from exp13_factcons import BM25
    facts = load_facts(args)
    od = out_dir(args)
    unch = unch_test_set(facts)
    mem = Mem(args)
    log = []
    for m in range(0, (2 if args.smoke else len(MONTHS)) + 1):
        cur = world_at(facts, m)
        bm = BM25(cur)
        notes = lambda qs: [[cur[i] for i in ix] for ix in bm.top(qs, args.k).tolist()]
        res, preds = evaluate(mem, facts, m, unch, notes)
        log.append({"month": m, **res})
        print("rag month", m, json.dumps({k: v for k, v in res.items() if not k.startswith("edited_new_m")}), flush=True)
    json.dump({"name": "rag", "k": args.k, "per_month": log}, open(os.path.join(od, "stream_rag.json"), "w"), indent=1)


def stage_retrain(args):
    facts = load_facts(args)
    od = out_dir(args)
    mem = Mem(args)
    final = world_at(facts, 2 if args.smoke else len(MONTHS))
    t0 = time.time()
    ex, tk, fl = mem.fit(lambda: mem.full(final), args.epochs)
    res, preds = evaluate(mem, facts, 2 if args.smoke else len(MONTHS), unch_test_set(facts))
    wjl(os.path.join(od, "preds_retrain_m6.jsonl"), preds)
    out = {"name": "retrain", "facts": len(final), "examples": ex, "tokens": tk, "flops": fl, "sec": round(time.time() - t0), "eval": res}
    json.dump(out, open(os.path.join(od, "train_retrain.json"), "w"), indent=1)
    print("retrain done", json.dumps(out), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prep", "stmt", "genqa", "genqa2", "k0", "stream", "rag", "retrain"])
    ap.add_argument("--method", default="mix")
    ap.add_argument("--budget", default="normal", choices=list(BUDGET))
    ap.add_argument("--name", default="")
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--pilot", action="store_true")   # 사전 시험: 처음 기억 3,900개, 석 달. 이 무대에 방법을 가를 여지가 있는지 먼저 본다   # 사실 몇백 개로 코드가 끝까지 도는지만 본다
    args = ap.parse_args()
    {"prep": stage_prep, "stmt": stage_stmt, "genqa": stage_genqa, "genqa2": stage_genqa2, "k0": stage_k0, "stream": stage_stream, "rag": stage_rag, "retrain": stage_retrain}[args.stage](args)
