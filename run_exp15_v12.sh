#!/bin/bash
# 실험 15 v1.2: 바뀌는 사실의 몫을 늘린다. 편집 3,000개(세상 사실의 49%가 바뀜)와 6,334개(62%)에서 v1.0의 주요 행을 다시 돌린다.
# 편집 1,000개(26%)는 v1.0의 값을 쓴다. 편집 100개(4%)는 시간 때문에 뺐다.
# v1.0의 학습이 끝난 GPU부터 차례로 쓴다.
#   GPU 5: (editonly가 끝나면) world e3000 -> ours e3000 -> samecost e3000 -> retrain e3000
#   GPU 6: (ours가 끝나면)     world e6334 -> ours e6334 -> samecost e6334
#   GPU 7: (samecost가 끝나면) retrain e6334
# 사용: nohup bash run_exp15_v12.sh >> logs/exp15/run.log 2>&1 &
cd "$(dirname "$0")"
ROOT=$(pwd -P)
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e; G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
set -a; . "$ROOT/.env"; set +a
PY=$ROOT/.venv/bin/python
L=logs/exp15
now() { TZ=Asia/Seoul date '+%H:%M'; }
tr() { CUDA_VISIBLE_DEVICES=$1 $PY exp15_mquake.py train --edit_num $2 --mode $3 > $L/train_e$2_$3.log 2>&1; echo "$(now) train e$2 $3: $(tail -1 $L/train_e$2_$3.log | cut -c1-200)"; }
ev() { CUDA_VISIBLE_DEVICES=$1 $PY exp15_mquake.py eval --edit_num $2 --model $3 > $L/eval_e$2_$3.log 2>&1; echo "$(now) eval e$2 $3: $(grep -o 'eval done.*' $L/eval_e$2_$3.log | cut -c1-300)"; }
waitf() { until [ -e "$1" ]; do sleep 30; done; sleep 30; }
(
  waitf runs/exp15/train_editonly.json
  tr $G5 3000 world; ev $G5 3000 world &
  tr $G5 3000 ours; ev $G5 3000 ours &
  tr $G5 3000 samecost; ev $G5 3000 samecost &
  tr $G5 3000 retrain; ev $G5 3000 retrain
  wait
) &
(
  waitf runs/exp15/train_ours.json
  tr $G6 6334 world; ev $G6 6334 world &
  tr $G6 6334 ours; ev $G6 6334 ours &
  tr $G6 6334 samecost; ev $G6 6334 samecost
  wait
) &
(
  waitf runs/exp15/train_samecost.json
  tr $G7 6334 retrain; ev $G7 6334 retrain
) &
wait
echo "$(now) v1.2 끝"
