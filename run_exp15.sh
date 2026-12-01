#!/bin/bash
# 실험 15 (MQuAKE-Remastered) v1.0을 처음부터 끝까지 돌린다.
#   GPU 6: (지금 도는 실험 13이 끝나면) 학습용 질문 만들기 -> 세상 사실 외우기(world) -> ours -> ft -> samecost
#          질문 만들기와 함께, 학습이 필요 없는 두 행(base, base-read)을 잰다
#   GPU 5: (지금 도는 실험 13이 끝나고 world가 나온 뒤) 처음부터 다시 외우기(retrain)
#   잴 때는 모델마다 단계별 정답률과, Claude Haiku 5.5가 나눠 묻는 여러 단계 정답률을 같이 잰다
# 사용: nohup bash run_exp15.sh <GPU 6의 실험 13 pid> <GPU 5의 실험 13 chain pid> > logs/exp15/run.log 2>&1 &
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

while kill -0 $1 2>/dev/null; do sleep 20; done
echo "$(now) GPU 6이 비었다. 질문 만들기 시작"
( CUDA_VISIBLE_DEVICES=$G6 $PY exp15_mquake.py genqa > $L/genqa.log 2>&1; echo "$(now) genqa: $(tail -1 $L/genqa.log)" ) &
GQ=$!
ev $G6 base
ev $G6 base --read
wait $GQ
[ -s runs/exp15/qa.jsonl ] || { echo "$(now) 질문 파일이 없다. 멈춘다"; exit 1; }
tr $G6 world
[ -e ckpt/exp15/world.pt ] || { echo "$(now) world 모델이 없다. 멈춘다"; exit 1; }
ev $G6 world &
( while kill -0 $2 2>/dev/null; do sleep 20; done; echo "$(now) GPU 5가 비었다"; tr $G5 retrain; ev $G5 retrain ) &
RT=$!
tr $G6 ours
ev $G6 ours &
tr $G6 ft
ev $G6 ft &
tr $G6 samecost
ev $G6 samecost
wait
$PY exp15_mquake.py report > /dev/null 2>&1
echo "$(now) v1.0 끝"
