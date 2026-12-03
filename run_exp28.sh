#!/bin/bash
# 실험 28: HoH 처음 기억 x 갱신 질문 엇갈림. 사용: nohup bash run_exp28.sh [기다릴 pid...] > logs/exp28/run.log 2>&1 &
# 첫 실행(17:16)은 같은 GPU의 Qwen2.5 학습과 겹쳐 OOM으로 죽었다(logs/exp28/first_oom/). 앞 작업이 끝난 뒤 다시 돈다.
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
ts() { TZ=Asia/Seoul date '+%H:%M'; }
for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 15; done; done
arm() {   # $1 접미, $2 GPU
  for s in 0 1 2; do
    n=ft_s0.5_test_readappend_seed$s
    EXP17_SUFFIX=$1 CUDA_VISIBLE_DEVICES=$2 .venv/bin/python exp17_hoh.py stream --method ft --scale 0.5 --seed $s --split test --read_eval append --name $n > logs/exp28/stream_$1_s$s.log 2>&1
    rc=$?; echo "$(ts) $1 seed $s stream 끝 rc=$rc"   # rc를 먼저 받는다($(ts)가 $?를 덮어쓰던 버그)
    [ $rc -ne 0 ] && continue
    EXP17_SUFFIX=$1 CUDA_VISIBLE_DEVICES="" .venv/bin/python exp17_agree.py $n --full --split test --months 6 --rule agree --read_pfx read_append_r9B_test --out_tag _r9B > logs/exp28/agree_$1_s$s.log 2>&1
    rc=$?; echo "$(ts) $1 seed $s 규칙 끝 rc=$rc"
  done
}
arm xtu $G6 &
arm xut $G7 &
wait
echo "$(ts) 실험 28 끝"
