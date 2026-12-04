#!/usr/bin/env python
"""실험 17: HoH-QA(ACL 2025)의 실제 Wikipedia 변경이 달마다 들어올 때 기억 모델을 고치기.

설계와 판정 기준: docs/exp17-hoh.md (결과 전). 실험 16(EvolvingQA)의 독립 검토에서 나온 것을 처음부터 넣었다.
  - 사실 문장은 질문에서 만든 문장이 아니라 HoH의 실제 근거 문장(Wikipedia 문장)이다.
  - 학습 질문은 9B가 근거 문장과 정답을 보고 만든다(답을 알려 주는 지시문). 시험 질문과 낱말 겹침 0.7 이상인 질문은 뺀다.
  - 되돌아가는 변경(A→B→A), 철자만 바뀐 변경, 주어가 없는 질문, 같은 질문의 반복은 뺀다. 숫자 답은 따로 집계한다.
  - 달마다 개발용과 시험용을 나눈다. 방법을 고를 때는 개발용만 본다.
  - 채점은 낱말 단위. 엄격한 채점은 새 답이 있고 옛 답이 없을 때만 맞다.
  - 비교하는 행끼리 예시의 종류별 개수가 같고, FLOPs는 0.5% 안에서 같다(예시를 조금 더하거나 빼서 맞춘다).

흐름. 처음 기억 K0 = 앞으로 바뀔 사실 1,800개의 옛 근거 문장 + 바뀌지 않는 사실 10,000개(HoH의 다른 행의 옛 근거 문장).
2024년 7월부터 12월까지 여섯 달, 달마다 300개(개발용 150, 시험용 150)의 새 근거 문장이 들어온다.

단계:
  prep                          : 사실을 고르고 runs/exp17/facts.jsonl을 만든다
  genqa --shard i --nshard n    : 9B가 근거 문장마다 학습 질문 6개를 만든다 (답을 알려 줌)
  merge_qa                      : 조각을 합친다
  k0                            : 학습 전 0.8B가 K0를 외운다
  stream --method M --scale s   : 여섯 달 고치며 매달 잰다. M = none | ft | mix | uniform. s = 예산 배수
  read --store current|append|oracle : 학습 없이 근거 문장을 찾아 읽고 답한다
  retrain                       : 여섯 달 뒤 지금 유효한 사실 전체를 처음부터 외운다 (FLOPs 100%의 기준)
"""
import argparse, collections, difflib, json, math, os, random, re, sys, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import numpy as np

from exp1_wake_write import ROOT, jl, norm, prompt_for, wjl

SUF = os.environ.get("EXP17_SUFFIX", "")   # v3.13 재현: "b"이면 runs/exp17b, ckpt/exp17b (겹치지 않는 새 사실 표본)
RUN = os.path.join(ROOT, "runs", "exp17" + SUF)
CKPT = os.path.join(ROOT, "ckpt", "exp17" + SUF)
RUN0 = os.path.join(ROOT, "runs", "exp17")
SRC = os.path.join(ROOT, "data", "ext", "hoh", "hoh_qas_240601_241201.parquet")
MONTHS = ["2024-07", "2024-08", "2024-09", "2024-10", "2024-11", "2024-12"]
N_UPD, N_FILL, N_FILL_TEST = 300, 10000, 1000


def toks(s):
    return set(re.findall(r"[a-z0-9]+", norm(s or "")))


def whole(pred, ans):
    """정답의 낱말이 모두 예측에 들어 있으면 맞다 (글자 부분 일치의 '6'이 '76'에 맞는 문제를 피한다)."""
    t = toks(ans)
    return bool(t) and t <= toks(pred)


def jacc(a, b):
    A, B = toks(a), toks(b)
    return len(A & B) / max(1, len(A | B))


def is_num(s):
    return bool(re.search(r"\d", s or ""))


def specific(q):
    """주어가 드러난 질문인가: 문장 첫 낱말이 아닌 대문자 낱말, 따옴표, 숫자 가운데 하나가 있다."""
    ws = q.split()
    return any(w[:1].isupper() for w in ws[1:]) or '"' in q or "'" in q[1:] or is_num(q)


