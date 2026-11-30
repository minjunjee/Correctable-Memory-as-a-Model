#!/bin/bash
# 실험 13이 도는 동안 3분마다 결과 표를 다시 만들고, 표가 바뀌었으면 대시보드를 다시 만들어 커밋하고 push한다.
# 실험이 모두 끝나면 한 번 더 하고 멈춘다. 사용: nohup bash run_autopublish.sh > logs/exp13/autopublish.log 2>&1 &
# Claude artifact는 여기서 올릴 수 없다. dashboard/page.html을 Artifact 도구로 따로 올려야 한다.
cd "$(dirname "$0")"
last=""
step() {
  .venv/bin/python exp13_factcons.py report > /dev/null 2>&1
  now=$(md5sum results/exp13_table.md 2>/dev/null | cut -d' ' -f1)
  if [ "$now" != "$last" ]; then
    last=$now
    echo "$(TZ=Asia/Seoul date '+%H:%M') 표가 바뀜: 대시보드를 다시 만들어 올린다"
    bash publish_dashboard.sh "실험 13의 새 결과를 대시보드에 넣는다" | tail -1
  fi
}
while pgrep -f "exp13_factcons.py (sleep|answer|gate|genqa)" > /dev/null; do step; sleep 180; done
step
echo "$(TZ=Asia/Seoul date '+%H:%M') 도는 실험이 없어 멈춘다"
