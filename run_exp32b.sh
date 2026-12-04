#!/bin/bash
# 실험 32 보강: task arithmetic, DARE를 seed 1, 2로. GPU 7. 평가 네 개는 API 대기라 동시에.
cd "$(dirname "$0")"
set -a; . ./.env; set +a
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
export CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
ts() { TZ=Asia/Seoul date '+%H:%M'; }
step() { name=$1; shift; "$@" > logs/exp32/$name.log 2>&1; rc=$?; echo "$(ts) $name 끝 rc=$rc"; }
echo "$(ts) 실험 32 보강 시작"
step merge_b_s1 .venv/bin/python exp32b_merge_seeds.py 1
step merge_b_s2 .venv/bin/python exp32b_merge_seeds.py 2
for m in merge_ta_s1 merge_ta_s2 merge_dare_s1 merge_dare_s2; do step eval_$m .venv/bin/python exp15_mquake.py eval --model $m & done
wait
echo "$(ts) 실험 32 보강 끝"
