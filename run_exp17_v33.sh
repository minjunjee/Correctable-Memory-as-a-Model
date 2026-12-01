#!/bin/bash
# 실험 17 v3.3: 쪽지의 문장마다 날짜를 붙인다. 작은 처음 기억, 배수 0.5, 두 달, 개발용 질문, 옛 문장이 남은 저장소에서 BM25 5개. GPU 7.
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
P=".venv/bin/python exp17_hoh.py"; L=logs/exp17
now() { TZ=Asia/Seoul date '+%H:%M'; }
$P stream --tiny --months 2 --method conf --scale 0.5 --read_eval append --dated --name tiny_conf_dated > $L/tiny_v33.log 2>&1 || { echo "$(now) 아주 작은 시험 실패: $(grep -m1 -E 'Error|Traceback' $L/tiny_v33.log)"; exit 1; }
echo "$(now) 아주 작은 시험 통과"
$P read --small --months 2 --store append > $L/v33_read_append.log 2>&1; echo "$(now) 학습 전 모델 + 읽기 (날짜 없음, 작은 저장소) 끝"
$P read --small --months 2 --store append --dated > $L/v33_read_append_dated.log 2>&1; echo "$(now) 학습 전 모델 + 읽기 (날짜) 끝"
$P stream --small --months 2 --method mix --scale 0.5 --read_eval append --dated --name mix_s0.5_dated_readappend > $L/v33_mix.log 2>&1; echo "$(now) Mix-review 날짜 끝"
$P stream --small --months 2 --method conf --scale 0.5 --read_eval append --dated --name conf_s0.5_dated_readappend > $L/v33_conf.log 2>&1; echo "$(now) 후보 F 끝"
echo "$(now) run_exp17_v33 끝"
