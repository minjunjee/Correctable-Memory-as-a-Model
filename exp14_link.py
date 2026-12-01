#!/usr/bin/env python
"""실험 14의 다음 단계 시험: 시험 문항의 정보 없이, 문단 둘을 이어야 답이 나오는 질문을 만든다.

MeMo는 문서 여러 개를 엮은 질문 53만 쌍으로 기억 모델을 학습시켰고, 엮을 문서는 시험 문항마다의 근거 문단끼리 묶어서 골랐다.
실제로 쓸 때는 어떤 질문이 올지 모르므로 그 묶음을 알 수 없다. 여기서는 문서만 보고 엮을 쌍을 고른다.

  pairs: 두 문단이 같은 고유명사를 함께 담고 있고, 그 고유명사가 전체에서 --maxdf개 이하의 문단에만 나오면 잇는다.
  cover: 설계용 문항(홀수 번째)의 근거 문단 쌍이 이은 쌍에 얼마나 들어오는지 센다. 규칙을 만드는 데는 쓰지 않고 재기만 한다.
  gen  : 이은 쌍마다 9B가 두 문단을 보고, 두 문단의 사실을 하나씩 이어야 답이 나오는 질문과 답을 --n개 만든다.
  학습은 exp14_train.py --subset link (문서 하나짜리 13만 쌍에서 뽑은 복습용 쌍과 섞는다), 시험은 exp14_direct.py와 exp14_hops.py.
"""
import argparse, collections, itertools, json, os, random, re, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np

from exp1_wake_write import ROOT, jl, norm, wjl

RUN = os.path.join(ROOT, "runs", "exp14")
PAIRS = os.path.join(RUN, "link_pairs.jsonl")
QA = os.path.join(RUN, "link_qa.jsonl")

# 문장 첫머리에 대문자로 오는 흔한 말. 고유명사의 앞에 붙어 있으면 뗀다
STOPCAP = set("The A An In On At After Before During Since It He She They His Her Their This That These Those As By For From With Its "
              "However Although While When Where Which Who What Also But And Or If There Many Most Some Other Both Each Several First "
              "Second Third One Two Three Four Five Later Early Today According Because Despite Under Over Between Among Following "
              "Throughout Until Upon Within Without January February March April May June July August September October November December "
              "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split())
RE_ENT = re.compile(r"[A-Z][\w'’\-]*(?:(?:\s+(?:of|the|de|la|van|von|del|di|da|al|el|le|du|des))*\s+[A-Z][\w'’\-]*)*")


def ents(text):
    """대문자로 시작하는 낱말이 이어진 덩어리를 고유명사로 본다. 두 낱말 이상이거나 다섯 글자 이상인 것만 쓴다."""
    out = set()
    for m in RE_ENT.finditer(text):
        toks = m.group(0).split()
        while toks and toks[0] in STOPCAP:
            toks = toks[1:]
        e = " ".join(toks)
        if toks and (len(toks) >= 2 or len(e) >= 5):
            out.add(e)
    return out


def mine(docs, maxdf):
    E = [ents(t) for t in docs]
    df = collections.Counter(e for s in E for e in s)
    inv = collections.defaultdict(list)
    for i, s in enumerate(E):
        for e in s:
            if 2 <= df[e] <= maxdf:
                inv[e].append(i)
    pairs = collections.defaultdict(list)
    for e, ds in inv.items():
        for a, b in itertools.combinations(ds, 2):
            pairs[(a, b)].append(e)
    return pairs


def stage_pairs(args):
    docs = [d["text"] for d in jl(os.path.join(RUN, "docs.jsonl"))]
    pairs = mine(docs, args.maxdf)
    rows = [{"a": a, "b": b, "ents": sorted(es, key=lambda e: -len(e))[:3]} for (a, b), es in sorted(pairs.items())]
    wjl(PAIRS, rows)
    print("문단", len(docs), "이은 쌍", len(rows), "| 쌍에 든 문단", len({x for r in rows for x in (r["a"], r["b"])}))


def stage_cover(args):
    pairs = {(r["a"], r["b"]) for r in jl(PAIRS)}
    items = [it for i, it in enumerate(jl(os.path.join(RUN, "items.jsonl"))) if i % 2 == 1]
    for hop in ("2hop", "3hop", "4hop"):
        sub = [it for it in items if it["hop"] == hop]
        full = [all(tuple(sorted(p)) in pairs for p in zip(it["evidence"], it["evidence"][1:]) if p[0] != p[1]) for it in sub]
        anyp = [any(tuple(sorted(p)) in pairs for p in itertools.combinations(set(it["evidence"]), 2)) for it in sub]
        print(f"  {hop} (n={len(sub)}): 이웃한 근거 쌍이 전부 이어진 문항 {100 * np.mean(full):.1f}% | 근거 쌍이 하나라도 이어진 문항 {100 * np.mean(anyp):.1f}%")


def gen_prompt(tok, a, b, es, n):
    names = "; ".join(es)
    u = (f"Paragraph 1: {a}\n\nParagraph 2: {b}\n\n"
         f"Both paragraphs mention: {names}.\n\n"
         f"Write {n} questions that can only be answered by combining one fact from Paragraph 1 with one fact from Paragraph 2. "
         "In the question, do not name the thing that connects the two facts: describe it through a fact from one paragraph "
         "(for example \"the composer of X\" or \"the country where Y was born\") and then ask for a fact about it that is stated in the "
         "other paragraph. Use both directions. Each question must be understandable without the paragraphs and must not contain its answer.\n"
         "For each question give the answer as the short answer first, copied from the paragraph in full (a complete date, a full name), "
         "then one sentence that names the connecting thing and states both facts.\n"
         'Output one JSON list and nothing else, like [{"q": "...", "a": "<short answer>. <one sentence>"}].')
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)


