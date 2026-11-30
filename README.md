# Correctable Memory as a Model

큰 LLM이 묻고 작은 언어 모델이 기억으로서 답하는 구도(MeMo: Memory as a Model, arXiv 2605.15156)에서, 작은 모델이 기억을 쓰고 굳히고 고치는 방식을 연구한다. 작업 제목이고 실험 결과에 따라 바뀔 수 있다.

기억 모델은 네 가지 일을 한다.

1. 깨어 있는 쓰기. weight를 얼린 채 문서를 한 번 읽고, 못 맞힌 자리를 저장소의 항목으로 남긴다.
2. 질의. 큰 LLM이 보낸 하위 질문에 저장소를 보고 짧게 답한다.
3. 잠. 저장소의 내용으로 질문과 답을 만들고, 옛 내용의 재생과 함께 weight를 학습한다. 다 굳은 항목은 저장소에서 내보낸다.
4. 정정. 저장된 사실과 어긋나는 새 문서가 오면 옛 항목을 대체하고, 다음 잠에서 weight에 반영한다.

## 먼저 읽을 것

| 파일 | 내용 |
|---|---|
| `docs/research-log.md` | 시간순 기록. 시도한 것, 결과, 결정과 이유. 실패도 적는다 |
| `docs/exp1-wake-write.md` | 실험 1의 설계, 결과 전에 정한 판정 기준, 결과 |
| `results/` | 실험별 숫자(json) |

## 돌리는 법

```bash
# 환경: Square_Attention의 .venv_tc(torch 2.15 cu132, transformers 5.23)에 datasets, peft, accelerate, rank_bm25를 더한 것을 .venv로 건다
export HF_HOME=/data/minjun_dev/hf_home
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e   # 물리 GPU 5. 이 서버는 번호가 아니라 UUID로 지정한다
CUDA_VISIBLE_DEVICES=$G5 .venv/bin/python exp1_wake_write.py prep
CUDA_VISIBLE_DEVICES=$G5 .venv/bin/python exp1_wake_write.py wake
CUDA_VISIBLE_DEVICES=$G5 .venv/bin/python exp1_wake_write.py retrieve
CUDA_VISIBLE_DEVICES=$G5 .venv/bin/python exp1_wake_write.py answer --shard 0 --nshard 3   # shard 1, 2는 GPU 6, 7에서
.venv/bin/python exp1_wake_write.py report
```

`data`, `runs`, `ckpt`, `logs`는 `/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model/` 아래로 건 symlink이고 git에 올리지 않는다. 쓸 수 있는 GPU는 물리 5, 6, 7번이다(2026-11-30 사용자 지정).
