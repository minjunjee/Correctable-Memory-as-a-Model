#!/bin/bash
# 기다릴 pid들이 끝나면 명령 파일의 줄을 차례로 돈다. 줄마다 "로그이름<TAB>명령".
# 사용: nohup bash run_chain.sh <GPU UUID> <명령 파일> <기다릴 pid...> > logs/chain_<이름>.log 2>&1 &
cd "$(dirname "$0")"
G=$1; F=$2; shift 2
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 10; done; done
while IFS=$'\t' read -r name cmd; do
  [ -z "$name" ] && continue
  echo "$(TZ=Asia/Seoul date '+%H:%M') $name 시작"
  bash -c "$cmd" > "logs/$name.log" 2>&1
  rc=$?   # $(date)가 $?를 덮어쓰기 전에 받는다
  echo "$(TZ=Asia/Seoul date '+%H:%M') $name 끝 (rc=$rc)"
done < "$F"
