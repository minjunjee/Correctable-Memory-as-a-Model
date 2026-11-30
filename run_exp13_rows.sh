#!/bin/bash
# 실험 13의 답하기 행을 차례로 돌린다. 사용: bash run_exp13_rows.sh <GPU UUID> <크기> <행> [<행> ...]
cd "$(dirname "$0")"
gpu=$1; size=$2; shift 2
for r in "$@"; do for t in mh sh; do
  if [ "$r" = chain_rag ] && [ "$t" = sh ]; then continue; fi   # 한 단계에서는 rag08과 같다
  CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python exp13_factcons.py answer --row $r --task $t --size $size
done; done
