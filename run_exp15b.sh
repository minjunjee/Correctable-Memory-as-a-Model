#!/bin/bash
# 실험 15 v1.0의 나머지를 돌린다 (run_exp15.sh를 18:23에 이것으로 바꿨다. 재는 일을 하나씩 기다리면 학습이 늦게 시작해서다).
# 학습은 GPU마다 하나씩, 재는 일(대부분 Claude 묶음을 기다리는 시간)은 학습 옆에서 뒤로 돌린다.
#   GPU 6: world -> ours -> ft -> samecost      GPU 5 (실험 13이 끝나면): retrain
#   재기: base(이미 도는 중), base-read, 그리고 모델이 나오는 대로
# 사용: nohup bash run_exp15b.sh <GPU 5의 실험 13 chain pid> > logs/exp15/run.log 2>&1 &
cd "$(dirname "$0")"
ROOT=$(pwd -P)
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e; G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
set -a; . "$ROOT/.env"; set +a
PY=$ROOT/.venv/bin/python
L=logs/exp15
now() { TZ=Asia/Seoul date '+%H:%M'; }
ev() { CUDA_VISIBLE_DEVICES=$1 $PY exp15_mquake.py eval --model $2 ${3:-} > $L/eval_$2${3:+_read}.log 2>&1; echo "$(now) eval $2 ${3:-}: $(grep -o 'eval done.*' $L/eval_$2${3:+_read}.log | cut -c1-400)"; }
tr() { CUDA_VISIBLE_DEVICES=$1 $PY exp15_mquake.py train --mode $2 > $L/train_$2.log 2>&1; echo "$(now) train $2: $(tail -1 $L/train_$2.log | cut -c1-200)"; }

echo "$(now) 바꾼 실행 시작"
ev $G6 base --read &
tr $G6 world
[ -e ckpt/exp15/world.pt ] || { echo "$(now) world 모델이 없다. 멈춘다"; exit 1; }
ev $G6 world &
( while kill -0 $1 2>/dev/null; do sleep 20; done; echo "$(now) GPU 5가 비었다"; tr $G5 retrain; ev $G5 retrain ) &
tr $G6 ours
ev $G6 ours &
tr $G6 ft
ev $G6 ft &
tr $G6 samecost
ev $G6 samecost &
wait
$PY exp15_mquake.py report > /dev/null 2>&1
echo "$(now) v1.0 끝"
