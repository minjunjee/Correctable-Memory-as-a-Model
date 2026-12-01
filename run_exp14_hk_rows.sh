#!/bin/bash
# 실험 14의 다른 조건: 묻는 모델을 Qwen2.5-32B 대신 Claude Haiku 5.5로 바꿔 같은 행을 돌린다 (빨리 돌려 보는 용도).
# MeMo의 평가 코드는 그대로이고, 묻는 모델의 주소(4225)에 serve_claude_lm.py가 떠서 요청을 Anthropic SDK로 넘긴다.
# 답 기록은 runs/exp14/hk/<이름>/ 에 쓰고(32B가 물은 runs/exp14/repro/ 와 섞지 않는다), 끝나면 Claude Haiku 5.5로 채점한다(judge_claude.py).
# 비용은 serve_claude_lm.py가 세고, BUDGET(달러)을 넘으면 요청을 거절한다. 그때는 그 행을 버리고 멈춘다.
# 환경 변수: BUDGET(달러), THINKING(adaptive가 기본. disabled면 묻는 모델의 생각을 끈다), SUB(답 기록을 둘 폴더 이름. 기본 hk), NQ, CONC
# 사용: BUDGET=10 nohup bash run_exp14_hk_rows.sh "<이름>|<반복 번호>|<기억의 종류>|<인자>" ... >> logs/exp14/hk_rows.log 2>&1 &
#   기억의 종류: shim (serve_memory.py에 인자를 준다, GPU 6) / vllm (MeMo가 공개한 1.5B를 vllm으로 띄운다, GPU 7. 인자는 쓰지 않는다)
cd "$(dirname "$0")"
ROOT=$(pwd -P)
D=/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
PY=$D/venv_memo/bin/python
MEMO=$D/third_party/MeMo
QNS=${QNS:-$D/data/memo/musique_questions_chunks_500_even.jsonl}
NQ=${NQ:-500}
CONC=${CONC:-80}
LOG=$D/logs/exp14
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
SM_MODEL=/data/minjun_dev/hf_home/hub/models--Glow-AI--QWEN2.5-1.5b_instruct-MSQ1000_step1-5_with_N_neg_batchsize256_best_epoch/snapshots/48bc49c6d0dd992fa22d96de14b99c11351d6392
export HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 VLLM_DISABLE_COMPILE_CACHE=1 CC=/usr/bin/gcc CXX=/usr/bin/g++
export XDG_CACHE_HOME=/data/minjun_dev/cache_memo DEEPEVAL_TELEMETRY_OPT_OUT=YES WANDB_MODE=disabled
now() { TZ=Asia/Seoul date '+%H:%M'; }
ready() { curl -sf --max-time 5 "http://localhost:$1/v1/models" > /dev/null 2>&1; }
stat() { curl -s --max-time 5 localhost:4225/stats | $PY -c "import json,sys; d=json.load(sys.stdin); print(d.get('$1'))" 2>/dev/null; }
probe() { curl -sf --max-time 100 -o /dev/null -X POST "http://localhost:4224/v1/chat/completions" -H 'Content-Type: application/json' \
  -d '{"model":"mem_model","messages":[{"role":"user","content":"Answer this question: Who wrote Hamlet?\n\n    IMPORTANT: x"}],"temperature":0.1,"max_tokens":32}'; }
SMPID=""
stop_sm() { [ -n "$SMPID" ] && kill $SMPID 2>/dev/null; SMPID=""; sleep 3; }

if ! ready 4225; then
  ( set -a; . "$ROOT/.env"; set +a; exec $PY $ROOT/serve_claude_lm.py --port 4225 --budget ${BUDGET:-10} --thinking ${THINKING:-adaptive} ) > $LOG/claude_lm.log 2>&1 &
  LMPID=$!
  for i in $(seq 1 20); do ready 4225 && break; sleep 2; done
fi
ready 4225 || { echo "$(now) Claude를 부르는 서버가 뜨지 않았다"; tail -3 $LOG/claude_lm.log; exit 1; }
echo "$(now) 묻는 모델 서버 준비됨: $(curl -s localhost:4225/stats)"

