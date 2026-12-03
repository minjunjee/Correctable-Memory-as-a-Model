"""실험 26 추가: 학습량을 θ0와 맞춘 θE(editonly_e24)로 크기, cosine을 재고 선형 0.5, task arithmetic, TIES로 합친다."""
import json, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import torch
from exp26_merge_norm import base, load, CKPT, RUN, OUT
from exp21_merge import ties

pre, w, e = base(), load("world"), load("editonly_e24")
keys = [k for k in w if k in pre and w[k].shape == pre[k].shape]
t0 = {k: w[k] - pre[k] for k in keys}
te = {k: e[k] - pre[k] for k in keys}
n0 = sum(float(t0[k].pow(2).sum()) for k in keys) ** 0.5
nE = sum(float(te[k].pow(2).sum()) for k in keys) ** 0.5
dot = sum(float((t0[k] * te[k]).sum()) for k in keys)
lay = [k for k in keys if "layers." in k]
dl = sum(float((t0[k] * te[k]).sum()) for k in lay); a0 = sum(float(t0[k].pow(2).sum()) for k in lay); aE = sum(float(te[k].pow(2).sum()) for k in lay)
stats = {"norm_tau0": round(n0, 2), "norm_tauE_e24": round(nE, 2), "ratio": round(n0 / nE, 3), "cosine": round(dot / (n0 * nE), 3), "cosine_layers": round(dl / (a0 * aE) ** 0.5, 3)}
print(json.dumps(stats), flush=True)
res = json.load(open(OUT)); res["e24_stats"] = stats; json.dump(res, open(OUT, "w"), indent=1)


def save(sd, name):
    torch.save({k: v.to(torch.bfloat16) for k, v in sd.items()}, os.path.join(CKPT, f"{name}.pt"))
    t = json.load(open(os.path.join(RUN, "train_editonly_e24.json")))
    json.dump({"mode": name, "examples": t["examples"], "sec": t["sec"], "src": "editonly_e24"}, open(os.path.join(RUN, f"train_{name}.json"), "w"), indent=1)
    print("saved", name, flush=True)


save({k: 0.5 * w[k] + 0.5 * e[k] for k in keys}, "e24_lin0.5")
save({k: pre[k] + t0[k] + te[k] for k in keys}, "e24_ta")
tm = ties([t0, te], k=0.2)
save({k: pre[k] + tm[k] for k in keys}, "e24_ties")
