#!/usr/bin/env python
"""실험 14의 학습: Qwen3.5-0.8B를 MeMo가 공개한 질문과 답으로 학습시킨다 ("0.8B의 MeMo").

data는 Hugging Face의 Glow-AI/MeMo에 있는 training_qas/musique/msq_subset1000_..._with_N_neg_docs.json이다.
방법은 MeMo의 학습 스크립트(sft_training/run_sft.sh)를 따른다: 질문을 user, 답을 assistant로 두고 답 token에만 loss,
3 epoch, 학습률 2e-5(warmup 5% 뒤 일정), weight decay 0.01, gradient clip 1.0, 실효 batch 256.
다른 점: 모델이 Qwen3.5-0.8B이고, weight를 fp32로 두고 계산만 bf16으로 한다(이 repo의 다른 학습과 같다).

사용: python exp14_train.py --subset <all|single> --name <이름> [--epochs 3] [--limit N]
  all    : 66만 쌍 전부. 80%는 시험 문항의 정답 묶음 안에서 만든 "문서 여럿에 걸친" 쌍이다
  single : 문서 하나에서 만든 13만 쌍만 (묶음을 쓰지 않는다)
  read   : single의 쌍마다 찾아온 문단 셋을 보고 답하는 예시를 만들어 학습한다. --init으로 single 모델에서 이어 간다.
           실패했다: 이미 외운 질문이라 문단을 보지 않고 답하게 됐다 (docs/exp14-memo-musique.md)
  reader : 학습 전 모델에서 시작해 읽기만 배운다. 85%는 출처 문단이 든 문단 셋을 보고 답하고, 15%는 출처 문단이 없어 "I don't know."라고 답한다
"""
import argparse, json, math, os, random, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import torch

from exp1_wake_write import ROOT
from exp2_sleep import SLM

DATA = os.path.join(ROOT, "data", "memo", "msq_subset1000_numsamplingepochs1_step1-5_with_N_neg_docs.json")
CKPT = os.path.join(ROOT, "ckpt", "exp14")


def load_pairs(subset):
    recs = json.load(open(DATA, encoding="utf-8"))["qa_pairs_cache"]
    out = []
    for r in recs:
        cross = r.get("type") == "crossdoc"
        if subset == "single" and cross:
            continue
        for qa in r.get("qa_pairs", []):
            q, a = qa.get("question"), qa.get("answer")
            if isinstance(q, str) and isinstance(a, str) and q.strip() and a.strip():
                out.append((q.strip(), a.strip()))
    return out


READ_HEAD = "Notes:\n"


def read_user(notes, q):
    """찾아온 문단을 보여 주고 묻는 글. serve_memory.py의 read 방식과 exp14_hops.py가 같은 함수를 쓴다."""
    return READ_HEAD + "\n".join(f"- {n}" for n in notes) + f"\n\nQuestion: {q}"


