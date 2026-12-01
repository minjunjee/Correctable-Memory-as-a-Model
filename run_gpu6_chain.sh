#!/bin/bash
# memo08_all 학습이 끝난 뒤 GPU 6에서 차례로 돌릴 것들. 한 번에 하나만 올린다 (기억 서버가 같은 GPU에 있다).
# 사용: nohup bash run_gpu6_chain.sh <학습 process의 pid> > logs/exp14/gpu6_chain.log 2>&1 &
cd "$(dirname "$0")"
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$G6 HF_HOME=/data/minjun_dev/hf_home
now() { TZ=Asia/Seoul date '+%H:%M'; }
while kill -0 "$1" 2>/dev/null; do sleep 10; done
echo "$(now) 학습이 끝났다. 3 epoch 모델의 설계용 시험"
.venv/bin/python exp14_hops.py run --split dev --rows none --ckpt all3=ckpt/exp14/memo08_all_ep3.pt
.venv/bin/python exp14_direct.py run --ckpt all3=ckpt/exp14/memo08_all_ep3.pt
echo "$(now) 문단을 잇는 시험"
bash run_exp14_link.sh
echo "$(now) 실험 13: 32K 나눠 외우기를 고친 코드로 다시"
.venv/bin/python exp13_factcons.py sleep --size 32k --mode inc --tag stop
echo "$(now) 끝"
