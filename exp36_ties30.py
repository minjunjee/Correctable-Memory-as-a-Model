"""실험 36: TIES를 MeMo처럼 상위 30%로 (리뷰 지적: 우리는 20%). world(θ0)와 editonly(θE, seed 0), 나머지는 실험 21과 같다."""
import torch
import exp21_merge as M
from transformers import AutoModelForCausalLM

base = {k: v.float() for k, v in AutoModelForCausalLM.from_pretrained(M.BASE, dtype=torch.float32).state_dict().items()}
world, edit = M.load("world"), M.load("editonly")
keys = [k for k in world if k in base and world[k].shape == base[k].shape]
tm = M.ties([{k: world[k] - base[k] for k in keys}, {k: edit[k] - base[k] for k in keys}], k=0.3)
M.save({k: base[k] + tm[k] for k in keys}, "merge_ties30", "editonly")
