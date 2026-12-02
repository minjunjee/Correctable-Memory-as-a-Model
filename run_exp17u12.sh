#!/bin/bash
# 실험 17 v3.21: 정답 없는 질문을 문장마다 12개로 늘려 처음 기억을 다시 외운다 (runs/exp17u12). 질문 만들기는 조각 셋을 대기열이 나눠 돌리고, 이 스크립트는 합치기와 처음 기억.
cd "$(dirname "$0")"
export EXP17_SUFFIX=u12
until [ -e runs/exp17u12/qa_shard0.jsonl ] && [ -e runs/exp17u12/qa_shard1.jsonl ] && [ -e runs/exp17u12/qa_shard2.jsonl ]; do sleep 60; done
.venv/bin/python exp17_hoh.py merge_qa --nshard 3 > logs/exp17u12/merge_qa.log 2>&1 || exit 1
.venv/bin/python exp17_hoh.py k0 > logs/exp17u12/k0.log 2>&1
