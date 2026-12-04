#!/bin/bash
# 실험 34: 속성 목록 질문으로 HoH 전체 체계. GPU 7. 질문 생성은 실험 32의 API 대기 평가와 함께 돌리고, 학습은 실험 32가 끝난 뒤.
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
export CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
ts() { TZ=Asia/Seoul date '+%H:%M'; }
mkdir -p logs/exp34 runs/exp17l
step() { name=$1; shift; "$@" > logs/exp34/$name.log 2>&1; rc=$?; echo "$(ts) $name 끝 rc=$rc"; [ $rc -eq 0 ] || { echo "$(ts) 실패로 멈춤"; exit 1; }; }
echo "$(ts) 실험 34 시작"
ln -sfn ../exp17/facts.jsonl runs/exp17l/facts.jsonl
for m in 0 1 2 3 4 5 6; do ln -sfn ../exp17/preds_read_append_r9B_test_m$m.jsonl runs/exp17l/preds_read_append_r9B_test_m$m.jsonl; done
[ -s runs/exp17l/qa.jsonl ] || step gen env GEN_BS=192 .venv/bin/python exp34_list.py
for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 20; done; done   # 실험 32(학습과 평가)가 끝나기를 기다린다
[ -s ckpt/exp17l/k0.pt ] || step k0 env EXP17_SUFFIX=l MEM_FUSED=1 .venv/bin/python exp17_hoh.py k0
for s in 0 1 2; do
  n=ft_s0.5_test_readappend_seed$s
  step stream_s$s env EXP17_SUFFIX=l MEM_FUSED=1 .venv/bin/python exp17_hoh.py stream --method ft --scale 0.5 --seed $s --split test --read_eval none --name $n
  step agree_s$s env EXP17_SUFFIX=l .venv/bin/python exp17_agree.py $n --full --split test --months 6 --rule agree --read_pfx read_append_r9B_test --out_tag _r9B
done
echo "$(ts) 실험 34 끝"
