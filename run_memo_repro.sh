#!/bin/bash
# MeMo의 MuSiQue 평가를 논문과 같은 조건으로 다시 돌린다.
# MeMo의 공개 코드(third_party/MeMo, commit a679d32)의 평가 스크립트를 고치지 않고 그대로 부른다.
# 인자와 온도는 그쪽의 evaluation_pipeline/structured_multi_turn/eval_msq_trng_structured_multi_step.sh와 같다.
# 이 서버에 맞춰 바꾼 것은 셋이다: GPU를 UUID로 지정, conda 대신 venv_memo, 묻는 모델의 --max-model-len을 131072에서 65536으로.
# 마지막 것은 96GB GPU 한 장에 KV cache가 들어가게 하려는 것이고 계산 결과는 바꾸지 않는다(rope scaling 설정은 그대로 둔다).
#
# 반복 셋을 GPU 둘에 나눠 동시에 돌릴 수 있다. 환경 변수: G_LM, G_SM(GPU UUID), LM_PORT, SM_PORT, LM_GPU_FRAC, SM_GPU_FRAC,
# MAX_CONC(평가 코드가 묻는 모델에 동시에 보내는 요청 수. 기본은 평가 코드와 같은 100. 평가 코드에 요청당 120초 제한이 박혀 있어서,
# 이 서버에서는 요청이 그 안에 끝나도록 줄여야 한다. 보내는 순서만 바뀌고 계산은 같다),
# LM_EXTRA(vllm에 더 줄 인자. 두 장에 나눌 때는 --disable-custom-all-reduce를 준다. GPU 사이에 값을 더하는 방식만 바뀌고 결과는 같다),
# LM_TP(묻는 모델을 나눠 올릴 GPU 수. G_LM에 UUID를 쉼표로 이어 준다. MeMo의 원래 서버 스크립트는 2다), LM_MAX_LEN(묻는 모델이 받는 최대 길이. 계산은 바꾸지 않는다), SKIP_SM=1(이미 떠 있는 기억 모델 서버를 쓴다), RUN_IDS="1 3"(돌릴 반복 번호).
# 사용: bash run_memo_repro.sh <기억 모델의 경로> <이름> [문항 수=1000] [반복=3]
#   예: bash run_memo_repro.sh /data/.../snapshots/<hash> memo15 1000 3
cd "$(dirname "$0")"
ROOT=$(pwd -P)
SM_MODEL=$1; NAME=$2; NQ=${3:-1000}; NUM_RUNS=${4:-3}
D=/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
PY=$D/venv_memo/bin/python
MEMO=$D/third_party/MeMo
QNS=${QNS:-$D/data/memo/musique_questions_chunks_1000.jsonl}   # 다른 문항 파일을 쓰려면 QNS로 준다
OUT=$D/runs/exp14/repro/$NAME
LOG=$D/logs/exp14
mkdir -p "$OUT" "$LOG"

export HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
export VLLM_DISABLE_COMPILE_CACHE=1 CC=/usr/bin/gcc CXX=/usr/bin/g++
export XDG_CACHE_HOME=/data/minjun_dev/cache_memo          # vllm과 torch가 쓰는 cache를 홈이 아니라 /data에 둔다
export DEEPEVAL_TELEMETRY_OPT_OUT=YES WANDB_MODE=disabled   # 채점 패키지가 사용 통계를 바깥으로 보내지 않게 한다. 채점 결과와는 무관하다
set -a; . "$ROOT/.env"; set +a                               # OPENROUTER_API_KEY 등. 값은 출력하지 않는다

G_LM=${G_LM:-GPU-cff86157-308b-5bfb-7f38-3a9801628cf9}       # 물리 GPU 7
G_SM=${G_SM:-GPU-446f0d79-347a-62cb-f394-be4a9f8b410e}       # 물리 GPU 5
LM_PORT=${LM_PORT:-4225}; SM_PORT=${SM_PORT:-4224}
RUN_IDS=${RUN_IDS:-$(seq 1 $NUM_RUNS)}
LM_MODEL=Qwen/Qwen2.5-32B-Instruct

