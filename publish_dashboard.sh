#!/bin/bash
# 결과 표와 대시보드를 다시 만들고 커밋해서 올린다. 실험 결과가 나올 때마다 돌린다. 사용: bash publish_dashboard.sh "커밋 제목"
# 대시보드는 https://minjunjee.com/dashboard/cMeMo/ 에 올린다 (2026-12-01 사용자 지시). 사이트 저장소(github.com/minjunjee/profile-site)의
# dashboard/cMeMo/index.html을 바꿔 main에 push하면 Vercel이 배포한다. 사이트 저장소의 작업 사본은 /data/minjun_dev/sites/profile-site-dashboard다.
cd "$(dirname "$0")"
.venv/bin/python exp13_factcons.py report > /dev/null 2>&1
.venv/bin/python exp14_memo_musique.py report > /dev/null 2>&1
.venv/bin/python exp14_hops.py report --split dev --brief > /dev/null 2>&1
.venv/bin/python exp14_direct.py report > /dev/null 2>&1
.venv/bin/python make_dashboard.py || exit 1
git add -A
git commit -q -m "${1:-대시보드 갱신} ($(TZ=Asia/Seoul date '+%m월 %d일 %H:%M') KST)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" || echo "바뀐 것 없음"
timeout 90 git push -q origin HEAD 2>&1 | tail -2
git log --oneline | head -1

# 사이트에 올린다
SRC=$(pwd -P)/dashboard/index.html
W=/data/minjun_dev/sites/profile-site-dashboard
(
  cd $W || exit 1
  for try in 1 2; do
    timeout 60 git fetch -q origin main || exit 1
    git checkout -q -B claude/dashboard-cmemo origin/main
    mkdir -p dashboard/cMeMo
    cp "$SRC" dashboard/cMeMo/index.html
    git add dashboard/cMeMo/index.html
    if git diff --cached --quiet; then echo "사이트: 바뀐 것 없음"; exit 0; fi
    git commit -q -m "대시보드 cMeMo 갱신: ${1:-대시보드 갱신} ($(TZ=Asia/Seoul date '+%m월 %d일 %H:%M') KST)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
    timeout 90 git push -q origin HEAD:main 2>&1 | tail -2
    if [ "$(timeout 60 git ls-remote origin refs/heads/main | cut -f1)" = "$(git rev-parse HEAD)" ]; then
      echo "사이트: https://minjunjee.com/dashboard/cMeMo/ 에 올렸다 (배포는 1분쯤 걸린다)"; exit 0
    fi
    echo "사이트: push가 되지 않아 한 번 더 시도한다"
  done
  echo "사이트: 올리지 못했다"
)
