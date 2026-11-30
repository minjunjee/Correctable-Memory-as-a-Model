#!/bin/bash
# 결과 표와 대시보드를 다시 만들고 커밋해서 올린다. 실험 결과가 나올 때마다 돌린다. 사용: bash publish_dashboard.sh "커밋 제목"
# Claude artifact(https://claude.ai/artifact/9vpp9LdcGGARXBCjaL9NzN)는 이 뒤에 Artifact 도구로 dashboard/page.html을 따로 올려야 한다.
cd "$(dirname "$0")"
.venv/bin/python exp13_factcons.py report > /dev/null 2>&1
.venv/bin/python exp14_memo_musique.py report > /dev/null 2>&1
.venv/bin/python exp14_hops.py report --split dev --brief > /dev/null 2>&1
.venv/bin/python exp14_direct.py report > /dev/null 2>&1
.venv/bin/python make_dashboard.py || exit 1
git add -A
git commit -q -m "${1:-대시보드 갱신} ($(TZ=Asia/Seoul date '+%m월 %d일 %H:%M') KST)

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>" || echo "바뀐 것 없음"
timeout 90 git push -q origin HEAD 2>&1 | tail -2
git log --oneline | head -1
