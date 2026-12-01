#!/bin/bash
# 문단을 잇는 시험을 처음부터 끝까지 돌린다 (GPU 6 하나). 이은 쌍은 exp14_link.py pairs로 미리 만들어 둔다.
#   1) 9B가 이은 쌍마다 두 문단을 엮은 질문을 만든다
#   2) 13만 쌍을 외운 0.8B(memo08_single)에서 이어서, 새 질문과 복습용 쌍으로 3 epoch 학습한다
#   3) 설계용 문항으로 잰다: 여러 단계 질문을 그대로(exp14_direct.py), 사실 하나를 묻는 질문(exp14_hops.py)
# 사용: nohup bash run_exp14_link.sh > logs/exp14/link.log 2>&1 &
cd "$(dirname "$0")"
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G6 HF_HOME=/data/minjun_dev/hf_home
now() { TZ=Asia/Seoul date '+%H:%M'; }
echo "$(now) 질문 만들기 시작"
.venv/bin/python exp14_link.py gen --n 4 --bs 48 || exit 1
echo "$(now) 학습 시작"
.venv/bin/python exp14_train.py --subset link --init ckpt/exp14/memo08_single_ep3.pt --name memo08_link --epochs 3 || exit 1
echo "$(now) 설계용 시험 시작"
.venv/bin/python exp14_direct.py run --ckpt link=ckpt/exp14/memo08_link_ep3.pt
.venv/bin/python exp14_hops.py run --split dev --rows none --ckpt link=ckpt/exp14/memo08_link_ep3.pt
echo "$(now) 끝"
