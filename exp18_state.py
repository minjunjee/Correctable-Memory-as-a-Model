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
FORCE_CHUNK = False   # 빠른 경로(row_fast)에서 켠다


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
        kk, a = kw["kk"], kw["a"]
        if FORCE_CHUNK and kw["k"].shape[1] > 1:
            # 여러 token을 읽을 때는 길이와 상관없이 chunk kernel을 쓴다. 짧은 입력만 fused kernel로 가면 같은 글을 읽어도
            # bf16 수치가 0.3%쯤 달라져, 합성 조건과 순차 조건의 차이에 kernel 차이가 섞인다.
            return chunk(r=kw["r"], w=kw["w"], k=kw["k"], v=kw["v"], a=-kk, b=kk * a, scale=kw.get("scale", 1.),
                         initial_state=kw.get("initial_state"), output_final_state=kw.get("output_final_state", False),
                         cu_seqlens=kw.get("cu_seqlens"), safe_gate=True, lower_bound=-0.6065306597126334, chunk_size=64)
        if CAP["on"]:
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


class Fast(Rwkv):
    """빠른 경로 (12월 2일 23시대). 한 행의 모든 조건을 이렇게 계산한다.
    1) 읽기 한 번: [순차] [삭제 뒤 순차] [머리말+문서1] ... [머리말+문서M]을 varlen(cu_seqlens)으로 이어 붙여 forward 한 번.
       각 segment는 빈 state에서 시작하므로, "머리말+문서i"의 문서 부분 전이는 머리말 state에서 문서 i만 읽은 독립 전이와 같다.
    2) 합성 한 번: 독립 합성, 독립 합성(삭제), 문맥 합성, 문맥 합성(삭제)을 layer마다 kernel 한 번(varlen)으로 계산.
       문맥 합성은 순차 segment에서 잡은 전이를 문서 경계로 잘라 쓴다(앞 문서까지 읽은 state에서 이어 읽은 전이와 같다).
    3) 생성 한 번: 모든 조건(유지 질문 포함)의 state를 batch로 묶어 질문 꼬리를 varlen으로 읽힌 뒤 greedy로 함께 생성."""

    def __init__(self):
        global FORCE_CHUNK
        super().__init__()
        FORCE_CHUNK = True
        self.lm_head = self.model.lm_head
        self.pad_id = self.ids("\n")[0]

    def fwd(self, segs, cache=None, capture=False, pad_to=0):
        """segs를 varlen으로 한 번에 읽는다. pad_to > 0이면 총 길이가 pad_to의 배수가 되게 빈 segment를 덧붙인다.
        Triton autotune key에 총 token 수가 들어가는 kernel(행렬곱 M, layernorm NB)이 있어서, 길이가 행마다 다르면
        거의 매번 autotune을 다시 한다(한 번에 3 ~ 4초). varlen에서는 segment끼리 state가 섞이지 않아 결과는 같다.
        덧붙인 segment는 cache의 마지막 행이 되므로, cache를 넘길 때는 호출하는 쪽이 그 행을 미리 넣어 둔다."""
        torch = self.torch
        from fla.models.utils import Cache
        tot = sum(len(x) for x in segs)
        if pad_to and tot % pad_to:
            segs = segs + [[self.pad_id] * (pad_to - tot % pad_to)]
        cu = [0]
        for x in segs:
            cu.append(cu[-1] + len(x))
        cache = Cache() if cache is None else cache
        CAP["on"], CAP["calls"] = capture, []
        with torch.no_grad():
            h = self.model.model(input_ids=torch.tensor([sum(segs, [])], device="cuda"), past_key_values=cache, use_cache=True,
                                 cu_seqlens=torch.tensor(cu, device="cuda", dtype=torch.int32)).last_hidden_state
        CAP["on"] = False
        calls, CAP["calls"] = CAP["calls"], []
        return h, cache, calls, cu

    def compose_many(self, calls, spans_list):
        """spans_list[c] = 합성 c에 이어 붙일 (시작, 끝) token 구간 목록. layer마다 kernel 한 번으로 모든 합성의 끝 state를 낸다."""
        torch = self.torch
        import fla.layers.rwkv7 as L
        idx, cu = [], [0]
        for spans in spans_list:
            for a, b in spans:
                idx.extend(range(a, b))
            cu.append(len(idx))
        if len(idx) % 256:   # 총 길이를 256의 배수로 (fwd의 pad_to와 같은 이유). 덧붙인 합성은 버린다
            idx.extend([0] * (256 - len(idx) % 256))
            cu.append(len(idx))
        ix = torch.tensor(idx, device="cuda")
        cu_t = torch.tensor(cu, device="cuda", dtype=torch.int32)
        out = []
        for l in range(self.L):
            g = {k: calls[l][k].index_select(1, ix) for k in ("w", "k", "v", "a", "b")}
            _, st = L._orig_chunk(r=torch.zeros_like(g["k"]), w=g["w"], k=g["k"], v=g["v"], a=g["a"], b=g["b"], scale=1.,
                                  initial_state=None, output_final_state=True, cu_seqlens=cu_t, safe_gate=True,
                                  lower_bound=-0.6065306597126334, chunk_size=64)
            out.append(st)
        return out   # [layer] -> [C, H, K, V]

    def gen_batch(self, items, max_new=40):
        """items: (layer별 recurrent [H,K,V] 목록, layer별 conv [D], layer별 ffn [D], 꼬리 token)."""
        torch = self.torch
        from fla.models.utils import Cache
        n_real = len(items)
        tot = sum(len(it[3]) for it in items)
        if tot % 128:   # 꼬리 길이 합을 128의 배수로 맞출 빈 행 하나 (state는 첫 행을 빌린다, 답은 버린다)
            items = items + [(items[0][0], items[0][1], items[0][2], [self.pad_id] * (128 - tot % 128))]
        B = len(items)
        cache = Cache()
        for l in range(self.L):
            cache.update(layer_idx=l, recurrent_state=torch.stack([it[0][l] for it in items]).contiguous(),
                         conv_state=torch.stack([it[1][l] for it in items]).contiguous(), ffn_state=torch.stack([it[2][l] for it in items]).contiguous(), offset=0)
        h, cache, _, cu = self.fwd([it[3] for it in items], cache)
        last = torch.tensor([c - 1 for c in cu[1:]], device="cuda")
        with torch.no_grad():
            nxt = self.lm_head(h[0].index_select(0, last)).argmax(-1)
        res = [[] for _ in range(B)]
        alive = [True] * n_real + [False] * (B - n_real)
        for _ in range(max_new):
            nl = nxt.tolist()
            for i in range(B):
                if alive[i]:
                    if nl[i] == 0:
                        alive[i] = False
                    else:
                        res[i].append(nl[i])
                        if "\n" in self.tok.decode(res[i]):
                            alive[i] = False
            if not any(alive):
                break
            with torch.no_grad():
                out = self.model(input_ids=nxt.view(B, 1), past_key_values=cache, use_cache=True)
            nxt = out.logits[:, -1].argmax(-1)
        return [self.tok.decode(x).split("\n")[0].strip() for x in res[:n_real]]

    def row(self, r):
        docs, q = r["docs"], r["q"]
        head, leaves, tail = self.pieces(docs, q)
        M, H = len(docs), len(head)
        dl = r.get("del_doc")
        keep = [i for i in range(M) if i != dl] if dl is not None else None
        segs = [head + sum(leaves, [])]
        if dl is not None:
            segs.append(head + sum([leaves[i] for i in keep], []))
        if M >= 2:
            segs += [head + lv for lv in leaves]
        h, cache, calls, cu = self.fwd(segs, capture=True, pad_to=512)
        st = lambda n, l: cache[l]["recurrent_state"][n]
        cv = lambda n, l: cache[l]["conv_state"][n]
        ff = lambda n, l: cache[l]["ffn_state"][n]
        seg_state = lambda n: ([st(n, l) for l in range(self.L)], [cv(n, l) for l in range(self.L)], [ff(n, l) for l in range(self.L)])
        conds = {"seq": seg_state(0)}
        if dl is not None:
            conds["seq_del"] = seg_state(1)
        if M >= 2:
            base = 2 if dl is not None else 1
            # 순차 segment 안 문서 i의 구간, 독립 segment 안 문서 i의 구간
            off, ctx_sp = H, []
            for lv in leaves:
                ctx_sp.append((off, off + len(lv)))
                off += len(lv)
            ind_sp = [(cu[base + i] + H, cu[base + i + 1]) for i in range(M)]
            hd = [(0, H)]
            plans = {"comp": hd + ind_sp, "ctx": hd + ctx_sp}
            if dl is not None:
                plans["comp_del"] = hd + [ind_sp[i] for i in keep]
                plans["ctx_del"] = hd + [ctx_sp[i] for i in keep]
            names = list(plans)
            comp = self.compose_many(calls, [plans[n] for n in names])
            for c, n in enumerate(names):
                if n.startswith("comp"):
                    lastleaf = (keep if n == "comp_del" else list(range(M)))[-1]
                    sh = base + lastleaf   # token shift 상태는 마지막 잎의 독립 읽기에서
                elif n == "ctx_del" and dl == M - 1:
                    sh = 1                 # 마지막 문서를 지우면 문맥 상태는 삭제 뒤 순차의 끝과 같다
                else:
                    sh = 0
                conds[n] = ([comp[l][c] for l in range(self.L)], [cv(sh, l) for l in range(self.L)], [ff(sh, l) for l in range(self.L)])
        del calls
        items, keys = [], []
        for n, (a, b, c) in conds.items():
            items.append((a, b, c, tail)); keys.append(n)
        if r.get("ret_q"):
            t2 = self.pieces(docs, r["ret_q"])[2]
            items.append((*conds["seq"], t2)); keys.append("ret_seq")
            items.append((*conds["comp"], t2)); keys.append("ret_comp")
        outs = self.gen_batch(items)
        o = {"id": r["id"]}
        o.update(dict(zip(keys, outs)))
        return o


