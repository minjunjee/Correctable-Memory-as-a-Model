# 실험 27: 3절(합치기, 읽기, 복습)을 표준 Transformer 기억으로 (본 학회 보강, 결과 전)

12월 03일 12:20 KST에 적었다. 결과를 보기 전이다. 코드는 `exp15_mquake.py`와 `exp21_merge.py`를 환경 변수(EXP15_SUFFIX=_q25, EXP15_MEMORY=Qwen/Qwen2.5-1.5B-Instruct, EXP15_FSCALE=2.05)로 돌린다. 출력 `runs/exp15_q25/`, `ckpt/exp15_q25/`. 실행 순서는 `run_exp27.sh`.

## 왜 하나

Gemini 비평 W3과 리뷰 09가 기억 모델이 Qwen3.5 하이브리드 하나뿐이라고 지적했다. MeMo는 Qwen2.5-Instruct를 기억으로 썼다. 논문 3절의 세 주장을 같은 계열의 표준 Transformer(Qwen2.5-1.5B-Instruct)에서 다시 잰다.

## 설계

실험 15와 같은 MQuAKE-Remastered CF-6334 편집 1,000개 분할, 같은 질문 파일, 같은 학습 설정(외우기 6 epoch, 고치기 4 epoch, lr 2e-5, batch 16), 같은 질문자(Claude Haiku 5.5). seed 0.
- world(θ0): 바뀌기 전 사실 5,186개를 외운다.
- editonly(θE): 학습 전 모델에서 바뀐 사실 1,358개만 외운다.
- 합치기: 선형(α = 0.5), task arithmetic, TIES(상위 20%), DARE(p = 0.9). 실험 21과 같은 설정.
- 읽기: 학습 전 모델과 θ0가 지금 유효한 사실 저장소에서 BM25 5문장을 읽는다.
- 복습과 함께 고치기(ours): 실험 15와 같다.
- FLOPs는 0.8B 식에 행렬 곱 매개변수 비(1.543B / 0.752B = 2.05)를 곱해 어림한다.

## 판정 기준 (결과 전)

1. 합치기: 선형 α = 0.5와 TIES의 바뀐 답 사례 여러 단계 정답률이 모두 20% 이하이면 "표준 Transformer에서도 합치기는 바뀐 값을 넣지 못한다".
2. 읽기: θ0 + 읽기의 바뀐 답 사례 정답률이 학습 전 모델 + 읽기보다 15점 이상 낮으면(문장 단위 paired bootstrap 구간이 0을 넘지 않음) "표준 Transformer에서도 외운 기억이 읽은 새 값을 누른다". 5점 안이면 "이 현상은 Qwen3.5에 한정된다"로 쓰고 본문을 고친다.
3. 복습: ours의 바뀐 답 사례 정답률이 90% 이상이면 "복습과 함께 고치면 된다".

진행 기록(12:21 KST): `run_exp27.sh`에 GPU 7의 앞 작업 PID를 넘길 때 pgrep이 셸 PID를 하나 더 잡아, Qwen2.5 θE(editonly) 학습이 Qwen2.5 곡선 실험과 같은 GPU 7에서 12:20에 바로 시작했다. 두 작업이 함께 77GB로 들어가 그대로 둔다(둘 다 느려진다). 같은 때 띄운 0.8B θE 24 epoch 학습(실험 26)은 메모리가 모자라 스스로 멈췄고(`logs/exp26/train_editonly_e24_oom.log`), GPU 7의 두 작업이 끝나면 다시 돈다.
