#!/bin/bash
# 실험 17 v3.4 준비: 기억 혼자의 답과 기억 + 읽기의 답을 합치는 규칙(exp17_agree.py)을 여러 기억에 계산하려고, 읽기 평가를 붙인 학습을 더 돌린다.
# 작은 처음 기억, 두 달, 개발용 질문. v3.3이 끝난 뒤 GPU 7.
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
P=".venv/bin/python exp17_hoh.py"; L=logs/exp17
now() { TZ=Asia/Seoul date '+%H:%M'; }
while pgrep -f "[r]un_exp17_v33.sh" > /dev/null; do sleep 15; done
$P read --small --months 2 --store current > $L/v34_read_current.log 2>&1; echo "$(now) 학습 전 모델 + 지금 유효한 문장만 읽기 끝"
for r in 0 0.25 0.75; do
  $P stream --small --months 2 --method mixr --rho $r --scale 0.5 --read_eval append --name mixr_rho${r}_s0.5_readappend > $L/v34_mixr${r}.log 2>&1; echo "$(now) Mix-review 복습 몫 $r 끝"
done
for s in 0.25 0.125; do
  $P stream --small --months 2 --method ft --scale $s --read_eval append --name ft_s${s}_readappend > $L/v34_ft_s${s}.log 2>&1; echo "$(now) 복습 없이 고치기 배수 $s 끝"
  $P stream --small --months 2 --method mix --scale $s --read_eval append --name mix_s${s}_readappend > $L/v34_mix_s${s}.log 2>&1; echo "$(now) Mix-review 배수 $s 끝"
done
echo "$(now) run_exp17_v34 끝"
