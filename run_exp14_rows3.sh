#!/bin/bash
# 실험 14의 판정용 실행 3: run_exp14_rows2.sh에, 채점이 막혔을 때의 처리를 더한 것.
# 12월 1일 10:40 KST부터 OpenRouter가 402(잔액 없음)를 돌려줘서 Gemini 채점이 되지 않는다. 평가 코드는 답 기록을 먼저 저장하고 채점하므로,
#   - 답 기록이 저장된 뒤 채점 오류가 보이면 평가를 내린다 (기록은 runs/exp14/repro/ 에 남고, 잔액이 생기면 --eval_only로 Gemini 채점만 다시 한다)
#   - 기록을 runs/exp14/repro_local/ 에 복사해 떠 있는 32B로 임시 채점한다 (judge_local.sh)
# 채점이 정상으로 끝나면(잔액이 생겼으면) Gemini의 결과가 그대로 남고, 임시 채점도 같이 한다.
# 인자에 든 checkpoint 파일이 아직 없으면 생길 때까지 기다린다.
# 사용: WAIT_PID=<앞 실행의 pid> nohup bash run_exp14_rows3.sh "<이름>|<반복 번호>|<serve_memory.py에 줄 인자>" ... >> logs/exp14/rows.log 2>&1 &
cd "$(dirname "$0")"
ROOT=$(pwd -P)
D=/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
PY=$D/venv_memo/bin/python
MEMO=$D/third_party/MeMo
QNS=$D/data/memo/musique_questions_chunks_500_even.jsonl
NQ=500
LOG=$D/logs/exp14
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419
export HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
export XDG_CACHE_HOME=/data/minjun_dev/cache_memo DEEPEVAL_TELEMETRY_OPT_OUT=YES WANDB_MODE=disabled
now() { TZ=Asia/Seoul date '+%H:%M'; }
ready() { curl -sf "http://localhost:$1/v1/models" > /dev/null 2>&1; }
mine() { ps -u "$(id -u)" -o pid,cmd | grep -E "$1" | grep -v grep | awk '{print $1}'; }
probe() { curl -sf --max-time 100 -o /dev/null -X POST "http://localhost:4224/v1/chat/completions" -H 'Content-Type: application/json' \
  -d '{"model":"mem_model","messages":[{"role":"user","content":"Answer this question: Who wrote Hamlet?\n\n    IMPORTANT: x"}],"temperature":0.1,"max_tokens":32}'; }

if [ -n "$WAIT_PID" ]; then while kill -0 "$WAIT_PID" 2>/dev/null; do sleep 15; done; fi
if [ -n "$WAIT_FILE" ]; then until [ -e "$WAIT_FILE" ]; do sleep 10; done; fi
ready 4225 || { echo "$(now) 32B 서버가 떠 있지 않다"; exit 1; }

for spec in "$@"; do
  NAME=${spec%%|*}; REST=${spec#*|}; R=${REST%%|*}; ARGS=${REST#*|}
  OUT=$D/runs/exp14/repro/$NAME; LOC=$D/runs/exp14/repro_local/$NAME; mkdir -p $OUT $LOC
  TR=$OUT/${NAME}_q${NQ}_run${R}.json; EL=$LOG/repro_${NAME}_q${NQ}_run${R}.log
  if [ -e $TR ]; then echo "$(now) $NAME 반복 $R 의 답 기록이 이미 있다"; continue; fi
  for w in $ARGS; do case "$w" in ckpt/*.pt) until [ -e "$ROOT/$w" ]; do sleep 20; done; sleep 45;; esac; done
  for try in 1 2; do
    for pid in $(mine "serve_memory.py"); do kill $pid 2>/dev/null; done; sleep 3
    CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G6 nohup $ROOT/.venv/bin/python $ROOT/serve_memory.py --port 4224 $ARGS > $LOG/serve_${NAME}_run${R}.log 2>&1 &
    for i in $(seq 1 60); do ready 4224 && break; sleep 5; done
    ready 4224 || { echo "$(now) $NAME: 기억 모델 서버가 뜨지 않았다"; tail -3 $LOG/serve_${NAME}_run${R}.log; continue; }
    echo "$(now) $NAME 반복 $R 시작, 시도 $try ($ARGS)"
    ( set -a; . "$ROOT/.env"; set +a
      cd $MEMO/evaluation_pipeline/structured_multi_turn && exec $PY eval_msq_trng_structured_multi_step.py \
        --lm_port 4225 --sm_port 4224 --msq_qns_path $QNS --max_num_questions $NQ --output_path $TR \
        --max_entity_turns 7 --max_answer_turns 8 --dead_end_threshold 3 \
        --lm_grounding_temperature 0.4 --sm_grounding_temperature 0.1 \
        --lm_entity_temperature 0.4 --sm_entity_temperature 0.1 \
        --lm_answer_temperature 1.0 --sm_answer_temperature 0.3 --lm_final_temperature 0.3 --max_concurrent 50 \
        > $EL 2>&1 ) &
    EV=$!
    DEAD=0
    while kill -0 $EV 2>/dev/null; do
      sleep 30
      kill -0 $EV 2>/dev/null || break
      if [ -e $TR ]; then   # 답 생성은 끝났고 채점 중이다. 채점 오류가 보이면 평가를 내린다
        if grep -q "Error in Judge" $EL; then kill $EV 2>/dev/null; sleep 3; echo "$(now) $NAME 반복 $R: Gemini 채점이 막혀 있다 (OpenRouter 402). 답 기록은 저장됐다"; break; fi
        continue
      fi
      if ! probe && ! probe; then DEAD=1; break; fi
    done
    if [ $DEAD = 1 ]; then
      kill $EV 2>/dev/null; sleep 5
      mv $EL $LOG/repro_${NAME}_q${NQ}_run${R}_broken_try${try}.log
      echo "$(now) $NAME 반복 $R: 기억 서버가 답하지 않아 실행을 내렸다 (시도 $try)"; tail -2 $LOG/serve_${NAME}_run${R}.log | cut -c1-200
      continue
    fi
    wait $EV 2>/dev/null
    SUM=$OUT/${NAME}_q${NQ}_run${R}deepeval_summary.json   # 채점 오류가 난 채로 요약이 쓰였으면 믿을 수 없으므로 치운다
    if [ -e $SUM ] && grep -q "Error in Judge" $EL; then mv $SUM $SUM.invalid; fi
    echo "$(now) $NAME 반복 $R 의 답 생성 끝: Gemini 채점 $(grep -o 'Correctness \[GEval\]: [0-9.]*% pass rate' $EL | tail -1) | 시간 초과 $(grep -c 'Request timed out' $EL) | 기억 서버 통계 $(curl -s --max-time 10 localhost:4224/stats)"
    if [ -e $TR ]; then cp $TR $LOC/; bash $ROOT/judge_local.sh $LOC/${NAME}_q${NQ}_run${R}.json; fi
    break
  done
done
for pid in $(mine "serve_memory.py"); do kill $pid 2>/dev/null; done
echo "$(now) 행이 모두 끝났다. 32B 서버는 띄워 둔다"
