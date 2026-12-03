#!/bin/bash
# 실험 30: 기억의 답을 보여 주는 9B 독자. GPU 7만 쓴다(사용자 지시, 12월 4일).
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
ts() { TZ=Asia/Seoul date '+%H:%M'; }
mkdir -p logs/exp30
run() {   # $1 접미, $2 기억 접두어 틀, $3 이름
  EXP17_SUFFIX=$1 CUDA_VISIBLE_DEVICES=$G7 .venv/bin/python exp30_hint.py --mem "$2" --seeds 0,1,2 > logs/exp30/$3.log 2>&1
  rc=$?; echo "$(ts) $3 끝 rc=$rc"
}
echo "$(ts) 실험 30 시작"
run u ft_s0.5_test_readappend_seed{s} u6
run u12d ft_s0.5_test_readappend_seed{s} u12
run d ft_s1_test_readappend_seed{s} budget2
run "" ft_s0.5_test_readappend_seed{s} targeted
echo "$(ts) 실험 30 끝"
