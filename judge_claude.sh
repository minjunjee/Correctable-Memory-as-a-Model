#!/bin/bash
# 저장된 답 기록을 Claude Haiku 5.5로 채점한다 (judge_claude.py). 결과는 runs/exp14/repro_claude/ 에 쓴다.
# 사용: bash judge_claude.sh <runs/exp14/repro_local 아래의 답 기록 .json> ...     (인자가 없으면 그 아래의 500문항 기록 전부)
cd "$(dirname "$0")"
ROOT=$(pwd -P)
D=/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
export DEEPEVAL_TELEMETRY_OPT_OUT=YES WANDB_MODE=disabled XDG_CACHE_HOME=/data/minjun_dev/cache_memo
set -a; . "$ROOT/.env"; set +a
[ $# -eq 0 ] && set -- $D/runs/exp14/repro_local/*/*_q500_run[0-9].json
cd $D/third_party/MeMo/evaluation_pipeline/structured_multi_turn && $D/venv_memo/bin/python $ROOT/judge_claude.py "$@" 2>&1 | tee $D/logs/exp14/judge_claude_full.log | grep --line-buffered -E "^RESULT|JUDGE_ERROR|Traceback"