DUMMY = ["This note has no new information.", "Nothing changed since the previous note.", "This note only marks a new entry."]


class Diag(Fast):
    """진단 1 (따로 읽은 문서가 앞 state를 지우는가)과 진단 2 (삭제 뒤 w개만 다시 읽기). docs/exp18-delta-state.md의 v4.1."""

    def compose_init(self, calls, spans_list, init, zero_v=True):
        """init[layer] = [N, H, K, V]에서 시작해 spans_list[n]의 전이를 적용한 끝 state. zero_v면 S·A만 남는다."""
        torch = self.torch
        import fla.layers.rwkv7 as L
        idx, cu = [], [0]
        for spans in spans_list:
            for a, b in spans:
                idx.extend(range(a, b))
            cu.append(len(idx))
        extra = 0
        if len(idx) % 256:   # autotune을 피하려 길이를 맞춘다. 덧붙인 segment는 0 state에서 시작하고 버린다
            idx.extend([0] * (256 - len(idx) % 256))
            cu.append(len(idx))
            extra = 1
        ix = torch.tensor(idx, device="cuda")
        cu_t = torch.tensor(cu, device="cuda", dtype=torch.int32)
        out = []
        for l in range(self.L):
            g = {k: calls[l][k].index_select(1, ix) for k in ("w", "k", "v", "a", "b")}
            if extra:
                init_l = torch.cat([init[l], torch.zeros_like(init[l][:1])])
            else:
                init_l = init[l]
            v = torch.zeros_like(g["v"]) if zero_v else g["v"]
            _, st = L._orig_chunk(r=torch.zeros_like(g["k"]), w=g["w"], k=g["k"], v=v, a=g["a"], b=g["b"], scale=1.,
                                  initial_state=init_l.contiguous(), output_final_state=True, cu_seqlens=cu_t, safe_gate=True,
                                  lower_bound=-0.6065306597126334, chunk_size=64)
            out.append(st)
        return out

    def diag_row(self, r, ks=(1, 3), ws=(1, 2, 4), want_ratio=False):
        docs, q = r["docs"], r["q"]
        head, leaves, tail = self.pieces(docs, q)
        M, H = len(docs), len(head)
        dl = r.get("del_doc")
        keep = [i for i in range(M) if i != dl]
        dummy = {0: []}
        for k in ks:
            dummy[k] = sum([self.ids(f"\n- {DUMMY[i]}") for i in range(k)], [])
        segs = [head + sum(leaves, []), head + sum([leaves[i] for i in keep], [])]
        ind = {}
        for k in (0,) + tuple(ks):
            for i in range(M):
                ind[(k, i)] = len(segs)
                segs.append(head + dummy[k] + leaves[i])
        rr = {}
        if r["task"] != "hoh":
            for w in ws:
                after = list(range(dl + 1, min(M, dl + 1 + w)))
                if after:
                    rr[w] = (len(segs), after)
                    segs.append(head + sum(leaves[:dl], []) + sum([leaves[i] for i in after], []))
        h, cache, calls, cu = self.fwd(segs, capture=True, pad_to=512)
        off, ctx_sp = H, []
        for lv in leaves:
            ctx_sp.append((off, off + len(lv)))
            off += len(lv)
        isp = lambda k, i: (cu[ind[(k, i)]] + H + len(dummy[k]), cu[ind[(k, i)] + 1])
        hd = [(0, H)]
        plans, shift = {}, {}
        for k in ks:
            plans[f"comp_p{k}"] = hd + [isp(k, i) for i in range(M)]
            shift[f"comp_p{k}"] = ind[(k, M - 1)]
            plans[f"comp_p{k}_del"] = hd + [isp(k, i) for i in keep]
            shift[f"comp_p{k}_del"] = ind[(k, keep[-1])]
        pre = sum(len(leaves[i]) for i in range(dl)) if dl is not None else 0
        for w, (si, after) in rr.items():
            sp, o2 = [], cu[si] + H + pre
            for i in after:
                sp.append((o2, o2 + len(leaves[i])))
                o2 += len(leaves[i])
            plans[f"rr{w}"] = hd + [ctx_sp[i] for i in range(dl)] + sp + [ctx_sp[i] for i in range(after[-1] + 1, M)]
            shift[f"rr{w}"] = si if after[-1] == M - 1 else 0
        names = list(plans)
        comp = self.compose_many(calls, [plans[n] for n in names])
        cv = lambda n, l: cache[l]["conv_state"][n]
        ff = lambda n, l: cache[l]["ffn_state"][n]
        items, keys = [], []
        for c, n in enumerate(names):
            sh = shift[n]
            items.append(([comp[l][c] for l in range(self.L)], [cv(sh, l) for l in range(self.L)], [ff(sh, l) for l in range(self.L)], tail))
            keys.append(n)
        if r.get("ret_q"):
            t2 = self.pieces(docs, r["ret_q"])[2]
            for k in ks:
                c = names.index(f"comp_p{k}")
                items.append(([comp[l][c] for l in range(self.L)], [cv(shift[f"comp_p{k}"], l) for l in range(self.L)], [ff(shift[f"comp_p{k}"], l) for l in range(self.L)], t2))
                keys.append(f"ret_comp_p{k}")
        o = {"id": r["id"]}
        o.update(dict(zip(keys, self.gen_batch(items))))
        o["rr_cost"] = {w: sum(len(leaves[i]) for i in after) / (H + sum(len(leaves[i]) for i in keep)) for w, (_, after) in rr.items()}
        if want_ratio and M >= 2:
            # 진단 1-가: 순서대로 읽은 state S(문서 i 직전)에 문서 i의 전이 A만 곱했을 때 남는 비율 ||S·A|| / ||S||
            torch = self.torch
            prev = self.compose_many(calls, [hd + ctx_sp[:i] for i in range(1, M)])   # [layer] -> [M-1, H, K, V]
            init = [prev[l][: M - 1] for l in range(self.L)]
            res = {}
            for name, spans in [("ctx", [[ctx_sp[i]] for i in range(1, M)])] + [(f"ind_p{k}", [[isp(k, i)] for i in range(1, M)]) for k in (0,) + tuple(ks)]:
                sa = self.compose_init(calls, spans, init)
                res[name] = [float((sa[l][: M - 1].flatten(1).norm(dim=1) / init[l].flatten(1).norm(dim=1).clamp_min(1e-6)).mean()) for l in range(self.L)]
            o["ratio"] = res
        del calls
        return o


