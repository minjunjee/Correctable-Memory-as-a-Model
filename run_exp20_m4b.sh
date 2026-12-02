#!/bin/bash
# 실험 20 v5.3: 4B 기억. 사용: nohup bash run_exp20_m4b.sh <GPU UUID> <cond> <기다릴 pid...> > logs/exp20_m4b_<cond>.log 2>&1 &
cd "$(dirname "$0")"
G=$1; C=$2; shift 2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 10; done; done
echo "$(TZ=Asia/Seoul date '+%H:%M') 4B $C 시작"
.venv/bin/python exp20_targets.py train --cond "$C" --seed 0 --memory Qwen/Qwen3.5-4B --max_tokens 2048
echo "$(TZ=Asia/Seoul date '+%H:%M') 4B $C 끝 (rc=$?)"
