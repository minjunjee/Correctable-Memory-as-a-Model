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
| `docs/poc-summary.md` | 2026-11-30 저녁까지의 결과를 한곳에 모은 요약. 여기부터 읽는다 |
| `docs/research-log.md` | 시간순 기록. 시도한 것, 결과, 결정과 이유. 실패도 적는다 |
| `docs/exp1-*.md` … `docs/exp12-*.md` | 실험마다의 설계, 결과 전에 정한 판정 기준, 결과 |
| `docs/exp13-factconsolidation.md` | 공개 벤치마크(MemoryAgentBench의 FactConsolidation)에서 기존 방식과 견준 것 |
| `docs/exp14-memo-musique.md` | MeMo가 쓴 MuSiQue 문항에서 MeMo를 재현하고 같은 절차로 우리 쪽을 잰 것 |
| `docs/prior-numbers.md` | 선행 연구의 논문에서 읽은 숫자와 출처 |
| `dashboard/index.html` | 결과를 한 화면에 모은 대시보드. 실험 결과가 나올 때마다 다시 만들어 https://minjunjee.com/dashboard/cMeMo/ 에 올린다(`publish_dashboard.sh`) |
| `results/` | 실험별 숫자(json)와 그림(`figures/`) |

## 코드

| 파일 | 실험 |
|---|---|
| `exp1_wake_write.py`, `exp1b_address.py` | 학습 없이 저장소만으로 답하기, 주소 만드는 법 |
| `exp2_sleep.py` | 질문과 답만으로 하는 첫 잠, 내보내는 기준 |
| `exp3_sleep.py` | 잠에 읽기 예시와 글을 넣기. 뒤 실험들의 평가와 표도 이 파일을 쓴다 |
| `exp4_correct.py` | 굳은 사실을 고치기. `CMM_SUITE=v2`를 주면 고친 잠으로 만든 첫 잠 모델로 돈다 |
| `exp5_followups.py`, `exp5_store.py` | 세 부류로 가르기, 옛 문장과 새 문장이 함께 있을 때, 정정이 세 번에 나눠 올 때, 저장소에서 꺼내 읽기 |
| `exp6_selfreplay.py`, `exp7_selfcontained.py` | 읽기 예시 고치기, 학습 질문 고쳐 쓰기 |
| `exp8_route.py` | weight로 답할지 저장소를 읽을지 정하기 |
| `exp9_more_questions.py`, `exp12_coverage.py` | 사실마다 학습 질문의 표현을 늘리기, 묻는 사실의 범위를 넓히기 |
| `exp10_multihop.py` | 기억에 하위 질문을 차례로 물어 여러 단계 질문에 답하기 (기준선) |
| `exp11_scale.py` | 정정을 1,000개 규모로, 다섯 번에 나눠 |
| `exp13_factcons.py` | 공개 벤치마크 FactConsolidation. 값이 바뀐 문장을 알아채 저장소에서 빼고, 나눠 묻고, 외우게 한다. `run_exp13_*.sh`가 묶어서 돌린다 |
| `exp14_memo_musique.py`, `exp14_train.py` | MuSiQue에서 MeMo와 견주기. 자료 준비와 집계, MeMo의 학습 방법으로 0.8B를 학습시키기(외우기, 읽기) |
| `exp14_hops.py`, `exp14_direct.py`, `exp14_protoq.py` | 묻는 큰 LLM 없이 기억만 재는 보조 시험. 사실 하나를 묻는 질문, 여러 사실을 이어야 하는 질문, 32B가 실제로 던진 질문 |
| `exp14_link.py` | 시험 문항 정보 없이 문단을 이어, 두 문단을 엮은 질문을 만들기 |
| `serve_memory.py` | 우리 0.8B 모델을 MeMo의 평가 코드가 부를 수 있는 주소 형식으로 띄우는 서버 |
| `run_memo_repro.sh`, `run_exp14_rows2.sh` | MeMo의 평가 코드로 재현을 돌리기, 같은 절차에 우리 쪽 행을 올리기(기억 서버가 멈추면 다시 돌린다) |
| `publish_dashboard.sh` | 표와 대시보드를 다시 만들고 커밋해서 올리고, 사이트(github.com/minjunjee/profile-site의 `dashboard/cMeMo/`)에도 올리기 |
| `make_figures.py`, `make_summary.py`, `make_dashboard.py` | 요약 그림, 요약 문서(`docs/poc-summary.template.md`에 실험 11의 숫자를 채운다), 대시보드(`dashboard/index.html`) |

## 돌리는 법

```bash
# 환경: Square_Attention의 .venv_tc(torch 2.15 cu132, transformers 5.23)에 datasets, peft, accelerate, rank_bm25를 더한 것을 .venv로 건다
export HF_HOME=/data/minjun_dev/hf_home
G5=GPU-446f0d79-347a-62cb-f394-be4a9f8b410e   # 물리 GPU 5. 이 서버는 번호가 아니라 UUID로 지정한다
CUDA_VISIBLE_DEVICES=$G5 .venv/bin/python exp1_wake_write.py prep      # 그다음 wake, retrieve, answer, report
CUDA_VISIBLE_DEVICES=$G5 .venv/bin/python exp3_sleep.py train --row qa_read_text
CUDA_VISIBLE_DEVICES=$G5 .venv/bin/python exp4_correct.py train --row corr_replay
```

스크립트마다 맨 위 주석에 단계 순서가 있다. 답 생성은 batch를 쓰면 48개 중 1개의 답이 달라져서 하나씩 한다. 그래서 평가는 `--shard`로 여러 프로세스에 나눠 돌린다. 학습은 프로세스 하나가 GPU 메모리를 75GB까지 잡으므로 GPU 한 장에 하나만 올린다.

`data`, `runs`, `ckpt`, `logs`는 `/data/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model/` 아래로 건 symlink이고 git에 올리지 않는다. `ckpt_home`도 같은 곳으로 건 symlink다. 큰 파일은 전부 `/data`에 있고 홈 쪽에는 두지 않는다. checkpoint는 모두 합쳐 70GB쯤이고 전부 다시 만들 수 있다. 뒤 실험에 필요한 것은 `ckpt/exp3/qa6_readk_text.pt` 하나다. MeMo의 평가 코드와 그 실행 환경은 `third_party/MeMo`와 `venv_memo`에 있고(둘 다 `/data`로 건 symlink), 채점에 쓰는 OpenRouter key는 git에 올리지 않는 `.env`에 둔다. 쓸 수 있는 GPU는 물리 5, 6, 7번이다(2026-11-30 사용자 지정).
