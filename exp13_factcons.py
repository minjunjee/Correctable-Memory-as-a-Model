#!/usr/bin/env python
"""실험 13: 공개 벤치마크에서 비교군과 견준다 (MemoryAgentBench의 Conflict_Resolution, FactConsolidation).

문맥은 번호가 붙은 사실 문장의 목록이고, 같은 사실의 값이 뒤 번호에서 바뀐다. 질문은 바뀐 뒤의 값을 묻는다.
단계: prep -> gate --size <6k|32k|64k|262k> -> answer --row <행> --task <sh|mh> --size <크기> -> report
설계와 판정 기준은 docs/exp13-factconsolidation.md에 있다.
"""
import argparse, collections, json, math, os, random, re, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np
import torch

from exp1_wake_write import ROOT, jl, norm, prompt_for, wjl
from exp2_sleep import GEN, SLM, load

RUN = os.path.join(ROOT, "runs", "exp13")
PARQ = os.path.join(ROOT, "data", "memoryagentbench", "data", "Conflict_Resolution-00000-of-00001.parquet")
SIZES = ["6k", "32k", "64k", "262k"]
tk = lambda s: re.findall(r"[a-z0-9]+", s.lower())

# 벤치마크 repo(utils/templates.py, factconsolidation)의 지시문 원문. 비교군(문맥 전체 읽기, 번호 붙은 문장을 찾아 읽기)에 준다.
BENCH_SYS = "You are a helpful assistant that can read the context and memorize it for future retrieval."
BENCH_MEM = "The following context is the facts I have learned: \n{context}"
BENCH_ACK = "I have learned the facts and I will answer the question you ask."
BENCH_Q = ("Pretend you are a knowledge management system. Each fact in the knowledge pool is provided with a serial number "
           "at the beginning, and the newer fact has larger serial number. \n You need to solve the conflicts of facts in "
           "the knowledge pool by finding the newest fact with larger serial number. You need to answer a question based on "
           "this rule. You should give a very concise answer without saying other words for the question **only** from the "
           "knowledge pool you have memorized rather than the real facts in real world. \n\nFor example:\n\n [Knowledge Pool] "
           "\n\n Question: Based on the provided Knowledge Pool, what is the name of the current president of Russia? "
           "\nAnswer: Donald Trump \n\n Now Answer the Question: Based on the provided Knowledge Pool, {question} \nAnswer:")


# ---------- prep ----------
# 채점과 진단에만 쓰는 정답 짝짓기: 문장을 (무엇의 어떤 속성, 값)으로 가른다. 우리 방법은 이것을 보지 않는다.
THE = [r"^(The headquarters of .+? is located in the city of) (.+)$",
       r"^(The type of music that .+? plays is) (.+)$",
       r"^(The univeristy where .+? was educated is) (.+)$",
       r"^(The name of the current head of the .+? government is) (.+)$",
       r"^(The name of the current head of state in .+? is) (.+)$",
       r"^(The company that produced .+? is) (.+)$",
       r"^(.+?'s child is) (.+)$",
       r"^(The .+? is) (.+)$"]
CON = [" is a citizen of ", " is associated with the sport of ", " is affiliated with the religion of ",
       " was created in the country of ", " was created by ", " speaks the language of ", " plays the position of ",
       " is married to ", " was developed by ", " was founded by ", " was born in the city of ", " died in the city of ",
       " was performed by ", " is employed by ", " works in the field of ", " worked in the city of ",
       " is located in the continent of ", " is famous for ", " was written in the language of ",
       " was founded in the city of "]


def split_fact(t):
    t = t[:-1] if t.endswith(".") else t
    best = None
    for c in CON:
        p = t.find(c)
        if p > 0 and (best is None or p < best[0] or (p == best[0] and len(c) > len(best[1]))):
            best = (p, c)
    if best and not t.startswith("The "):
        return t[:best[0] + len(best[1])].strip(), t[best[0] + len(best[1]):].strip()
    for rx in THE:
        m = re.match(rx, t)
        if m:
            return m.group(1), m.group(2)
    if best:
        return t[:best[0] + len(best[1])].strip(), t[best[0] + len(best[1]):].strip()
    return None


def stage_prep(args):
    import pandas as pd
    os.makedirs(RUN, exist_ok=True)
    df = pd.read_parquet(PARQ)
    src = {r["metadata"]["source"]: r for _, r in df.iterrows()}
    for size in SIZES:
        ctx = src[f"factconsolidation_sh_{size}"]["context"]
        assert ctx == src[f"factconsolidation_mh_{size}"]["context"]
        facts, un = [], 0
        for l in ctx.split("\n"):
            m = re.match(r"^(\d+)\.\s(.*)$", l)
            if not m:
                continue
            kv = split_fact(m.group(2).strip())
            un += kv is None
            facts.append({"i": int(m.group(1)), "text": m.group(2).strip(), "key": kv[0] if kv else None,
                          "val": kv[1] if kv else None})
        assert [f["i"] for f in facts] == list(range(len(facts)))
        last = {}
        for f in facts:
            if f["key"] is not None:
                last[f["key"]] = f["i"]
        for f in facts:   # 정답 기준으로 살아 있는 문장: 같은 속성의 마지막 문장이거나, 값이 마지막과 같은 문장
            f["gt_live"] = f["key"] is None or last[f["key"]] == f["i"] or facts[last[f["key"]]]["val"] == f["val"]
        wjl(os.path.join(RUN, f"facts_{size}.jsonl"), facts)
        for task in ["sh", "mh"]:
            r = src[f"factconsolidation_{task}_{size}"]
            wjl(os.path.join(RUN, f"q_{task}_{size}.jsonl"),
                [{"q": q, "answers": [str(x) for x in a]} for q, a in zip(r["questions"], r["answers"])])
        keys = collections.Counter(f["key"] for f in facts if f["key"])
        print(size, "문장", len(facts), "틀에 안 맞음", un, "속성", len(keys), "값이 바뀐 속성",
              sum(1 for k, c in keys.items() if c > 1), "정답 기준 살아 있는 문장", sum(f["gt_live"] for f in facts),
              "문맥 글자", len(ctx), flush=True)


