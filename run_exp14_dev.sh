#!/bin/bash
# 실험 14의 설계용 실행: 홀수 번째 문항 100개, 9B가 묻고 글자로 채점. 고르는 규칙을 정하는 데만 쓴다.
cd "$(dirname "$0")"
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419
C=ckpt/exp14/memo08_single_ep3.pt
run() { CUDA_VISIBLE_DEVICES=$G6 .venv/bin/python exp14_memo_musique.py run --row ours --dev --ckpt $C "$@" 2>&1 | grep -E "^done|Error|Traceback" ; }
run --tag mem_wrapper --mode wrapper
run --tag mem_bare --mode bare
run --tag store --mode store --tau_read -1e9
run --tag hyb_reader_first --mode hybrid --rule reader_first --tau_read -0.36
run --tag hyb_reader_first_t10 --mode hybrid --rule reader_first --tau_read -0.105
run --tag hyb_both --mode hybrid --rule both
run --tag hyb_mem_first_mean --mode hybrid --rule mem_first --conf mean --tau -0.2
