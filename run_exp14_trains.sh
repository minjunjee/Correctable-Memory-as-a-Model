#!/bin/bash
# 가장 긴 목록 외우기가 GPU 6에서 끝나면 실험 14의 학습 둘을 차례로 돌린다. 사용: nohup bash run_exp14_trains.sh &
cd "$(dirname "$0")"
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419
while pgrep -u "$(id -u)" -f "exp13_factcons.py sleep --size 262k" > /dev/null; do sleep 20; done
echo "$(TZ=Asia/Seoul date '+%H:%M') GPU 6이 비었다"
CUDA_VISIBLE_DEVICES=$G6 .venv/bin/python exp14_train.py --subset single --name memo08_single > logs/exp14/train_memo08_single.log 2>&1
echo "$(TZ=Asia/Seoul date '+%H:%M') single 끝"
CUDA_VISIBLE_DEVICES=$G6 .venv/bin/python exp14_train.py --subset all --name memo08_all > logs/exp14/train_memo08_all.log 2>&1
echo "$(TZ=Asia/Seoul date '+%H:%M') all 끝"
