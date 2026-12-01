#!/bin/bash
# 임시 채점: 저장된 답 기록을 MeMo의 평가 코드(--eval_only)로 다시 채점하되, 채점 모델만 떠 있는 Qwen2.5-32B로 바꾼다.
# 12월 1일 10:40 KST에 OpenRouter가 402(잔액 없음)를 돌려주기 시작해서 Gemini로 채점할 수 없게 됐다. 채점 지시문과 절차는 그대로다.
# 결과는 runs/exp14/repro_local/ 아래에만 쓴다. 논문과 같은 채점(Gemini)의 결과가 있는 runs/exp14/repro/ 와 섞지 않는다.
# 사용: bash judge_local.sh <runs/exp14/repro_local 아래의 기록 파일> ...
cd "$(dirname "$0")"
D=/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
export DEEPEVAL_TELEMETRY_OPT_OUT=YES WANDB_MODE=disabled XDG_CACHE_HOME=/data/minjun_dev/cache_memo
export OPENROUTER_BASE_URL=http://localhost:4225/v1 OPENROUTER_API_KEY=dummy OPENROUTER_MODEL_NAME=qwen2_5_32b
for f in "$@"; do
  case "$f" in *repro_local*) ;; *) echo "repro_local 아래의 파일만 받는다: $f"; continue;; esac
  ( cd $D/third_party/MeMo/evaluation_pipeline/structured_multi_turn && $D/venv_memo/bin/python eval_msq_trng_structured_multi_step.py --eval_only --output_path "$f" \
      > $D/logs/exp14/judge_local_$(basename "$f" .json).log 2>&1 )
  echo "$(TZ=Asia/Seoul date '+%H:%M') $(basename "$f"): $(grep -o 'Correctness \[GEval\]: [0-9.]*% pass rate' $D/logs/exp14/judge_local_$(basename "$f" .json).log | tail -1) | 채점 오류 $(grep -c 'Error in Judge' $D/logs/exp14/judge_local_$(basename "$f" .json).log)"
done
