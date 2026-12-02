#!/bin/bash
# 실험 20 v5.2: 2B 기억의 빠진 점 k = 4 (논문 그림 1의 점선 구간). 앞 작업이 끝나면 GPU 7에서 돈다.
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9 HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 10; done; done
echo "$(TZ=Asia/Seoul date '+%H:%M') 2B k4 시작"
.venv/bin/python exp20_targets.py train --cond k4 --seed 0 --memory Qwen/Qwen3.5-2B
echo "$(TZ=Asia/Seoul date '+%H:%M') 2B k4 끝 (rc=$?)"
