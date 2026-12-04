"""실험 31을 띄우기 전 GPU 최적화 점검 (12월 4일, 사용자 지시: 돌리기 전에 최적화를 꼭 확인).
A. 0.8B 처음 기억 학습: 한 step을 forward+backward / gradient clip / 옵티마이저로 나눠 잰다. 지금 설정(AdamW foreach)과 fused AdamW를 견준다.
B. 9B 질문 생성: gen_batches의 batch 크기 48(지금)과 더 큰 batch의 시간과 출력 일치율.
쓰는 법: EXP17_SUFFIX=u CUDA_VISIBLE_DEVICES=<GPU 7> python bench_exp31.py train|gen
"""
import json, os, sys, time
from types import SimpleNamespace
import torch

part = sys.argv[1]
if part == "train":
    import exp17_hoh as H
    args = SimpleNamespace(seed=0, reader=None, memory=os.environ.get("BENCH_MEMORY"), full=True, small=False, tiny=False, bs=16, max_tokens=6144, lr=2e-5, epochs=6, ul_w=1.0)
    facts = H.load_facts(args)
    mem = H.Mem(args)
    ts = H.world_at(facts, 0)[:1500]
    t0 = time.time()
    data = mem.full(ts)
    print("data", len(data), "build sec", round(time.time() - t0, 1), flush=True)
    order = sorted(range(len(data)), key=lambda i: len(data[i][0]))[:]
    import random
    rng = random.Random(0)
    rng.shuffle(order)
    bl, cur = [], []
    for s in range(0, len(order), args.bs * 50):
        part_ = sorted(order[s:s + args.bs * 50], key=lambda i: len(data[i][0]))
        for i in part_:
            if cur and (len(cur) >= args.bs or (len(cur) + 1) * len(data[i][0]) > args.max_tokens):
                bl.append(cur); cur = []
            cur.append(i)
    rng.shuffle(bl)
    model = mem.model
    model.train()

    def run(opt, n=80, tag=""):
        tf = tc = to = tp = 0.0
        ntok = 0
        for k, b in enumerate(bl[:n + 10]):
            torch.cuda.synchronize(); a = time.time()
            T = max(len(data[i][0]) for i in b)
            x = torch.full((len(b), T), mem.pad, dtype=torch.long); y = torch.full((len(b), T), -100, dtype=torch.long); m = torch.zeros((len(b), T), dtype=torch.long)
            for j, i in enumerate(b):
                xi, yi = data[i][0], data[i][1]
                x[j, :len(xi)] = torch.tensor(xi); y[j, :len(yi)] = torch.tensor(yi); m[j, :len(xi)] = 1
            x, y, m = x.cuda(), y.cuda(), m.cuda()
            torch.cuda.synchronize(); a1 = time.time()
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = model(input_ids=x, attention_mask=m, labels=y).loss
            loss.backward()
            torch.cuda.synchronize(); a2 = time.time()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            torch.cuda.synchronize(); a3 = time.time()
            opt.step(); opt.zero_grad(set_to_none=True)
            torch.cuda.synchronize(); a4 = time.time()
            if k >= 10:   # 처음 10 step은 예열로 뺀다
                tp += a1 - a; tf += a2 - a1; tc += a3 - a2; to += a4 - a3; ntok += int(m.sum())
        tot = tp + tf + tc + to
        print(json.dumps({"opt": tag, "ms_per_step": round(1000 * tot / n, 1), "prep_ms": round(1000 * tp / n, 1), "fwd_bwd_ms": round(1000 * tf / n, 1),
                          "clip_ms": round(1000 * tc / n, 1), "opt_ms": round(1000 * to / n, 1), "tokens_per_step": round(ntok / n), "mem_GB": round(torch.cuda.max_memory_allocated() / 1e9, 1)}), flush=True)

    run(torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0), tag="AdamW (지금, foreach)")
    run(torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.0, fused=True), tag="AdamW fused")
else:
    from exp2_sleep import GEN, load
    from exp16_evolving import gen_batches
    from exp23_targeting import p_attr, p_q
    facts = [json.loads(l) for l in open("runs/exp17/facts.jsonl")]
    qs = [f["q"] for f in facts][:192]
    tok, model = load(GEN)
    model.eval(); tok.padding_side = "left"
    res = {}
    for bs in (48, 192):
        torch.cuda.synchronize(); a = time.time()
        o = gen_batches(tok, model, [p_attr(tok, q) for q in qs], 60, bs=bs)
        torch.cuda.synchronize(); res[("attr", bs)] = (round(time.time() - a, 1), o)
        print("attr bs", bs, "sec", res[("attr", bs)][0], flush=True)
    attrs = []
    for o in res[("attr", 48)][1][:192]:
        i, j = o.find("{"), o.rfind("}")
        try:
            attrs.append(str(json.loads(o[i:j + 1])["attribute"]))
        except Exception:
            attrs.append("attribute")
    ps = [p_q(tok, f["ev"], a) for f, a in zip(facts[:192], attrs)]
    for bs in (48, 192):
        torch.cuda.synchronize(); a = time.time()
        o = gen_batches(tok, model, ps, 400, bs=bs)
        torch.cuda.synchronize(); res[("q", bs)] = (round(time.time() - a, 1), o)
        print("q bs", bs, "sec", res[("q", bs)][0], "mem_GB", round(torch.cuda.max_memory_allocated() / 1e9, 1), flush=True)
    same_attr = sum(a == b for a, b in zip(res[("attr", 48)][1], res[("attr", 192)][1])) / len(qs)
    same_q = sum(a == b for a, b in zip(res[("q", 48)][1], res[("q", 192)][1])) / len(ps)
    print("출력 일치율 attr", round(same_attr, 3), "q", round(same_q, 3), flush=True)
