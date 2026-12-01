#!/bin/bash
# 실험 17 v3.1: 우리 방법의 후보 둘을 작은 처음 기억, 배수 0.5, 두 달, 개발용 질문으로 Mix-review와 견준다. 문 열기 흐름이 끝나면 GPU 7에서 돈다.
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
P=".venv/bin/python exp17_hoh.py"; L=logs/exp17
now() { TZ=Asia/Seoul date '+%H:%M'; }
until [ -e runs/exp17/small/stream_ft_s1_seed0.json ]; do sleep 20; done
( set -e; for m in nbr adapt; do $P stream --tiny --months 2 --method $m; done ) > $L/tiny_v31.log 2>&1 || { echo "$(now) 후보의 아주 작은 시험 실패: $(grep -m1 -E 'Error|Traceback' $L/tiny_v31.log)"; exit 1; }
echo "$(now) 후보의 아주 작은 시험 통과"
for m in nbr adapt uniform ft; do
  $P stream --small --months 2 --method $m --scale 0.5 > $L/v31_${m}_s0.5.log 2>&1; echo "$(now) v3.1 $m 배수 0.5 끝"
done
echo "$(now) run_exp17_v31 끝"
