#!/bin/bash
# 실험 14의 다른 조건: 묻는 모델을 Claude Haiku 5.5로 바꾸고, 여러 행을 한꺼번에 돌린다.
# 묻는 모델의 요청은 serve_claude_lm.py --batch가 모아서 Message Batches API로 보낸다. 이 계정은 Messages API로는 동시에 25개쯤만 받아 주는데
# (12월 1일에 잰 값), 묶어 보내면 그 한도에 걸리지 않고 값이 절반이다. 묶음 하나가 돌아오는 데 1분 반에서 2분쯤 걸리므로,
# 평가 코드는 제한 시간만 120초에서 7,200초로 늘린 사본(eval_msq_trng_structured_multi_step_longtimeout.py)을 쓴다. 그 밖에는 같다.
# 행마다 기억 서버를 따로 띄우고(주소와 GPU를 행마다 준다) 평가를 동시에 시작한다. 답 기록은 runs/exp14/<SUB>/<이름>/ 에 쓴다.
# 다 끝나면 Claude Haiku 5.5로 차례로 채점한다(judge_claude.py --same_dir).
# 환경 변수: BUDGET(달러. 넘으면 다 내린다), SUB(기본 hk), NQ(기본 500), CONC(행마다 동시에 돌릴 문항 수. 기본 500), THINKING(adaptive가 기본)
# 사용: BUDGET=60 nohup bash run_exp14_hk_batch.sh "<이름>|<반복>|<shim 또는 vllm>|<GPU의 UUID 또는 cpu>|<기억 서버의 port>|<serve_memory.py에 줄 인자>" ... > logs/exp14/hk_batch.log 2>&1 &
cd "$(dirname "$0")"
ROOT=$(pwd -P)
D=/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
PY=$D/venv_memo/bin/python
MEMO=$D/third_party/MeMo
QNS=${QNS:-$D/data/memo/musique_questions_chunks_500_even.jsonl}
NQ=${NQ:-500}; CONC=${CONC:-500}; SUB=${SUB:-hk}
LOG=$D/logs/exp14
SM_MODEL=/data/minjun_dev/hf_home/hub/models--Glow-AI--QWEN2.5-1.5b_instruct-MSQ1000_step1-5_with_N_neg_batchsize256_best_epoch/snapshots/48bc49c6d0dd992fa22d96de14b99c11351d6392
export HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 VLLM_DISABLE_COMPILE_CACHE=1 CC=/usr/bin/gcc CXX=/usr/bin/g++
export XDG_CACHE_HOME=/data/minjun_dev/cache_memo DEEPEVAL_TELEMETRY_OPT_OUT=YES WANDB_MODE=disabled
now() { TZ=Asia/Seoul date '+%H:%M'; }
ready() { curl -sf --max-time 5 "http://localhost:$1/v1/models" > /dev/null 2>&1; }
jget() { $PY -c "import json,sys; d=json.load(sys.stdin); print(d.get('$1'))" 2>/dev/null; }
lmstat() { curl -s --max-time 5 localhost:4225/stats | jget "$1"; }

if ! ready 4225; then
  ( set -a; . "$ROOT/.env"; set +a; exec $PY $ROOT/serve_claude_lm.py --port 4225 --budget ${BUDGET:-10} --thinking ${THINKING:-adaptive} --batch --window ${WINDOW:-12} ) > $LOG/claude_lm_batch.log 2>&1 &
  LMPID=$!
  for i in $(seq 1 20); do ready 4225 && break; sleep 2; done
fi
ready 4225 || { echo "$(now) Claude를 부르는 서버가 뜨지 않았다"; tail -3 $LOG/claude_lm_batch.log; exit 1; }
echo "$(now) 묻는 모델 서버 준비됨: $(curl -s localhost:4225/stats | cut -c1-200)"

declare -A SMPID EVPID TR EL PORT KIND STATE
NAMES=()
for spec in "$@"; do
  IFS='|' read -r NAME R K GPU P ARGS <<< "$spec"
  KEY="${NAME}_run${R}"
  OUT=$D/runs/exp14/$SUB/$NAME; mkdir -p $OUT
  TR[$KEY]=$OUT/${NAME}_q${NQ}_run${R}.json; EL[$KEY]=$LOG/${SUB}_${NAME}_q${NQ}_run${R}.log; PORT[$KEY]=$P; KIND[$KEY]=$K
  if [ -e ${TR[$KEY]} ]; then echo "$(now) $KEY 의 답 기록이 이미 있다"; continue; fi
  [ "$GPU" = cpu ] && GPU=""
  if [ "$K" = vllm ]; then
    CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU nohup $PY -m vllm.entrypoints.openai.api_server --host localhost --port $P --trust-remote-code \
      --model "$SM_MODEL" --tensor-parallel-size 1 --dtype bfloat16 --served-model-name mem_model \
      --max_model_len 32678 --gpu-memory-utilization 0.30 > $LOG/${SUB}_sm_${KEY}.log 2>&1 &
  else
    CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU nohup $ROOT/.venv/bin/python $ROOT/serve_memory.py --port $P $ARGS > $LOG/${SUB}_sm_${KEY}.log 2>&1 &
  fi
  SMPID[$KEY]=$!
  NAMES+=("$KEY")
