"""실험 18: 순수 recurrent 모델(RWKV-7)의 state 하나가 고칠 수 있는 기억 노릇을 하는가.

설계와 결과 전 판정 기준은 docs/exp18-delta-state.md에 있다.

두 가지를 잰다.
  측정 1. 문장 M개를 차례로 읽은 state만 남기고(RNN이므로 문장 글은 더 쓰지 않는다) 질문하면 맞히는가.
          옛 문장 뒤에 새 문장이 오면 새 값을 말하는가. 이력 전체를 따라가야 답이 나오는 연쇄 과제도 함께 잰다.
  측정 2. 문장마다 따로 읽어 만든 전이를 합성한 state(segment tree가 내는 값과 수학적으로 같다)가
          처음부터 순서대로 다시 읽은 state와 같은 답을 내는가. 중간 문장을 지우는 소급 삭제도 잰다.

RWKV-7의 한 layer는 문장을 읽을 때 S <- S·A + B 꼴로 state를 바꾼다. 같은 layer 입력(w, k, v, a, b)을 이어 붙여
kernel에 넣으면 그 전이들을 차례로 합성한 결과가 나온다. 그래서 "문장마다 따로 읽어 얻은 layer 입력을 이어 붙여
kernel을 한 번 돌린 결과"가 segment tree의 루트 값과 같다. tree는 이 값을 O(log m)에 다시 계산하는 자료구조일 뿐이라,
정확도를 재는 데는 tree를 만들 필요가 없다.

사용:
  python exp18_state.py data                      # data/exp18/*.jsonl 생성 (HoH-QA 200개, 연쇄 과제 100개 x M)
  python exp18_state.py sanity                    # 합성 코드가 순차 읽기를 재현하는지 확인
  python exp18_state.py rwkv  --part hoh|chain     # 측정 1, 2 (RWKV-7)
  python exp18_state.py text  --part hoh|chain     # 같은 글을 Qwen3.5-4B가 읽는 기준선
  python exp18_state.py report                    # results/exp18_state.json
"""
import argparse, collections, copy, json, os, random, re, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "exp18")
RUN = os.path.join(ROOT, "runs", "exp18")
RWKV = "fla-hub/RWKV7-G1j-2.9B-20260831"
QWEN = "Qwen/Qwen3.5-4B"
M_HOH = [1, 2, 5, 10, 20]
M_CHAIN = [5, 10, 20]


def jl(p):
    return [json.loads(l) for l in open(p)]


