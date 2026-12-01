#!/bin/bash
# 실험 17 v3.18: 학습 질문을 정답을 알려 주지 않고 만든다 (runs/exp17u, ckpt/exp17u). 사실은 처음 표본과 같다. 9B 질문 만들기 -> 합치기 -> 정식 처음 기억.
cd "$(dirname "$0")"
export EXP17_SUFFIX=u
P=".venv/bin/python exp17_hoh.py"; L=logs/exp17u
$P genqa --unaware --shard 0 --nshard 1 > $L/genqa0.log 2>&1 || exit 1
$P merge_qa --nshard 1 > $L/merge_qa.log 2>&1 || exit 1
$P k0 > $L/k0.log 2>&1