def load_read_examples(rng, k=3, p_gold=0.8, closed_frac=0.3, idk=False, limit=0):
    """문서 하나에서 만든 쌍마다 '찾아온 문단 k개를 보고 답하는 예시'를 만든다 (실험 3~6의 읽기 예시와 같은 것).
    문단은 시험 때와 같이 그 질문으로 BM25를 돌려 고른다. 80%는 출처 문단이 들어 있게 하고(없으면 끝자리에 넣는다),
    20%는 출처 문단을 빼서 문단이 도움이 안 될 때 외운 것으로 답하게 한다. 문단 없이 묻는 예시도 30% 섞는다."""
    from exp1_wake_write import jl
    from exp13_factcons import BM25
    docs = jl(os.path.join(ROOT, "runs", "exp14", "docs.jsonl"))
    text2did = {d["text"]: d["did"] for d in docs}
    chunk = {}
    for line in open(os.path.join(ROOT, "data", "memo", "musique_corpus_chunks_1000.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        chunk[r["docid"]] = text2did.get(r["text"])
    recs = json.load(open(DATA, encoding="utf-8"))["qa_pairs_cache"]
    items = []
    for r in recs:
        if r.get("type") == "crossdoc":
            continue
        did = chunk.get(r.get("doc_id"))
        if did is None:
            continue
        for qa in r.get("qa_pairs", []):
            q, a = qa.get("question"), qa.get("answer")
            if isinstance(q, str) and isinstance(a, str) and q.strip() and a.strip():
                items.append((q.strip(), a.strip(), did))
    texts = [d["text"] for d in docs]
    bm = BM25(texts)
    top = bm.top([q for q, _, _ in items], k + 1)
    out, n_gold = [], 0
    pick = set(rng.sample(range(len(items)), limit)) if limit and limit < len(items) else None
    for n, ((q, a, did), t) in enumerate(zip(items, top.tolist())):
        if pick is not None and n not in pick:
            continue
        if rng.random() < p_gold:
            ids = t[:k] if did in t[:k] else t[:k - 1] + [did]
            n_gold += 1
        else:
            ids = [i for i in t if i != did][:k]
            if idk:   # 읽기만 배우는 모델: 출처 문단이 없으면 모른다고 답하게 한다
                a = "I don't know."
        ids = list(ids)
        rng.shuffle(ids)
        out.append((read_user([texts[i] for i in ids], q), a))
    closed = [(q, a) for q, a, _ in rng.sample(items, int(closed_frac * len(items)))]
    print(json.dumps({"read_examples": len(out), "with_source": n_gold, "closed_examples": len(closed)}), flush=True)
    del bm
    torch.cuda.empty_cache()
    return out + closed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default="all", choices=["all", "single", "read", "reader", "link"])
    ap.add_argument("--replay", type=float, default=2.0)   # link에서, 새 질문 하나마다 섞을 문서 하나짜리 쌍의 수 (이미 외운 것의 복습)
    ap.add_argument("--init", default="")   # 이어서 학습할 checkpoint
    ap.add_argument("--p_gold", type=float, default=0.85)   # reader에서 출처 문단이 든 예시의 비율
    ap.add_argument("--name", required=True)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--accum", type=int, default=4)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--max_len", type=int, default=1024)
    ap.add_argument("--max_tokens", type=int, default=6000)   # 한 batch의 token 수 한도 (padding 포함)
    ap.add_argument("--limit", type=int, default=0)       # 속도를 재려고 일부만 돌릴 때
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--no_save", action="store_true")
    args = ap.parse_args()
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    tok = AutoTokenizer.from_pretrained(SLM)
    model = AutoModelForCausalLM.from_pretrained(SLM, dtype=torch.float32, device_map="cuda")
    end = tok.convert_tokens_to_ids("<|im_end|>")
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    if args.init:
        model.load_state_dict(torch.load(args.init, map_location="cuda"))
        model.float()
    if args.subset == "read":
        pairs = load_read_examples(rng)
    elif args.subset == "reader":   # 학습 전 모델에서 시작해 읽기만 배운다. 문단에 답이 없으면 모른다고 답한다
        pairs = load_read_examples(rng, p_gold=args.p_gold, closed_frac=0.0, idk=True, limit=args.limit)
        args.limit = 0
    elif args.subset == "link":   # 시험 문항 정보 없이 이은 문단 쌍에서 만든 질문(exp14_link.py)과, 문서 하나짜리 쌍의 복습
        from exp1_wake_write import jl
        link = [(x["q"], x["a"]) for r in jl(os.path.join(ROOT, "runs", "exp14", "link_qa.jsonl")) for x in r["qa"]]
        single = load_pairs("single")
        rng.shuffle(single)
        pairs = link + single[:int(args.replay * len(link))]
        print(json.dumps({"link_pairs": len(link), "replay_pairs": len(pairs) - len(link)}), flush=True)
    else:
        pairs = load_pairs(args.subset)
    if args.limit:
        rng.shuffle(pairs)
        pairs = pairs[:args.limit]
    t0 = time.time()
    prompts = [tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True) for q, _ in pairs]
    P = tok(prompts, add_special_tokens=False)["input_ids"]
    A = tok([a for _, a in pairs], add_special_tokens=False)["input_ids"]
    data = []
    for p, a in zip(P, A):
        x = p + a + [end]
        if len(x) <= args.max_len:
            data.append((x, [-100] * len(p) + a + [end]))
    n_tok = sum(len(x) for x, _ in data)
    print(json.dumps({"name": args.name, "subset": args.subset, "pairs": len(pairs), "kept": len(data), "mean_tokens": round(n_tok / len(data), 1),
                      "tokenize_sec": round(time.time() - t0)}), flush=True)
    steps_per_epoch = math.ceil(len(data) / (args.bs * args.accum))   # 어림. 실제 step 수는 묶음에 따라 조금 다르다
    total = steps_per_epoch * args.epochs
    warm = max(1, int(0.05 * total))
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01, fused=True)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / warm))
    os.makedirs(CKPT, exist_ok=True)
    model.train()
    t0, seen, step = time.time(), 0, 0
    for ep in range(1, args.epochs + 1):
        order = list(range(len(data)))
        rng.shuffle(order)
        # 길이가 비슷한 것끼리 묶는다: 큰 토막 안에서만 길이순으로 줄 세우고, batch의 순서는 다시 섞는다
        chunk = args.bs * 64
        batches = []
        for s in range(0, len(order), chunk):
            part = sorted(order[s:s + chunk], key=lambda i: len(data[i][0]))
            cur = []
            for i in part:   # 한 batch를 --bs개까지, 그리고 padding을 넣은 token 수가 --max_tokens를 넘지 않게 묶는다 (어휘가 24만 개라 logit이 크다)
                if cur and (len(cur) >= args.bs or (len(cur) + 1) * len(data[i][0]) > args.max_tokens):
                    batches.append(cur)
                    cur = []
                cur.append(i)
            if cur:
                batches.append(cur)
        rng.shuffle(batches)
        tot, n_b, pending = 0.0, 0, 0
        target = args.bs * args.accum   # 실효 batch 크기 (MeMo와 같은 256)
        opt.zero_grad(set_to_none=True)
        for bi, idx in enumerate(batches):
            T = max(len(data[i][0]) for i in idx)
            x = torch.full((len(idx), T), pad, dtype=torch.long)
            y = torch.full((len(idx), T), -100, dtype=torch.long)
            m = torch.zeros((len(idx), T), dtype=torch.long)
            for j, i in enumerate(idx):
                xi, yi = data[i]
                x[j, :len(xi)] = torch.tensor(xi)
                y[j, :len(yi)] = torch.tensor(yi)
                m[j, :len(xi)] = 1
            with torch.autocast("cuda", dtype=torch.bfloat16):
                out = model(input_ids=x.cuda(), attention_mask=m.cuda(), labels=y.cuda())
            (out.loss * len(idx) / target).backward()   # 예시 수로 가중해서, 묶음 크기가 달라도 256개의 평균이 되게 한다
            tot += out.loss.item()
            n_b += 1
            seen += len(idx)
            pending += len(idx)
            if pending >= target or bi == len(batches) - 1:
                pending = 0
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                sched.step()
                opt.zero_grad(set_to_none=True)
                step += 1
            if (bi + 1) % 200 == 0:
                el = time.time() - t0
                print(f"epoch {ep} batch {bi + 1}/{len(batches)} loss {tot / n_b:.4f} 초당 {seen / el:.0f}쌍 "
                      f"남은 시간 {(len(data) * args.epochs - seen) / (seen / el) / 60:.0f}분", flush=True)
        print(json.dumps({"epoch": ep, "loss": round(tot / n_b, 4), "sec": round(time.time() - t0), "pairs_per_sec": round(seen / (time.time() - t0))}), flush=True)
        if not args.no_save:
            torch.save({k: v.to(torch.bfloat16) if v.is_floating_point() else v for k, v in model.state_dict().items()},
                       os.path.join(CKPT, f"{args.name}_ep{ep}.pt"))
    print("train done", args.name, flush=True)


if __name__ == "__main__":
    main()
