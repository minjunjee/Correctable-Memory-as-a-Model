"""실험 32: MQuAKE 핵심 행에 갱신 seed를 더할 때 쓰는 합치기. world(θ0, seed 0 그대로)와 editonly_s<seed>를 섞는다.
선형 α = 0.5와 TIES(상위 20%)만 만든다(실험 15, 21과 같은 식). 사용: python exp32_merge_seeds.py <seed>"""
import json, os, sys
import torch
import exp21_merge as M
from transformers import AutoModelForCausalLM

s = int(sys.argv[1])
src = f"editonly_s{s}"
base = {k: v.float() for k, v in AutoModelForCausalLM.from_pretrained(M.BASE, dtype=torch.float32).state_dict().items()}
world, edit = M.load("world"), M.load(src)
keys = [k for k in world if k in base and world[k].shape == base[k].shape]
assert len(keys) == len(world)
M.save({k: 0.5 * world[k] + 0.5 * edit[k] for k in keys}, f"merge_a0.5_s{s}", src)
tm = M.ties([{k: world[k] - base[k] for k in keys}, {k: edit[k] - base[k] for k in keys}], k=0.2)
M.save({k: base[k] + tm[k] for k in keys}, f"merge_ties_s{s}", src)
