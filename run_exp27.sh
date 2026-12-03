#!/bin/bash
# 실험 27 실행 순서. 사용: nohup bash run_exp27.sh <GPU6 앞 작업 pid> <GPU7 앞 작업 pid> > logs/exp27/run.log 2>&1 &
cd "$(dirname "$0")"
set -a; . ./.env; set +a
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
export EXP15_SUFFIX=_q25 EXP15_MEMORY=Qwen/Qwen2.5-1.5B-Instruct EXP15_FSCALE=2.05
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
P=".venv/bin/python exp15_mquake.py"; L=logs/exp27
ts() { TZ=Asia/Seoul date '+%H:%M'; }
w() { while kill -0 "$1" 2>/dev/null; do sleep 15; done; }
# A: GPU6 world, GPU7 editonly 그리고 학습 전 모델의 읽기
( w "$1"; echo "$(ts) world 시작"; CUDA_VISIBLE_DEVICES=$G6 $P train --mode world > $L/train_world.log 2>&1; echo "$(ts) world 끝 $?" ) &
A6=$!
( w "$2"; echo "$(ts) editonly 시작"; CUDA_VISIBLE_DEVICES=$G7 $P train --mode editonly > $L/train_editonly.log 2>&1; echo "$(ts) editonly 끝 $?"
  CUDA_VISIBLE_DEVICES=$G7 $P eval --model base --read > $L/eval_base-read.log 2>&1; echo "$(ts) base-read 끝 $?" ) &
A7=$!
wait $A6 $A7
# B: GPU6 ours, GPU7 합치기와 평가
( CUDA_VISIBLE_DEVICES=$G6 $P train --mode ours > $L/train_ours.log 2>&1; echo "$(ts) ours 끝 $?"
  CUDA_VISIBLE_DEVICES=$G6 $P eval --model ours > $L/eval_ours.log 2>&1; echo "$(ts) eval ours 끝 $?" ) &
B6=$!
( $P merge --alphas 0.5 > $L/merge_linear.log 2>&1; CUDA_VISIBLE_DEVICES="" .venv/bin/python exp21_merge.py > $L/merge_more.log 2>&1; echo "$(ts) 합치기 끝"
  for m in world merge_a0.5 merge_ties merge_ta merge_dare; do CUDA_VISIBLE_DEVICES=$G7 $P eval --model $m > $L/eval_$m.log 2>&1; echo "$(ts) eval $m 끝 $?"; done
  CUDA_VISIBLE_DEVICES=$G7 $P eval --model world --read > $L/eval_world-read.log 2>&1; echo "$(ts) eval world-read 끝 $?" ) &
B7=$!
wait $B6 $B7
echo "$(ts) 실험 27 끝"