cleanup() { kill $LM_PID $SM_PID 2>/dev/null; wait $LM_PID $SM_PID 2>/dev/null; echo "서버를 내렸다"; }
trap cleanup EXIT

wait_port() {  # $1 포트, $2 서버 PID
  for i in $(seq 1 120); do
    curl -sf "http://localhost:$1/v1/models" > /dev/null 2>&1 && { echo "포트 $1 준비됨"; return 0; }
    kill -0 $2 2>/dev/null || { echo "포트 $1의 서버가 죽었다"; return 1; }
    sleep 10
  done
  echo "포트 $1이 20분 안에 뜨지 않았다"; return 1
}

# 기억 모델 서버를 먼저 띄우고 준비된 뒤에 묻는 모델을 띄운다. 같은 GPU에 올릴 때 메모리를 다투지 않게 하려는 것이다
if [ "${SKIP_SM:-0}" != 1 ]; then
  CUDA_VISIBLE_DEVICES=$G_SM $PY -m vllm.entrypoints.openai.api_server --host localhost --port $SM_PORT --trust-remote-code \
    --model "$SM_MODEL" --tensor-parallel-size 1 --dtype bfloat16 --served-model-name mem_model \
    --max_model_len 32678 --gpu-memory-utilization ${SM_GPU_FRAC:-0.30} > $LOG/vllm_sm_$NAME.log 2>&1 &
  SM_PID=$!
  wait_port $SM_PORT $SM_PID || exit 1
fi
if [ "${SKIP_LM:-0}" != 1 ]; then
  CUDA_VISIBLE_DEVICES=$G_LM $PY -m vllm.entrypoints.openai.api_server --host localhost --port $LM_PORT --trust-remote-code \
    --model $LM_MODEL --tensor-parallel-size ${LM_TP:-1} --dtype bfloat16 --served-model-name qwen2_5_32b \
    --max-model-len ${LM_MAX_LEN:-65536} --gpu-memory-utilization ${LM_GPU_FRAC:-0.93} ${LM_EXTRA:-} \
    --rope-scaling '{"type":"yarn","factor":4.0,"original_max_position_embeddings":32768}' > $LOG/vllm_lm_$LM_PORT.log 2>&1 &
  LM_PID=$!
fi
if [ "${SKIP_LM:-0}" != 1 ]; then wait_port $LM_PORT $LM_PID || exit 1; fi
# 다른 실행이 띄운 서버를 쓸 때는 포트가 열릴 때까지 기다린다
for port in $LM_PORT $SM_PORT; do until curl -sf "http://localhost:$port/v1/models" > /dev/null 2>&1; do sleep 10; done; done

cd $MEMO/evaluation_pipeline/structured_multi_turn
for RUN in $RUN_IDS; do
  echo "$(TZ=Asia/Seoul date '+%H:%M') $NAME 반복 $RUN/$NUM_RUNS 시작"
  $PY eval_msq_trng_structured_multi_step.py \
    --lm_port $LM_PORT --sm_port $SM_PORT --msq_qns_path $QNS --max_num_questions $NQ \
    --output_path $OUT/${NAME}_q${NQ}_run${RUN}.json \
    --max_entity_turns 7 --max_answer_turns 8 --dead_end_threshold 3 \
    --lm_grounding_temperature 0.4 --sm_grounding_temperature 0.1 \
    --lm_entity_temperature 0.4 --sm_entity_temperature 0.1 \
    --lm_answer_temperature 1.0 --sm_answer_temperature 0.3 --lm_final_temperature 0.3 --max_concurrent ${MAX_CONC:-100} \
    > $LOG/repro_${NAME}_q${NQ}_run${RUN}.log 2>&1
  echo "$(TZ=Asia/Seoul date '+%H:%M') $NAME 반복 $RUN 끝 (exit $?)"
  tail -5 $LOG/repro_${NAME}_q${NQ}_run${RUN}.log | cut -c1-300
done
