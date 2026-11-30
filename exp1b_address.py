#!/usr/bin/env python
"""실험 1b: 주소를 문장 평균 vector 하나에서 token 단위 비교로 바꾼다 (학습 없음).

질문의 token마다 저장된 문장(제목 포함)의 token 가운데 가장 잘 맞는 것을 찾고, 그 값을 질문 token에 대해 더한다.
맞는 정도는 두 가지로 잰다.
  H{l}: layer l hidden state의 cosine
  A{l}: full attention layer l의 query와 key의 내적(위치 회전을 넣기 전 값). 질문 token 전체를 더한 것(sum)과 마지막 token만 본 것(last)
결과는 runs/exp1/scores_<이름>.npy (문항 x 문장)과 runs/exp1/address.json이다.
"""
import collections, json, os, sys, time

os.environ.setdefault("HF_HOME", "/data/minjun_dev/hf_home")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np
import torch
import torch.nn.functional as F

from exp1_wake_write import RUN, jl, load_model, topk, K

HL = [0, 2, 6, 14, 22]
AL = [3, 7, 11, 15, 19, 23]


@torch.no_grad()
def main():
    tok, model = load_model()
    paras = jl(os.path.join(RUN, "paras.jsonl"))
    notes = jl(os.path.join(RUN, "notes.jsonl"))
    items = jl(os.path.join(RUN, "items.jsonl"))
    by_pid = collections.defaultdict(list)
    for n in notes:
        by_pid[n["pid"]].append(n)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    cap = {}
    hooks = []
    for l in AL:
        att = model.model.layers[l].self_attn
        hooks.append(att.q_norm.register_forward_hook(lambda m, i, o, l=l: cap.__setitem__(("q", l), o.float())))
        hooks.append(att.k_norm.register_forward_hook(lambda m, i, o, l=l: cap.__setitem__(("k", l), o.float())))

    def run(batch_ids):
        T = max(len(i) for i in batch_ids)
        x = torch.full((len(batch_ids), T), pad, dtype=torch.long)
        m = torch.zeros((len(batch_ids), T), dtype=torch.bool)
        for j, i in enumerate(batch_ids):
            x[j, :len(i)] = torch.tensor(i)
            m[j, :len(i)] = True
        out = model(input_ids=x.cuda(), attention_mask=m.long().cuda(), output_hidden_states=True)
        return out, m.cuda()

    # 질문 쪽 특징: token을 모두 이어 붙이고, token이 어느 문항 것인지 적어 둔다
    qH = {l: [] for l in HL}
    qA = {l: [] for l in AL}
    q_item, q_last = [], []
    for s in range(0, len(items), 64):
        ids = [tok(it["question"], add_special_tokens=False)["input_ids"] for it in items[s:s + 64]]
        out, m = run(ids)
        for j, i in enumerate(ids):
            for l in HL:
                qH[l].append(F.normalize(out.hidden_states[l][j, :len(i)].float(), dim=-1))
            for l in AL:
                qA[l].append(cap[("q", l)][j, :len(i)])
            q_item += [s + j] * len(i)
            q_last += [0] * (len(i) - 1) + [1]
    qH = {l: torch.cat(v) for l, v in qH.items()}          # [NQ, 1024]
    qA = {l: torch.cat(v) for l, v in qA.items()}          # [NQ, 8, 256]
    q_item = torch.tensor(q_item).cuda()
    q_last = torch.tensor(q_last, dtype=torch.bool).cuda()
    NQ, NI, NN = len(q_item), len(items), len(notes)
    print("question tokens", NQ, flush=True)

    names = [f"H{l}" for l in HL] + [f"A{l}{a}" for l in AL for a in ("sum", "last")]
    S = {n: torch.zeros(NI, NN, dtype=torch.float32) for n in names}

    encs = [tok(p["title"] + "\n" + p["text"], add_special_tokens=False)["input_ids"][:512] for p in paras]
    order = sorted(range(len(paras)), key=lambda i: len(encs[i]))
    t0 = time.time()
    for s in range(0, len(order), 32):
        idx = order[s:s + 32]
        out, m = run([encs[i] for i in idx])
        B, T = m.shape
        # token -> 문장 번호(batch 안), 제목 token -> 문단 번호(batch 안)
        t2n = torch.full((B, T), -1, dtype=torch.long)
        t2p = torch.full((B, T), -1, dtype=torch.long)
        bn = []
        for j, i in enumerate(idx):
            ns = by_pid[i]
            first = min(n["a"] for n in ns) if ns else len(encs[i])
            t2p[j, :first] = j
            for n in ns:
                t2n[j, n["a"]:n["b"]] = len(bn)
                bn.append((n["nid"], j))
        if not bn:
            continue
        t2n, t2p = t2n.flatten().cuda(), t2p.flatten().cuda()
        sent_tok = (t2n >= 0).nonzero()[:, 0]
        title_tok = (t2p >= 0).nonzero()[:, 0]
        nid = torch.tensor([b[0] for b in bn])
        npara = torch.tensor([b[1] for b in bn]).cuda()

        def per_note(M):  # M: [NQ, B*T] -> [NQ, 문장 수]. 문장 token과 제목 token 가운데 최댓값
            a = torch.full((M.shape[0], len(bn)), -1e4, device=M.device)
            a.scatter_reduce_(1, t2n[sent_tok][None].expand(M.shape[0], -1), M[:, sent_tok], reduce="amax", include_self=True)
            b = torch.full((M.shape[0], B), -1e4, device=M.device)
            b.scatter_reduce_(1, t2p[title_tok][None].expand(M.shape[0], -1), M[:, title_tok], reduce="amax", include_self=True)
            return torch.maximum(a, b[:, npara])

        def per_item(Mn, rows=None):  # 질문 token에 대해 더한다
            z = torch.zeros(NI, Mn.shape[1], device=Mn.device)
            if rows is None:
                z.index_add_(0, q_item, Mn)
            else:
                z.index_add_(0, q_item[rows], Mn[rows])
            return z.cpu()

        for l in HL:
            h = F.normalize(out.hidden_states[l].float().reshape(B * T, -1), dim=-1)
            S[f"H{l}"][:, nid] = per_item(per_note(qH[l] @ h.T))
        for l in AL:
            k = cap[("k", l)].reshape(B * T, 2, -1)                    # [BT, 2, 256]
            M = None
            for c in range(2):
                sim = torch.einsum("qgd,td->qgt", qA[l][:, 4 * c:4 * c + 4], k[:, c]).amax(1)
                M = sim if M is None else torch.maximum(M, sim)
            Mn = per_note(M)
            S[f"A{l}sum"][:, nid] = per_item(Mn)
            S[f"A{l}last"][:, nid] = per_item(Mn, q_last)
        del out
        if (s // 32) % 20 == 0:
            print(f"batch {s}/{len(order)} {time.time() - t0:.0f}s", flush=True)
    for h in hooks:
        h.remove()

    dev = [i for i, it in enumerate(items) if it["split"] == "dev"]
    test = [i for i, it in enumerate(items) if it["split"] == "test"]
    full = np.ones(NN, dtype=bool)

    def recall(sc, idxs, k):
        return float(np.mean([bool(set(topk(sc[i], full, k).tolist()) & set(items[i]["ans_notes"])) for i in idxs]))

    table = {}
    for n in names:
        sc = S[n].numpy()
        np.save(os.path.join(RUN, f"scores_{n}.npy"), sc)
        table[n] = {"dev_r@1": recall(sc, dev, 1), "dev_r@5": recall(sc, dev, 5), "dev_r@20": recall(sc, dev, 20),
                    "test_r@5": recall(sc, test, 5)}
        print(n, json.dumps(table[n]), flush=True)
    best = max(names, key=lambda n: table[n]["dev_r@5"])
    json.dump({"variants": table, "chosen_by_dev_r@5": best}, open(os.path.join(RUN, "address.json"), "w"), indent=1)
    print("chosen", best)


if __name__ == "__main__":
    main()
