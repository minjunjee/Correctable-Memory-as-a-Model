#!/bin/bash
# GPU 하나를 늘 채워 두는 작업자. 사용자 요청(2026-12-01): "GPU 비우지 마. 미리 계획해서 바로바로 올려."
# 대기열 runs/queue/jobs.txt의 맨 앞 작업을, 이 GPU가 2분 넘게 비어 있을 때(쓰는 메모리 20GB 미만) 꺼내 돌린다.
# 작업 한 줄은 셸 명령이다. CUDA_VISIBLE_DEVICES는 작업자가 정해 준다. 학습 뒤에 재는 일은 줄 안에서 '&'로 뒤로 돌리면 된다.
# 다른 스크립트가 이미 학습을 올려 두었으면 그 GPU는 차 있으므로 건드리지 않는다. 멈추려면 runs/queue/stop 파일을 만든다.
# 사용: nohup bash gpu_worker.sh <GPU UUID> <이름> >> logs/queue.log 2>&1 &
cd "$(dirname "$0")"
UUID=$1; NAME=$2
Q=runs/queue/jobs.txt; LOCK=runs/queue/.lock
mkdir -p runs/queue
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
set -a; . ./.env; set +a
now() { TZ=Asia/Seoul date '+%m-%d %H:%M'; }
used() { nvidia-smi --query-gpu=uuid,memory.used --format=csv,noheader,nounits | awk -F', ' -v u="$UUID" '$1==u{print $2}'; }
idle=0
while [ ! -e runs/queue/stop ]; do
  if [ "$(used)" -lt 20000 ]; then idle=$((idle + 1)); else idle=0; fi
  if [ $idle -ge 4 ]; then   # 30초마다 보므로 2분
    job=$( ( flock 9; [ -s $Q ] || exit 0; head -1 $Q; tail -n +2 $Q > $Q.tmp; mv $Q.tmp $Q ) 9>$LOCK )
    if [ -n "$job" ]; then
      echo "$(now) [$NAME] 시작: $job"
      CUDA_VISIBLE_DEVICES=$UUID bash -c "$job"
      echo "$(now) [$NAME] 끝 (종료 코드 $?): ${job:0:120}"
      idle=0
      continue
    fi
  fi
  sleep 30
done
echo "$(now) [$NAME] 멈춤 파일을 보고 끝낸다"