# ---------------------------------------------------------------- prep
def stage_prep(args):
    import pandas as pd
    h = pd.read_parquet(SRC)
    rows, seen_q = [], set()
    drop = collections.Counter()
    for r in h.itertuples():
        od = list(r.outdated_infos) if r.outdated_infos is not None else []
        q, a, ev = (r.question or "").strip(), (r.answer or "").strip(), (r.evidence or "").strip()
        t = str(r.last_modified_time)[:7]
        if not od or t not in MONTHS:
            drop["바뀐 달이 범위 밖이거나 옛 값 없음"] += 1
            continue
        o = od[-1]
        a_old, ev_old = (o.get("answer") or "").strip(), (o.get("evidence") or "").strip()
        nq = norm(q)
        if not (a and a_old and ev and ev_old) or len(a) > 60 or len(a_old) > 60:
            drop["빈 값 또는 긴 답"] += 1
        elif norm(a) == norm(a_old) or not whole(ev, a) or not whole(ev_old, a_old):
            drop["옛 값과 새 값이 같거나 근거 문장에 답이 없음"] += 1
        elif any(norm(a) == norm(x.get("answer") or "") for x in od):
            drop["되돌아가는 변경 (A→B→A)"] += 1
        elif not is_num(a) and not is_num(a_old) and difflib.SequenceMatcher(None, norm(a), norm(a_old)).ratio() >= 0.75:
            drop["철자만 바뀐 변경"] += 1
        elif not specific(q):
            drop["주어가 드러나지 않은 질문"] += 1
        elif nq in seen_q:
            drop["같은 질문의 반복"] += 1
        else:
            seen_q.add(nq)
            rows.append({"q": q, "a": a, "ev": ev, "a_old": a_old, "ev_old": ev_old, "t": t, "title": (r.document or {}).get("title", ""), "num": is_num(a)})
    print("prep 걸러진 것", dict(drop), "남은 것", len(rows), flush=True)
    rng = random.Random(0)
    rng.shuffle(rows)
    facts, used = [], set()
    if args.resample:   # v3.13: 처음 표본의 바뀐 사실과 바뀌지 않는 사실의 질문을 빼고 새 바뀐 사실을 뽑는다. 바뀌지 않는 사실은 처음 표본 그대로
        orig = jl(os.path.join(RUN0, "facts.jsonl"))
        taken = {norm(f["q"]) for f in orig}
        taken_ev = {f["ev"] for f in orig} | {f["ev_old"] for f in orig if f["kind"] == "update"}   # 같은 근거 문장을 다시 쓰지 않는다
        for m, mon in enumerate(MONTHS, start=1):
            pool = [x for x in rows if x["t"] == mon and norm(x["q"]) not in taken and x["ev"] not in taken_ev and x["ev_old"] not in taken_ev]
            for i, x in enumerate(pool[:N_UPD]):
                facts.append({"id": f"u{m}_{i}", "kind": "update", "month": m, "split": "dev" if i < N_UPD // 2 else "test", **x})
        facts += [f for f in orig if f["kind"] == "filler"]
        os.makedirs(RUN, exist_ok=True)
        wjl(os.path.join(RUN, "facts.jsonl"), facts)
        print("prep (resample)", collections.Counter((f["kind"], f["month"], f["split"]) for f in facts), flush=True)
        return
    for m, mon in enumerate(MONTHS, start=1):
        pool = [x for x in rows if x["t"] == mon]
        for i, x in enumerate(pool[:N_UPD]):
            used.add(id(x))
            facts.append({"id": f"u{m}_{i}", "kind": "update", "month": m, "split": "dev" if i < N_UPD // 2 else "test", **x})
    rest = [x for x in rows if id(x) not in used]
    for i, x in enumerate(rest[:N_FILL]):   # 바뀌지 않는 사실: 다른 행의 옛 근거 문장. 우리 흐름에서는 바뀌지 않는다
        facts.append({"id": f"f_{i}", "kind": "filler", "month": 0, "split": "test" if i < N_FILL_TEST else "train", "q": x["q"], "a": x["a_old"], "ev": x["ev_old"], "t": x["t"], "title": x["title"], "num": is_num(x["a_old"])})
    os.makedirs(RUN, exist_ok=True)
    wjl(os.path.join(RUN, "facts.jsonl"), facts)
    print("prep", collections.Counter((f["kind"], f["month"], f["split"]) for f in facts), flush=True)


# ---------------------------------------------------------------- 9B 학습 질문 (답을 알려 줌)
def qa_prompt_unaware(tok, fact, n=6):
    """v3.18: 정답을 알려 주지 않는다. 9B가 문장의 서로 다른 사실을 골라 질문과 답을 쓴다."""
    u = (f"Sentence: {fact}\n\n"
         f"Write {n} questions, each about a different fact stated in the sentence, with its short answer copied exactly from the sentence. "
         "Each question must name the subject explicitly, must be understandable without the sentence, and must not contain its answer.\n"
         'Output one JSON object and nothing else, like {"qa": [{"q": "...", "a": "..."}, ...]}.')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)

def texts_and_answers(facts):
    items = {}
    for f in facts:
        if f["kind"] == "update":
            items[f["ev_old"]] = (f["a_old"], f["q"])
            items[f["ev"]] = (f["a"], f["q"])
        else:
            items[f["ev"]] = (f["a"], f["q"])
    return items


def stage_genqa(args):
    from exp2_sleep import GEN, load
    from exp16_evolving import gen_batches, qa_prompt_known
    facts = jl(os.path.join(RUN, "facts.jsonl"))
    items = texts_and_answers(facts)
    texts = sorted(items)[args.shard::args.nshard]
    t0, qa = time.time(), {}
    if SUF and not args.unaware and os.path.exists(os.path.join(RUN0, "qa.jsonl")):   # 재현: 처음 표본에서 이미 만든 질문은 다시 쓴다 (바뀌지 않는 사실)
        old = {r["text"]: r for r in jl(os.path.join(RUN0, "qa.jsonl")) if r["qs"]}
        qa = {t: old[t] for t in texts if t in old}
        print("genqa 다시 쓰는 문장", len(qa), "/", len(texts), flush=True)
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    for attempt in range(3):
        todo = [t for t in texts if t not in qa]
        if not todo:
            break
        for s in range(0, len(todo), 960):   # 960개마다 진행을 찍는다
            part = todo[s:s + 960]
            if args.unaware:
                outs = gen_batches(tok, model, [qa_prompt_unaware(tok, t, args.nq) for t in part], 400 if args.nq <= 6 else 800, sample=attempt > 0)
            else:
                outs = gen_batches(tok, model, [qa_prompt_known(tok, t, items[t][0]) for t in part], 220, sample=attempt > 0)
            for t, o in zip(part, outs):
                a, tq = items[t]
                x, y = o.find("{"), o.rfind("}")
                if args.unaware:   # v3.18: 9B가 고른 (질문, 답) 쌍. 답은 문장에 있어야 하고, 질문에 답이 없어야 하며, 시험 질문과 겹침 0.7 미만
                    try:
                        pairs = [(d["q"].strip(), d["a"].strip()) for d in json.loads(o[x:y + 1])["qa"] if isinstance(d, dict)]
                    except Exception:
                        continue
                    pairs = [(q, aa) for q, aa in pairs if q and aa and len(aa) <= 60 and whole(t, aa) and not whole(q, aa) and jacc(q, tq) < 0.7]
                    pairs = list(dict((q, aa) for q, aa in pairs).items())
                    if len(pairs) >= 3:
                        qa[t] = {"text": t, "a": pairs[0][1], "qs": [q for q, _ in pairs[:args.nq]], "amap": dict(pairs[:args.nq])}
                    continue
                try:
                    qs = json.loads(o[x:y + 1])["qs"]
                except Exception:
                    continue
                qs = [q.strip() for q in qs if isinstance(q, str) and q.strip() and not whole(q, a) and jacc(q, tq) < 0.7]
                qs = list(dict.fromkeys(qs))
                if len(qs) >= 3:
                    qa[t] = {"text": t, "a": a, "qs": qs[:6]}
            print("genqa", args.shard, attempt, s + len(part), "/", len(todo), "얻음", len(qa), "/", len(texts), "초", round(time.time() - t0), flush=True)
    wjl(os.path.join(RUN, f"qa_shard{args.shard}.jsonl"), [qa.get(t, {"text": t, "a": items[t][0], "qs": []}) for t in texts])
    print("genqa done", args.shard, "질문이 없는 문장", sum(1 for t in texts if t not in qa), "/", len(texts), flush=True)


def diff_spans(old, new, maxn=2):
    """v3.19: 새 문장에서 옛 문장과 달라진 낱말 구간 (바뀌거나 들어간 것). HoH 정답을 쓰지 않고 바뀐 값을 겨눈다."""
    a, b = re.findall(r"\S+", old), re.findall(r"\S+", new)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if tag in ("replace", "insert"):
            sp = " ".join(b[j1:j2]).strip(" ,.;:()")
            if sp and len(sp) <= 60 and sp not in out:
                out.append(sp)
    return out[:maxn]


def stage_genqa_diff(args):
    """v3.19: 처음 기억 문장은 정답을 모르고 만든 질문(runs/exp17u/qa.jsonl)을 그대로 쓰고, 달마다 들어오는 새 근거 문장만
    옛 문장과의 차이 구간을 답으로 하는 질문으로 바꾼다. 차이 구간마다 질문 6개를 만들어 문장마다 6개까지 남긴다."""
    from exp2_sleep import GEN, load
    from exp16_evolving import gen_batches, qa_prompt_known
    facts = jl(os.path.join(RUN, "facts.jsonl"))
    base = {r["text"]: r for r in jl(os.path.join(ROOT, "runs", os.environ.get("EXP17_QA_BASE", "exp17u"), "qa.jsonl"))}
    items = [(f["ev"], sp, f["q"]) for f in facts if f["kind"] == "update" for sp in diff_spans(f["ev_old"], f["ev"])]
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    outs = gen_batches(tok, model, [qa_prompt_known(tok, ev, sp) for ev, sp, _ in items], 220)
    per = {}
    for (ev, sp, tq), o in zip(items, outs):
        x, y = o.find("{"), o.rfind("}")
        try:
            qs = json.loads(o[x:y + 1])["qs"]
        except Exception:
            continue
        qs = [q.strip() for q in qs if isinstance(q, str) and q.strip() and not whole(q, sp) and jacc(q, tq) < 0.7]
        per.setdefault(ev, []).append([(q, sp) for q in dict.fromkeys(qs)])
    n_diff = 0
    for ev, groups in per.items():
        pairs = []
        for k in range(6):   # 차이 구간끼리 번갈아 6개까지
            for g in groups:
                if k < len(g) and len(pairs) < 6:
                    pairs.append(g[k])
        if len(pairs) >= 3:
            base[ev] = {"text": ev, "a": pairs[0][1], "qs": [q for q, _ in pairs], "amap": dict(pairs)}
            n_diff += 1
    wjl(os.path.join(RUN, "qa.jsonl"), list(base.values()))
    print("genqa_diff 차이 구간", len(items), "차이 질문을 얻은 새 문장", n_diff, "/", sum(1 for f in facts if f["kind"] == "update"), flush=True)


def stage_merge_qa(args):
    rows = []
    for i in range(args.nshard):
        rows += jl(os.path.join(RUN, f"qa_shard{i}.jsonl"))
    wjl(os.path.join(RUN, "qa.jsonl"), rows)
    print("merge_qa", len(rows), "질문이 없는 문장", sum(1 for r in rows if not r["qs"]), flush=True)


# ---------------------------------------------------------------- 기억 모델
class Mem:
    def __init__(self, args, init=None):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from exp2_sleep import SLM
        self.args, self.torch = args, torch
        torch.manual_seed(args.seed)
        self.rng = random.Random(args.seed)
        mid = getattr(args, "reader", None) or getattr(args, "memory", None) or SLM   # v3.6: 읽기만 하는 다른 모델(예: Qwen/Qwen3.5-9B, bf16). v3.23: 학습하는 다른 기억(--memory, fp32)
        self.tok = AutoTokenizer.from_pretrained(mid)
        self.tok.padding_side = "left"
        self.end = self.tok.convert_tokens_to_ids("<|im_end|>")
        self.pad = self.tok.pad_token_id if self.tok.pad_token_id is not None else self.tok.eos_token_id
        reader = getattr(args, "reader", None)
        self.model = AutoModelForCausalLM.from_pretrained(mid, dtype=torch.bfloat16 if reader else torch.float32, device_map="cuda")
        self.nparam = sum(p.numel() for p in self.model.parameters()) if reader else None
        self.fscale = (sum(p.numel() for p in self.model.parameters()) / 852e6) if (mid != SLM and not reader) else 1.0   # v3.23: 다른 기억의 학습 FLOPs는 0.8B 식에 매개변수 비로 어림   # 다른 모델의 추론 FLOPs는 2 × 매개변수 수 × 토큰으로 센다
        if init:
            self.model.load_state_dict({k: v.float() for k, v in torch.load(init, map_location="cuda").items()})
        if os.environ.get("MEM_GC") == "1" and not reader:   # 실험 20 v6.1 (7B 기억): activation checkpointing으로 메모리를 줄인다
            self.model.gradient_checkpointing_enable()
            self.model.config.use_cache = False
        qp = os.path.join(RUN, "qa.jsonl")
        self.qa = {r["text"]: r for r in jl(qp)} if os.path.exists(qp) else {}
        self.cache = {}
        self.flops = self.examples = self.tokens = 0
        self.dates = None   # v3.3: {문장: "2024-07"}. None이면 날짜를 붙이지 않는다

    def render(self, t):
        if self.dates is None:
            return t
        return f"[{self.dates.get(t, K0_DATE)}] {t}"

    def has(self, ts):
        return [t for t in ts if t in self.qa and self.qa[t]["qs"]]

    def qa_ex(self, prompt, ans):
        if prompt.endswith("<think>\n"):   # 생각 단계를 켜 두는 대화 형식(2B, 9B)은 0.8B처럼 빈 생각 단계로 맞춘다
            prompt = prompt[:-len("<think>\n")] + "<think>\n\n</think>\n\n"
        p = self.tok(prompt, add_special_tokens=False)["input_ids"]
        t = self.tok(ans, add_special_tokens=False)["input_ids"] + [self.end]
        return p + t, [-100] * len(p) + t

    def closed1(self, t, q):
        if (t, q) not in self.cache:
            self.cache[(t, q)] = self.qa_ex(prompt_for(self.tok, q, []), self.ans(t, q))
        return self.cache[(t, q)]

    def ans(self, t, q):
        """v3.18: 정답을 모르고 만든 학습 질문은 질문마다 답이 다르다 (amap). 없으면 문장의 답 하나."""
        return self.qa[t].get("amap", {}).get(q, self.qa[t]["a"])

    def closed(self, ts):
        return [self.closed1(t, q) for t in ts for q in self.qa[t]["qs"]]

    def closed_ul(self, t, q, old):
        """옛 답이 새 답과 처음 갈라지는 토큰 자리와 그 옛 토큰을 붙인 질문·답 예시 (후보 D)."""
        key = ("ul", t, q)
        if key not in self.cache:
            x, y = self.closed1(t, q)
            p = self.tok(prompt_for(self.tok, q, []), add_special_tokens=False)["input_ids"]
            new_ids = self.tok(self.qa[t]["a"], add_special_tokens=False)["input_ids"]
            old_ids = self.tok(old, add_special_tokens=False)["input_ids"]
            i = next((k for k in range(min(len(new_ids), len(old_ids))) if new_ids[k] != old_ids[k]), None)
            if i is None and len(old_ids) > len(new_ids):
                i = len(new_ids) if len(new_ids) < len(old_ids) else None
            ul = (len(p) + i, old_ids[i]) if i is not None and i < len(old_ids) and len(p) + i < len(x) else None
            self.cache[key] = (x, y, ul)
        return self.cache[key]

    def text1(self, t):
        if t not in self.cache:
            ids = self.tok(t, add_special_tokens=False)["input_ids"]
            self.cache[t] = (ids, [-100] + ids[1:])
        return self.cache[t]

    def read1(self, pool, hard=None):
        """hard: 후보 G. 섞는 문장이 있으면 그 하나를 hard(이번 달에 들어온 다른 사실의 새 문장)에서 뽑는다.
        그래서 쪽지에 더 새 날짜의 문장이 있어도 질문과 다른 사실이면 따르지 않는 것을 배운다."""
        rng = self.rng
        t = rng.choice(pool)
        ls = [t] + rng.sample(pool, min(len(pool), rng.choice([0, 2, 4])))
        if hard and len(ls) > 1:
            h = rng.choice(hard)
            if h != t and h not in ls:
                ls[1] = h
        rng.shuffle(ls)
        q = rng.choice(self.qa[t]["qs"])
        return self.qa_ex(prompt_for(self.tok, q, [self.render(x) for x in ls]), self.ans(t, q))

    def read_conflict(self, t, old_ev, pool):
        """후보 E: 새 근거 문장과 옛 근거 문장이 함께 든 쪽지를 주고 새 값으로 답하게 하는 읽기 예시."""
        rng = self.rng
        ls = [t, old_ev] + rng.sample(pool, rng.choice([0, 2]))
        rng.shuffle(ls)
        q = rng.choice(self.qa[t]["qs"])
        return self.qa_ex(prompt_for(self.tok, q, [self.render(x) for x in ls]), self.ans(t, q))

    def full(self, ts):
        ts = self.has(ts)
        nq = sum(len(self.qa[t]["qs"]) for t in ts)
        return self.closed(ts) + [self.read1(ts) for _ in range(nq)] + [self.text1(t) for t in ts]

    def fit(self, build, epochs):
        from exp15_mquake import ex_flops
        torch, args, rng = self.torch, self.args, self.rng
        data0 = build()
        steps = max(1, math.ceil(len(data0) / args.bs) * epochs)
        if os.environ.get("MEM_OPTIM") == "adafactor":   # 실험 20 v6.1 (7B 기억): fp32 가중치와 AdamW 상태가 GPU 한 장에 들어가지 않아 Adafactor(1차 모멘트 없음, 고정 lr)를 쓴다
            from transformers.optimization import Adafactor
            opt = Adafactor(self.model.parameters(), lr=args.lr, scale_parameter=False, relative_step=False, warmup_init=False, beta1=None, weight_decay=0.0)
        elif os.environ.get("MEM_FUSED") == "1":   # 실험 31 (12월 4일): 같은 AdamW 식을 하나의 CUDA 커널로. 0.8B에서 옵티마이저 37 -> 15ms/step (bench_exp31.py)
            opt = torch.optim.AdamW(self.model.parameters(), lr=args.lr, weight_decay=0.0, fused=True)
        else:
            opt = torch.optim.AdamW(self.model.parameters(), lr=args.lr, weight_decay=0.0)
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / steps))))
        self.model.train()
        t0, ex, tk, fl = time.time(), 0, 0, 0
        for ep in range(epochs):
            data = data0 if ep == 0 else build()
            order = list(range(len(data)))
            rng.shuffle(order)
            bl = []
            for s in range(0, len(order), args.bs * 50):   # 길이가 비슷한 것끼리, 예시 16개와 padding 포함 토큰 max_tokens 가운데 먼저 닿는 데서 끊는다
                part = sorted(order[s:s + args.bs * 50], key=lambda i: len(data[i][0]))
                cur = []
                for i in part:
                    if cur and (len(cur) >= args.bs or (len(cur) + 1) * len(data[i][0]) > args.max_tokens):
                        bl.append(cur)
                        cur = []
                    cur.append(i)
                if cur:
                    bl.append(cur)
            rng.shuffle(bl)
            for b in bl:
                T = max(len(data[i][0]) for i in b)
                x = torch.full((len(b), T), self.pad, dtype=torch.long)
                y = torch.full((len(b), T), -100, dtype=torch.long)
                m = torch.zeros((len(b), T), dtype=torch.long)
                ul_rows = []
                for j, i in enumerate(b):
                    xi, yi = data[i][0], data[i][1]
                    x[j, :len(xi)] = torch.tensor(xi)
                    y[j, :len(yi)] = torch.tensor(yi)
                    m[j, :len(xi)] = 1
                    tk += len(xi)
                    fl += ex_flops(len(xi)) * self.fscale
                    if len(data[i]) == 3 and data[i][2]:
                        ul_rows.append((j,) + tuple(data[i][2]))
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    out = self.model(input_ids=x.cuda(non_blocking=True), attention_mask=m.cuda(non_blocking=True), labels=y.cuda(non_blocking=True))
                loss = out.loss
                if ul_rows:   # 후보 D: 옛 토큰의 확률 p를 낮추는 -log(1 - p)
                    rj = torch.tensor([r[0] for r in ul_rows], device="cuda")
                    rp = torch.tensor([r[1] - 1 for r in ul_rows], device="cuda")
                    rt = torch.tensor([r[2] for r in ul_rows], device="cuda")
                    lp = torch.log_softmax(out.logits[rj, rp].float(), dim=-1)
                    pr = lp.gather(1, rt[:, None]).squeeze(1).exp().clamp(max=1 - 1e-6)
                    loss = loss + self.args.ul_w * (-torch.log1p(-pr)).mean() * len(ul_rows) / len(b)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                opt.step()
                sched.step()
                opt.zero_grad(set_to_none=True)
            ex += len(data)
            print("epoch", ep + 1, "/", epochs, "예시", len(data), "초", round(time.time() - t0), flush=True)
        self.examples += ex
        self.tokens += tk
        self.flops += fl
        return ex, tk, fl

    def ask(self, qs, notes=None, bs=64):
        from exp15_mquake import ex_flops
        torch = self.torch
        self.model.eval()
        ps = [prompt_for(self.tok, q, notes[i] if notes else []) for i, q in enumerate(qs)]
        if True:   # 9B, 2B의 대화 형식은 생각 단계를 켜 둔다. 0.8B처럼 빈 생각 단계로 바로 답하게 한다 (0.8B에는 해당 없음)
            ps = [p[:-len("<think>\n")] + "<think>\n\n</think>\n\n" if p.endswith("<think>\n") else p for p in ps]
        out, fl = [None] * len(ps), 0
        self.last_p = [None] * len(ps)   # v3.5: 답 토큰의 평균 확률 (ClashEval의 확률 비교 규칙에 쓴다)
        stop = {self.end, self.tok.eos_token_id, self.pad}
        order = sorted(range(len(ps)), key=lambda i: len(ps[i]))
        for s in range(0, len(order), bs):
            ids = order[s:s + bs]
            enc = self.tok([ps[i] for i in ids], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            lp = None
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
                try:
                    r = self.model.generate(**enc, max_new_tokens=24, do_sample=False, pad_token_id=self.pad, eos_token_id=[self.end, self.tok.eos_token_id],
                                            output_scores=True, return_dict_in_generate=True)
                    y = r.sequences
                    lp = self.model.compute_transition_scores(y, r.scores, normalize_logits=True).float().cpu()
                except Exception as e:   # 확률을 못 구해도 답은 예전처럼 낸다
                    print("확률 계산 실패, 답만 낸다:", repr(e)[:200], flush=True)
                    y = self.model.generate(**enc, max_new_tokens=24, do_sample=False, pad_token_id=self.pad, eos_token_id=[self.end, self.tok.eos_token_id])
            for j, i in enumerate(ids):
                g = y[j, enc["input_ids"].shape[1]:]
                out[i] = self.tok.decode(g, skip_special_tokens=True).strip().split("\n")[0].strip()
                ntok = int(enc["attention_mask"][j].sum()) + len(g)
                fl += ex_flops(ntok) / 3 * self.fscale if self.nparam is None else 2 * self.nparam * ntok
                if lp is not None:
                    gl = g.tolist()
                    n = next((k for k, t in enumerate(gl) if t in stop), len(gl))
                    self.last_p[i] = round(float(lp[j, :max(n, 1)].exp().mean()), 5)
        self.model.train()
        return out, fl


def match_flops(mem, data, target, pool_fn):
    """종류별 개수를 맞춘 자료를, 예시를 조금 더하거나 빼서 FLOPs가 target의 ±0.5% 안에 들게 한다."""
    from exp15_mquake import ex_flops
    f = sum(ex_flops(len(d[0])) for d in data)
    while f > target * 1.005 and len(data) > 1:
        x = data.pop(mem.rng.randrange(len(data)))
        f -= ex_flops(len(x[0]))
    while f < target * 0.995:
        x = pool_fn()
        data.append(x)
        f += ex_flops(len(x[0]))
    return data


def load_facts(args):
    """--small: 바뀌지 않는 사실을 3,000개(유지 시험용 1,000 포함)로 줄인 처음 기억. 문 열기 조건을 빨리 보려고 쓴다."""
    facts = jl(os.path.join(RUN, "facts.jsonl"))
    if getattr(args, "small", False):
        facts = [f for f in facts if f["kind"] == "update" or int(f["id"].split("_")[1]) < 3000]
    if getattr(args, "tiny", False):   # 코드가 끝까지 도는지만 본다
        facts = [f for f in facts if (f["kind"] == "filler" and int(f["id"].split("_")[1]) < 200) or (f["kind"] == "update" and f["month"] <= 2 and int(f["id"].split("_")[1]) % 150 < 10)]
    return facts


def tag_(args):
    t = "tiny" if getattr(args, "tiny", False) else ("small" if getattr(args, "small", False) else "")
    if getattr(args, "memory", None) and os.environ.get("EXP17_MEMTAG_OFF") != "1":   # v3.23: 다른 기억 모델은 폴더를 나눈다 (예: small_m2B). 실험 35는 기억마다 따로 만든 폴더를 써서 끈다
        t = (t + "_" if t else "") + "m" + args.memory.split("-")[-1]
    return t


def ck_dir(args):
    return os.path.join(CKPT, tag_(args)) if tag_(args) else CKPT


def run_dir(args):
    d = os.path.join(RUN, tag_(args)) if tag_(args) else RUN
    os.makedirs(d, exist_ok=True)
    return d


K0_DATE = "2024-06"


def rtag(args):
    """읽는 모델이 기본(0.8B)이 아니면 파일 이름에 붙이는 꼬리. 예: Qwen/Qwen3.5-9B -> _r9B"""
    r = getattr(args, "reader", None)
    return f"_r{r.split('-')[-1]}" if r else ""


def filter_store(store, dm, thr=0.5, cand=20):
    """v3.17 (paper) 기준선: 기억 없이 날짜와 중복만으로 저장소를 거른다. 2024-06보다 새 날짜인 문장마다 BM25로 비슷한 문장 cand개를 찾고,
    그 가운데 더 오래된 날짜이고 낱말 겹침(Jaccard)이 thr 이상인 문장을 뺀다. 저장소 관리자가 수정 날짜로 옛 판을 지우는 일을 흉내 낸다."""
    from exp13_factcons import BM25
    newer = [x for x in store if dm.get(x, K0_DATE) > K0_DATE]
    if not newer:
        return list(store)
    bm = BM25(store)
    drop = set()
    for x, ix in zip(newer, bm.top(newer, cand).tolist()):
        for i in ix:
            y = store[i]
            if y != x and dm.get(y, K0_DATE) < dm.get(x, K0_DATE) and jacc(x, y) >= thr:
                drop.add(y)
    return [x for x in store if x not in drop]


def date_map(facts):
    return {f["ev"]: MONTHS[f["month"] - 1] for f in facts if f["kind"] == "update"}


# ---------------------------------------------------------------- 세상의 상태와 재기
def world_at(facts, m):
    """m달까지의 변경이 들어간 뒤 지금 유효한 근거 문장."""
    return [f["ev"] if (f["kind"] == "filler" or f["month"] <= m) else f["ev_old"] for f in facts]


def evaluate(mem, facts, m, split, notes_fn=None):
    upd = [f for f in facts if f["kind"] == "update" and f["split"] == split]
    fill = [f for f in facts if f["kind"] == "filler" and f["split"] == "test"]
    ev = upd + fill
    ans, fl = mem.ask([f["q"] for f in ev], notes_fn([f["q"] for f in ev]) if notes_fn else None)
    probs = getattr(mem, "last_p", [None] * len(ans))
    r = collections.defaultdict(list)
    for f, a in zip(ev, ans):
        if f["kind"] == "filler":
            r["filler"].append(whole(a, f["a"]))
            r["filler_num" if f["num"] else "filler_text"].append(whole(a, f["a"]))
            continue
        new, old = whole(a, f["a"]), whole(a, f["a_old"])
        if f["month"] <= m:
            r["sofar_new"].append(new)
            r["sofar_strict"].append(new and not old)
            r["sofar_outdated"].append(old and not new)
            r[f"cohort{f['month']}_new"].append(new)
            if f["month"] == m:
                r["arrival_new"].append(new)
                r["arrival_strict"].append(new and not old)
            r["sofar_new_num" if f["num"] else "sofar_new_text"].append(new)
        else:
            r["pending_old"].append(old)   # 아직 바뀌지 않은 사실: 옛 값을 지키는가
    out = {k: round(float(np.mean(v)), 4) for k, v in r.items()}
    out["n"] = {k: len(v) for k, v in r.items() if not k.startswith("cohort")}
    out["eval_flops"] = fl
    preds = [{"id": f["id"], "kind": f["kind"], "month": f["month"], "pred": a, "p": p_} for f, a, p_ in zip(ev, ans, probs)]
    return out, preds


def out_name(args):
    return args.name or (f"{args.method}" + (f"_rho{args.rho:g}" if args.method in ("mixr", "ftpast") else "") + f"_s{args.scale:g}_seed{args.seed}")


def stage_k0(args):
    facts = load_facts(args)
    mem = Mem(args)
    k0 = world_at(facts, 0)
    ex, tk, fl = mem.fit(lambda: mem.full(k0), args.epochs)
    os.makedirs(ck_dir(args), exist_ok=True)
    mem.torch.save({k: v.to(mem.torch.bfloat16) for k, v in mem.model.state_dict().items()}, os.path.join(ck_dir(args), "k0.pt"))
    mem = Mem(args, os.path.join(ck_dir(args), "k0.pt"))   # bf16으로 저장한 것을 다시 읽어 잰다
    res = {sp: evaluate(mem, facts, 0, sp)[0] for sp in ("dev", "test")}
    log = {"name": "k0", "facts": len(k0), "examples": ex, "tokens": tk, "flops": fl, "epochs": args.epochs, "eval": res}
    json.dump(log, open(os.path.join(run_dir(args), "train_k0.json"), "w"), indent=1)
    print("k0 done", json.dumps(log), flush=True)


def stage_stream(args):
    from exp15_mquake import ex_flops
    facts = load_facts(args)
    mem = Mem(args, os.path.join(ck_dir(args), "k0.pt"))
    if args.dated:
        mem.dates = date_map(facts)
    name = out_name(args)
    log, t0 = [], time.time()
    R, E, s = 1.0, 1, args.scale   # 예산: Mix-review가 변경 질문을 1 epoch, 복습 1배로 학습하는 양에 s를 곱한다
    for m in range(1, args.months + 1):
        cur = world_at(facts, m)
        packet = mem.has([f["ev"] for f in facts if f["kind"] == "update" and f["month"] == m])
        pset = set(packet)
        kept = mem.has([t for t in cur if t not in pset])
        allf = mem.has(cur)
        nq = sum(len(mem.qa[t]["qs"]) for t in packet)
        n_new, n_rep, n_r, n_t = round(s * nq), round(s * R * nq), round(s * nq), max(1, round(s * len(packet)))
        n_c = n_new + n_rep
        pc_all = lambda: mem.closed1(*(lambda t: (t, mem.rng.choice(mem.qa[t]["qs"])))(mem.rng.choice(packet)))
        if args.method == "none":
            build = None
        elif args.method == "mix":   # (paper) Mix-review: 이번 달 변경 + 다른 사실의 질문·답 복습
            def build():
                pc, kc = mem.closed(packet), mem.closed(kept)
                return (mem.rng.sample(pc, min(len(pc), n_new)) + mem.rng.sample(kc, n_rep) + [mem.read1(packet + kept) for _ in range(n_r)] +
                        [mem.text1(t) for t in mem.rng.sample(packet, min(len(packet), n_t))] + [mem.text1(t) for t in mem.rng.sample(kept, n_t)])
        elif args.method == "ft":    # (paper) 복습 없이: 이번 달 변경만으로 같은 개수를 채운다
            def build():
                pc = mem.closed(packet)
                return ([pc[i % len(pc)] for i in mem.rng.sample(range(max(n_c, len(pc))), n_c)] + [mem.read1(packet) for _ in range(n_r)] +
                        [mem.text1(packet[i % len(packet)]) for i in range(2 * n_t)])
        elif args.method == "uniform":   # (paper) 고르게 다시 학습(MeMo식)
            def build():
                ac = mem.closed(allf)
                return mem.rng.sample(ac, n_c) + [mem.read1(allf) for _ in range(n_r)] + [mem.text1(t) for t in mem.rng.sample(allf, 2 * n_t)]
        elif args.method == "nbr":   # (ours 후보 A) 간섭받을 사실을 먼저 복습: 복습 몫의 절반을 이번 달 문장과 BM25로 가장 비슷한 사실에 쓴다
            from exp13_factcons import BM25
            bmk = BM25(kept)
            nbr = sorted({kept[i] for ix in bmk.top(packet, args.nbr_k).tolist() for i in ix})
            def build():
                pc, kc, nc = mem.closed(packet), mem.closed(kept), mem.closed(nbr)
                h = n_rep // 2
                return (mem.rng.sample(pc, min(len(pc), n_new)) + [nc[i % len(nc)] for i in mem.rng.sample(range(max(h, len(nc))), h)] + mem.rng.sample(kc, n_rep - h) +
                        [mem.read1(packet + kept) for _ in range(n_r)] + [mem.text1(t) for t in mem.rng.sample(packet, min(len(packet), n_t))] +
                        [mem.text1(t) for t in mem.rng.sample(nbr, min(len(nbr), n_t // 2))] + [mem.text1(t) for t in mem.rng.sample(kept, n_t - min(len(nbr), n_t // 2))])
        elif args.method == "mixr":   # (paper) Mix-review의 복습 몫 ρ만 바꾼 것: 질문·답 예시 n_c 가운데 ρ를 복습에 (맞바꿈 선을 그린다)
            nr_, nn_ = round(args.rho * n_c), n_c - round(args.rho * n_c)
            def build():
                pc, kc = mem.closed(packet), mem.closed(kept)
                return ([pc[i % len(pc)] for i in mem.rng.sample(range(max(nn_, len(pc))), nn_)] + mem.rng.sample(kc, nr_) + [mem.read1(packet + kept) for _ in range(n_r)] +
                        [mem.text1(t) for t in mem.rng.sample(packet, min(len(packet), n_t))] + [mem.text1(t) for t in mem.rng.sample(kept, n_t)])
        elif args.method == "conf":   # (ours 후보 E) 읽기 예시의 절반을 "옛 문장과 새 문장이 함께 든 쪽지 -> 새 값"으로
            oldev = {f["ev"]: f["ev_old"] for f in facts if f["kind"] == "update"}
            def build():
                pc, kc = mem.closed(packet), mem.closed(kept)
                hr = n_r // 2
                return (mem.rng.sample(pc, min(len(pc), n_new)) + mem.rng.sample(kc, n_rep) +
                        [mem.read_conflict(t, oldev[t], kept) for t in (mem.rng.choice(packet) for _ in range(hr))] + [mem.read1(packet + kept) for _ in range(n_r - hr)] +
                        [mem.text1(t) for t in mem.rng.sample(packet, min(len(packet), n_t))] + [mem.text1(t) for t in mem.rng.sample(kept, n_t)])
        elif args.method == "ftpast":   # (ours 후보 H) 복습을 지난 달들에 바뀐 사실에만 쓴다. 규칙 아래에서 바뀌지 않은 사실은 쪽지가 되찾고,
            # 지난 달에 바뀐 사실은 쪽지에 옛 문장과 새 문장이 섞여 기억이 알아야 하기 때문이다. 질문·답 예시 n_c 가운데 ρ를 지난 변경에
            past = mem.has([f["ev"] for f in facts if f["kind"] == "update" and f["month"] < m])
            np_, nc_ = (round(args.rho * n_c), n_c - round(args.rho * n_c)) if past else (0, n_c)
            def build():
                pc = mem.closed(packet)
                pp = mem.closed(past) if past else []
                return ([pc[i % len(pc)] for i in mem.rng.sample(range(max(nc_, len(pc))), nc_)] +
                        ([pp[i % len(pp)] for i in mem.rng.sample(range(max(np_, len(pp))), np_)] if np_ else []) +
                        [mem.read1(packet) for _ in range(n_r)] + [mem.text1(packet[i % len(packet)]) for i in range(2 * n_t)])
        elif args.method == "qaonly":   # (ours 후보 I) 이번 달에 바뀐 사실의 질문·답 예시만. 읽기·문장 예시 없이, 남는 FLOPs도 질문·답으로 채운다
            def build():
                pc = mem.closed(packet)
                return [pc[i % len(pc)] for i in mem.rng.sample(range(max(n_c, len(pc))), n_c)]
        elif args.method == "confh":   # (ours 후보 G) 후보 E와 같되, 보통 읽기 예시의 섞는 문장 하나를 이번 달에 들어온 다른 사실의 새 문장으로
            oldev = {f["ev"]: f["ev_old"] for f in facts if f["kind"] == "update"}
            def build():
                pc, kc = mem.closed(packet), mem.closed(kept)
                hr = n_r // 2
                return (mem.rng.sample(pc, min(len(pc), n_new)) + mem.rng.sample(kc, n_rep) +
                        [mem.read_conflict(t, oldev[t], kept) for t in (mem.rng.choice(packet) for _ in range(hr))] + [mem.read1(packet + kept, hard=packet) for _ in range(n_r - hr)] +
                        [mem.text1(t) for t in mem.rng.sample(packet, min(len(packet), n_t))] + [mem.text1(t) for t in mem.rng.sample(kept, n_t)])
        elif args.method == "ul":   # (ours 후보 D) 옛 답 누르기: 자료는 Mix-review와 같고, 바뀐 사실의 질문·답에 옛 답이 갈라지는 토큰을 붙인다
            old_of = {f["ev"]: f["a_old"] for f in facts if f["kind"] == "update"}
            def build():
                pcu = [mem.closed_ul(t, q, old_of[t]) for t in packet for q in mem.qa[t]["qs"]]
                kc = mem.closed(kept)
                return (mem.rng.sample(pcu, min(len(pcu), n_new)) + mem.rng.sample(kc, n_rep) + [mem.read1(packet + kept) for _ in range(n_r)] +
                        [mem.text1(t) for t in mem.rng.sample(packet, min(len(packet), n_t))] + [mem.text1(t) for t in mem.rng.sample(kept, n_t)])
        elif args.method == "typ":   # (ours 후보 C) 잘 잊히는 종류(숫자 답)를 먼저 복습: 복습 몫의 절반을 숫자 답인 사실에 쓴다
            numk = [t for t in kept if is_num(mem.qa[t]["a"])]
            def build():
                pc, kc, nc = mem.closed(packet), mem.closed(kept), mem.closed(numk)
                h = n_rep // 2
                return (mem.rng.sample(pc, min(len(pc), n_new)) + mem.rng.sample(nc, h) + mem.rng.sample(kc, n_rep - h) +
                        [mem.read1(packet + kept) for _ in range(n_r)] + [mem.text1(t) for t in mem.rng.sample(packet, min(len(packet), n_t))] +
                        [mem.text1(t) for t in mem.rng.sample(numk, n_t // 2)] + [mem.text1(t) for t in mem.rng.sample(kept, n_t - n_t // 2)])
        elif args.method == "adapt":   # (ours 후보 B) 예산을 둘로 나눠, 앞 절반 뒤에 물어보고 아직 틀리는 사실에 뒤 절반을 쓴다
            build = "adapt"
        else:
            raise SystemExit(args.method)
        ex = tk = fl = 0
        if build:
            # FLOPs 맞추기: 이 달의 목표는 Mix-review 구성의 기대 FLOPs(같은 seed의 표본 셋의 평균)
            if not hasattr(stage_stream, "_tgt"):
                stage_stream._tgt = {}
            if m not in stage_stream._tgt:
                st = mem.rng.getstate()
                pc, kc = mem.closed(packet), mem.closed(kept)
                ts = []
                for _ in range(3):
                    d = (mem.rng.sample(pc, min(len(pc), n_new)) + mem.rng.sample(kc, n_rep) + [mem.read1(packet + kept) for _ in range(n_r)] +
                         [mem.text1(t) for t in mem.rng.sample(packet, min(len(packet), n_t))] + [mem.text1(t) for t in mem.rng.sample(kept, n_t)])
                    ts.append(sum(ex_flops(len(x)) for x, _ in d))
                mem.rng.setstate(st)
                stage_stream._tgt[m] = float(np.mean(ts))
            tgt = stage_stream._tgt[m]
            probe_fl = 0
            if build == "adapt":
                def mixb(ts, frac):   # Mix-review 구성을 frac만큼, 변경 쪽은 ts에서만
                    pc, kc = mem.closed(ts), mem.closed(kept)
                    a_, b_, c_, d_ = round(frac * n_new), round(frac * n_rep), round(frac * n_r), max(1, round(frac * n_t))
                    return ([pc[i % len(pc)] for i in mem.rng.sample(range(max(a_, len(pc))), a_)] + mem.rng.sample(kc, b_) + [mem.read1(ts + kept) for _ in range(c_)] +
                            [mem.text1(ts[i % len(ts)]) for i in range(d_)] + [mem.text1(t) for t in mem.rng.sample(kept, d_)])
                e1, t1, f1 = mem.fit(lambda: match_flops(mem, mixb(packet, 0.5), tgt / 2, pc_all), E)
                pq = [mem.qa[t]["qs"][0] for t in packet]
                ans, probe_fl = mem.ask(pq)
                wrong = [t for t, a in zip(packet, ans) if not whole(a, mem.qa[t]["a"])] or packet
                print("adapt: 앞 절반 뒤 학습 질문으로 물으니 틀린 변경", len(wrong), "/", len(packet), flush=True)
                pw = lambda: mem.closed1(*(lambda t: (t, mem.rng.choice(mem.qa[t]["qs"])))(mem.rng.choice(wrong)))
                e2, t2, f2 = mem.fit(lambda: match_flops(mem, mixb(wrong, 0.5), tgt / 2 - probe_fl, pw), E)
                ex, tk, fl = e1 + e2, t1 + t2, f1 + f2
            else:
                pool = {"mix": pc_all, "ft": pc_all, "nbr": pc_all, "typ": pc_all, "ul": pc_all, "mixr": pc_all, "conf": pc_all, "confh": pc_all, "ftpast": pc_all, "qaonly": pc_all, "uniform": lambda: mem.closed1(*(lambda t: (t, mem.rng.choice(mem.qa[t]["qs"])))(mem.rng.choice(allf)))}[args.method]
                ex, tk, fl = mem.fit(lambda: match_flops(mem, build(), tgt, pool), E)
        row = {"month": m, "examples": ex, "tokens": tk, "flops": fl, "probe_flops": probe_fl if build else 0}
        if args.read_eval != "none":   # v3.2: 같은 기억이 저장소에서 찾은 문장 5개를 읽고 답한다
            from exp13_factcons import BM25
            store = cur if args.read_eval == "current" else sorted(set(cur) | {f["ev_old"] for f in facts if f["kind"] == "update"})
            bm_ = BM25(store)
            notes_fn = lambda qs: [[mem.render(store[i]) for i in ix] for ix in bm_.top(qs, args.k).tolist()]
        for sp in ("dev", "test") if args.both_splits else (args.split,):
            res, preds = evaluate(mem, facts, m, sp)
            row[sp] = res
            wjl(os.path.join(run_dir(args), f"preds_{name}_{sp}_m{m}.jsonl"), preds)
            if args.read_eval != "none":
                res_r, preds_r = evaluate(mem, facts, m, sp, notes_fn)
                row[f"{sp}_read_{args.read_eval}"] = res_r
                wjl(os.path.join(run_dir(args), f"preds_{name}_{sp}_read_{args.read_eval}_m{m}.jsonl"), preds_r)
        log.append(row)
        print("month", json.dumps({k: (v if k in ("month", "examples", "flops") else "...") for k, v in row.items()}),
              json.dumps({sp: {k: row[sp][k] for k in ("arrival_new", "sofar_new", "sofar_outdated", "pending_old", "filler") if k in row[sp]} for sp in row if sp in ("dev", "test")}), flush=True)
    out = {"name": name, "method": args.method, "scale": args.scale, "seed": args.seed, "examples": mem.examples, "tokens": mem.tokens, "flops": mem.flops,
           "sec": round(time.time() - t0), "per_month": log}
    json.dump(out, open(os.path.join(run_dir(args), f"stream_{name}.json"), "w"), indent=1)
    print("stream done", name, flush=True)


def stage_read(args):
    """학습 없이 근거 문장을 읽고 답한다. current: 지금 유효한 문장에서 BM25 5개. append: 옛 문장도 남은 저장소에서 BM25 5개. oracle: 정답 근거 문장 하나."""
    from exp13_factcons import BM25
    facts = load_facts(args)
    mem = Mem(args)
    if args.dated:
        mem.dates = date_map(facts)
    log = []
    for m in range(0, args.months + 1):
        cur = world_at(facts, m)
        if args.store == "none":   # v3.7 대조: 쪽지 없이 혼자 답한다 (9B 혼자)
            notes = None
        elif args.store == "oracle":
            gold = {f["q"]: (f["ev"] if (f["kind"] == "filler" or f["month"] <= m) else f["ev_old"]) for f in facts}
            notes = lambda qs: [[gold[q]] for q in qs]
        else:
            store = cur if args.store == "current" else sorted(set(cur) | {f["ev_old"] for f in facts if f["kind"] == "update"})
            if args.store == "filtered":   # v3.17: 날짜와 중복으로 거른 저장소 (기억 없음)
                store = filter_store(store, date_map(facts))
            if args.retriever == "dense":   # v3.14: 밀집 검색기
                from exp17_dense import DenseRet
                bm = DenseRet(store)
            else:
                bm = BM25(store)
            if args.qx_pfx:   # v3.12 후보 K: 기억이 문서 없이 낸 답을 검색어에 덧붙인다 (그 달의 기억 예측)
                qx = {}
                for sp in args.read_splits.split(","):
                    pp = os.path.join(run_dir(args), f"preds_{args.qx_pfx}_{sp}_m{m}.jsonl")
                    if os.path.exists(pp):
                        for d in jl(pp):
                            qx[d["id"]] = d["pred"]
                idq = {f["q"]: f["id"] for f in facts}
                notes = lambda qs: [[mem.render(store[i]) for i in ix] for ix in bm.top([q + " " + qx.get(idq.get(q), "") for q in qs], args.k).tolist()]
            else:
                notes = lambda qs: [[mem.render(store[i]) for i in ix] for ix in bm.top(qs, args.k).tolist()]
        row = {"month": m}
        sps = args.read_splits.split(",")   # 탐색에서는 dev만 재서 시험용 값을 미리 보지 않는다 (12월 2일 04:25 독립 검토의 지적)
        for sp in sps:
            res, preds = evaluate(mem, facts, m, sp, notes)
            row[sp] = res
            wjl(os.path.join(run_dir(args), f"preds_read_{args.store}{'_dated' if args.dated else ''}{rtag(args)}{'_qx' if args.qx_pfx else ''}{'_dense' if args.retriever == 'dense' else ''}_{sp}_m{m}.jsonl"), preds)
        log.append(row)
        print("read", args.store, m, json.dumps({sp: {k: row[sp].get(k) for k in ("sofar_new", "sofar_outdated", "pending_old", "filler")} for sp in sps if sp == "dev"}), flush=True)
    json.dump({"name": f"read_{args.store}", "k": args.k, "per_month": log}, open(os.path.join(run_dir(args), f"stream_read_{args.store}{'_dated' if args.dated else ''}{rtag(args)}{'_qx' if args.qx_pfx else ''}{'_dense' if args.retriever == 'dense' else ''}.json"), "w"), indent=1)


def stage_retrain(args):
    facts = load_facts(args)
    mem = Mem(args)
    final = world_at(facts, args.months)
    ex, tk, fl = mem.fit(lambda: mem.full(final), args.epochs)
    res = {sp: evaluate(mem, facts, args.months, sp)[0] for sp in ("dev", "test")}
    out = {"name": "retrain", "facts": len(final), "examples": ex, "tokens": tk, "flops": fl, "eval": res}
    json.dump(out, open(os.path.join(run_dir(args), "train_retrain.json"), "w"), indent=1)
    print("retrain done", json.dumps(out), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prep", "genqa", "genqa_diff", "merge_qa", "k0", "stream", "read", "retrain"])
    ap.add_argument("--method", default="mix")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--months", type=int, default=6)
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--both_splits", action="store_true")
    ap.add_argument("--store", default="current", choices=["current", "append", "oracle", "none", "filtered"])
    ap.add_argument("--read_splits", default="dev,test")
    ap.add_argument("--qx_pfx", default=None)
    ap.add_argument("--resample", action="store_true")
    ap.add_argument("--unaware", action="store_true")
    ap.add_argument("--nq", type=int, default=6)
    ap.add_argument("--memory", default=None)   # v3.23: 기억 모델 (예: Qwen/Qwen3.5-2B). 없으면 0.8B   # v3.21: 정답 없는 질문을 문장마다 몇 개 만들지   # v3.18: genqa에서 정답을 알려 주지 않는다
    ap.add_argument("--retriever", default="bm25", choices=["bm25", "dense"])   # v3.14   # v3.13: prep에서 겹치지 않는 새 바뀐 사실 표본   # v3.12: 검색어에 덧붙일 기억 예측의 이름 (예: ft_s0.5_m6_readappend)   # read 단계에서 잴 묶음. 로그에는 dev 값만 찍는다
    ap.add_argument("--name", default="")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--max_tokens", type=int, default=6144)   # batch 하나의 padding 포함 토큰 상한 (근거 문장이 길어 logit이 커진다)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--nbr_k", type=int, default=5)
    ap.add_argument("--ul_w", type=float, default=1.0)
    ap.add_argument("--rho", type=float, default=0.5)
    ap.add_argument("--read_eval", default="none", choices=["none", "current", "append"])
    ap.add_argument("--dated", action="store_true")
    ap.add_argument("--reader", default=None)   # v3.6: read 단계에서 읽는 모델 (예: Qwen/Qwen3.5-9B)   # v3.3: 쪽지의 문장마다 날짜를 붙인다 (처음 기억 2024-06, 새 문장은 그 달)   # v3.2: 달마다 기억이 찾아 읽고도 답하게 한다   # mixr: 질문·답 예시 가운데 복습 몫   # ul: 옛 답 누르기 항의 가중치 (결과 전에 1로 정함)   # nbr: 바뀐 문장마다 BM25 이웃 몇 개를 복습 후보로 삼나
    ap.add_argument("--small", action="store_true")
    ap.add_argument("--tiny", action="store_true")   # 사실 몇백 개로 코드가 끝까지 도는지만 본다   # 바뀌지 않는 사실을 3,000개로 줄인 처음 기억 (문 열기 조건용)
    args = ap.parse_args()
    {"prep": stage_prep, "genqa": stage_genqa, "genqa_diff": stage_genqa_diff, "merge_qa": stage_merge_qa, "k0": stage_k0, "stream": stage_stream, "read": stage_read, "retrain": stage_retrain}[args.stage](args)
