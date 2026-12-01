#!/bin/bash
# 실험 16 작은 규모 시험: 사실 몇백 개로 모든 단계가 끝까지 도는지 본다. 통과하면 runs/exp16/smoke/ok를 만들어 대기열의 긴 작업이 출발한다.
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
export CUDA_VISIBLE_DEVICES=${1:-GPU-cff86157-308b-5bfb-7f38-3a9801628cf9}
until [ -s runs/exp16/qa.jsonl ]; do sleep 20; done
P=".venv/bin/python exp16_evolving.py"
L=logs/exp16/smoke.log
: > $L
set -e
$P k0 --smoke --epochs 1 >> $L 2>&1
for m in mix uniform ft; do $P stream --smoke --method $m --budget tight >> $L 2>&1; done
$P rag --smoke >> $L 2>&1
$P retrain --smoke --epochs 1 >> $L 2>&1
for f in train_k0.json stream_mix_tight.json stream_uniform_tight.json stream_ft_tight.json stream_rag.json train_retrain.json; do test -s runs/exp16/smoke/$f; done
touch runs/exp16/smoke/ok
echo "smoke ok $(TZ=Asia/Seoul date '+%H:%M')" >> $L
