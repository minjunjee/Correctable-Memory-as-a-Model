#!/bin/bash
# 실험 13의 판정용 실행 전체. 사용: nohup bash run_exp13_test.sh &
cd "$(dirname "$0")"
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e; G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
L=logs/exp13
py() { gpu=$1; shift; CUDA_VISIBLE_DEVICES=$gpu .venv/bin/python exp13_factcons.py "$@"; }
waitfor() { until [ -e "$1" ]; do sleep 20; done; }
# GPU 5, 줄 1: 32K의 질문 만들기, 그다음 잠 둘
( py $G5 genqa --size 32k; py $G5 sleep --size 32k --mode end; py $G5 sleep --size 32k --mode inc ) > $L/q5a.log 2>&1 &
# GPU 5, 줄 2: 6K의 나머지 잠, 그다음 32K의 잠 하나
( waitfor runs/exp13/sleep_sleep-end_6k.json
  for m in inc inc_noreplay end_all; do py $G5 sleep --size 6k --mode $m; done
  waitfor runs/exp13/qa_32k.jsonl; py $G5 sleep --size 32k --mode end_all ) > $L/q5b.log 2>&1 &
# GPU 6: 32K의 답하기 전부, 그다음 대체 판정이 필요 없는 64K와 262K의 비교군, 그다음 32K의 잠 하나
( bash run_exp13_rows.sh $G6 32k store chain_rag rag9 rag08 store9 store_oracle chain_store9 lc08 lc9
  bash run_exp13_rows.sh $G6 64k chain_rag rag9 rag08 lc08
  bash run_exp13_rows.sh $G6 262k chain_rag rag9 rag08
  waitfor runs/exp13/qa_32k.jsonl; py $G6 sleep --size 32k --mode inc_noreplay
  bash run_exp13_rows.sh $G6 64k lc9 ) > $L/q6.log 2>&1 &
# GPU 7: 대체 판정이 끝나는 대로 64K와 262K의 저장소 행
( waitfor runs/exp13/gate_64k.json; bash run_exp13_rows.sh $G7 64k store store_oracle store9 chain_store9
  waitfor runs/exp13/gate_262k.json; bash run_exp13_rows.sh $G7 262k store store_oracle store9 chain_store9 ) > $L/q7.log 2>&1 &
wait
