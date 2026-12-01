#!/bin/bash
# 실험 17 v3.4: 후보 G(confh)를 먼저 돌리고, 기억·읽기를 합치는 규칙(exp17_agree.py)을 계산할 기억들을 더 돌린다.
# 작은 처음 기억, 두 달, 개발용 질문, 옛 문장이 남은 저장소에서 읽기 평가. GPU 7.
# (학습 전 모델 + 지금 유효한 문장만 읽기는 03:21에, Mix-review 복습 몫 0은 이 스크립트 전에 따로 돌렸다)
cd "$(dirname "$0")"
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
P=".venv/bin/python exp17_hoh.py"; L=logs/exp17
now() { TZ=Asia/Seoul date '+%H:%M'; }
while pgrep -f "[e]xp17_hoh.py stream --small --months 2 --method mixr --rho 0 " > /dev/null; do sleep 10; done
echo "$(now) Mix-review 복습 몫 0 끝"
$P stream --tiny --months 2 --method confh --scale 0.5 --read_eval append --dated --name tiny_confh_dated > $L/tiny_confh.log 2>&1 || { echo "$(now) 후보 G 아주 작은 시험 실패: $(grep -m1 -E 'Error|Traceback' $L/tiny_confh.log)"; exit 1; }
echo "$(now) 후보 G 아주 작은 시험 통과"
$P stream --small --months 2 --method confh --scale 0.5 --read_eval append --dated --name confh_s0.5_dated_readappend > $L/v34_confh.log 2>&1; echo "$(now) 후보 G 끝"
for r in 0.25 0.75; do
  $P stream --small --months 2 --method mixr --rho $r --scale 0.5 --read_eval append --name mixr_rho${r}_s0.5_readappend > $L/v34_mixr${r}.log 2>&1; echo "$(now) Mix-review 복습 몫 $r 끝"
done
for s in 0.25 0.125; do
  $P stream --small --months 2 --method ft --scale $s --read_eval append --name ft_s${s}_readappend > $L/v34_ft_s${s}.log 2>&1; echo "$(now) 복습 없이 고치기 배수 $s 끝"
  $P stream --small --months 2 --method mix --scale $s --read_eval append --name mix_s${s}_readappend > $L/v34_mix_s${s}.log 2>&1; echo "$(now) Mix-review 배수 $s 끝"
done
echo "$(now) run_exp17_v34 끝"