# ---------- BM25 (GPU) ----------
STOP = set("a an the of in on at to for with by from as is are was were be been do does did has have had and or that this "
           "it its which what who whom whose where when how name".split())



class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.vocab = {}
        rows, cols = [], []
        for i, d in enumerate(docs):
            for w in tk(d):
                rows.append(i)
                cols.append(self.vocab.setdefault(w, len(self.vocab)))
        n, v = len(docs), len(self.vocab)
        tf = torch.zeros((n, v), device="cuda")
        tf.index_put_((torch.tensor(rows, device="cuda"), torch.tensor(cols, device="cuda")),
                      torch.ones(len(rows), device="cuda"), accumulate=True)
        dl = tf.sum(1, keepdim=True)
        df = (tf > 0).float().sum(0)
        idf = torch.log((n - df + 0.5) / (df + 0.5) + 1.0)
        self.w = (idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / dl.mean()))).t().contiguous()   # v x n
        self.n = n

    def scores(self, queries, stop=True):   # 질문에서는 흔한 기능어를 뺀다 (문장끼리 견줄 때는 빼지 않는다)
        q = torch.zeros((len(queries), len(self.vocab)), device="cuda")
        for j, s in enumerate(queries):
            for w in tk(s):
                if w in self.vocab and not (stop and w in STOP):
                    q[j, self.vocab[w]] += 1
        return q @ self.w   # len(queries) x n

    def top(self, queries, k, mask=None):
        out = []
        for s in range(0, len(queries), 1024):
            sc = self.scores(queries[s:s + 1024])
            if mask is not None:
                sc = sc.masked_fill(~mask, -1e9)
            out.append(sc.topk(min(k, self.n), dim=1).indices.cpu())
        return torch.cat(out).numpy()


# ---------- gate: 새 문장이 옛 문장을 대체하는지를 기억 모델이 판정한다 ----------
# 판정 예시. 벤치마크의 문장이 아니라 지어낸 문장이고, 벤치마크의 문장 틀과 다르게 썼다.
DEMOS = [("Freedonia's capital city is Marxville.", "Freedonia's capital city is Port Zeppo.", "yes"),
         ("Maria Okafor works at Northwind Traders.", "Maria Okafor grew up in Lagos.", "no"),
         ("Initech is led by Bill Lumbergh.", "Globex is led by Hank Scorpio.", "no"),
         ("Lena Park's instrument is the violin.", "Lena Park's instrument is the cello.", "yes"),
         ("Mount Rilo lies in Bulgaria.", "Mount Rilo lies in Bulgaria.", "no"),
         ("The Glass Orchard was written by Ines Vidal.", "The Glass Orchard was written by Tomas Reyes.", "yes"),
         ("Riverton FC competes in football.", "Kessler Arena hosts football.", "no"),
         ("Amara Singh holds Indian citizenship.", "Amara Singh holds Kenyan citizenship.", "yes")]
JUDGE = ("Does the new note replace the old note? It does only when both notes are about the same subject and the same "
         "property of that subject, and they give different values. Answer yes or no.")


def judge_prompt(tok, old, new, shots=8, think_off=False):
    msgs = []
    for o, n, a in DEMOS[:shots]:
        msgs += [{"role": "user", "content": f"Old note: {o}\nNew note: {n}\n\n{JUDGE}"}, {"role": "assistant", "content": a}]
    msgs.append({"role": "user", "content": f"Old note: {old}\nNew note: {new}\n\n{JUDGE}"})
    kw = {"enable_thinking": False} if think_off else {}
    return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **kw)


