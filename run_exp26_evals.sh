cd /home/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model
export CUDA_DEVICE_ORDER=PCI_BUS_ID HF_HOME=/data/minjun_dev/hf_home HF_HUB_OFFLINE=1
G6=GPU-23d6f53a-13cb-5e0e-0db3-e9eeb686e419; G7=GPU-cff86157-308b-5bfb-7f38-3a9801628cf9
(CUDA_VISIBLE_DEVICES=$G6 .venv/bin/python exp15_mquake.py eval --model merge_ta_c1.25 --mode merge_ta_c1.25 --no_chain > logs/exp26/eval_merge_ta_c1.25.log 2>&1; CUDA_VISIBLE_DEVICES=$G6 .venv/bin/python exp15_mquake.py eval --model merge_ta_c1.75 --mode merge_ta_c1.75 --no_chain > logs/exp26/eval_merge_ta_c1.75.log 2>&1) &
(CUDA_VISIBLE_DEVICES=$G7 .venv/bin/python exp15_mquake.py eval --model merge_ta_c1.5 --mode merge_ta_c1.5 --no_chain > logs/exp26/eval_merge_ta_c1.5.log 2>&1; CUDA_VISIBLE_DEVICES=$G7 .venv/bin/python exp15_mquake.py eval --model merge_ta_c4 --mode merge_ta_c4 --no_chain > logs/exp26/eval_merge_ta_c4.log 2>&1) &
wait
echo all-done
