#!/bin/bash
# 실험 31: 속성 이름 질문으로 HoH-QA 전체 체계. GPU 7만 쓴다(사용자 지시). docs/exp31-attr-hoh.md
# 최적화(bench_exp31.py, 12월 4일 04:5x KST): 9B 생성 batch 192(48보다 1.66배 빠름), 학습은 fused AdamW(step 133.7 -> 109.3ms)
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
export CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
ts() { TZ=Asia/Seoul date '+%H:%M'; }
step() { name=$1; shift; "$@" > logs/exp31/$name.log 2>&1; rc=$?; echo "$(ts) $name 끝 rc=$rc"; [ $rc -eq 0 ] || { echo "$(ts) 실패로 멈춤"; exit 1; }; }
echo "$(ts) 실험 31 시작"
mkdir -p runs/exp17a
ln -sfn ../exp17/facts.jsonl runs/exp17a/facts.jsonl
for m in 0 1 2 3 4 5 6; do ln -sfn ../exp17/preds_read_append_r9B_test_m$m.jsonl runs/exp17a/preds_read_append_r9B_test_m$m.jsonl; done
[ -s runs/exp17a/qa.jsonl ] || step gen env GEN_BS=192 .venv/bin/python exp31_attr.py
[ -s ckpt/exp17a/k0.pt ] || step k0 env EXP17_SUFFIX=a MEM_FUSED=1 .venv/bin/python exp17_hoh.py k0
for s in 0 1 2; do
  n=ft_s0.5_test_readappend_seed$s
  step stream_s$s env EXP17_SUFFIX=a MEM_FUSED=1 .venv/bin/python exp17_hoh.py stream --method ft --scale 0.5 --seed $s --split test --read_eval none --name $n
  step agree_s$s env EXP17_SUFFIX=a .venv/bin/python exp17_agree.py $n --full --split test --months 6 --rule agree --read_pfx read_append_r9B_test --out_tag _r9B
done
step hint env EXP17_SUFFIX=a .venv/bin/python exp30_hint.py --mem "ft_s0.5_test_readappend_seed{s}" --seeds 0,1,2
echo "$(ts) 실험 31 끝"
