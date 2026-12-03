#!/bin/bash
# 실험 28 규칙 단계 다시 돌리기. run_exp28.sh가 규칙 단계에 GPU를 주지 않아(CUDA_VISIBLE_DEVICES="") BM25가 CUDA를 못 찾고 죽었다(18:06).
# 학습(stream)은 정상이라, 각 stream이 끝나기를 기다렸다가 같은 GPU에서 규칙 단계만 돈다.
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
ts() { TZ=Asia/Seoul date '+%H:%M'; }
arm() {
  for s in 0 1 2; do
    n=ft_s0.5_test_readappend_seed$s
    until grep -q "stream done $n" logs/exp28/stream_$1_s$s.log 2>/dev/null; do sleep 30; done
    EXP17_SUFFIX=$1 CUDA_VISIBLE_DEVICES=$2 .venv/bin/python exp17_agree.py $n --full --split test --months 6 --rule agree --read_pfx read_append_r9B_test --out_tag _r9B > logs/exp28/agree_$1_s$s.log 2>&1
    rc=$?; echo "$(ts) $1 seed $s 규칙(다시) 끝 rc=$rc"
  done
}
arm xtu $G6 &
arm xut $G7 &
wait
echo "$(ts) 실험 28 규칙(다시) 끝"
