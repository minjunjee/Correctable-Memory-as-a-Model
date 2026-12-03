#!/bin/bash
# E1 ~ E3이 끝나면 실험 28(E4)을 다시 돌리고, 그다음 7B 기억(E5)을 GPU마다 돌린다.
cd "$(dirname "$0")"
w() { for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 15; done; done; }
w "$@"
bash run_exp28.sh > logs/exp28/run.log 2>&1
bash run_chain.sh GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419 runs/queue_mine/q7b_s0.tsv > logs/chain_q7b_s0.log 2>&1 &
bash run_chain.sh GPU-cff86157-308b-5bfb-7f38-3a9801628cf9 runs/queue_mine/q7b_s1.tsv > logs/chain_q7b_s1.log 2>&1 &
wait
