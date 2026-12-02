#!/bin/bash
# v3.21: 처음 기억(runs/exp17u12)이 끝나면 고치기 실행을 GPU 작업자 대기열에 넣는다. 그 전에는 GPU를 붙잡지 않는다.
cd "$(dirname "$0")"
until grep -q "^k0 done" logs/exp17u12/k0.log 2>/dev/null && [ -e runs/exp17u12d/qa.jsonl ]; do sleep 120; done
P="EXP17_SUFFIX=u12d .venv/bin/python exp17_hoh.py stream --months 6 --scale 0.5 --read_eval append"
( flock 9; { echo "$P --split dev --method ft --seed 0 --name ft_s0.5_dev_readappend_seed0 > logs/exp17u12d/v321_ft_dev.log 2>&1"
  for s in 0 1 2; do for m in ft mix; do echo "$P --split test --method $m --seed $s --name ${m}_s0.5_test_readappend_seed$s > logs/exp17u12d/v321_${m}_seed$s.log 2>&1"; done; done; cat runs/queue/jobs.txt; } > runs/queue/jobs.tmp && mv runs/queue/jobs.tmp runs/queue/jobs.txt ) 9>runs/queue/.lock
echo "$(TZ=Asia/Seoul date '+%H:%M') v3.21 고치기 실행 7개를 대기열에 넣음"