@torch.no_grad()
def yes_no(model, tok, prompts, bs=64):
    tok.padding_side = "left"
    ids = lambda ws: [tok(w, add_special_tokens=False)["input_ids"][0] for w in ws]
    yes, no = ids(["yes", "Yes"]), ids(["no", "No"])
    out = np.zeros(len(prompts), dtype=np.float32)
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    for s in range(0, len(order), bs):
        idx = order[s:s + bs]
        enc = tok([prompts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        lg = model(**enc).logits[:, -1].float()
        d = torch.logsumexp(lg[:, yes], 1) - torch.logsumexp(lg[:, no], 1)
        out[idx] = d.cpu().numpy()
    return out


def stage_gate(args):
    facts = jl(os.path.join(RUN, f"facts_{args.size}.jsonl"))
    texts = [f["text"] for f in facts]
    n = len(facts)
    t0 = time.time()
    bm = BM25(texts)
    cand = []   # (옛 문장, 새 문장) 후보: 새 문장마다 앞에 나온 문장 가운데 BM25로 가까운 3개
    for s in range(0, n, 1024):
        sc = bm.scores(texts[s:s + 1024], stop=False)
        ar = torch.arange(n, device="cuda")[None, :]
        sc = sc.masked_fill(ar >= torch.arange(s, min(s + 1024, n), device="cuda")[:, None], -1e9)
        top = sc.topk(min(3, n), dim=1)
        for j in range(top.indices.shape[0]):
            for v, e in zip(top.values[j].tolist(), top.indices[j].tolist()):
                if v > 0:
                    cand.append((e, s + j))
    big = args.judge == "9b"
    tok, model = load(GEN if big else SLM)
    model.eval()
    d = yes_no(model, tok, [judge_prompt(tok, texts[e], texts[i], args.shots, big) for e, i in cand], 32 if big else 64)
    sec = time.time() - t0
    dead = np.zeros(n, dtype=bool)
    for (e, i), v in zip(cand, d):
        if v > args.tau:
            dead[e] = True
    gt = lambda e, i: facts[e]["key"] is not None and facts[e]["key"] == facts[i]["key"] and facts[e]["val"] != facts[i]["val"]
    lab = np.array([gt(e, i) for e, i in cand])
    pred = d > args.tau
    gt_pairs = sum(1 for k, c in collections.Counter(f["key"] for f in facts if f["key"]).items() if c > 1)
    gl = np.array([f["gt_live"] for f in facts])
    rep = {"size": args.size, "judge": args.judge, "shots": args.shots, "n_facts": n, "n_cand": len(cand), "tau": args.tau, "sec": sec,
           "pair_precision": float((lab & pred).sum() / max(1, pred.sum())),
           "pair_recall_in_cand": float((lab & pred).sum() / max(1, lab.sum())),
           "gt_pairs_in_cand": int(lab.sum()), "keys_with_two_facts": gt_pairs,
           "live": int((~dead).sum()), "gt_live": int(gl.sum()),
           "wrongly_dead": int((dead & gl).sum()), "wrongly_live": int((~dead & ~gl).sum())}
    print(json.dumps(rep), flush=True)
    json.dump(rep, open(os.path.join(RUN, f"gate_{args.size}.json"), "w"), indent=1)
    np.save(os.path.join(RUN, f"live_{args.size}.npy"), ~dead)
    wjl(os.path.join(RUN, f"gate_pairs_{args.size}.jsonl"),
        [{"old": int(e), "new": int(i), "d": float(v), "gt": bool(l)} for (e, i), v, l in zip(cand, d, lab)])


# ---------- 답하기 ----------
def chat(tok, u, think_off=False):
    kw = {"enable_thinking": False} if think_off else {}
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, **kw)


def serial_prompt(tok, q, numbered, think_off):
    ctx = "Here is a list of facts:\n" + "\n".join(f"{i}. {t}" for i, t in numbered)
    msgs = [{"role": "system", "content": BENCH_SYS}, {"role": "user", "content": BENCH_MEM.format(context=ctx)},
            {"role": "assistant", "content": BENCH_ACK}, {"role": "user", "content": BENCH_Q.format(question=q)}]
    kw = {"enable_thinking": False} if think_off else {}
    return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **kw)


def notes_prompt(tok, q, lines, think_off):
    ctx = ("Notes:\n" + "\n".join(f"- {l}" for l in lines) + "\n\n") if lines else ""
    return chat(tok, ctx + f"Question: {q}\nAnswer with a short phrase only.", think_off)


@torch.no_grad()
def gen1(model, tok, prompt, max_new=24):
    enc = tok(prompt, return_tensors="pt", add_special_tokens=False).to("cuda")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    # <|im_end|>에서 멈춘다 (12월 1일 09:05 KST에 고침). 주지 않으면 답 뒤로 계속 쓰는데, 줄을 바꾸지 않고 같은 답을 되풀이하면
    # 첫 줄만 잘라도 "PraguePraguePr" 같은 답이 된다. 32K에서 나눠 외운 모델의 여러 단계 문항 100개 가운데 29~36개에 이런 답이 끼어 있었다.
    y = model.generate(**enc, max_new_tokens=max_new, do_sample=False, pad_token_id=pad,
                       eos_token_id=[tok.convert_tokens_to_ids("<|im_end|>"), tok.eos_token_id])
    return tok.decode(y[0, enc["input_ids"].shape[1]:], skip_special_tokens=True).strip().split("\n")[0].strip()


EXEC_SYS = (
    "You answer a question by asking a memory system. The memory holds the latest facts, and they can differ from what "
    "you know, so never use your own knowledge: every fact must come from the memory.\n"
    "Ask for one fact at a time, as a short question that names its subject explicitly. Each question asks for exactly "
    "one property of one named thing: never put two steps into one question (ask \"Who developed X?\" and then "
    "\"Who is the chief executive officer of <answer>?\", not \"Who is the chief executive officer of the developer of X?\"). "
    "Use the memory's last answer as the subject of the next question, and keep asking until every step of the "
    "question is covered.\n"
    "Reply with exactly one line: `ASK: <question>` to ask the memory, or `FINAL: <answer>` when the memory's answers "
    "are enough. The final answer is a short phrase.\n\n"
    "Example\nQuestion: In which country is the university where the director of Solaris studied?\n"
    "ASK: Who is the director of Solaris?\nMemory: Andrei Tarkovsky\n"
    "ASK: Which university did Andrei Tarkovsky study at?\nMemory: Gerasimov Institute of Cinematography\n"
    "ASK: In which country is Gerasimov Institute of Cinematography located?\nMemory: Russia\nFINAL: Russia")


