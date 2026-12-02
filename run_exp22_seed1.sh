#!/bin/bash
# 실험 22의 표(논문 표 4)에서 seed가 하나뿐인 줄을 seed 1로 한 번 더 돌린다.
# 사용: nohup bash run_exp22_seed1.sh <GPU UUID> <기다릴 pid> <조건...> > logs/exp22/seed1_<gpu>.log 2>&1 &
cd "$(dirname "$0")"
G=$1; W=$2; shift 2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
while kill -0 "$W" 2>/dev/null; do sleep 10; done
for c in "$@"; do
  echo "$(TZ=Asia/Seoul date '+%H:%M') 실험 22 $c seed 1 시작"
  .venv/bin/python exp22_exhaustive.py train --cond "$c" --seed 1 > "logs/exp22/${c}_s1.log" 2>&1
  echo "$(TZ=Asia/Seoul date '+%H:%M') 실험 22 $c seed 1 끝 (rc=$?)"
done
