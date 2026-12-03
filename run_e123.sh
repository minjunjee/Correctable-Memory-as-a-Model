#!/bin/bash
# 사용자 요청(12월 3일 17시대) 추가 실험 E1 ~ E3.
#  E1: θE 단독(editonly, editonly_e24)의 단계 정답률 (Qwen3.5-0.8B, 묻는 모델 없이)
#  E2: Qwen2.5-1.5B의 MeMo식 선형 합치기 α = 0.7, 0.8 (Claude 질문자까지)
#  E3: Qwen2.5-1.5B의 k = 2, 4 (seed 0, 1)
cd "$(dirname "$0")"
set -a; . ./.env; set +a
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
L=logs/e123; ts() { TZ=Asia/Seoul date '+%H:%M'; }
( for m in editonly editonly_e24; do CUDA_VISIBLE_DEVICES=$G6 .venv/bin/python exp15_mquake.py eval --model $m --no_chain > $L/e1_$m.log 2>&1; echo "$(ts) E1 $m 끝 $?"; done
  for c in k2 k4; do CUDA_VISIBLE_DEVICES=$G6 .venv/bin/python exp20_targets.py train --cond $c --seed 0 --memory Qwen/Qwen2.5-1.5B-Instruct > $L/e3_${c}_s0.log 2>&1; echo "$(ts) E3 $c s0 끝 $?"; done ) &
( for c in k2 k4; do CUDA_VISIBLE_DEVICES=$G7 .venv/bin/python exp20_targets.py train --cond $c --seed 1 --memory Qwen/Qwen2.5-1.5B-Instruct > $L/e3_${c}_s1.log 2>&1; echo "$(ts) E3 $c s1 끝 $?"; done ) &
( export EXP15_SUFFIX=_q25 EXP15_MEMORY=Qwen/Qwen2.5-1.5B-Instruct EXP15_FSCALE=2.05
  CUDA_VISIBLE_DEVICES="" .venv/bin/python exp15_mquake.py merge --alphas 0.7 0.8 > $L/e2_merge.log 2>&1; echo "$(ts) E2 합치기 끝 $?"
  for a in 0.7 0.8; do CUDA_VISIBLE_DEVICES=$G7 .venv/bin/python exp15_mquake.py eval --model merge_a$a > $L/e2_eval_a$a.log 2>&1; echo "$(ts) E2 eval α=$a 끝 $?"; done ) &
wait
echo "$(ts) E1 ~ E3 끝"