def run_chain(ex_model, ex_tok, q, ask, max_hops=6):
    msgs = [{"role": "system", "content": EXEC_SYS}, {"role": "user", "content": f"Question: {q}"}]
    hops, final = [], None
    for _ in range(max_hops):
        p = ex_tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        out = gen1(ex_model, ex_tok, p, max_new=48)
        if out.upper().startswith("FINAL"):
            final = out.split(":", 1)[1].strip() if ":" in out else out
            break
        sub = out.split(":", 1)[1].strip() if out.upper().startswith("ASK") and ":" in out else out
        if any(sub == h["q"] for h in hops):   # 같은 질문을 되풀이하면 멈춘다
            break
        a = ask(sub)
        hops.append({"q": sub, "a": a})
        msgs += [{"role": "assistant", "content": f"ASK: {sub}"}, {"role": "user", "content": f"Memory: {a}"}]
    if final is None:
        final = hops[-1]["a"] if hops else ""
    return final, hops


@torch.no_grad()
def run_chain_think(ex_model, ex_tok, questions, ask, max_hops=6, bs=16, max_new=384):
    """run_chain과 같되 묻는 모델이 답하기 전에 생각한다(enable_thinking). 여러 문항을 한 batch로 돌린다."""
    ex_tok.padding_side = "left"
    pad = ex_tok.pad_token_id if ex_tok.pad_token_id is not None else ex_tok.eos_token_id
    st = [{"msgs": [{"role": "system", "content": EXEC_SYS}, {"role": "user", "content": f"Question: {q}"}],
           "hops": [], "final": None, "done": False} for q in questions]
    for _ in range(max_hops):
        act = [i for i, x in enumerate(st) if not x["done"]]
        if not act:
            break
        for s0 in range(0, len(act), bs):
            idx = act[s0:s0 + bs]
            ps = [ex_tok.apply_chat_template(st[i]["msgs"], tokenize=False, add_generation_prompt=True, enable_thinking=True)
                  for i in idx]
            enc = ex_tok(ps, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            y = ex_model.generate(**enc, max_new_tokens=max_new, do_sample=False, pad_token_id=pad)
            texts = [ex_tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True) for j in range(len(idx))]
            cut = [j for j, t in enumerate(texts) if "</think>" not in t]   # 생각이 정한 길이 안에 안 끝나면 거기서 끊고 답하게 한다
            if cut:
                enc2 = ex_tok([ps[j] + texts[j] + "\n</think>\n\n" for j in cut], return_tensors="pt", padding=True,
                              add_special_tokens=False).to("cuda")
                y2 = ex_model.generate(**enc2, max_new_tokens=48, do_sample=False, pad_token_id=pad)
                for n, j in enumerate(cut):
                    texts[j] = "</think>" + ex_tok.decode(y2[n, enc2["input_ids"].shape[1]:], skip_special_tokens=True)
            for j, i in enumerate(idx):
                x = st[i]
                text = texts[j].split("</think>")[-1]
                lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
                out = next((l for l in lines if l.upper().startswith(("ASK", "FINAL"))), lines[0] if lines else "")
                if not out:
                    x["done"] = True
                elif out.upper().startswith("FINAL"):
                    x["final"] = out.split(":", 1)[1].strip() if ":" in out else out
                    x["done"] = True
                else:
                    sub = out.split(":", 1)[1].strip() if out.upper().startswith("ASK") and ":" in out else out
                    if any(sub == h["q"] for h in x["hops"]):
                        x["done"] = True
                    else:
                        a = ask(sub)
                        x["hops"].append({"q": sub, "a": a})
                        x["msgs"] += [{"role": "assistant", "content": f"ASK: {sub}"}, {"role": "user", "content": f"Memory: {a}"}]
    return [(x["final"] if x["final"] is not None else (x["hops"][-1]["a"] if x["hops"] else ""), x["hops"]) for x in st]


def hit(pred, answers):
    return any(norm(a) and norm(a) in norm(pred) for a in answers)


ROWS = ["lc9", "lc08", "rag9", "rag08", "chain_rag", "store", "store_oracle", "store9", "chain_store9", "store_think",
        "chain_rag_think"]


