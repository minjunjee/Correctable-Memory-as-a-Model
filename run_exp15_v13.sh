#!/bin/bash
# 실험 15 v1.3: 외운 모델이 저장소(지금 유효한 사실)도 읽을 때. 모델이 나오는 대로 --read로 잰다. 학습은 없다.
# 사용: nohup bash run_exp15_v13.sh >> logs/exp15/run.log 2>&1 &
cd "$(dirname "$0")"
ROOT=$(pwd -P)
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
set -a; . "$ROOT/.env"; set +a
PY=$ROOT/.venv/bin/python
L=logs/exp15
now() { TZ=Asia/Seoul date '+%H:%M'; }
evr() { until [ -e runs/exp15/train_$2.json ]; do sleep 30; done; sleep 20
  CUDA_VISIBLE_DEVICES=$1 $PY exp15_mquake.py eval --model $2 --read > $L/eval_$2_read.log 2>&1
  echo "$(now) eval $2 --read: $(grep -o 'eval done.*' $L/eval_$2_read.log | cut -c1-400)"; }
evr $G7 world &
evr $G6 ours &
evr $G7 retrain &
wait
echo "$(now) v1.3 끝"
