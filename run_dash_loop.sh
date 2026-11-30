#!/bin/bash
# 실험 13이 도는 동안 2분마다 결과 표와 대시보드(dashboard/index.html)를 다시 만든다. 사용: nohup bash run_dash_loop.sh &
cd "$(dirname "$0")"
while pgrep -f "exp13_factcons.py (sleep|answer|gate|genqa)" > /dev/null; do
  .venv/bin/python exp13_factcons.py report > /dev/null 2>&1 && .venv/bin/python make_dashboard.py > /dev/null 2>&1
  sleep 120
done
.venv/bin/python exp13_factcons.py report > /dev/null 2>&1 && .venv/bin/python make_dashboard.py > /dev/null 2>&1
