#!/bin/bash
# run_exp14_rows2.sh로 이미 시작한 행 하나를 지켜본다: 답 기록이 저장된 뒤 Gemini 채점이 오류를 내면 평가를 내리고, 32B로 임시 채점한다.
# 사용: nohup bash watch_judge.sh <이름> <반복 번호> >> logs/exp14/rows.log 2>&1 &
cd "$(dirname "$0")"
ROOT=$(pwd -P)
D=/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
NAME=$1; R=$2
TR=$D/runs/exp14/repro/$NAME/${NAME}_q500_run${R}.json; EL=$D/logs/exp14/repro_${NAME}_q500_run${R}.log
SUM=$D/runs/exp14/repro/$NAME/${NAME}_q500_run${R}deepeval_summary.json
now() { TZ=Asia/Seoul date '+%H:%M'; }
until [ -e $TR ]; do sleep 10; done
for i in $(seq 1 30); do
  sleep 10
  if grep -q "Error in Judge" $EL; then
    for pid in $(ps -u "$(id -u)" -o pid,cmd | grep "eval_msq_trng_structured_multi_step.py" | grep "${NAME}_q500_run${R}.json" | grep -v grep | awk '{print $1}'); do kill $pid 2>/dev/null; done
    sleep 3; [ -e $SUM ] && mv $SUM $SUM.invalid
    echo "$(now) $NAME 반복 $R: Gemini 채점이 막혀 있다 (OpenRouter 402). 답 기록은 저장됐다"
    break
  fi
  [ -e $SUM ] && break
done
mkdir -p $D/runs/exp14/repro_local/$NAME; cp $TR $D/runs/exp14/repro_local/$NAME/
bash $ROOT/judge_local.sh $D/runs/exp14/repro_local/$NAME/${NAME}_q500_run${R}.json