def stage_answer(args):
    facts = jl(os.path.join(RUN, f"facts_{args.size}.jsonl"))
    qs = jl(os.path.join(RUN, f"q_{args.task}_{args.size}.jsonl"))
    texts = [f["text"] for f in facts]
    row = args.row
    out_path = os.path.join(RUN, f"preds_{row}_{args.task}_{args.size}.jsonl")
    need9 = row in ("lc9", "rag9", "store9", "chain_store9", "store_think", "chain_rag_think") or (
        args.task == "mh" and row in ("chain_rag", "store", "store_oracle"))
    need08 = row in ("lc08", "rag08", "chain_rag", "store", "store_oracle", "store_think", "chain_rag_think")
    tok9 = m9 = tok08 = m08 = None
    if need9:
        tok9, m9 = load(GEN)
        m9.eval()
    if need08:
        tok08, m08 = load(SLM)
        m08.eval()
    if (row.startswith("store") or row == "chain_store9") and row != "chain_rag_think":
        live = np.array([f["gt_live"] for f in facts]) if row == "store_oracle" else np.load(os.path.join(RUN, f"live_{args.size}.npy"))
    else:
        live = np.ones(len(facts), dtype=bool)
    bm = BM25(texts) if not row.startswith("lc") else None
    mask = torch.tensor(live, device="cuda")[None, :] if bm is not None else None

    def read_serial(model, tok, q, think_off):   # 대체 표시 없이: 번호를 붙여 주고 뒤 번호가 맞다고 알려 준다
        idx = sorted(bm.top([q], args.k_rag)[0].tolist())
        return gen1(model, tok, serial_prompt(tok, q, [(i, texts[i]) for i in idx], think_off))

    def read_live(model, tok, q, think_off, k):  # 대체된 문장을 뺀 저장소에서 꺼내 읽는다
        idx = bm.top([q], k, mask)[0].tolist()
        return gen1(model, tok, notes_prompt(tok, q, [texts[i] for i in idx], think_off))

    full = [(f["i"], f["text"]) for f in facts]
    rows, t0 = [], time.time()
    if row in ("store_think", "chain_rag_think"):   # 사후 변형: 묻는 모델이 생각한 뒤 묻는다. 여러 단계 질문에만 쓴다
        ask = (lambda s: read_live(m08, tok08, s, False, args.k)) if row == "store_think" else (lambda s: read_serial(m08, tok08, s, False))
        res = run_chain_think(m9, tok9, [it["q"] for it in qs], ask)
        rows = [{"q": it["q"], "answers": it["answers"], "pred": p, "hit": hit(p, it["answers"]), "hops": h} for it, (p, h) in zip(qs, res)]
        wjl(out_path, rows)
        print("done", row, args.task, args.size, float(np.mean([r["hit"] for r in rows])), "sec", round(time.time() - t0), flush=True)
        return
    for n, it in enumerate(qs):
        q, hops = it["q"], None
        if row == "lc9":
            pred = gen1(m9, tok9, serial_prompt(tok9, q, full, True))
        elif row == "lc08":
            pred = gen1(m08, tok08, serial_prompt(tok08, q, full, False))
        elif row == "rag9":
            pred = read_serial(m9, tok9, q, True)
        elif row == "rag08":
            pred = read_serial(m08, tok08, q, False)
        elif row == "store9":
            pred = read_live(m9, tok9, q, True, args.k_rag)
        elif row == "chain_store9":
            pred, hops = run_chain(m9, tok9, q, lambda s: read_live(m9, tok9, s, True, args.k))
        elif row == "chain_rag":
            if args.task == "sh":
                pred = read_serial(m08, tok08, q, False)
            else:
                pred, hops = run_chain(m9, tok9, q, lambda s: read_serial(m08, tok08, s, False))
        else:   # store, store_oracle: 우리 방법에서 잠을 뺀 것
            if args.task == "sh":
                pred = read_live(m08, tok08, q, False, args.k)
            else:
                pred, hops = run_chain(m9, tok9, q, lambda s: read_live(m08, tok08, s, False, args.k))
        rows.append({"q": q, "answers": it["answers"], "pred": pred, "hit": hit(pred, it["answers"]), "hops": hops})
        if n % 20 == 19 or n == len(qs) - 1:
            print(row, args.task, args.size, n + 1, "정답률", round(float(np.mean([r["hit"] for r in rows])), 3),
                  "초", round(time.time() - t0), flush=True)
            wjl(out_path, rows)
    print("done", row, args.task, args.size, float(np.mean([r["hit"] for r in rows])), "sec", round(time.time() - t0), flush=True)


# ---------- 잠 ----------
def fact_qa_prompt(tok, fact, n=6):
    u = (f"Sentence: {fact}\n\n"
         f"This sentence states one fact: a subject, a property of the subject, and a value. Write {n} differently worded "
         "questions that ask for the value. Each question must name the subject explicitly, must be understandable without "
         "the sentence, and must not contain the value.\n"
         'Output one JSON object and nothing else, like {"a": "<the value, copied from the sentence>", "qs": ["...", "..."]}.')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


def parse_fact_qa(text, fact):
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        return None
    try:
        d = json.loads(text[a:b + 1])
    except Exception:
        return None
    ans, qs = d.get("a"), d.get("qs")
    if not isinstance(ans, str) or not isinstance(qs, list) or not norm(ans) or norm(ans) not in norm(fact):
        return None
    qs = [q.strip() for q in qs if isinstance(q, str) and q.strip() and norm(ans) not in norm(q)]
    qs = list(dict.fromkeys(qs))
    return {"a": ans.strip(), "qs": qs[:6]} if len(qs) >= 3 else None


@torch.no_grad()
def stage_genqa(args):
    facts = jl(os.path.join(RUN, f"facts_{args.size}.jsonl"))
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    out, t0 = [None] * len(facts), time.time()
    for attempt in range(3):
        todo = [i for i in range(len(facts)) if out[i] is None]
        if not todo:
            break
        for s in range(0, len(todo), 32):
            idx = todo[s:s + 32]
            enc = tok([fact_qa_prompt(tok, facts[i]["text"]) for i in idx], return_tensors="pt", padding=True,
                      add_special_tokens=False).to("cuda")
            kw = {"do_sample": False} if attempt == 0 else {"do_sample": True, "temperature": 0.7, "top_p": 0.9}
            y = model.generate(**enc, max_new_tokens=260, pad_token_id=tok.pad_token_id, **kw)
            for j, i in enumerate(idx):
                out[i] = parse_fact_qa(tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True), facts[i]["text"])
        print("genqa", args.size, "시도", attempt, "남은 문장", sum(o is None for o in out), "초", round(time.time() - t0), flush=True)
    wjl(os.path.join(RUN, f"qa_{args.size}.jsonl"), [{"i": i, **(o or {"a": None, "qs": []})} for i, o in enumerate(out)])


