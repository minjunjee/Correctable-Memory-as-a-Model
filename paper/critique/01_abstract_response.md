# Abstract 비평 1 (Gemini, 사용자가 12월 1일 22:05 KST쯤 전달)에 대한 처리

비평 원문은 사용자가 채팅으로 전달했다. 요청문은 `01_abstract_request.md`다. 아래는 지적마다 받아들였는지와 그 이유다.

| 지적 | 처리 | 이유 |
|---|---|---|
| "matched training FLOPs"라고 해 놓고 바로 뒤의 비교는 FLOPs가 다르다 | 받아들임. 이 말을 TBD 문장(이어서 학습과의 비교)으로 옮겼다 | 실제로 FLOPs를 맞춘 비교는 그 하나뿐이다 |
| 새 문서를 누가 읽는지 모호하다 | 받아들임. "the outdated memory reads the retrieved new facts"로 주어를 박았다 | 읽는 것은 0.8B 기억 모델이다 |
| "untrained model"은 무작위 초기화 모델로 읽힌다 | 받아들임. abstract와 본문 모두 "the pretrained model, before any memorization"으로 바꿨다 | 맞는 지적이다. 본문 1절에도 같은 실수가 있었다 |
| "because the memorized old values override what it reads"는 인과를 단정한다 | 받아들이되 다르게 고쳤다. 원인 진술 대신 관찰을 썼다: 바뀐 단계의 19.6%에서 외운 옛 값으로 답한다 | 단계별 답을 세어 본 근거가 있다(같은 다섯 문장을 읽은 학습 전 모델은 95.6%에 새 값). "interfere" 같은 흐린 말보다 숫자가 낫다 |
| 합치기를 0.25, 0.5만 해 보고 "at most 5.3%"라고 하면 공격받는다. MeMo는 합치기를 덮어쓰기가 아니라 더하기에 쓴다 | 받아들임. "at the largest weight we tried"로 범위를 좁히고 "as MeMo does to add documents"로 바꿨다. 3.2절에 MeMo 공개 코드가 지원하는 다른 합치기(SLERP, TIES, DARE)를 적었다 | 다른 비율과 다른 합치기는 돌리지 않았다. 돌릴지는 실험 쪽 결정이라 사용자에게 묻는다 |
| "36.0%"가 무엇인지 모호하다 | 받아들임. "leaves only 36.0% of unedited cases correct" | |
| "replaying questions"는 답 없는 질문처럼 읽힌다 | 받아들임. "question--answer pairs" | |
| "97.4% of both"가 합산으로 읽힐 수 있다 | 받아들임. "97.4% on edited and 97.4% on unedited cases" | |
| 마지막 문장이 과장이다 | 받아들임. "In this setting"으로 범위를 좁혔다 | 모델 하나, 벤치마크 하나, seed 하나다 |
| 문서에서 질문으로 넘어가는 고리가 없다 | 받아들임. 첫 문장에 "fine-tuned on question--answer pairs generated from the documents"를 넣었다 | |
| 사실 수와 시험 사례의 관계가 급하다 | 받아들임. "multi-hop questions about edited and unedited facts" | |
| 윤문 제안 "such a memory degrades as soon as..." | 받아들이지 않음 | 기억이 나빠지는 것이 아니라 내용이 낡는 것이다. "the facts memorized in its weights become outdated"로 썼다 |
| 윤문 제안의 줄표(—) | 받아들이지 않음 | 문장을 나눠 썼다 |
| 핵심 기여가 TBD(같은 FLOPs의 이어서 학습과의 비교)에 걸려 있다. 지금 abstract는 "replay가 forgetting을 막는다"는 뻔한 결론으로 읽힐 수 있다 | 동의. abstract 메모에 결과별 두 갈래를 적어 두었다 | 결과가 나와야 정할 수 있다 |
| ROME, MEMIT, AlphaEdit 같은 편집 기법이 왜 없냐는 질문이 나온다 | 본문 1절과 7절에서 범위를 긋는다. 기준선으로 넣을지는 사용자에게 묻는다 | 실험이 필요하다. 선행 논문 표로는 1,000개 편집에서 ROME, MEMIT가 크게 무너진다 |
| 큰 LLM에 바로 문서를 읽히면 되지 않냐는 질문이 나온다 | 표 2에 넣을 행으로 TBD를 달았다. 돌릴지는 사용자에게 묻는다 | 기억 모델을 쓰지 않는 기준선이라 범위 밖이지만, 참고값으로는 필요하다. GPU 없이 Claude batch로 돌 수 있다 |
| pass@3 채점, seed 하나, paired bootstrap을 본문에 밝혀라 | 이미 4절에 있다 | |
