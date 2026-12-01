#!/bin/bash
# 실험 17 v3.13 재현: 겹치지 않는 새 바뀐 사실 표본(runs/exp17b). 9B 학습 질문 만들기 -> 합치기 -> 정식 처음 기억 외우기. GPU는 작업자가 정해 준다.
cd "$(dirname "$0")"
export EXP17_SUFFIX=b
P=".venv/bin/python exp17_hoh.py"; L=logs/exp17b
$P genqa --shard 0 --nshard 1 > $L/genqa0.log 2>&1 || exit 1
$P merge_qa --nshard 1 > $L/merge_qa.log 2>&1 || exit 1
$P k0 > $L/k0.log 2>&1