def stage_diag(args):
    R = Diag()
    rows = []
    for part in ("hoh", "chain"):
        for r in jl(os.path.join(DATA, f"{part}.jsonl")):
            if (part == "hoh" and r["M"] in (5, 10, 20)) or (part == "chain"):
                rows.append(r)
    rows = [r for i, r in enumerate(rows) if i % args.nshard == args.shard]
    outp = os.path.join(RUN, f"diag_s{args.shard}.jsonl")
    import glob
    done = {x["id"] for p in glob.glob(os.path.join(RUN, "diag_s*.jsonl")) for x in jl(p)}
    f = open(outp, "a")
    t0 = time.time()
    hoh20 = collections.Counter()
    for n, r in enumerate(rows):
        if r["id"] in done:
            continue
        want = (r["task"] == "hoh" and r["M"] == 20 and int(r["id"][1:].split("_")[0]) < 60) or (r["task"] != "hoh" and r["M"] == 10)
        o = R.diag_row(r, want_ratio=want)
        f.write(json.dumps(o, ensure_ascii=False) + "\n")
        f.flush()
        if n % 50 == 0:
            print(f"{n}/{len(rows)} {time.time() - t0:.0f}s", flush=True)
    print("끝", time.time() - t0)


def stage_diag_report(args):
    import glob
    import numpy as np
    data = {}
    for part in ("hoh", "chain"):
        data.update({r["id"]: r for r in jl(os.path.join(DATA, f"{part}.jsonl"))})
    base = {}
    for p in glob.glob(os.path.join(RUN, "rwkv_*_s*.jsonl")):
        base.update({x["id"]: x for x in jl(p)})
    D = {}
    for p in glob.glob(os.path.join(RUN, "diag_s*.jsonl")):
        D.update({x["id"]: x for x in jl(p)})
    res = {"n": len(D)}
    G = collections.defaultdict(list)
    for i, o in D.items():
        G[(data[i]["task"], data[i]["M"])].append((data[i], o, base[i]))
    for (task, M), xs in sorted(G.items()):
        d = {"n": len(xs)}
        sc = (lambda p, g: whole(p, g)) if task == "hoh" else (lambda p, g, t=task: score(t, p, g))
        for k in (0, 1, 3):
            ck = "comp" if k == 0 else f"comp_p{k}"
            src = (lambda r, o, b: b) if k == 0 else (lambda r, o, b: o)
            d[f"{ck}_new"] = pct([sc(src(r, o, b)[ck], r["gold"]) for r, o, b in xs])
            d[f"{ck}_del"] = pct([sc(src(r, o, b)[ck + "_del"], r["gold_del"]) for r, o, b in xs])
            d[f"{ck}_agree_del"] = pct([agree(task, src(r, o, b)[ck + "_del"], b["seq_del"], r["gold_del"]) for r, o, b in xs])
            if task == "hoh":
                d[f"{ck}_ret"] = pct([whole(src(r, o, b)["ret_" + ck], r["ret_gold"]) for r, o, b in xs])
        if task != "hoh":
            d["rr0_agree"] = pct([agree(task, b["ctx_del"], b["seq_del"], r["gold_del"]) for r, o, b in xs])
            d["rr0_acc"] = pct([score(task, b["ctx_del"], r["gold_del"]) for r, o, b in xs])
            for w in (1, 2, 4):
                ys = [(r, o, b) for r, o, b in xs if f"rr{w}" in o]
                zs = [(r, o, b) for r, o, b in xs if f"rr{w}" not in o]   # 지운 문서가 끝 가까이라 다시 읽을 것이 w개보다 적거나 없음
                # 다시 읽을 문서가 없으면(지운 것이 맨 뒤) 문맥 합성이 곧 다시 읽기다
                ans = [(r, o.get(f"rr{w}", b["ctx_del"]), b) for r, o, b in xs]
                d[f"rr{w}_agree"] = pct([agree(task, a, b["seq_del"], r["gold_del"]) for r, a, b in ans])
                d[f"rr{w}_acc"] = pct([score(task, a, r["gold_del"]) for r, a, b in ans])
                d[f"rr{w}_cost"] = round(100 * float(np.mean([o["rr_cost"].get(str(w), o["rr_cost"].get(w, 0)) if o.get("rr_cost") else 0 for r, o, b in xs])), 1)
            d["seq_del_acc"] = pct([score(task, b["seq_del"], r["gold_del"]) for r, o, b in xs])
            # 확인: 다시 읽기가 끝 문서까지 닿은 경우는 처음부터 다시 읽기와 같아야 한다
            full = [(r, o, b) for r, o, b in xs for w in (1, 2, 4) if f"rr{w}" in o and r["del_doc"] + w >= r["M"] - 1]
            d["check_rr_full_agree"] = pct([agree(task, o[f"rr{w}"], b["seq_del"], r["gold_del"]) for r, o, b in xs for w in (1, 2, 4) if f"rr{w}" in o and r["del_doc"] + w >= r["M"] - 1])
        rat = [o["ratio"] for r, o, b in xs if o.get("ratio")]
        if rat:
            d["ratio_n"] = len(rat)
            for nm in rat[0]:
                arr = np.array([x[nm] for x in rat])   # [rows, layers]
                d[f"ratio_{nm}"] = [round(float(v), 3) for v in arr.mean(0)]
        res[f"{task}/M{M}"] = d
    json.dump(res, open(os.path.join(ROOT, "results", "exp18_diag.json"), "w"), ensure_ascii=False, indent=1)
    for k, v in res.items():
        if isinstance(v, dict):
            print(k, {a: b for a, b in v.items() if not isinstance(b, list)})
            for a, b in v.items():
                if isinstance(b, list):
                    print("   ", a, "앞 8 layer", b[:8], "| 평균", round(sum(b) / len(b), 3))


