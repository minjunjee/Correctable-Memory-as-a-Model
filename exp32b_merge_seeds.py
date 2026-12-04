"""실험 32 보강: task arithmetic과 DARE도 갱신 seed 1, 2의 θE(editonly_s<seed>)로 만든다. 식과 DARE 마스크 seed(0, 1)는 실험 21과 같다.
사용: python exp32b_merge_seeds.py <seed>"""
import sys
import torch
import exp21_merge as M
from transformers import AutoModelForCausalLM

s = int(sys.argv[1])
src = f"editonly_s{s}"
base = {k: v.float() for k, v in AutoModelForCausalLM.from_pretrained(M.BASE, dtype=torch.float32).state_dict().items()}
world, edit = M.load("world"), M.load(src)
keys = [k for k in world if k in base and world[k].shape == base[k].shape]
assert len(keys) == len(world)
tw = {k: world[k] - base[k] for k in keys}
te = {k: edit[k] - base[k] for k in keys}
M.save({k: base[k] + tw[k] + te[k] for k in keys}, f"merge_ta_s{s}", src)
dw, de = M.dare(tw, 0.9, 0), M.dare(te, 0.9, 1)
M.save({k: base[k] + dw[k] + de[k] for k in keys}, f"merge_dare_s{s}", src)
