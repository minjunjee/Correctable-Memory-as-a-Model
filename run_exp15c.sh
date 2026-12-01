#!/bin/bash
# 실험 15 v1.0의 나머지 (run_exp15b.sh를 18:35에 이것으로 바꿨다. GPU 5와 7이 비어서 셋에 나눈다).
#   GPU 5: retrain (지금 바로)                       GPU 6: (world가 끝나면) ours
#   GPU 7: (world가 끝나면) ft -> (ours가 끝나면) samecost
#   재기는 모델이 나오는 대로 그 GPU에서 뒤로 돌린다.
# 사용: nohup bash run_exp15c.sh <world 학습 pid> >> logs/exp15/run.log 2>&1 &
cd "$(dirname "$0")"
ROOT=$(pwd -P)
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e; G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
set -a; . "$ROOT/.env"; set +a
PY=$ROOT/.venv/bin/python
L=logs/exp15
now() { TZ=Asia/Seoul date '+%H:%M'; }
ev() { CUDA_VISIBLE_DEVICES=$1 $PY exp15_mquake.py eval --model $2 ${3:-} > $L/eval_$2${3:+_read}.log 2>&1; echo "$(now) eval $2 ${3:-}: $(grep -o 'eval done.*' $L/eval_$2${3:+_read}.log | cut -c1-400)"; }
tr() { CUDA_VISIBLE_DEVICES=$1 $PY exp15_mquake.py train --mode $2 > $L/train_$2.log 2>&1; echo "$(now) train $2: $(tail -1 $L/train_$2.log | cut -c1-200)"; }

echo "$(now) 바꾼 실행 c 시작"
( tr $G5 retrain; ev $G5 retrain ) &
while kill -0 $1 2>/dev/null; do sleep 20; done
[ -e ckpt/exp15/world.pt ] || { echo "$(now) world 모델이 없다. 멈춘다"; exit 1; }
echo "$(now) world 학습 끝: $(tail -1 $L/train_world.log | cut -c1-200)"
ev $G6 world &
( tr $G6 ours; ev $G6 ours ) &
OURS=$!
( tr $G7 ft; ev $G7 ft &
  while [ ! -e runs/exp15/train_ours.json ]; do sleep 20; done
  tr $G7 samecost; ev $G7 samecost; wait ) &
wait
$PY exp15_mquake.py report > /dev/null 2>&1
echo "$(now) v1.0 끝"
