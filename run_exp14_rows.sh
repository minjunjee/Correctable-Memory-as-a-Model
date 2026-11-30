#!/bin/bash
# 실험 14의 판정용 실행: 우리 기억 모델들을 MeMo의 평가 코드(논문과 같은 조건)에 올린다.
# 재현의 반복 2가 끝나기를 기다렸다가, 재현 실행과 그 서버를 내리고, 32B 서버를 새로 띄워 행을 차례로 돌린다.
# 문항은 짝수 번째 500개, 반복은 한 번, 동시 요청은 50개다. 기억 모델은 serve_memory.py가 GPU 6에서 답한다.
# 사용: nohup bash run_exp14_rows.sh "<이름>|<serve_memory.py에 줄 인자>" ... > logs/exp14/rows.log 2>&1 &
cd "$(dirname "$0")"
ROOT=$(pwd -P)
D=/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
PY=$D/venv_memo/bin/python
MEMO=$D/third_party/MeMo
QNS=$D/data/memo/musique_questions_chunks_500_even.jsonl
NQ=500
LOG=$D/logs/exp14
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e; G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
export HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 VLLM_DISABLE_COMPILE_CACHE=1 CC=/usr/bin/gcc CXX=/usr/bin/g++
export XDG_CACHE_HOME=/data/minjun_dev/cache_memo DEEPEVAL_TELEMETRY_OPT_OUT=YES WANDB_MODE=disabled
set -a; . "$ROOT/.env"; set +a
now() { TZ=Asia/Seoul date '+%H:%M'; }
ready() { curl -sf "http://localhost:$1/v1/models" > /dev/null 2>&1; }
mine() { ps -u "$(id -u)" -o pid,cmd | grep -E "$1" | grep -v grep | awk '{print $1}'; }

if [ "${SKIP_WAIT:-0}" != 1 ]; then
  until [ -e $D/runs/exp14/repro/memo15/memo15_q1000_run2deepeval_summary.json ]; do sleep 20; done
  echo "$(now) 재현의 반복 2가 끝났다. 재현 실행과 서버를 내린다"
  for pat in "run_memo_repro.sh" "eval_msq_trng_structured_multi_step.py" "vllm.entrypoints.openai.api_server"; do
    for pid in $(mine "$pat"); do kill $pid 2>/dev/null; done
  done
  sleep 25
fi

if ! ready 4225; then
  CUDA_VISIBLE_DEVICES="$G7,$G5" nohup $PY -m vllm.entrypoints.openai.api_server --host localhost --port 4225 --trust-remote-code \
    --model Qwen/Qwen2.5-32B-Instruct --tensor-parallel-size 2 --dtype bfloat16 --served-model-name qwen2_5_32b \
    --max-model-len 65536 --gpu-memory-utilization 0.90 --disable-custom-all-reduce \
    --rope-scaling '{"type":"yarn","factor":4.0,"original_max_position_embeddings":32768}' > $LOG/vllm_lm_rows.log 2>&1 &
  for i in $(seq 1 90); do ready 4225 && break; sleep 10; done
fi
ready 4225 || { echo "$(now) 32B 서버가 뜨지 않았다"; exit 1; }
echo "$(now) 32B 서버 준비됨"

for spec in "$@"; do
  NAME=${spec%%|*}; ARGS=${spec#*|}
  OUT=$D/runs/exp14/repro/$NAME; mkdir -p $OUT
  if [ -e $OUT/${NAME}_q${NQ}_run1deepeval_summary.json ]; then echo "$(now) $NAME 은 이미 있다"; continue; fi
  for pid in $(mine "serve_memory.py"); do kill $pid 2>/dev/null; done; sleep 3
  CUDA_VISIBLE_DEVICES=$G6 nohup $ROOT/.venv/bin/python $ROOT/serve_memory.py --port 4224 $ARGS > $LOG/serve_$NAME.log 2>&1 &
  for i in $(seq 1 60); do ready 4224 && break; sleep 5; done
  ready 4224 || { echo "$(now) $NAME: 기억 모델 서버가 뜨지 않았다"; tail -3 $LOG/serve_$NAME.log; continue; }
  echo "$(now) $NAME 시작 ($ARGS)"
  ( cd $MEMO/evaluation_pipeline/structured_multi_turn && $PY eval_msq_trng_structured_multi_step.py \
      --lm_port 4225 --sm_port 4224 --msq_qns_path $QNS --max_num_questions $NQ \
      --output_path $OUT/${NAME}_q${NQ}_run1.json \
      --max_entity_turns 7 --max_answer_turns 8 --dead_end_threshold 3 \
      --lm_grounding_temperature 0.4 --sm_grounding_temperature 0.1 \
      --lm_entity_temperature 0.4 --sm_entity_temperature 0.1 \
      --lm_answer_temperature 1.0 --sm_answer_temperature 0.3 --lm_final_temperature 0.3 --max_concurrent 50 \
      > $LOG/repro_${NAME}_q${NQ}_run1.log 2>&1 )
  echo "$(now) $NAME 끝: $(grep -o 'Correctness \[GEval\]: [0-9.]*% pass rate' $LOG/repro_${NAME}_q${NQ}_run1.log | tail -1) | 기억 서버 통계 $(curl -s localhost:4224/stats)"
done
for pid in $(mine "serve_memory.py"); do kill $pid 2>/dev/null; done
echo "$(now) 행이 모두 끝났다. 32B 서버는 띄워 둔다"