def stage_fastcheck(args):
    """빠른 경로가 느린 경로와 같은 답을 내는지 몇 행에서 본다."""
    R = Fast()
    for part in ("chain", "hoh"):
        rows = jl(os.path.join(DATA, f"{part}.jsonl"))
        pick = [x for x in rows if x["M"] in (2, 5, 10, 20)][: args.limit or 6]
        for r in pick:
            t0 = time.time(); o = R.row(r); t1 = time.time()
            docs, q = r["docs"], r["q"]
            slow = {"seq": R.answer_seq(docs, q)}
            hc, per, tail = R.leaf_inputs(docs, q)
            slow["comp"] = R.answer_comp(hc, per, list(range(len(docs))), tail)
            t2 = time.time()
            print(f"{r['id']}: 빠름 {t1 - t0:.2f}s 느림(두 조건만) {t2 - t1:.2f}s | seq {o['seq']!r} / {slow['seq']!r} | comp {o['comp']!r} / {slow['comp']!r} | ctx {o.get('ctx')!r}", flush=True)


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
    R = Fast()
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
        o = R.row(r)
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
    ap.add_argument("stage", choices=["data", "sanity", "fastcheck", "rwkv", "text", "report", "diag", "diag_report"])
    ap.add_argument("--part", default="hoh", choices=["hoh", "chain"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshard", type=int, default=1)
    a = ap.parse_args()
    {"data": stage_data, "sanity": stage_sanity, "fastcheck": stage_fastcheck, "diag": stage_diag, "diag_report": stage_diag_report, "rwkv": stage_rwkv, "text": stage_text, "report": stage_report}[a.stage](a)
