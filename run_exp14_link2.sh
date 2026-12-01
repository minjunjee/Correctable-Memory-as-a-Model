#!/bin/bash
# 문단을 잇는 시험의 뒷부분만: 지금까지 만들어진 질문으로 학습하고 설계용 문항으로 잰다 (GPU 6 하나, 17분쯤).
# 질문 만들기(run_exp14_link.sh의 1단계)는 5,590쌍 가운데 3,408쌍에서 멈췄다. 같은 GPU의 기억 서버가 멈춰서 내렸다.
# 사용: nohup bash run_exp14_link2.sh > logs/exp14/link2.log 2>&1 &
cd "$(dirname "$0")"
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G6 HF_HOME=/data/minjun_dev/hf_home
now() { TZ=Asia/Seoul date '+%H:%M'; }
echo "$(now) 학습 시작"
.venv/bin/python exp14_train.py --subset link --init ckpt/exp14/memo08_single_ep3.pt --name memo08_link --epochs 3 || exit 1
echo "$(now) 설계용 시험 시작"
.venv/bin/python exp14_direct.py run --ckpt link=ckpt/exp14/memo08_link_ep3.pt
.venv/bin/python exp14_hops.py run --split dev --rows none --ckpt link=ckpt/exp14/memo08_link_ep3.pt
echo "$(now) 끝"
