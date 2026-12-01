#!/bin/bash
# 서버에서 main.pdf를 만든다. tectonic과 한국어 글꼴(NotoSansKR)은 /data/minjun_dev/tools에 있다 (12월 1일 사용자가 받음).
# tectonic이 받는 TeX 패키지는 /data/minjun_dev/cache에 쌓는다 (기본값은 홈의 ~/.cache).
cd "$(dirname "$0")"
ln -sfn /data/minjun_dev/tools/fonts fonts
XDG_CACHE_HOME=/data/minjun_dev/cache /data/minjun_dev/tools/tectonic --keep-logs main.tex 2>&1 | grep -E "error|Overfull|Writing .main.pdf"
grep -c "Missing character" main.log | sed 's/^/빠진 글자: /'
