#!/bin/bash
# OpenRouter에 잔액이 생긴 뒤 돌린다: 답 기록은 있는데 Gemini 채점이 없는 행을 평가 코드의 --eval_only로 채점만 다시 한다.
# 32B는 쓰지 않는다. 행 하나에 채점 요청 500번, 1~2분이다. 채점 오류가 한 번이라도 나면 그 행의 요약은 남기지 않는다.
# 사용: bash judge_gemini.sh          (끝나면 bash publish_dashboard.sh "Gemini 채점" 으로 표를 다시 만든다)
cd "$(dirname "$0")"
ROOT=$(pwd -P)
D=/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
export DEEPEVAL_TELEMETRY_OPT_OUT=YES WANDB_MODE=disabled XDG_CACHE_HOME=/data/minjun_dev/cache_memo
set -a; . "$ROOT/.env"; set +a
# 먼저 요청 하나로 잔액이 있는지 본다. 402면 채점을 시작하지 않는다
CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 60 -X POST "$OPENROUTER_BASE_URL/chat/completions" -H "Authorization: Bearer $OPENROUTER_API_KEY" \
  -H 'Content-Type: application/json' -d "{\"model\":\"$OPENROUTER_MODEL_NAME\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with OK.\"}],\"max_tokens\":5}")
if [ "$CODE" != 200 ]; then echo "OpenRouter가 $CODE 을 돌려준다 (402면 잔액 없음). 채점하지 않는다"; exit 1; fi
for f in $D/runs/exp14/repro/*/*_q500_run[0-9].json; do
  SUM=${f%.json}deepeval_summary.json
  [ -e "$SUM" ] && continue
  L=$D/logs/exp14/judge_gemini_$(basename "$f" .json).log
  ( cd $D/third_party/MeMo/evaluation_pipeline/structured_multi_turn && timeout 900 $D/venv_memo/bin/python eval_msq_trng_structured_multi_step.py --eval_only --output_path "$f" > $L 2>&1 )
  if grep -q "Error in Judge" $L; then
    [ -e "$SUM" ] && mv "$SUM" "$SUM.invalid"
    echo "$(basename "$f"): 채점 오류. $(grep -o "'message': '[^']*'" $L | head -1)"
  else
    echo "$(basename "$f"): $(grep -o 'Correctness \[GEval\]: [0-9.]*% pass rate' $L | tail -1)"
  fi
done
