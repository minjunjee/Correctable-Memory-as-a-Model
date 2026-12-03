"""실험 21 (주장 1의 견고성): 실험 15의 같은 두 기억을 다른 방법으로 합친다. docs/exp21-robustness.md.
world = 바뀌기 전 사실을 외운 기억, editonly = 학습 전 모델에서 바뀐 사실만 학습(MeMo식), ft = world에서 바뀐 사실만 이어서 학습.
  python exp21_merge.py   # ckpt/exp15/ 에 merge_ta.pt, merge_ties.pt, merge_dare.pt, mergeft_a0.6 ~ 0.9.pt 를 만든다
"""
import json, os, sys
import torch

ROOT = os.path.dirname(os.path.abspath(__file__))
SUF15 = os.environ.get("EXP15_SUFFIX", "")   # 실험 27: 다른 기억 모델의 폴더
BASE = os.environ.get("EXP15_MEMORY") or "Qwen/Qwen3.5-0.8B"
CKPT = os.path.join(ROOT, "ckpt", "exp15" + SUF15)
RUN = os.path.join(ROOT, "runs", "exp15" + SUF15)


def load(n):
    return {k: v.float() for k, v in torch.load(os.path.join(CKPT, f"{n}.pt"), map_location="cpu").items()}


def save(sd, name, src):
    torch.save({k: v.to(torch.bfloat16) for k, v in sd.items()}, os.path.join(CKPT, f"{name}.pt"))
    t = json.load(open(os.path.join(RUN, f"train_{src}.json")))
    json.dump({"mode": name, "examples": t["examples"], "sec": t["sec"], "src": src}, open(os.path.join(RUN, f"train_{name}.json"), "w"), indent=1)
    print("saved", name, flush=True)


def ties(taus, k=0.2):
    """TIES-Merging (Yadav et al. 2023): 각 task vector에서 크기 상위 k만 남기고, 원소마다 부호를 합의 부호로 정한 뒤 그 부호와 같은 값만 평균."""
    out = {}
    for name in taus[0]:
        ts = []
        for t in taus:
            x = t[name]
            if x.numel() > 1:
                kk = max(1, int(k * x.numel()))
                th = x.abs().flatten().kthvalue(x.numel() - kk + 1).values
                x = torch.where(x.abs() >= th, x, torch.zeros_like(x))
            ts.append(x)
        st = torch.stack(ts)
        sign = torch.sign(st.sum(0))
        agree = (torch.sign(st) == sign) & (st != 0)
        cnt = agree.sum(0).clamp_min(1)
        out[name] = (st * agree).sum(0) / cnt
    return out


def dare(t, p=0.9, seed=0):
    """DARE (Yu et al. 2024): task vector의 원소를 확률 p로 버리고 1/(1-p)로 키운다."""
    g = torch.Generator().manual_seed(seed)
    out = {}
    for name, x in t.items():
        m = (torch.rand(x.shape, generator=g) >= p).float()
        out[name] = x * m / (1 - p)
    return out


def main():
    from transformers import AutoModelForCausalLM
    base = {k: v.float() for k, v in AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.float32).state_dict().items()}
    world, edit = load("world"), load("editonly")
    keys = [k for k in world if k in base and world[k].shape == base[k].shape]
    assert len(keys) == len(world), (len(keys), len(world))
    tw = {k: world[k] - base[k] for k in keys}
    te = {k: edit[k] - base[k] for k in keys}
    # task arithmetic: 두 task vector를 더한다 (가중치 1)
    save({k: base[k] + tw[k] + te[k] for k in keys}, "merge_ta", "editonly")
    # TIES: 상위 20%, 합의 부호, 평균, 배율 1
    tm = ties([tw, te], k=0.2)
    save({k: base[k] + tm[k] for k in keys}, "merge_ties", "editonly")
    # DARE + task arithmetic: 두 task vector에 각각 DARE(p=0.9)를 쓰고 더한다
    dw, de = dare(tw, 0.9, 0), dare(te, 0.9, 1)
    save({k: base[k] + dw[k] + de[k] for k in keys}, "merge_dare", "editonly")
    # 미세조정 복사본과의 선형 보간, 비율 0.6 ~ 0.9
    if not os.path.exists(os.path.join(CKPT, "ft.pt")):   # 실험 27은 미세조정 복사본을 만들지 않는다
        return
    ft = load("ft")
    for a in (0.6, 0.7, 0.8, 0.9):
        save({k: (1 - a) * world[k] + a * ft[k] for k in keys}, f"mergeft_a{a:g}", "ft")


if __name__ == "__main__":
    main()
