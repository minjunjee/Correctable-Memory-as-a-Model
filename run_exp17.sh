#!/bin/bash
# 실험 17 실행 (12월 2일 01:15 KST). 9B 질문 조각이 다 나오면: 합치기 -> 아주 작은 시험 -> 정식 처음 기억(GPU 6), 작은 처음 기억과 문 열기 조건(GPU 7), 학습 없는 세 행(GPU 5).
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e; G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
P=".venv/bin/python exp17_hoh.py"; L=logs/exp17
now() { TZ=Asia/Seoul date '+%H:%M'; }
until grep -q "genqa done" $L/genqa0.log 2>/dev/null && grep -q "genqa done" $L/genqa1.log 2>/dev/null; do sleep 20; done
$P merge_qa --nshard 2 > $L/merge_qa.log 2>&1 || { echo "$(now) merge 실패"; exit 1; }
echo "$(now) $(tail -1 $L/merge_qa.log)"
# 아주 작은 시험: 모든 단계가 끝까지 도는지 (GPU 7)
export CUDA_VISIBLE_DEVICES=$G7
( set -e
  $P k0 --tiny --epochs 1
  for m in none mix ft uniform; do $P stream --tiny --months 2 --method $m --both_splits; done
  for st in current append oracle; do $P read --tiny --months 2 --store $st; done
  $P retrain --tiny --months 2 --epochs 1 ) > $L/tiny.log 2>&1 || { echo "$(now) 아주 작은 시험 실패: $(grep -m1 -E 'Error|Traceback' $L/tiny.log)"; exit 1; }
echo "$(now) 아주 작은 시험 통과"
# 정식 처음 기억 (GPU 6)
CUDA_VISIBLE_DEVICES=$G6 nohup $P k0 > $L/k0.log 2>&1 &
# 학습 없는 세 행 (GPU 5, EvolvingQA 사전 시험이 끝나면)
( until ! pgrep -u "$(id -u)" -f "exp16_evolving.py (k0|stream) --pilot" > /dev/null; do sleep 30; done
  for st in current append oracle; do CUDA_VISIBLE_DEVICES=$G5 $P read --store $st > $L/read_$st.log 2>&1; done
  echo "$(now) 학습 없는 세 행 끝" ) &
# 작은 처음 기억과 문 열기 조건 (GPU 7)
$P k0 --small > $L/k0_small.log 2>&1 && echo "$(now) 작은 처음 기억 끝"
for cfg in "none 1" "mix 1" "mix 0.5" "mix 0.25" "uniform 1" "ft 1"; do set -- $cfg
  $P stream --small --months 2 --method $1 --scale $2 > $L/gate_$1_s$2.log 2>&1; echo "$(now) 문 열기 $1 s$2 끝"
done
wait
echo "$(now) run_exp17 끝"
