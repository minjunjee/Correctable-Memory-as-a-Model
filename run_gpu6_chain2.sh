#!/bin/bash
# 문단을 잇는 시험(run_exp14_link2.sh)이 끝난 뒤 GPU 6에서 실험 13의 32K 나눠 외우기를 고친 코드로 다시 돌린다.
# 사용: nohup bash run_gpu6_chain2.sh <기다릴 process의 pid> > logs/exp13/q32_stop.log 2>&1 &
cd "$(dirname "$0")"
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G6 HF_HOME=/data/minjun_dev/hf_home
while kill -0 "$1" 2>/dev/null; do sleep 10; done
echo "$(TZ=Asia/Seoul date '+%H:%M') 실험 13: 32K 나눠 외우기를 고친 코드로 다시"
.venv/bin/python exp13_factcons.py sleep --size 32k --mode inc --tag stop
echo "$(TZ=Asia/Seoul date '+%H:%M') 끝"
