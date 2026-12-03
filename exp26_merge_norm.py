"""실험 26 (Gemini 비평 W1): MeMo식 합치기가 왜 옛 값을 남기나. 두 task vector의 크기와 방향을 재고,
바뀐 사실 쪽 task vector를 크기만 키워 더하면 바뀐 값이 들어가는지 본다. docs/exp26-merge-norm.md.
  python exp26_merge_norm.py stats            # 크기, cosine (CPU)
  python exp26_merge_norm.py build --c 2 4    # ckpt/exp15/merge_ta_c{c}.pt = pre + tau0 + c * tauE
"""
import argparse, json, os, sys
import torch
ROOT = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(ROOT, "ckpt", "exp15")
RUN = os.path.join(ROOT, "runs", "exp15")
OUT = os.path.join(ROOT, "results", "exp26_merge_norm.json")


def load(n):
    return {k: v.float() for k, v in torch.load(os.path.join(CKPT, f"{n}.pt"), map_location="cpu").items()}


def base():
    from transformers import AutoModelForCausalLM
    return {k: v.float() for k, v in AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32).state_dict().items()}


def stats(args):
    pre, w, e, ft = base(), load("world"), load("editonly"), load("ft")
    keys = [k for k in w if k in pre and w[k].shape == pre[k].shape]
    def tot(f):
        return sum(f(k) for k in keys)
    n0 = tot(lambda k: (w[k] - pre[k]).pow(2).sum().item()) ** 0.5
    nE = tot(lambda k: (e[k] - pre[k]).pow(2).sum().item()) ** 0.5
    nF = tot(lambda k: (ft[k] - w[k]).pow(2).sum().item()) ** 0.5
    dot = tot(lambda k: ((w[k] - pre[k]) * (e[k] - pre[k])).sum().item())
    res = {"norm_tau0_world_minus_pre": round(n0, 3), "norm_tauE_editonly_minus_pre": round(nE, 3), "ratio_tau0_over_tauE": round(n0 / nE, 3),
           "cosine_tau0_tauE": round(dot / (n0 * nE), 4), "norm_ft_minus_world": round(nF, 3)}
    # 층 종류별 (embedding, attention, mlp, linear-attention 등) 크기 비율
    groups = {}
    for k in keys:
        g = "embed" if "embed" in k else ("mlp" if "mlp" in k else ("attn" if "attn" in k or "attention" in k else "other"))
        a = groups.setdefault(g, [0.0, 0.0])
        a[0] += (w[k] - pre[k]).pow(2).sum().item(); a[1] += (e[k] - pre[k]).pow(2).sum().item()
    res["ratio_by_group"] = {g: round((a[0] / max(a[1], 1e-12)) ** 0.5, 3) for g, a in groups.items()}
    for n in ("train_world.json", "train_editonly.json"):
        p = os.path.join(RUN, n)
        if os.path.exists(p):
            t = json.load(open(p)); res[n.replace(".json", "")] = {k: t.get(k) for k in ("examples", "tokens", "flops", "sec")}
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps(res, indent=1))


def build(args):
    pre, w, e = base(), load("world"), load("editonly")
    keys = [k for k in w if k in pre and w[k].shape == pre[k].shape]
    for c in args.c:
        sd = {k: pre[k] + (w[k] - pre[k]) + c * (e[k] - pre[k]) for k in keys}
        name = f"merge_ta_c{c:g}"
        torch.save({k: v.to(torch.bfloat16) for k, v in sd.items()}, os.path.join(CKPT, f"{name}.pt"))
        t = json.load(open(os.path.join(RUN, "train_editonly.json")))
        json.dump({"mode": name, "examples": t["examples"], "sec": t["sec"], "src": "editonly"}, open(os.path.join(RUN, f"train_{name}.json"), "w"), indent=1)
        print("saved", name, flush=True)


def build_split(c=2.155):
    """Gemini 비평(3.1절): τE를 임베딩(출력층과 공유)에서만 키운 것과 층에서만 키운 것을 따로 만든다."""
    pre, w, e = base(), load("world"), load("editonly")
    keys = [k for k in w if k in pre and w[k].shape == pre[k].shape]
    is_emb = lambda k: "embed" in k or "lm_head" in k
    for tag, scale_emb, scale_lay in (("embonly", c, 1.0), ("layonly", 1.0, c)):
        sd = {k: pre[k] + (w[k] - pre[k]) + (scale_emb if is_emb(k) else scale_lay) * (e[k] - pre[k]) for k in keys}
        name = f"merge_ta_c{c:g}_{tag}"
        torch.save({k: v.to(torch.bfloat16) for k, v in sd.items()}, os.path.join(CKPT, f"{name}.pt"))
        t = json.load(open(os.path.join(RUN, "train_editonly.json")))
        json.dump({"mode": name, "examples": t["examples"], "sec": t["sec"], "src": "editonly"}, open(os.path.join(RUN, f"train_{name}.json"), "w"), indent=1)
        print("saved", name, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["stats", "build", "split"])
    ap.add_argument("--c", type=float, nargs="*", default=[2.0])
    a = ap.parse_args()
    if a.stage == "split":
        build_split(a.c[0])
    else:
        {"stats": stats, "build": build}[a.stage](a)
