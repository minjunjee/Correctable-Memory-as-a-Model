#!/bin/bash
# 실험 14의 판정용 실행 2: run_exp14_rows.sh가 끝난 뒤, 떠 있는 32B 서버(4225)를 그대로 써서 행을 더 돌린다.
# run_exp14_rows.sh와 다른 점은 반복 번호를 줄 수 있다는 것 하나다. 같은 행을 여러 번 돌려 반복 사이의 흔들림을 본다.
# 사용: nohup bash run_exp14_rows2.sh "<이름>|<반복 번호>|<serve_memory.py에 줄 인자>" ... >> logs/exp14/rows.log 2>&1 &
# WAIT_PID를 주면 그 process가 끝날 때까지 기다렸다가 시작한다.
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
set -a; . "$ROOT/.env"; set +a
now() { TZ=Asia/Seoul date '+%H:%M'; }
ready() { curl -sf "http://localhost:$1/v1/models" > /dev/null 2>&1; }
mine() { ps -u "$(id -u)" -o pid,cmd | grep -E "$1" | grep -v grep | awk '{print $1}'; }

if [ -n "$WAIT_PID" ]; then while kill -0 "$WAIT_PID" 2>/dev/null; do sleep 15; done; fi
ready 4225 || { echo "$(now) 32B 서버가 떠 있지 않다"; exit 1; }

for spec in "$@"; do
  NAME=${spec%%|*}; REST=${spec#*|}; R=${REST%%|*}; ARGS=${REST#*|}
  OUT=$D/runs/exp14/repro/$NAME; mkdir -p $OUT
  if [ -e $OUT/${NAME}_q${NQ}_run${R}deepeval_summary.json ]; then echo "$(now) $NAME 반복 $R 은 이미 있다"; continue; fi
  for pid in $(mine "serve_memory.py"); do kill $pid 2>/dev/null; done; sleep 3
  CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G6 nohup $ROOT/.venv/bin/python $ROOT/serve_memory.py --port 4224 $ARGS > $LOG/serve_${NAME}_run${R}.log 2>&1 &
  for i in $(seq 1 60); do ready 4224 && break; sleep 5; done
  ready 4224 || { echo "$(now) $NAME: 기억 모델 서버가 뜨지 않았다"; tail -3 $LOG/serve_${NAME}_run${R}.log; continue; }
  echo "$(now) $NAME 반복 $R 시작 ($ARGS)"
  ( cd $MEMO/evaluation_pipeline/structured_multi_turn && $PY eval_msq_trng_structured_multi_step.py \
      --lm_port 4225 --sm_port 4224 --msq_qns_path $QNS --max_num_questions $NQ \
      --output_path $OUT/${NAME}_q${NQ}_run${R}.json \
      --max_entity_turns 7 --max_answer_turns 8 --dead_end_threshold 3 \
      --lm_grounding_temperature 0.4 --sm_grounding_temperature 0.1 \
      --lm_entity_temperature 0.4 --sm_entity_temperature 0.1 \
      --lm_answer_temperature 1.0 --sm_answer_temperature 0.3 --lm_final_temperature 0.3 --max_concurrent 50 \
      > $LOG/repro_${NAME}_q${NQ}_run${R}.log 2>&1 )
  echo "$(now) $NAME 반복 $R 끝: $(grep -o 'Correctness \[GEval\]: [0-9.]*% pass rate' $LOG/repro_${NAME}_q${NQ}_run${R}.log | tail -1) | 기억 서버 통계 $(curl -s localhost:4224/stats)"
done
for pid in $(mine "serve_memory.py"); do kill $pid 2>/dev/null; done
echo "$(now) 행이 모두 끝났다. 32B 서버는 띄워 둔다"
