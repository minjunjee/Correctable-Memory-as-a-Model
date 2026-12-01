# 비평 3 (Gemini, 원고 전체 두 번째, 사용자가 12월 1일 밤 전달)에 대한 처리

## 사실 확인부터 한 것

| 지적 | 확인 결과 |
|---|---|
| [치명적] 표 2의 "Correction with replay, reading" 행이 바뀐 답 98.0, 원래 답 97.6인데 5.2절은 97.6이라고 쓴다 | 원고와 PDF의 표는 바뀐 답 97.6, 원래 답 98.0이고 결과 파일(`ours-read`: 0.976, 0.980)과 본문이 모두 같다. Gemini가 열을 바꿔 읽은 것으로 본다. 고칠 것 없음 |
| 3.2절 식에서 α가 빠졌다 | 원고에는 있다. 줄 끝에서 "+"와 "αθ_E" 사이가 끊겨 글자 추출에서 빠진 것으로 본다. 오해를 막으려고 식을 따로 한 줄(display)로 뺐다 |
| 표 1의 |E| | 비평 2 때 확인했다. 제대로 찍힌다 |
| 학습 질문 없는 45개가 모두 바뀌지 않은 사실인가 | 맞다. 바뀐 사실의 새 값은 모두 질문이 있다. 3.1절에 "all of them unchanged ones"를 넣었다. F0에는 같은 이유로 질문이 없는 사실이 65개(그 가운데 20개는 바뀔 사실의 옛 값)다 |

## 비평이 놓쳤고 내가 찾은 것

ACL 형식 지침은 abstract를 200단어 이하로 정한다(acl-style-files의 formatting.md: "It should be no longer than 200 words"). 비평 1, 2를 반영하며 294단어가 되어 있었다. 비평 3의 윤문안은 더 길었다. 문장마다 숫자 하나만 남기고 199단어(TBD 문장 포함)로 줄였다.

## 받아들인 것

| 지적 | 고친 것 |
|---|---|
| abstract 마지막 문장이 replay만 주어로 세워 앞 문장(이어서 학습도 같다)과 어긋난다 | "keeping a memory correct requires updating its weights together with unchanged facts" |
| 6절의 발견(묻는 모델이 반사실적 답을 의심)이 abstract와 기여 목록에 없다 | abstract에 한 문장, 1절 결과 문단에 네 번째 발견, 기여 목록에 네 번째 항목을 넣었다 |
| "noise"는 통계적으로 엄밀하지 않다 | "mostly reflect the executive rather than the memory" |
| 370, 240의 모수 3,000이 안 보인다 | "87.3% of the 3,000 edited questions ... misses 382, and in 370 of these ..."로 이어지게 썼다 |
| 키워드 목록을 부록에 밝히고, 키워드 탐지는 놓칠 수 있으니 하한으로 읽어라 | 부록 B에 목록 전체를 적었다. "at least 240 ... (65%); ... lower bound", "precision 20/20" |
| 5.5의 "about 98%"는 63개 표본에서 뭉뚱그린 값이다 | 정확한 값과 표본 수: 98.2%, 98.4%, "only 63 unedited cases" |
| 각주 3이 장황하고 방어적이다 | 두 문장으로 줄였다. 다만 윤문안의 "selected a priori"는 쓰지 않았다. 예시 수만 맞춘 행의 결과는 그 결정 전에 봤기 때문이다. "before its result was known"으로 썼다 |
| "suggest themselves", "cannot be told apart", "over 99.5%", "whatever the memory does", "often answered" | 각각 "are natural candidates", "neither difference is significant", "99.7%", "regardless of how well the memory is corrected", "frequently answered" |

## 받아들이지 않은 것

| 제안 | 이유 |
|---|---|
| "executive's parametric knowledge imposes an upper bound" | "parametric"은 이 문맥에서 덧붙는 것이 없어 "own knowledge ... caps"로 썼다 |
| 윤문안의 줄표 | 쓰지 않는다 |
| abstract 윤문안 전체 | 200단어 규정을 넘는다 |

## 실험이 필요해서 사용자에게 다시 묻는 것 (비평 2와 같다)

1. 읽기의 지시 민감도 (학습 없음, 추론 한 번)
2. 보간 비율 0.6~0.9, TIES나 DARE
3. 묻는 모델이 문서를 직접 읽는 행

## 외부 논문 숫자 확인

비평이 짚은 "[메모]"의 숫자들을 원문을 여는 agent에게 맡겼고(12월 1일 23시대), agent가 arXiv HTML과 ACL Anthology PDF를 직접 읽었다.

| 주장 | 결과 | 본문에서 고친 것 |
|---|---|---|
| MeMo Table 2: MuSiQue 48.3 대 HippoRAG 2 42.2 | 맞다(48.30 ± 1.25, 42.17 ± 0.12). HippoRAG 2는 MeMo 저자가 같은 묻는 모델(Qwen2.5-32B)로 다시 돌린 값 | "run with the same executive"를 붙였다 |
| MeMo Table 6: 합치면 26.85 → 15.81, 합치기 가운데 최고 | 맞다. 15.81은 6가지 방법 14개 설정 가운데 TIES(ρ=0.3)의 값 | "the best of fourteen merging settings, TIES" |
| MeMo는 겹치지 않는 묶음을 더하는 것만 재고 바뀌는 묶음은 future work | 맞다. 다만 원문 표현은 "extensions to dynamic corpora" | 표현을 원문대로 |
| 기억 모델을 쓰는 이유(비용) | 논문 본문에 있다: 기억의 답 길이가 묶음 크기와 무관해 추론 비용이 일정하다. 프라이버시 이유는 없다 | 1절의 이유를 이것으로 바꾸고 MeMo를 인용. "주인이 학습시키는 작은 모델에 머문다"는 근거가 없어 뺐다 |
| MQuAKE: MEMIT 5.4% | **틀렸다.** EMNLP 2023판 Table 5는 k=3000에서 1.8. 5.4는 2024년 arXiv v3에서 부분집합을 고친 뒤의 값. "3,000 edits"도 틀렸다(3,000 사례의 편집, 사례마다 1~4개) | 1.8%와 "the edits of 3,000 cases"로 바꿨다 |
| TemporalWiki: 차이만 학습해도 비슷하거나 낫고 12배 싸다 | 맞다. 다만 12배는 K-Adapter의 값이고, 그냥 차이만 학습하면 안 바뀐 지식을 잊는다. Mix-review가 기준선으로 들어 있다(처음 학습 자료를 섞음) | 세 가지를 모두 넣었다. 3.3의 Mix-Review 인용에서 확인하지 못한 CKL 인용은 뺐다 |
| 2026년 preprint 넷은 이미 굳힌 값을 덮어쓰지 않는다 | 셋(Language Models Need Sleep, EVAF, UniMem)은 맞다. CLAM은 LongMemEval의 knowledge-update 질문을 재지만, 옛 값이 weight에서 덮어쓰였는지는 따로 보지 않는다 | 문장을 그대로 바꿨다 |
| CMC는 바깥 기억이다 | 맞다. MQuAKE-Remastered CF-3k의 앞 800개 두 단계 사례로 흐름을 만들고(옛 사실 뒤에 새 사실이 글로 들어옴), 그래프에 정리해 얼린 reader가 읽는다 | 설명을 구체적으로 바꿨다 |

MeMo의 합치기 실험에서 가장 나은 것이 TIES였다는 점은, 우리 쪽에서 선형 합치기만 돌린 것에 대한 반박을 더 무겁게 만든다. TIES를 돌리는 실험이 더 필요해졌다.