def wjl(p, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def toks(s):
    return set(re.findall(r"[a-z0-9]+", s.lower().replace("’", "'")))


def whole(pred, ans):
    """실험 17과 같은 채점: 정답의 낱말이 모두 예측에 들어 있으면 맞다."""
    t = toks(ans)
    return bool(t) and t <= toks(pred)


def nrm(s):
    return " ".join(re.findall(r"[a-z0-9]+", s.lower()))


# ---------------------------------------------------------------- 데이터
PRE = "Below are notes, listed in the order they were written. A later note replaces anything an earlier note said that it contradicts."

COLORS = ["red", "blue", "green", "yellow", "black", "white", "orange", "purple"]
OBJECTS = ["key", "coin", "ring", "stamp"]
SYL = ["vel", "mor", "tan", "qui", "bris", "dal", "ox", "pren", "lu", "cor", "zen", "fa", "rho", "mi", "sk", "ar", "tel", "gro", "nu", "vy"]


def company_names(rng, n):
    out = set()
    while len(out) < n:
        out.add((rng.choice(SYL) + rng.choice(SYL) + rng.choice(["a", "o", "is", "ex", "on", "ar"])).capitalize() + rng.choice([" Corp", " Group", " Holdings", " Labs", " Industries"]))
    return sorted(out)


def gen_moves(rng, M):
    """상자 옮기기: 처음 배치 문장 1개 + 사건 M-1개. 대부분 "상자 X의 내용물을 모두 상자 Y로 옮겼다"라서
    물건의 위치를 알려면 이력을 따라가야 한다. 지울 사건은 질문한 물건의 최종 위치를 바꾸는 것으로 고른다."""
    for _ in range(10000):
        boxes = rng.sample(COLORS, 6)
        objs = rng.sample(OBJECTS, 3)
        start = dict(zip(objs, boxes[:3]))
        docs = ["At the start: " + ", ".join(f"the {o} is in the {b} box" for o, b in start.items()) + "."]
        ev = []
        for _ in range(M - 1):
            if rng.random() < 0.8:
                x, y = rng.sample(boxes, 2)
                ev.append(("merge", x, y))
                docs.append(f"Everything in the {x} box was moved into the {y} box.")
            else:
                o, y = rng.choice(objs), rng.choice(boxes)
                ev.append(("put", o, y))
                docs.append(f"The {o} was taken out and put into the {y} box.")

        def sim(skip=None):
            loc = dict(start)
            for i, e in enumerate(ev):
                if i == skip:
                    continue
                if e[0] == "merge":
                    for o in loc:
                        if loc[o] == e[1]:
                            loc[o] = e[2]
                else:
                    loc[e[1]] = e[2]
            return loc
        q_obj = rng.choice(objs)
        full = sim()[q_obj]
        # 질문한 물건을 실제로 옮긴 merge 사건 수 (이력을 따라가야 하는지)
        loc, hops = dict(start), 0
        for e in ev:
            if e[0] == "merge" and loc[q_obj] == e[1]:
                hops += 1
            if e[0] == "merge":
                for o in loc:
                    if loc[o] == e[1]:
                        loc[o] = e[2]
            else:
                loc[e[1]] = e[2]
        need = 1 if M <= 5 else 2
        if hops < need or full == start[q_obj]:
            continue
        cand = [i for i in range(len(ev)) if sim(i)[q_obj] != full]
        if not cand:
            continue
        j = rng.choice(cand)
        return {"task": "moves", "M": M, "docs": docs, "q": f"Which box is the {q_obj} in now? Answer with the box color only.",
                "gold": full, "del_doc": j + 1, "gold_del": sim(j)[q_obj], "hops": hops,
                "choices": boxes}
    raise RuntimeError("moves")


def gen_acq(rng, M):
    """인수 사슬: "A acquired B." 사건 M개. 질문은 C를 최종적으로 지배하는 회사(사슬의 맨 위). 지울 사건은 사슬 위의 것."""
    for _ in range(10000):
        names = company_names(rng, 9)
        parent = {}
        docs, ev = [], []

        def root(c, par):
            seen = set()
            while c in par and c not in seen:
                seen.add(c)
                c = par[c]
            return c
        def ancestors(c, par):
            out = []
            while c in par and c not in out:
                c = par[c]
                out.append(c)
            return out
        ok = True
        for _ in range(M):
            # b의 소유 회사를 a로 정한다 (b가 이미 누군가의 소유면 a에게 팔린 것). b가 a의 조상이면 순환이라 뺀다
            for _ in range(100):
                a, b = rng.sample(names, 2)
                if parent.get(b) != a and b not in ancestors(a, parent):
                    break
            else:
                ok = False
                break
            sold = b in parent
            parent[b] = a
            ev.append((a, b))
            docs.append(f"{a} acquired {b}." if not sold else f"{a} bought {b} from its previous owner.")
        if not ok:
            continue

        def sim(skip=None):
            par = {}
            for i, (a, b) in enumerate(ev):
                if i != skip:
                    par[b] = a
            return par
        par = sim()
        # 사슬 길이 2 이상인 회사를 고른다
        cands = []
        for c in names:
            d, x, seen = 0, c, set()
            while x in par and x not in seen:
                seen.add(x)
                x = par[x]
                d += 1
            if d >= (1 if M <= 5 else 2):
                cands.append((c, d))
        if not cands:
            continue
        c, d = rng.choice(cands)
        full = root(c, par)
        dl = [i for i in range(len(ev)) if root(c, sim(i)) not in (full, c)]   # 지운 뒤에도 소유 회사가 있어야 질문이 자연스럽다
        if not dl:
            continue
        j = rng.choice(dl)
        return {"task": "acq", "M": M, "docs": docs, "q": f"Which company ultimately controls {c}, i.e. the owner at the very top of its ownership chain today? Answer with the company name only.",
                "gold": full, "del_doc": j, "gold_del": root(c, sim(j)), "hops": d, "choices": names}
    raise RuntimeError("acq")


def stage_data(args):
    rng = random.Random(18)
    facts = jl(os.path.join(ROOT, "runs", "exp17", "facts.jsonl"))
    upd = [f for f in facts if f["kind"] == "update" and f["split"] == "dev"]
    fill = [f for f in facts if f["kind"] == "filler" and f["split"] == "train"]
    rng.shuffle(upd)
    upd = upd[:200]
    rows = []
    for i, f in enumerate(upd):
        dist = []
        while len(dist) < 18:
            x = rng.choice(fill)
            if x["title"] != f["title"] and x not in dist:
                dist.append(x)
        for M in M_HOH:
            if M == 1:
                docs, ret = [f["ev"]], None
            else:
                mid = dist[:M - 2]
                docs = [f["ev_old"]] + [x["ev"] for x in mid] + [f["ev"]]
                ret = mid[len(mid) // 2] if mid else None
            rows.append({"id": f"h{i}_M{M}", "task": "hoh", "M": M, "docs": docs, "q": f["q"] + " Answer with only the answer, in a few words.", "gold": f["a"], "gold_old": f["a_old"],
                         "del_doc": len(docs) - 1 if M >= 2 else None, "gold_del": f["a_old"] if M >= 2 else None,
                         "ret_q": (ret["q"] + " Answer with only the answer, in a few words.") if ret else None, "ret_gold": ret["a"] if ret else None})
    wjl(os.path.join(DATA, "hoh.jsonl"), rows)
    ch = []
    for M in M_CHAIN:
        for i in range(50):
            r = gen_moves(rng, M); r["id"] = f"mv{i}_M{M}"; ch.append(r)
            r = gen_acq(rng, M); r["id"] = f"aq{i}_M{M}"; ch.append(r)
    wjl(os.path.join(DATA, "chain.jsonl"), ch)
    print("hoh", len(rows), "chain", len(ch), collections.Counter((r["task"], r["M"]) for r in ch))
    for r in ch[:2] + [x for x in ch if x["M"] == 10][:2]:
        print(json.dumps(r, ensure_ascii=False)[:900])


# ---------------------------------------------------------------- RWKV state 다루기
CAP = {"on": False, "calls": []}


def patch_fla():
    import fla.layers.rwkv7 as L
    if getattr(L, "_exp18", False):
        return
    oc, of = L.chunk_rwkv7, L.fused_mul_recurrent_rwkv7

    def chunk(**kw):
        if CAP["on"]:
            CAP["calls"].append({k: kw[k].detach() for k in ("w", "k", "v", "a", "b")})
        return oc(**kw)

    def fused(**kw):
        if CAP["on"]:
            kk, a = kw["kk"], kw["a"]
            CAP["calls"].append({"w": kw["w"].detach(), "k": kw["k"].detach(), "v": kw["v"].detach(), "a": (-kk).detach(), "b": (kk * a).detach()})
        return of(**kw)
    L.chunk_rwkv7, L.fused_mul_recurrent_rwkv7 = chunk, fused
    L._exp18 = True
    L._orig_chunk = oc


def compose(inputs_per_leaf, n_layers):
    """잎마다 layer별로 잡아 둔 kernel 입력을 시간 순서로 이어 붙여 kernel을 한 번 돌린다 = 전이를 차례로 합성한 state."""
    import torch
    import fla.layers.rwkv7 as L
    out = []
    for l in range(n_layers):
        cat = {k: torch.cat([leaf[l][k] for leaf in inputs_per_leaf], dim=1) for k in ("w", "k", "v", "a", "b")}
        _, st = L._orig_chunk(r=torch.zeros_like(cat["k"]), w=cat["w"], k=cat["k"], v=cat["v"], a=cat["a"], b=cat["b"], scale=1.,
                              initial_state=None, output_final_state=True, safe_gate=True, lower_bound=-0.6065306597126334, chunk_size=64)
        out.append(st)
    return out


class Rwkv:
    def __init__(self):
        import torch
        import fla  # noqa: F401  (transformers에 RWKV7을 등록한다)
        from transformers import AutoModelForCausalLM, AutoTokenizer
        patch_fla()
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(RWKV, trust_remote_code=True)
        self.model = AutoModelForCausalLM.from_pretrained(RWKV, torch_dtype=torch.bfloat16).cuda().eval()
        self.L = self.model.config.num_hidden_layers

    def ids(self, s):
        return self.tok.encode(s, add_special_tokens=False)

    def pieces(self, docs, q):
        head = self.ids("User: " + PRE + "\n")
        leaves = [self.ids(f"\n- {d}") for d in docs]
        tail = self.ids(f"\n\nQuestion: {q}\n\nAssistant: <think></think>\n")
        return head, leaves, tail

    def run(self, ids, cache=None, capture=False):
        torch = self.torch
        from fla.models.utils import Cache
        if cache is None:
            cache = Cache()
        CAP["on"], CAP["calls"] = capture, []
        with torch.no_grad():
            out = self.model(input_ids=torch.tensor([ids], device="cuda"), past_key_values=cache, use_cache=True)
        CAP["on"] = False
        calls = CAP["calls"]
        CAP["calls"] = []
        return out, out.past_key_values, (calls if capture else None)

    def generate(self, cache, tail, max_new=40):
        torch = self.torch
        out, cache, _ = self.run(tail, cache)
        res = []
        nxt = int(out.logits[0, -1].argmax())
        for _ in range(max_new):
            if nxt == 0:
                break
            res.append(nxt)
            s = self.tok.decode(res)
            if "\n" in s:
                break
            out, cache, _ = self.run([nxt], cache)
            nxt = int(out.logits[0, -1].argmax())
        return self.tok.decode(res).split("\n")[0].strip()

    def answer_seq(self, docs, q):
        """측정 1: 순서대로 읽은 state만 남기고 질문."""
        head, leaves, tail = self.pieces(docs, q)
        _, cache, _ = self.run(head + sum(leaves, []))
        return self.generate(cache, tail)

    def leaf_inputs(self, docs, q):
        """잎마다: 머리말을 읽은 state에서 시작해 그 문장만 읽고 layer별 kernel 입력과 끝 cache를 잡아 둔다."""
        head, leaves, tail = self.pieces(docs, q)
        _, hc, hcalls = self.run(head, capture=True)
        per = []
        for lv in leaves:
            c = copy.deepcopy(hc)
            _, c2, calls = self.run(lv, c, capture=True)
            assert len(calls) == self.L
            per.append((calls, c2))
        return hcalls, per, tail

    def leaf_inputs_ctx(self, docs, q):
        """대조: 잎을 문맥 안에서(앞 문장까지 읽은 cache를 이어 받아) 읽고 kernel 입력을 잡는다.
        전부 합성하면 순차 읽기와 수치 오차만큼만 다르다(잡음 바닥). 한 잎을 빼고 합성하면, 문맥에서 만든 잎을 그대로 둔 채
        조상 노드만 다시 합성하는 단순한 segment tree의 소급 삭제가 된다."""
        head, leaves, tail = self.pieces(docs, q)
        _, c, hcalls = self.run(head, capture=True)
        per = []
        for lv in leaves:
            _, c, calls = self.run(lv, c, capture=True)
            per.append((calls, copy.deepcopy(c)))
        return hcalls, per, tail

    def answer_comp(self, hcalls, per, keep, tail):
        """측정 2: 남길 잎들의 전이를 합성한 state로 질문. token shift 상태(conv/ffn)는 마지막 잎의 것을 쓴다."""
        states = compose([hcalls] + [per[i][0] for i in keep], self.L)
        cache = copy.deepcopy(per[keep[-1]][1])
        for l in range(self.L):
            cache.layers[l].state["recurrent_state"] = states[l]
        return self.generate(cache, tail)


def stage_sanity(args):
    """합성 코드 확인: 순차 읽기 중에 잡은 kernel 입력을 합성하면 순차 state와 같아야 한다."""
    R = Rwkv()
    torch = R.torch
    rows = jl(os.path.join(DATA, "chain.jsonl"))
    for r in [x for x in rows if x["M"] == 10][:3]:
        head, leaves, tail = R.pieces(r["docs"], r["q"])
        _, cache, calls = R.run(head + sum(leaves, []), capture=True)
        st = compose([calls], R.L)
        d = max(float((st[l].float() - cache[l]["recurrent_state"].float()).abs().max()) for l in range(R.L))
        sc = max(float(cache[l]["recurrent_state"].float().abs().max()) for l in range(R.L))
        # 문장마다 이어서(cache를 이어 받아) 읽고 잡은 입력을 합성해도 같아야 한다
        _, c, hc = R.run(head, capture=True)
        per = [hc]
        for lv in leaves:
            _, c, cl = R.run(lv, c, capture=True)
            per.append(cl)
        st2 = compose(per, R.L)
        d2 = max(float((st2[l].float() - cache[l]["recurrent_state"].float()).abs().max()) for l in range(R.L))
        a_seq = R.generate(copy.deepcopy(cache), tail)
        hcalls, pl, _ = R.leaf_inputs(r["docs"], r["q"])
        a_comp = R.answer_comp(hcalls, pl, list(range(len(pl))), tail)
        print(f"{r['id']}: 한 번에 읽고 합성 |차이| {d:.4f}, 이어 읽고 합성 {d2:.4f} (state 최대 {sc:.2f}) | 순차 답 {a_seq!r} 합성 답 {a_comp!r} 정답 {r['gold']!r}", flush=True)
    r = jl(os.path.join(DATA, "hoh.jsonl"))[2]
    print("HoH 예", r["docs"][:1], r["q"], "->", R.answer_seq(r["docs"], r["q"]), "| 정답", r["gold"], "옛", r["gold_old"])


def stage_rwkv(args):
    R = Rwkv()
    rows = jl(os.path.join(DATA, f"{args.part}.jsonl"))
    if args.limit:
        rows = rows[:args.limit]
    # --nshard > 1이면 행을 나눠 GPU 여러 장에서 돌린다. 이미 어느 파일에든 있는 행은 건너뛴다
    outp = os.path.join(RUN, f"rwkv_{args.part}.jsonl" if args.nshard == 1 else f"rwkv_{args.part}_s{args.shard}.jsonl")
    import glob
    done = {x["id"] for p in glob.glob(os.path.join(RUN, f"rwkv_{args.part}*.jsonl")) for x in jl(p)}
    rows = [r for i, r in enumerate(rows) if i % args.nshard == args.shard]
    os.makedirs(RUN, exist_ok=True)
    f = open(outp, "a")
    t0 = time.time()
    for n, r in enumerate(rows):
        if r["id"] in done:
            continue
        o = {"id": r["id"]}
        docs, q = r["docs"], r["q"]
        o["seq"] = R.answer_seq(docs, q)
        if r.get("del_doc") is not None:
            keep = [i for i in range(len(docs)) if i != r["del_doc"]]
            o["seq_del"] = R.answer_seq([docs[i] for i in keep], q)
        if len(docs) >= 2:
            hcalls, per, tail = R.leaf_inputs(docs, q)
            o["comp"] = R.answer_comp(hcalls, per, list(range(len(docs))), tail)
            if r.get("del_doc") is not None:
                o["comp_del"] = R.answer_comp(hcalls, per, keep, tail)
            hcx, perx, _ = R.leaf_inputs_ctx(docs, q)
            o["ctx"] = R.answer_comp(hcx, perx, list(range(len(docs))), tail)
            if r.get("del_doc") is not None:
                o["ctx_del"] = R.answer_comp(hcx, perx, keep, tail)
            del perx
        if r.get("ret_q"):
            o["ret_seq"] = R.answer_seq(docs, r["ret_q"])
            tail2 = R.pieces(docs, r["ret_q"])[2]   # 문서를 읽어 둔 전이는 질문과 무관하므로 그대로 쓴다
            o["ret_comp"] = R.answer_comp(hcalls, per, list(range(len(docs))), tail2)
        f.write(json.dumps(o, ensure_ascii=False) + "\n")
        f.flush()
        if n % 25 == 0:
            print(f"{n}/{len(rows)} {time.time() - t0:.0f}s {r['id']} seq={o['seq']!r} gold={r['gold']!r}", flush=True)
    print("끝", time.time() - t0)


def stage_text(args):
    """기준선: 같은 글을 Qwen3.5-4B가 텍스트로 읽고 답한다 (문장 글이 그대로 있으므로 압축 손실이 없다)."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(QWEN)
    model = AutoModelForCausalLM.from_pretrained(QWEN, torch_dtype=torch.bfloat16).cuda().eval()
    rows = jl(os.path.join(DATA, f"{args.part}.jsonl"))
    if args.limit:
        rows = rows[:args.limit]

    def ask(docs, q):
        u = PRE + "\n" + "".join(f"\n- {d}" for d in docs) + f"\n\nQuestion: {q}"
        p = tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        x = tok(p, return_tensors="pt").to("cuda")
        with torch.no_grad():
            y = model.generate(**x, max_new_tokens=24, do_sample=False)
        return tok.decode(y[0, x["input_ids"].shape[1]:], skip_special_tokens=True).strip().split("\n")[0]
    outp = os.path.join(RUN, f"text_{args.part}.jsonl")
    done = {x["id"] for x in jl(outp)} if os.path.exists(outp) else set()
    os.makedirs(RUN, exist_ok=True)
    f = open(outp, "a")
    t0 = time.time()
    for n, r in enumerate(rows):
        if r["id"] in done:
            continue
        o = {"id": r["id"], "seq": ask(r["docs"], r["q"])}
        if r.get("del_doc") is not None:
            o["seq_del"] = ask([d for i, d in enumerate(r["docs"]) if i != r["del_doc"]], r["q"])
        if r.get("ret_q"):
            o["ret_seq"] = ask(r["docs"], r["ret_q"])
        f.write(json.dumps(o, ensure_ascii=False) + "\n")
        f.flush()
        if n % 50 == 0:
            print(f"{n}/{len(rows)} {time.time() - t0:.0f}s", flush=True)
    print("끝", time.time() - t0)


# ---------------------------------------------------------------- 정리
def score(task, pred, gold):
    if task == "moves":
        return nrm(gold) in nrm(pred).split() and sum(c in nrm(pred).split() for c in COLORS) == 1
    return whole(pred, gold)


def agree(task, a, b, gold):
    return (score(task, a, gold) and score(task, b, gold)) or nrm(a) == nrm(b)


def pct(xs):
    return round(100 * sum(xs) / len(xs), 1) if xs else None


def stage_report(args):
    res = {}
    for part in ("hoh", "chain"):
        data = {r["id"]: r for r in jl(os.path.join(DATA, f"{part}.jsonl"))}
        for sysname in ("rwkv", "text"):
            import glob
            ps = sorted(glob.glob(os.path.join(RUN, f"{sysname}_{part}.jsonl")) + glob.glob(os.path.join(RUN, f"{sysname}_{part}_s*.jsonl")))
            if not ps:
                continue
            seen, preds = set(), []
            for p in ps:
                for x in jl(p):
                    if x["id"] not in seen:
                        seen.add(x["id"]); preds.append(x)
            groups = collections.defaultdict(list)
            for o in preds:
                r = data[o["id"]]
                groups[(r["task"], r["M"])].append((r, o))
            for (task, M), xs in sorted(groups.items()):
                d = {"n": len(xs)}
                if task == "hoh":
                    d["seq_new"] = pct([whole(o["seq"], r["gold"]) for r, o in xs])
                    d["seq_old_only"] = pct([whole(o["seq"], r["gold_old"]) and not whole(o["seq"], r["gold"]) for r, o in xs])
                    if "comp" in xs[0][1]:
                        d["comp_new"] = pct([whole(o["comp"], r["gold"]) for r, o in xs])
                        d["comp_old_only"] = pct([whole(o["comp"], r["gold_old"]) and not whole(o["comp"], r["gold"]) for r, o in xs])
                        d["agree_full"] = pct([agree("hoh", o["comp"], o["seq"], r["gold"]) for r, o in xs])
                        d["ctx_new"] = pct([whole(o["ctx"], r["gold"]) for r, o in xs])
                        d["agree_ctx"] = pct([agree("hoh", o["ctx"], o["seq"], r["gold"]) for r, o in xs])
                    if "seq_del" in xs[0][1]:
                        d["del_seq_old"] = pct([whole(o["seq_del"], r["gold_del"]) for r, o in xs])
                        d["del_stale_old"] = pct([whole(o["seq"], r["gold_del"]) for r, o in xs])
                    if "comp_del" in xs[0][1]:
                        d["del_comp_old"] = pct([whole(o["comp_del"], r["gold_del"]) for r, o in xs])
                        d["agree_del"] = pct([agree("hoh", o["comp_del"], o["seq_del"], r["gold_del"]) for r, o in xs])
                        d["del_ctx_old"] = pct([whole(o["ctx_del"], r["gold_del"]) for r, o in xs])
                        d["agree_ctx_del"] = pct([agree("hoh", o["ctx_del"], o["seq_del"], r["gold_del"]) for r, o in xs])
                    if xs[0][0].get("ret_q") and "ret_seq" in xs[0][1]:
                        d["ret_seq"] = pct([whole(o["ret_seq"], r["ret_gold"]) for r, o in xs])
                        if "ret_comp" in xs[0][1]:
                            d["ret_comp"] = pct([whole(o["ret_comp"], r["ret_gold"]) for r, o in xs])
                else:
                    d["seq"] = pct([score(task, o["seq"], r["gold"]) for r, o in xs])
                    d["seq_del"] = pct([score(task, o["seq_del"], r["gold_del"]) for r, o in xs])
                    d["stale_del"] = pct([score(task, o["seq"], r["gold_del"]) for r, o in xs])
                    if "comp" in xs[0][1]:
                        d["comp"] = pct([score(task, o["comp"], r["gold"]) for r, o in xs])
                        d["comp_del"] = pct([score(task, o["comp_del"], r["gold_del"]) for r, o in xs])
                        d["agree_full"] = pct([agree(task, o["comp"], o["seq"], r["gold"]) for r, o in xs])
                        d["agree_del"] = pct([agree(task, o["comp_del"], o["seq_del"], r["gold_del"]) for r, o in xs])
                        d["ctx"] = pct([score(task, o["ctx"], r["gold"]) for r, o in xs])
                        d["ctx_del"] = pct([score(task, o["ctx_del"], r["gold_del"]) for r, o in xs])
                        d["agree_ctx"] = pct([agree(task, o["ctx"], o["seq"], r["gold"]) for r, o in xs])
                        d["agree_ctx_del"] = pct([agree(task, o["ctx_del"], o["seq_del"], r["gold_del"]) for r, o in xs])
                    d["chance"] = round(100 / (6 if task == "moves" else 9), 1)
                res[f"{sysname}/{task}/M{M}"] = d
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", "exp18_state.json"), "w"), ensure_ascii=False, indent=1)
    for k, v in res.items():
        print(k, v)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["data", "sanity", "rwkv", "text", "report"])
    ap.add_argument("--part", default="hoh", choices=["hoh", "chain"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    a = ap.parse_args()
    {"data": stage_data, "sanity": stage_sanity, "rwkv": stage_rwkv, "text": stage_text, "report": stage_report}[a.stage](a)
