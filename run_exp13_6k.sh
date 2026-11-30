#!/bin/bash
# 실험 13의 6k(설계용) 행을 GPU 둘에 나눠 돌린다. 사용: bash run_exp13_6k.sh
cd "$(dirname "$0")"
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e; G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419
( for r in store store_oracle chain_rag; do for t in mh sh; do
    CUDA_VISIBLE_DEVICES=$G5 .venv/bin/python exp13_factcons.py answer --row $r --task $t --size 6k; done; done ) > logs/exp13/ans_6k_a.log 2>&1 &
( CUDA_VISIBLE_DEVICES=$G6 .venv/bin/python exp13_factcons.py genqa --size 6k
  for r in rag9 rag08 store9 lc08 lc9 chain_store9; do for t in mh sh; do
    CUDA_VISIBLE_DEVICES=$G6 .venv/bin/python exp13_factcons.py answer --row $r --task $t --size 6k; done; done ) > logs/exp13/ans_6k_b.log 2>&1 &
wait
