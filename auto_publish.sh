#!/bin/bash
# 대시보드 자동 갱신 (12월 2일 사용자 요청: "대시보드에 계속 업데이트해").
# 10분마다 대시보드를 다시 만들고, "마지막으로 만든 때" 줄을 뺀 내용이 바뀌었을 때만 올린다. 멈추려면 runs/queue/stop_publish를 만든다.
cd "$(dirname "$0")"
H=runs/.auto_publish_hash
while [ ! -e runs/queue/stop_publish ]; do
  .venv/bin/python make_dashboard_v.py > /dev/null 2>&1
  h=$(grep -v "마지막으로 만든 때" dashboard/index.html | md5sum | cut -d' ' -f1)
  if [ "$h" != "$(cat $H 2>/dev/null)" ]; then
    bash publish_dashboard.sh "대시보드 자동 갱신 (진행 상황)" > /dev/null 2>&1 && echo "$h" > $H && echo "$(TZ=Asia/Seoul date '+%H:%M') 올림"
  fi
  sleep 600
done