def parse(text):
    a, b = text.find("["), text.rfind("]")
    if a < 0 or b <= a:
        return []
    try:
        d = json.loads(text[a:b + 1])
    except Exception:
        return []
    out = []
    for x in d if isinstance(d, list) else []:
        q, ans = (x.get("q"), x.get("a")) if isinstance(x, dict) else (None, None)
        if isinstance(q, str) and isinstance(ans, str) and len(q.split()) >= 5 and ans.strip():
            short = ans.split(".")[0]
            if norm(short) and norm(short) not in norm(q):
                out.append({"q": q.strip(), "a": ans.strip()})
    return out


def stage_gen(args):
    import torch
    from exp2_sleep import GEN, load
    docs = [d["text"] for d in jl(os.path.join(RUN, "docs.jsonl"))]
    pairs = jl(PAIRS)
    if args.limit:
        random.Random(0).shuffle(pairs)
        pairs = pairs[:args.limit]
    done = {(r["a"], r["b"]): r for r in jl(QA)} if os.path.exists(QA) else {}
    todo = [p for p in pairs if (p["a"], p["b"]) not in done]
    todo.sort(key=lambda p: len(docs[p["a"]]) + len(docs[p["b"]]))   # 길이가 비슷한 것끼리 묶는다
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    rows, t0 = list(done.values()), time.time()
    for s in range(0, len(todo), args.bs):
        part = todo[s:s + args.bs]
        enc = tok([gen_prompt(tok, docs[p["a"]], docs[p["b"]], p["ents"], args.n) for p in part], return_tensors="pt", padding=True,
                  add_special_tokens=False).to("cuda")
        with torch.no_grad():
            y = model.generate(**enc, max_new_tokens=args.max_new, do_sample=False, pad_token_id=tok.pad_token_id,
                               eos_token_id=[tok.convert_tokens_to_ids("<|im_end|>"), tok.eos_token_id])   # 답이 끝나면 멈춘다
        for j, p in enumerate(part):
            rows.append({**p, "qa": parse(tok.decode(y[j, enc["input_ids"].shape[1]:], skip_special_tokens=True))})
        if (s // args.bs) % 5 == 0:
            wjl(QA, rows)
            n_done = s + len(part)
            print(f"gen {n_done}/{len(todo)} 쌍, 질문 {sum(len(r['qa']) for r in rows)}개, 초 {round(time.time() - t0)}, "
                  f"남은 시간 {round((time.time() - t0) / n_done * (len(todo) - n_done) / 60)}분", flush=True)
    wjl(QA, rows)
    print("gen done 쌍", len(rows), "질문", sum(len(r["qa"]) for r in rows), "질문이 하나도 없는 쌍", sum(not r["qa"] for r in rows), "초", round(time.time() - t0))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["pairs", "cover", "gen"])
    ap.add_argument("--maxdf", type=int, default=5)
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--bs", type=int, default=48)
    ap.add_argument("--max_new", type=int, default=420)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    {"pairs": stage_pairs, "cover": stage_cover, "gen": stage_gen}[args.stage](args)
