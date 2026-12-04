#!/bin/bash
# 실험 35: HoH 전체 체계를 Qwen2.5-1.5B-Instruct 기억으로. GPU 7만. docs/exp35-q25-hoh.md
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 EXP17_MEMTAG_OFF=1 MEM_FUSED=1
export CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
M=Qwen/Qwen2.5-1.5B-Instruct
ts() { TZ=Asia/Seoul date '+%H:%M'; }
mkdir -p logs/exp35
step() { name=$1; shift; "$@" > logs/exp35/$name.log 2>&1; rc=$?; echo "$(ts) $name 끝 rc=$rc"; [ $rc -eq 0 ] || { echo "$(ts) 실패로 멈춤"; exit 1; }; }
prep() {   # $1 폴더 접미, $2 질문 파일 폴더
  d=runs/exp17$1; mkdir -p $d ckpt/exp17$1
  ln -sfn ../exp17/facts.jsonl $d/facts.jsonl; ln -sfn ../$2/qa.jsonl $d/qa.jsonl
  for m in 0 1 2 3 4 5 6; do ln -sfn ../exp17/preds_read_append_r9B_test_m$m.jsonl $d/preds_read_append_r9B_test_m$m.jsonl; done
}
upd() {   # $1 폴더 접미
  n=ft_s0.5_test_readappend_seed0
  step stream_$1 env EXP17_SUFFIX=$1 .venv/bin/python exp17_hoh.py stream --memory $M --method ft --scale 0.5 --seed 0 --split test --read_eval none --name $n
  step agree_$1 env EXP17_SUFFIX=$1 .venv/bin/python exp17_agree.py $n --full --split test --months 6 --rule agree --read_pfx read_append_r9B_test --out_tag _r9B
}
echo "$(ts) 실험 35 시작"
prep q25t exp17; prep q25u exp17u; prep q25a exp17a; prep q25xtu exp17xtu; prep q25xut exp17xut
[ -s ckpt/exp17q25t/k0.pt ] || step k0_q25t env EXP17_SUFFIX=q25t .venv/bin/python exp17_hoh.py k0 --memory $M
upd q25t
[ -s ckpt/exp17q25u/k0.pt ] || step k0_q25u env EXP17_SUFFIX=q25u .venv/bin/python exp17_hoh.py k0 --memory $M
upd q25u
ln -sfn ../exp17q25t/k0.pt ckpt/exp17q25xtu/k0.pt; ln -sfn ../exp17q25u/k0.pt ckpt/exp17q25xut/k0.pt
cp runs/exp17q25t/train_k0.json runs/exp17q25xtu/; cp runs/exp17q25u/train_k0.json runs/exp17q25xut/
upd q25xtu; upd q25xut
[ -s ckpt/exp17q25a/k0.pt ] || step k0_q25a env EXP17_SUFFIX=q25a .venv/bin/python exp17_hoh.py k0 --memory $M
upd q25a
echo "$(ts) 실험 35 끝"
