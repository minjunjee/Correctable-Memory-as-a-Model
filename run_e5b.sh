#!/bin/bash
# 실험 20 v6.2: 표 6의 7B 빈칸(k = 2, 4)을 채운다. GPU 7. docs/exp20-targeted-questions.md
# 옵티마이저(Adafactor)와 batch는 v6.1과 같다. activation checkpointing만 끈다(같은 gradient를 다시 계산하지 않고 저장할 뿐이라 결과는 같고 약 25% 빠르다).
# 메모리가 모자라 실패하면 같은 실행을 checkpointing을 켜고 다시 돈다. 순서: k2 s0, k4 s0, k2 s1, k4 s1 (시간이 모자라도 seed 0은 남게).
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
ts() { TZ=Asia/Seoul date '+%H:%M'; }
for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 30; done; done
echo "$(ts) v6.2 시작"
for job in "k2 0" "k4 0" "k2 1" "k4 1"; do
  set -- $job; c=$1; s=$2; n=exp20_q7b_${c}_s$s
  MEM_OPTIM=adafactor .venv/bin/python exp20_targets.py train --cond $c --seed $s --memory Qwen/Qwen2.5-7B-Instruct --max_tokens 2048 > logs/$n.log 2>&1
  rc=$?; echo "$(ts) $n 끝 rc=$rc (checkpointing 끔)"
  if [ $rc -ne 0 ] && grep -q "OutOfMemory" logs/$n.log; then
    mv logs/$n.log logs/${n}_oom.log
    MEM_OPTIM=adafactor MEM_GC=1 .venv/bin/python exp20_targets.py train --cond $c --seed $s --memory Qwen/Qwen2.5-7B-Instruct --max_tokens 2048 > logs/$n.log 2>&1
    rc=$?; echo "$(ts) $n 끝 rc=$rc (checkpointing 켬)"
  fi
done
echo "$(ts) v6.2 끝"
