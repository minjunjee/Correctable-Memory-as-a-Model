#!/bin/bash
# 실험 25: 질문 생성(gen)이 끝나고 그 GPU의 앞 작업이 끝나면 S6를 학습한다.
# 사용: nohup bash run_exp24_train.sh <GPU UUID> <seed> <기다릴 pid...> > logs/exp25/H6_s<seed>.log 2>&1 &
cd "$(dirname "$0")"
G=$1; S=$2; shift 2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 10; done; done
[ -s runs/exp25/qa_H6.jsonl ] || { echo "질문 파일이 없다"; exit 1; }
echo "$(TZ=Asia/Seoul date '+%H:%M') 실험 25 H6 seed $S 시작"
.venv/bin/python exp25_generator.py train --seed "$S"
echo "$(TZ=Asia/Seoul date '+%H:%M') 실험 25 H6 seed $S 끝 (rc=$?)"