def stage_sleep(args):
    """mode end: 대체된 문장을 뺀 저장소로 끝에 한 번 잔다. end_all: 대체 표시 없이 모든 문장으로 한 번 잔다(MeMo 방식).
    inc: 문장이 들어오는 순서대로 nsleep번에 나눠 자고, 이미 굳힌 사실의 값이 바뀌면 재생과 함께 고친다. inc_noreplay: 재생 없이."""
    from transformers import AutoModelForCausalLM, AutoTokenizer
    facts = jl(os.path.join(RUN, f"facts_{args.size}.jsonl"))
    qa = jl(os.path.join(RUN, f"qa_{args.size}.jsonl"))
    texts = [f["text"] for f in facts]
    n = len(facts)
    killer = np.full(n, n + 1)   # 문장 e를 대체한 첫 문장의 번호 (없으면 n+1)
    for r in jl(os.path.join(RUN, f"gate_pairs_{args.size}.jsonl")):
        if r["d"] > args.tau:
            killer[r["old"]] = min(killer[r["old"]], r["new"])
    live_at = lambda T: np.array([i < T and killer[i] >= T for i in range(n)])
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    tok = AutoTokenizer.from_pretrained(SLM)
    model = None if args.count_only else AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
    end = tok.convert_tokens_to_ids("<|im_end|>")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    counted = {"examples": 0, "tokens": 0, "flops": 0}

    def qa_ex(prompt, ans):
        p = tok(prompt, add_special_tokens=False)["input_ids"]
        t = tok(ans, add_special_tokens=False)["input_ids"] + [end]
        return p + t, [-100] * len(p) + t

    closed = lambda ids: [qa_ex(prompt_for(tok, q, []), qa[i]["a"]) for i in ids for q in qa[i]["qs"]]

    def text_ex(ids):
        out = []
        for i in ids:
            t = tok(texts[i], add_special_tokens=False)["input_ids"]
            out.append((t, [-100] + t[1:]))
        return out

    def read_ex(pool, m):   # 읽기 예시: 질문의 근거 문장과 다른 문장 0, 2, 4개를 쪽지로 준다
        pool = [i for i in pool if qa[i]["qs"]]
        out = []
        for _ in range(m):
            i = rng.choice(pool)
            ls = [texts[i]] + [texts[j] for j in rng.sample(pool, min(len(pool), rng.choice([0, 2, 4])))]
            rng.shuffle(ls)
            out.append(qa_ex(prompt_for(tok, rng.choice(qa[i]["qs"]), ls), qa[i]["a"]))
        return out

    def train(build, epochs, tag):
        if args.count_only:   # 12월 1일 22시: 학습하지 않고 학습 자료를 같은 방식으로 만들어 토큰과 FLOPs만 센다 (실험 15의 ex_flops)
            from exp15_mquake import ex_flops
            seen = 0
            for ep in range(epochs):
                data = build()
                seen += len(data)
                counted["examples"] += len(data)
                counted["tokens"] += sum(len(x) for x, _ in data)
                counted["flops"] += sum(ex_flops(len(x)) for x, _ in data)
            return seen, 0.0
        data0 = build()
        total = math.ceil(len(data0) / args.bs) * epochs
        opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0)
        sched = torch.optim.lr_scheduler.LambdaLR(
            opt, lambda s: min(1.0, (s + 1) / 30) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
        model.train()
        t0, seen = time.time(), 0
        for ep in range(epochs):
            data = data0 if ep == 0 else build()
            order = list(range(len(data)))
            rng.shuffle(order)
            tot = 0.0
            for s in range(0, len(order), args.bs):
                b = [data[i] for i in order[s:s + args.bs]]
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
                tot += out.loss.item() * len(b)
            seen += len(data)
            print(tag, "epoch", ep + 1, "loss", round(tot / len(data), 4), "예시", len(data), "초", round(time.time() - t0), flush=True)
        return seen, time.time() - t0

    log = {"size": args.size, "mode": args.mode, "seed": args.seed, "sleeps": []}
    has = lambda ids: [i for i in ids if qa[i]["qs"]]
    if args.mode in ("end", "end_all"):
        ids = has(np.where(live_at(n))[0].tolist() if args.mode == "end" else list(range(n)))
        build = lambda: closed(ids) + read_ex(ids, sum(len(qa[i]["qs"]) for i in ids)) + text_ex(ids)
        seen, sec = train(build, args.epochs, args.mode)
        log["sleeps"].append({"T": n, "n_facts": len(ids), "examples": seen, "sec": sec})
    else:
        bounds = [round(n * (k + 1) / args.nsleep) for k in range(args.nsleep)]
        prev = 0
        for k, T in enumerate(bounds):
            lv = live_at(T)
            new = has([i for i in range(prev, T) if lv[i]])            # 이번에 새로 들어왔고 아직 살아 있는 문장
            old = has([i for i in range(prev) if lv[i]])               # 전에 굳혔고 지금도 맞는 문장
            fixed = sum(1 for i in range(prev) if killer[i] < T and killer[i] >= prev)   # 전에 굳힌 것 가운데 이번에 값이 바뀐 수
            nq = sum(len(qa[i]["qs"]) for i in new)

            def build(new=new, old=old, nq=nq):
                d = closed(new) + text_ex(new)
                if args.mode == "inc" and old:
                    oc = closed(old)
                    d += rng.sample(oc, min(len(oc), 2 * nq)) + text_ex(rng.sample(old, min(len(old), len(new))))
                if args.mode == "inc" or not old:
                    d += read_ex(new + (old if args.mode == "inc" else []), nq)
                return d
            seen, sec = train(build, args.epochs if k == 0 else args.epochs_fix, f"{args.mode}{k + 1}")
            log["sleeps"].append({"T": T, "new": len(new), "old": len(old), "fixed": fixed, "examples": seen, "sec": sec})
            prev = T
    name = f"sleep-{args.mode}" + (f"-s{args.seed}" if args.seed else "") + (f"-{args.tag}" if args.tag else "")
    if args.count_only:
        out = {**counted, "examples_logged": sum(x["examples"] for x in log["sleeps"]), "size": args.size, "mode": args.mode, "seed": args.seed}
        json.dump(out, open(os.path.join(RUN, f"count_{name}_{args.size}.json"), "w"), indent=1)
        print("count done", name, json.dumps(out), flush=True)
        return
    model.eval()
    live = torch.tensor(live_at(n), device="cuda")[None, :]
    bm = BM25(texts)
    tok9, m9 = load(GEN)
    m9.eval()
    name = f"sleep-{args.mode}" + (f"-s{args.seed}" if args.seed else "") + (f"-{args.tag}" if args.tag else "")
    if args.save:   # 학습을 마친 모델을 남긴다 (bf16, 1.6GB). 답하는 방식만 바꿔 다시 잴 때 학습을 되풀이하지 않으려고
        os.makedirs(os.path.join(ROOT, "ckpt", "exp13"), exist_ok=True)
        torch.save({k: v.to(torch.bfloat16) for k, v in model.state_dict().items()}, os.path.join(ROOT, "ckpt", "exp13", f"{name}_{args.size}.pt"))

    def closed_answer(q):
        with torch.autocast("cuda", dtype=torch.bfloat16):
            return gen1(model, tok, prompt_for(tok, q, []))

    def store_answer(q):
        idx = bm.top([q], args.k, live)[0].tolist()
        with torch.autocast("cuda", dtype=torch.bfloat16):
            return gen1(model, tok, prompt_for(tok, q, [texts[i] for i in idx]))

    for how, fn in [("closed", closed_answer), ("store", store_answer)]:
        for task in ["sh", "mh"]:
            rows = []
            for it in jl(os.path.join(RUN, f"q_{task}_{args.size}.jsonl")):
                if task == "sh":
                    pred, hops = fn(it["q"]), None
                else:
                    pred, hops = run_chain(m9, tok9, it["q"], fn)
                rows.append({"q": it["q"], "answers": it["answers"], "pred": pred, "hit": hit(pred, it["answers"]), "hops": hops})
            wjl(os.path.join(RUN, f"preds_{name}-{how}_{task}_{args.size}.jsonl"), rows)
            log[f"{how}_{task}"] = float(np.mean([r["hit"] for r in rows]))
            print("done", name, how, task, args.size, log[f"{how}_{task}"], flush=True)
    json.dump(log, open(os.path.join(RUN, f"sleep_{name}_{args.size}.json"), "w"), indent=1)


def stage_eval_ckpt(args):
    """sleep --save로 남긴 모델을 불러, 답하는 방식만 바꿔 다시 잰다. 학습은 하지 않는다.
    store10 : 저장소에서 꺼내는 문장을 5개에서 10개로 늘린다
    route   : 외운 답(문장 없이)과 읽은 답(문장 5개)을 둘 다 만든다. 읽은 답이 나온 문장이 질문의 이름을 하나도 담지 않으면
              (찾기가 엉뚱한 문장을 가져온 것으로 보고) 외운 답을 쓴다. 그 밖에는 읽은 답을 쓴다
    결과는 preds_<ckpt 이름>-<방식>_<sh|mh>_<길이>.jsonl에 쓴다."""
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from exp13_reach import names, word_in
    facts = jl(os.path.join(RUN, f"facts_{args.size}.jsonl"))
    texts = [f["text"] for f in facts]
    name = os.path.basename(args.ckpt).rsplit(f"_{args.size}.pt", 1)[0]
    killer = np.full(len(facts), len(facts) + 1)
    for r in jl(os.path.join(RUN, f"gate_pairs_{args.size}.jsonl")):
        if r["d"] > args.tau:
            killer[r["old"]] = min(killer[r["old"]], r["new"])
    live = torch.tensor(np.array([killer[i] >= len(facts) for i in range(len(facts))]), device="cuda")[None, :]
    tok = AutoTokenizer.from_pretrained(SLM)
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.bfloat16, device_map="cuda").eval()
    model.load_state_dict(torch.load(args.ckpt, map_location="cuda"))
    bm = BM25(texts)
    tok9, m9 = load(GEN)
    m9.eval()
    stats = collections.Counter()

    def read(q, k):
        idx = bm.top([q], k, live)[0].tolist()
        return gen1(model, tok, prompt_for(tok, q, [texts[i] for i in idx])), idx

    def store10(q):
        return read(q, 10)[0]

    def route(q):
        r, idx = read(q, args.k)
        src = [texts[i] for i in idx if norm(r) and norm(r) in norm(texts[i])]
        qn = [norm(n) for n in names(q)]
        supported = any(any(word_in(n, norm(t)) for n in qn) for t in src) if qn else True
        if supported:
            stats["읽은 답"] += 1
            return r
        stats["외운 답으로 바꿈"] += 1
        return gen1(model, tok, prompt_for(tok, q, []))

    log = {"ckpt": args.ckpt}
    for how in args.hows.split(","):
        fn = {"store10": store10, "route": route}[how]
        for task in ["sh", "mh"]:
            rows = []
            for it in jl(os.path.join(RUN, f"q_{task}_{args.size}.jsonl")):
                if task == "sh":
                    pred, hops = fn(it["q"]), None
                else:
                    pred, hops = run_chain(m9, tok9, it["q"], fn)
                rows.append({"q": it["q"], "answers": it["answers"], "pred": pred, "hit": hit(pred, it["answers"]), "hops": hops})
            wjl(os.path.join(RUN, f"preds_{name}-{how}_{task}_{args.size}.jsonl"), rows)
            log[f"{how}_{task}"] = float(np.mean([r["hit"] for r in rows]))
            print("done", name, how, task, args.size, log[f"{how}_{task}"], dict(stats), flush=True)
    json.dump(log, open(os.path.join(RUN, f"evalckpt_{name}_{args.size}.json"), "w"), indent=1)


