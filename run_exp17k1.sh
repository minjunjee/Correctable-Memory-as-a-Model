#!/bin/bash
# 실험 17 v3.16: 처음 기억을 다른 seed(1)로 다시 외운다 (runs/exp17k1, ckpt/exp17k1). 사실과 학습 질문은 처음 표본과 같다. 읽기 행은 처음 기억과 무관해 runs/exp17의 것을 링크해 쓴다.
cd "$(dirname "$0")"
EXP17_SUFFIX=k1 .venv/bin/python exp17_hoh.py k0 --seed 1 > logs/exp17k1/k0.log 2>&1