for spec in "$@"; do
  NAME=${spec%%|*}; REST=${spec#*|}; R=${REST%%|*}; REST=${REST#*|}; KIND=${REST%%|*}; ARGS=${REST#*|}
  OUT=$D/runs/exp14/${SUB:-hk}/$NAME; mkdir -p $OUT
  TR=$OUT/${NAME}_q${NQ}_run${R}.json; EL=$LOG/${SUB:-hk}_${NAME}_q${NQ}_run${R}.log
  if [ -e $TR ]; then echo "$(now) $NAME 반복 $R 의 답 기록이 이미 있다"; continue; fi
  C0=$(stat cost)
  for try in 1 2; do
    stop_sm
    if [ "$KIND" = vllm ]; then
      CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G7 nohup $PY -m vllm.entrypoints.openai.api_server --host localhost --port 4224 --trust-remote-code \
        --model "$SM_MODEL" --tensor-parallel-size 1 --dtype bfloat16 --served-model-name mem_model \
        --max_model_len 32678 --gpu-memory-utilization 0.30 > $LOG/hk_sm_${NAME}_run${R}_try${try}.log 2>&1 &
    else
      CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G6 nohup $ROOT/.venv/bin/python $ROOT/serve_memory.py --port 4224 $ARGS > $LOG/hk_sm_${NAME}_run${R}_try${try}.log 2>&1 &
    fi
    SMPID=$!
    for i in $(seq 1 90); do ready 4224 && break; sleep 5; done
    ready 4224 || { echo "$(now) $NAME: 기억 모델 서버가 뜨지 않았다"; tail -3 $LOG/hk_sm_${NAME}_run${R}_try${try}.log | cut -c1-200; continue; }
    echo "$(now) $NAME 반복 $R 시작, 시도 $try ($KIND $ARGS)"
    ( export OPENROUTER_BASE_URL=http://localhost:9/v1 OPENROUTER_API_KEY=dummy OPENROUTER_MODEL_NAME=none   # 평가 코드 끝의 채점은 쓰지 않는다. 밖으로 나가지 않게 막아 둔다
      cd $MEMO/evaluation_pipeline/structured_multi_turn && exec $PY eval_msq_trng_structured_multi_step.py \
        --lm_port 4225 --sm_port 4224 --msq_qns_path $QNS --max_num_questions $NQ --output_path $TR \
        --max_entity_turns 7 --max_answer_turns 8 --dead_end_threshold 3 \
        --lm_grounding_temperature 0.4 --sm_grounding_temperature 0.1 \
        --lm_entity_temperature 0.4 --sm_entity_temperature 0.1 \
        --lm_answer_temperature 1.0 --sm_answer_temperature 0.3 --lm_final_temperature 0.3 --max_concurrent $CONC \
        > $EL 2>&1 ) &
    EV=$!
    BAD=""
    while kill -0 $EV 2>/dev/null; do
      sleep 15
      if [ -e $TR ]; then sleep 2; kill $EV 2>/dev/null; break; fi   # 답 기록이 저장됐다. 평가 코드의 채점 단계는 쓰지 않으므로 내린다
      kill -0 $EV 2>/dev/null || break
      if [ "$(stat rejected_budget)" != 0 ]; then BAD=budget; break; fi
      if [ "$KIND" != vllm ]; then if ! probe && ! probe; then BAD=dead; break; fi; else ready 4224 || { BAD=dead; break; }; fi
    done
    if [ -n "$BAD" ]; then
      kill $EV 2>/dev/null; sleep 3
      mv $EL ${EL%.log}_broken_try${try}.log
      if [ $BAD = budget ]; then echo "$(now) $NAME 반복 $R: 정해 둔 금액을 넘어 멈췄다. $(curl -s localhost:4225/stats)"; stop_sm; exit 2; fi
      echo "$(now) $NAME 반복 $R: 기억 서버가 답하지 않아 실행을 내렸다 (시도 $try)"; continue
    fi
    wait $EV 2>/dev/null
    if [ ! -e $TR ]; then echo "$(now) $NAME 반복 $R: 답 기록이 생기지 않았다"; tail -2 $EL | cut -c1-200; continue; fi
    echo "$(now) $NAME 반복 $R 의 답 생성 끝: 시간 초과 $(grep -c 'Request timed out' $EL) | JSON을 못 읽은 답 $(grep -c 'JSON parse failed' $EL) | 이 행의 비용 약 \$$($PY -c "print(round($(stat cost) - $C0, 2))") (지금까지 \$$($PY -c "print(round($(stat cost), 2))"))"
    ( set -a; . "$ROOT/.env"; set +a; cd $MEMO/evaluation_pipeline/structured_multi_turn && $PY $ROOT/judge_claude.py --same_dir $TR 2>&1 | tee $LOG/hk_judge_${NAME}_run${R}.log | grep --line-buffered -E "^RESULT|JUDGE_ERROR|Traceback" )
    break
  done
done
stop_sm
echo "$(now) 행이 모두 끝났다: $(curl -s localhost:4225/stats)"
