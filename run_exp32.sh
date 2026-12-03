#!/bin/bash
# 실험 32: MQuAKE 핵심 행(복습, 선형 0.5, TIES)에 갱신 seed 1, 2를 더한다. 단계 정답률만 잰다(묻는 모델 API 없음). GPU 7. docs/exp32-mquake-seeds.md
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
export CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
ts() { TZ=Asia/Seoul date '+%H:%M'; }
for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 30; done; done
mkdir -p logs/exp32
step() { name=$1; shift; "$@" > logs/exp32/$name.log 2>&1; rc=$?; echo "$(ts) $name 끝 rc=$rc"; }
echo "$(ts) 실험 32 시작"
for s in 1 2; do
  step ours_s$s .venv/bin/python exp15_mquake.py train --mode ours --name ours_s$s --seed $s
  step editonly_s$s .venv/bin/python exp15_mquake.py train --mode editonly --name editonly_s$s --seed $s
  step merge_s$s .venv/bin/python exp32_merge_seeds.py $s
  for m in ours_s$s merge_a0.5_s$s merge_ties_s$s; do step eval_$m .venv/bin/python exp15_mquake.py eval --model $m --no_chain; done
done
echo "$(ts) 실험 32 끝"
