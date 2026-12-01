#!/bin/bash
# 실험 15 v1.1: MeMo식 합치기. GPU 5에서 retrain이 끝나면 editonly를 학습하고, world와 섞은 모델 둘을 잰다.
# 사용: nohup bash run_exp15_v11.sh >> logs/exp15/run.log 2>&1 &
cd "$(dirname "$0")"
ROOT=$(pwd -P)
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
set -a; . "$ROOT/.env"; set +a
PY=$ROOT/.venv/bin/python
L=logs/exp15
now() { TZ=Asia/Seoul date '+%H:%M'; }
ev() { CUDA_VISIBLE_DEVICES=$1 $PY exp15_mquake.py eval --model $2 > $L/eval_$2.log 2>&1; echo "$(now) eval $2: $(grep -o 'eval done.*' $L/eval_$2.log | cut -c1-400)"; }
until [ -e runs/exp15/train_retrain.json ] && [ -e ckpt/exp15/world.pt ]; do sleep 30; done
sleep 30
echo "$(now) v1.1 시작: editonly 학습"
CUDA_VISIBLE_DEVICES=$G5 $PY exp15_mquake.py train --mode editonly > $L/train_editonly.log 2>&1
echo "$(now) train editonly: $(tail -1 $L/train_editonly.log | cut -c1-200)"
$PY exp15_mquake.py merge --alphas 0.25 0.5 > $L/merge.log 2>&1 || { echo "$(now) 합치기 실패"; tail -3 $L/merge.log; exit 1; }
ev $G5 merge_a0.25 &
ev $G5 merge_a0.5 &
wait
$PY exp15_mquake.py report > /dev/null 2>&1
echo "$(now) v1.1 끝"