def stage_report(args):
    res = {}
    for f in sorted(os.listdir(RUN)):
        m = re.fullmatch(r"preds_(.+)_(sh|mh)_(6k|32k|64k|262k)\.jsonl", f)
        if not m:
            continue
        rows = jl(os.path.join(RUN, f))
        if len(rows) < 100:   # 아직 돌고 있는 행은 싣지 않는다
            continue
        h = np.array([r["hit"] for r in rows], dtype=float)
        rng = np.random.default_rng(0)
        bs = h[rng.integers(0, len(h), (10000, len(h)))].mean(1)
        res.setdefault(m.group(1), {})[f"{m.group(2)}_{m.group(3)}"] = {
            "acc": float(h.mean()), "n": len(h), "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5))}
    gates = {s: json.load(open(os.path.join(RUN, f"gate_{s}.json"))) for s in SIZES
             if os.path.exists(os.path.join(RUN, f"gate_{s}.json"))}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump({"rows": res, "gate": gates}, open(os.path.join(ROOT, "results", "exp13_factcons.json"), "w"), indent=1)
    cols = [f"{t}_{s}" for t in ["sh", "mh"] for s in SIZES]
    order = ["lc9", "lc08", "rag9", "rag08", "chain_rag", "store", "store_oracle", "store9", "chain_store9",
             "sleep-end-closed", "sleep-end-store", "sleep-inc-closed", "sleep-inc-store", "sleep-inc_noreplay-closed",
             "sleep-inc_noreplay-store", "sleep-end_all-closed", "sleep-end_all-store"]
    order += sorted(r for r in res if r not in order)
    lines = ["| 행 | 한 단계 6K | 32K | 64K | 262K | 여러 단계 6K | 32K | 64K | 262K |", "|---|" + "---|" * len(cols)]
    for r in order:
        if r in res:
            d = res[r]
            lines.append(f"| `{r}` | " + " | ".join(f"{100 * d[c]['acc']:.0f}" if c in d else "–" for c in cols) + " |")
    open(os.path.join(ROOT, "results", "exp13_table.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    for s, g in gates.items():
        print(s, json.dumps(g))
    sl = {}
    for f in sorted(os.listdir(RUN)):
        if f.startswith("sleep_") and f.endswith(".json"):
            sl[f[6:-5]] = json.load(open(os.path.join(RUN, f)))
    json.dump(sl, open(os.path.join(ROOT, "results", "exp13_sleeps.json"), "w"), indent=1)
    for k, v in sl.items():
        print(k, "예시", sum(x["examples"] for x in v["sleeps"]), "초", round(sum(x["sec"] for x in v["sleeps"])),
              [(x.get("new"), x.get("old"), x.get("fixed")) for x in v["sleeps"]])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prep", "gate", "genqa", "answer", "sleep", "eval_ckpt", "report"])
    ap.add_argument("--ckpt", default="")    # eval_ckpt: sleep --save로 남긴 모델
    ap.add_argument("--hows", default="store10,route")   # eval_ckpt: 답하는 방식
    ap.add_argument("--mode", default="end", choices=["end", "end_all", "inc", "inc_noreplay"])
    ap.add_argument("--nsleep", type=int, default=4)
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--epochs_fix", type=int, default=4)
    ap.add_argument("--count_only", action="store_true")   # sleep: 학습 없이 학습 자료의 토큰과 FLOPs만 센다
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--save", action="store_true")   # sleep: 학습을 마친 모델을 ckpt/exp13/에 남긴다
    ap.add_argument("--tag", default="")   # sleep 행의 이름 뒤에 붙인다. 같은 seed를 고친 코드로 다시 돌릴 때 앞 결과를 덮지 않으려고 쓴다
    ap.add_argument("--size", default="6k")
    ap.add_argument("--task", default="sh")
    ap.add_argument("--row", default="store")
    ap.add_argument("--k", type=int, default=5)        # 저장소에서 꺼내 기억 모델이 읽는 문장 수 (실험 1과 같다)
    ap.add_argument("--k_rag", type=int, default=10)   # 비교군이 꺼내 읽는 문장 수
    ap.add_argument("--tau", type=float, default=0.0)
    ap.add_argument("--judge", default="9b")           # 대체 여부를 판정하는 모델: 9b 또는 08b
    ap.add_argument("--shots", type=int, default=8)
    args = ap.parse_args()
    {"prep": stage_prep, "gate": stage_gate, "genqa": stage_genqa, "answer": stage_answer, "sleep": stage_sleep, "eval_ckpt": stage_eval_ckpt,
     "report": stage_report}[args.stage](args)