done
for KEY in "${NAMES[@]}"; do
  for i in $(seq 1 120); do ready ${PORT[$KEY]} && break; sleep 5; done
  ready ${PORT[$KEY]} || { echo "$(now) $KEY: 기억 서버가 뜨지 않았다"; tail -2 $LOG/${SUB}_sm_${KEY}.log | cut -c1-200; STATE[$KEY]=failed; }
done
for KEY in "${NAMES[@]}"; do
  [ "${STATE[$KEY]}" = failed ] && continue
  ( export OPENROUTER_BASE_URL=http://localhost:9/v1 OPENROUTER_API_KEY=dummy OPENROUTER_MODEL_NAME=none   # 평가 코드 끝의 채점은 쓰지 않는다. 밖으로 나가지 않게 막아 둔다
    cd $MEMO/evaluation_pipeline/structured_multi_turn && exec $PY eval_msq_trng_structured_multi_step_longtimeout.py \
      --lm_port 4225 --sm_port ${PORT[$KEY]} --msq_qns_path $QNS --max_num_questions $NQ --output_path ${TR[$KEY]} \
      --max_entity_turns 7 --max_answer_turns 8 --dead_end_threshold 3 \
      --lm_grounding_temperature 0.4 --sm_grounding_temperature 0.1 \
      --lm_entity_temperature 0.4 --sm_entity_temperature 0.1 \
      --lm_answer_temperature 1.0 --sm_answer_temperature 0.3 --lm_final_temperature 0.3 --max_concurrent $CONC \
      > ${EL[$KEY]} 2>&1 ) &
  EVPID[$KEY]=$!
  STATE[$KEY]=running
  echo "$(now) $KEY 시작 (${KIND[$KEY]}, port ${PORT[$KEY]})"
done

while :; do
  LEFT=0
  for KEY in "${NAMES[@]}"; do
    [ "${STATE[$KEY]}" = running ] || continue
    if [ -e ${TR[$KEY]} ]; then   # 답 기록이 저장됐다. 평가 코드의 채점 단계는 쓰지 않으므로 내린다
      sleep 2; kill ${EVPID[$KEY]} 2>/dev/null; STATE[$KEY]=done
      echo "$(now) $KEY 의 답 생성 끝: 묻는 모델 오류 $(grep -c 'Error in\|failed:' ${EL[$KEY]}) 줄, 문항 다시 시도 $(grep -c 'Retrying' ${EL[$KEY]}), 기억 서버 $(curl -s --max-time 5 localhost:${PORT[$KEY]}/stats | cut -c1-160)"
      kill ${SMPID[$KEY]} 2>/dev/null
      continue
    fi
    if ! kill -0 ${EVPID[$KEY]} 2>/dev/null; then STATE[$KEY]=failed; echo "$(now) $KEY: 평가가 답 기록 없이 끝났다"; tail -2 ${EL[$KEY]} | cut -c1-200; continue; fi
    if [ "${KIND[$KEY]}" = shim ]; then   # 요청이 쌓였는데 5분 넘게 답이 없으면 기억 서버가 멈춘 것이다
      S=$(curl -s --max-time 5 localhost:${PORT[$KEY]}/stats)
      Q=$(echo "$S" | jget queue); I=$(echo "$S" | jget idle_for)
      if [ -z "$S" ] || { [ "$Q" != 0 ] && [ "$Q" != None ] && [ "$I" != None ] && [ "${I%.*}" -gt 300 ] 2>/dev/null; }; then
        kill ${EVPID[$KEY]} 2>/dev/null; STATE[$KEY]=failed
        echo "$(now) $KEY: 기억 서버가 멈췄다 ($S). 이 행을 내렸다"; continue
      fi
    else
      ready ${PORT[$KEY]} || { kill ${EVPID[$KEY]} 2>/dev/null; STATE[$KEY]=failed; echo "$(now) $KEY: 기억 서버가 죽었다. 이 행을 내렸다"; continue; }
    fi
    LEFT=$((LEFT + 1))
  done
  [ $LEFT = 0 ] && break
  if [ "$(lmstat rejected_budget)" != 0 ]; then
    echo "$(now) 정해 둔 금액을 넘었다. 다 내린다: $(curl -s localhost:4225/stats | cut -c1-300)"
    for KEY in "${NAMES[@]}"; do kill ${EVPID[$KEY]} ${SMPID[$KEY]} 2>/dev/null; done
    exit 2
  fi
  sleep 20
done
for KEY in "${NAMES[@]}"; do kill ${SMPID[$KEY]} 2>/dev/null; done
echo "$(now) 답 생성이 모두 끝났다: $(curl -s localhost:4225/stats)"
for KEY in "${NAMES[@]}"; do
  [ "${STATE[$KEY]}" = done ] || continue
  ( set -a; . "$ROOT/.env"; set +a; cd $MEMO/evaluation_pipeline/structured_multi_turn && $PY $ROOT/judge_claude.py --same_dir ${TR[$KEY]} 2>&1 | tee $LOG/${SUB}_judge_${KEY}.log | grep --line-buffered -E "^RESULT|JUDGE_ERROR|Traceback" )
done
echo "$(now) 채점까지 끝났다"
