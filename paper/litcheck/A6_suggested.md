# A6 원문 확인: reviewer가 제안한 네 편 (StreamingQA, MemoryLLM, Gekhman et al., Active Reading)

2026-12-03 04:07 KST에 서지 확인 agent가 썼다. 네 편 모두 실제로 있는 논문이고, 출판처도 reviewer가 짐작한 대로다. Active Reading만 arXiv preprint가 아니라 ICLR 2026에 실렸다. 인용문은 원문 그대로 옮겼고, 위치는 절, 표, 그림과 출판본 PDF의 쪽 번호로 적었다. 읽지 못했거나 원문에서 찾지 못한 것은 UNVERIFIED 또는 "논문에 없음"으로 적었다. 기억으로 채운 내용은 없다. 원문 숫자를 바탕으로 내가 따로 해석한 문장에는 **[우리 해석]**을 붙였다. 검증한 BibTeX은 같은 폴더의 `A6.bib`에 있다.

## 읽은 범위

네 편 모두 arXiv HTML 최신판을 text로 바꿔 본문, 부록, 참고문헌까지 전부 읽었다. 그다음 출판본 PDF를 받아 text로 바꾸고, 인용할 문장과 표 숫자가 출판본에도 같은지 대조했다. 쪽 번호는 출판본 PDF의 쪽이다.

| 논문 | 전부 읽은 판 | 대조한 출판본 | 비고 |
|---|---|---|---|
| StreamingQA | arXiv 2205.11388v1 HTML | PMLR v162 PDF, 19쪽 | 그림은 숫자 없이 보지 않았다. 숫자는 부록 표 6, 7에서 가져왔다 |
| MemoryLLM | arXiv 2402.04624v2 HTML | PMLR v235 PDF, 14쪽 | 표 1 숫자가 두 판에서 같다. 그림 4~7은 이미지를 열어 보지 않았다 |
| Gekhman et al. | arXiv 2405.05904v3 HTML | ACL Anthology PDF, 20쪽 | 부록 A~K 중 B, E, F, G를 읽었다. C, D, H~K는 제목과 첫 문단만 보았다 |
| Active Reading | arXiv 2508.09494v1 HTML | ICLR 2026 proceedings PDF, 16쪽 | 본문과 부록 전부. 그림 2, 5, 6은 PDF를 그림으로 그려 눈으로 읽었다 |

출판처는 각 출판사 페이지에서 직접 확인했다. StreamingQA와 MemoryLLM은 PMLR 논문 페이지, Gekhman et al.은 ACL Anthology 페이지와 그곳의 BibTeX, Active Reading은 ICLR proceedings 페이지와 그곳의 BibTeX, 그리고 OpenReview API를 보았다. OpenAlex API에서도 네 편의 출판처가 같게 나왔다. `paper-search` skill은 script가 설치되어 있지 않아서, 그 skill이 쓰는 OpenAlex API를 직접 불렀다. Semantic Scholar API는 요청 한도 초과(429)로 답을 받지 못했다.

## 0. 요약

| 논문 | 확인한 출판처 | 무엇을 보였나 | 우리 논문과의 관계 |
|---|---|---|---|
| Liška et al. 2022, StreamingQA | ICML 2022, PMLR 162:13604–13622 | 뉴스가 시간 순으로 쌓일 때 closed-book LM을 달마다 fine-tuning하면 좋아지지만 처음부터 다시 학습한 모델에 못 미친다. 검색 index에 새 기사를 넣는 것이 가장 큰 개선이고, 그 위에 generator LM을 갱신하면 조금 더 좋아진다 | 새 지식을 더하는 상황만 다룬다. 같은 사실의 값이 바뀌어 옛 값과 새 값이 충돌하는 경우는 "did not tackle"이라고 미래 과제로 남겼다. 우리 논문이 다루는 빈자리다 |
| Wang et al. 2024, MemoryLLM | ICML 2024, PMLR 235:50453–50466 | Llama2-7B의 각 layer에 memory token을 두고, 새 글을 forward pass만으로 이 memory에 써 넣는다. ZsRE와 CounterFactual 편집 benchmark에서 사실 한 문장을 써 넣은 뒤 편집 성공률이 98.5~99.8%였다 | 업데이트를 weight 학습이 아니라 memory에 글을 써 넣는 일로 푼 다른 설계다. CounterFactual은 원래 사실을 거짓 사실로 바꾸는 편집이므로 지식 업데이트를 평가한 셈이다. 다만 옛 값을 학습한 memory가 새 값을 받는 상황은 시험하지 않았다 |
| Gekhman et al. 2024 | EMNLP 2024 main, pp. 7765–7784 | 모델이 모르는 사실의 QA 예제는 아는 사실의 예제보다 훨씬 느리게 학습되고, 결국 학습되면 다른 질문에서 틀린 답이 선형으로 늘어난다 | 우리 기억 모델은 바로 "모르는 사실을 fine-tuning으로 넣는" 경우다. 그런데 이 논문은 사실 하나를 질문 하나로만 학습하고, 학습한 사실을 다른 표현으로 물었을 때 답하는지는 재지 않는다. 지식 업데이트도 일부러 빼고 실험했다(부록 F) |
| Lin et al. 2026, Active Reading | ICLR 2026 (poster), pp. 120605–120620. arXiv는 2025년 8월 | 모델이 문서마다 공부 전략을 스스로 만들고, 각 전략으로 문서를 다시 쓴 synthetic data로 학습한다. Llama 3.1 8B가 SimpleWikiQA 66.25%, FinanceBench information-extraction 66.18%에 이르렀다. 다양성이 중요하다는 근거는 self-BLEU와 data 크기 곡선이고, 변형 수를 직접 바꾸는 통제 실험은 없다 | 같은 학습 step에서 distinct한 synthetic data가 많을수록 좋아진다는 점이 우리 paraphrase 실험과 같은 방향이다. 질문을 거의 모든 답에 대해 만든 synthetic QA가 coverage는 가장 높은데 정확도는 47.87%에서 멈춘다는 점도 우리 결과와 맞는다. 하지만 질문 하나당 변형 수를 통제하지 않았고, 바뀐 사실은 다루지 않는다 |

reviewer 질문에 대한 짧은 답은 이렇다. 네 편 모두 존재하고 저자와 출판처가 맞다. Active Reading은 reviewer가 쓴 arXiv 2508.09494가 맞지만 ICLR 2026 출판본이 있으니 출판본으로 인용한다. 네 편 중 우리 논문의 핵심 상황, 즉 질문으로 학습한 기억 모델이 옛 값을 외운 뒤 사실이 바뀌는 상황을 직접 다룬 논문은 없다.

---

## 1. Liška et al. 2022, "StreamingQA: A Benchmark for Adaptation to New Knowledge over Time in Question Answering Models"

### 1.1 서지 (확인함)

- 저자는 PMLR PDF 서명란 순서로 Adam Liška, Tomáš Kočiský, Elena Gribovskaya, Tayfun Terzi, Eren Sezener, Devang Agrawal, Cyprien de Masson d'Autume, Tim Scholtes, Manzil Zaheer, Susannah Young, Ellen Gilsenan-McMahon, Sophia Austin, Phil Blunsom, Angeliki Lazaridou이다. 앞의 네 명은 "Equal contribution in random order"로 표시되어 있다. 소속은 대부분 DeepMind이다.
- 출판처는 Proceedings of the 39th International Conference on Machine Learning (ICML 2022), PMLR volume 162, pages 13604–13622이다. PMLR 페이지 `proceedings.mlr.press/v162/liska22a.html`에서 확인했다.
- arXiv:2205.11388은 v1 하나뿐이고 2022년 5월 23일에 올라왔다.
- PMLR BibTeX은 이름에서 발음 기호를 뺐다(Liska, Kocisky). BibTeX에는 PDF 서명란대로 발음 기호를 넣었다.

### 1.2 무엇을 하는가

2007~2020년 영어 WMT 뉴스 기사 약 1,100만 건에 날짜를 붙이고, 질문에도 "이 질문을 한 날짜"를 붙인 QA dataset을 만들었다. 평가는 2020년의 분기마다 하고, 모델은 그 분기까지 나온 기사만 쓸 수 있다. 평가 질문은 생성 질문 약 2.8만 개와 사람이 쓴 질문 약 8.8천 개이고, 지난달 기사에 대한 recent 질문과 2007년 이후 아무 시점 기사에 대한 past 질문으로 나뉜다. 모델은 세 종류다. closed-book(CB)은 448M Transformer-XL LM을 QA로 fine-tuning한 것이다. open-book(OB)은 같은 LM을 generator로 쓰는 RAG에 DPR로 20개 passage를 가져온다. FiD는 T5-base에 64개 passage를 넣는다. LM은 세 가지로 준비한다. 2019년 말까지만 학습한 Stale, Stale을 2020년 기사로 달마다 이어서 fine-tuning한 FT, 2020년 말까지 처음부터 다시 학습한 Retr.이다. open-book 모델은 항상 2020년 기사를 검색 index에 추가한다(IU, index update). 옛 기사는 index에서 지우지 않는다.

### 1.3 주요 결과와 인용

**closed-book에서 달마다 fine-tuning하면 좋아지지만 재학습에 못 미친다.** §4.1 (PDF p.5): "we observe that CB+Retr. outperforms or is on par with all other models, and so vanilla adaptation that we consider for CB+FT should be improved to bridge the gap from fine-tuning to retraining." 생성 질문 recent subset의 F1은 Stale 0.1845, FT가 해당 분기까지 학습했을 때(lag 0Q) 0.2270, Retr. 0.2389이다(부록 표 6, PDF p.19). 서론(PDF p.2)은 같은 결과를 "incremental fine-tuning works reasonably well without causing catastrophic forgetting"으로 요약하고, 각주 2에서 한 달치 fine-tuning이 "95% fewer steps than full retraining"라고 적었다.

**index 갱신이 가장 큰 개선이고, generator 갱신은 그 위에 조금 더한다.** §4.2 (PDF p.6): "Our results indicate that although the major performance gain comes from updating the search index, updating knowledge in the LM generator improves performance on recent subset questions too." 2020년 전체 질문에 대한 static 평가(부록 표 7, PDF p.19)에서 생성 질문 recent subset의 F1은 다음과 같다.

| 모델 | Stale generator, index만 갱신 (IU) | generator를 달마다 fine-tuning (IU+FT) | generator 재학습 (IU+Retr.) |
|---|---|---|---|
| OB (RAG) | 0.3393 | 0.3383 | 0.3685 |
| FiD | 0.5616 | 0.5776 | 0.5697 |
| 참고: closed-book | Stale 0.1822 | FT 0.2287 | Retr. 0.2390 |

RAG형 OB에서는 generator를 fine-tuning해도 나아지지 않았고(0.3393에서 0.3383), 재학습해야 올랐다. 초록의 "models with an outdated underlying LM under-perform those with a retrained LM"은 이 비교를 가리킨다.

**어느 쪽이 유리한지는 entity 빈도에 따라 다르다.** 서론(PDF p.2): "parametric and semi-parametric approaches to adaptation are complementary: parametric adaptation improves accuracy of questions about frequent knowledge/named entities, where semi-parametric, dense retrieval-based methods can under-perform". §4.3에 따르면 자주 나오는 entity일수록 DPR recall@1이 약 5%p 떨어지고 generator 성능은 오른다.

**값이 바뀔 수 있는 질문이 더 어렵고, 충돌하는 정보는 다루지 않았다.** §4.4 (PDF p.8): "the open-book models generally performed worse on “updated” questions (e.g., 0.435 vs 0.494 F1 for FiD+IU+FT on past, generated)". 이 분석은 저자도 "preliminary"라고 했다. §6 Future work (PDF p.9): "While we study adaptation to new knowledge, retrieving conflicting information due to updated knowledge (e.g., “How many seasons are in Game of Thrones?”) is another important direction we did not tackle here." 같은 절에 "the problem of what to compress into weights or what to add to the search space"도 미래 과제로 적혀 있다.

### 1.4 우리 논문과의 관계

StreamingQA는 "검색 index에 새 문서를 넣는 것이 가장 싸고 효과가 크며, LM을 갱신하면 조금 더 낫다"는 우리 논문의 출발점이 되는 선행 연구다. 그러나 이 논문의 parametric 업데이트는 raw 뉴스 기사로 LM을 fine-tuning하는 것이고, 질문으로 학습한 기억 모델이 아니다. 또 새 사실이 더해지는 상황만 보았고, 같은 사실의 값이 바뀌어 옛 기사와 새 기사가 index에 함께 있을 때 무엇이 일어나는지는 저자가 직접 하지 않았다고 썼다. 우리 HoH 실험의 text store도 옛 문장을 지우지 않으므로 같은 조건이다. 그래서 이 논문은 Related Work에서 "temporal adaptation 연구는 새 지식 추가를 보았고, 값이 바뀌는 충돌은 남겨 두었다"는 문장의 근거로 인용하는 것이 맞다. 우리 Table의 "reading"이 기억 모델을 고치지 못한다는 결과와, StreamingQA에서 RAG generator를 fine-tuning해도 recent F1이 오르지 않은 결과(0.3393에서 0.3383)는 둘 다 "generator 쪽 업데이트가 쉽지 않다"는 방향이지만, 설정이 달라 같은 현상이라고 쓰면 안 된다 **[우리 해석]**.

---

## 2. Wang et al. 2024, "MEMORYLLM: Towards Self-Updatable Large Language Models"

### 2.1 서지 (확인함)

- 저자는 Yu Wang, Yifan Gao, Xiusi Chen, Haoming Jiang, Shiyang Li, Jingfeng Yang, Qingyu Yin, Zheng Li, Xian Li, Bing Yin, Jingbo Shang, Julian McAuley이다. UC San Diego, Amazon, UCLA 소속이고, 첫 저자는 Amazon 인턴 중에 한 일이라고 적혀 있다.
- 출판처는 Proceedings of the 41st International Conference on Machine Learning (ICML 2024), PMLR volume 235, pages 50453–50466이다. PMLR 페이지 `proceedings.mlr.press/v235/wang24s.html`에서 확인했고, PMLR 목록은 OpenReview forum `p0lKWzdikQ`로 연결된다.
- 제목 표기는 PMLR과 arXiv 모두 "MEMORYLLM"이고, 본문에서는 MemoryLLM이라고 쓴다.
- arXiv:2402.04624는 v1이 2024년 2월 7일, v2가 2024년 5월 26일이다. v2와 PMLR PDF의 절 구성과 표 1 숫자는 같다.

### 2.2 무엇을 하는가

Llama2-7B의 32개 layer마다 memory token 7,680개를 둔다. 각 token은 hidden state와 같은 4,096차원 vector이고, 모두 합치면 1.066B개의 값이다(§3.3, PDF p.5). 답을 만들 때는 입력 token이 그 layer의 memory token 전부에 attention한다. 새 글을 써 넣을 때(self-update)는 각 layer에서 memory의 마지막 K=256개 token과 새 글의 hidden state를 함께 transformer layer에 넣고, 출력의 마지막 256개 hidden state를 새 memory token으로 쓴다. 기존 memory에서는 256개를 무작위로 지워 크기를 유지한다(§3.1.2, 그림 1). 이 과정에는 back-propagation이 없다. 문제 정의(§2.1, PDF p.2)에 "potentially eliminating the need for back-propagation for efficiency"라고 적혀 있다. 무작위로 지우기 때문에 오래된 내용은 한 번 쓸 때마다 K/N 비율로 지수적으로 사라진다(§3.1.3). 이 구조가 동작하도록 C4 데이터로 next-token prediction 학습을 A100 8장에서 3일 동안 했다(§4.2). 학습 중에 Llama2 weight도 갱신하는지는 내가 읽은 본문에 명시되어 있지 않다(UNVERIFIED). 학습이 끝난 뒤에는 Llama2 쪽 parameter를 고정하고 memory만 바뀐다고 §2.2에 적혀 있다.

### 2.3 지식 업데이트와 편집 평가

reviewer가 물은 "업데이트나 편집을 평가했는가"에 대한 답은 "그렇다"이다. ROME(Meng et al., 2022)의 평가 설정을 따라 ZsRE의 처음 10,000개와 CounterFactual의 처음 2,000개로 평가했다(§4.3.1, PDF p.6). CounterFactual에 대해서는 "Each example includes the question, the original fact, and the false fact, where we aim to inject the false fact into the model."이라고 썼다. 원래 사실을 거짓 사실로 바꾸는 것이므로 이미 아는 사실을 업데이트하는 평가다. 편집 방법은 사실 문장을 memory에 써 넣는 것이다. 표 1 설명(PDF p.6)은 "“w/EF” means “with editing facts”, indicating the model after updating the memory pool with the new fact."이다.

| 방법 | ZsRE Score | Efficacy | Generalization | Specificity | CounterFactual Score | Efficacy | Generalization | Specificity |
|---|---|---|---|---|---|---|---|---|
| Llama2-7B | 55.6 | 55.9 | 54.7 | 56.3 | 20.7 | 13.7 | 16.6 | 83.4 |
| FT | 50.3 | 78.6 | 80.6 | 29.0 | 10.0 | 99.7 | 96.9 | 3.6 |
| ROME | 69.3 | 88.7 | 70.2 | 56.3 | 69.2 | 82.6 | 75.2 | 55.8 |
| IKE (문맥에 사실을 넣음) | - | - | - | - | 70.7 | 99.8 | 96.2 | 45.4 |
| MemoryLLM-7B (w/ EF) | 79.2 | 99.8 | 96.7 | 57.1 | 75.3 | 98.5 | 82.2 | 57.0 |

Efficacy는 편집한 질문의 정답률, Generalization은 그 질문을 바꿔 쓴 질문의 정답률, Specificity는 관련 없는 사실의 정답률이고, Score는 셋의 조화평균이다. 본문은 첫 지표를 "Efficiency"라고 쓰고 표는 "Efficacy"라고 써서 이름이 어긋난다. 편집을 한 건씩 새 memory에서 했는지, 여러 건을 이어서 써 넣었는지는 본문에 적혀 있지 않다(UNVERIFIED). 편집 직후에 바로 평가한 것으로 읽힌다. 새로 쓴 token은 그 시점에 지워지지 않기 때문이다(§3.4 "there is no random dropping applied to the new memory tokens at the last update").

**보존 실험.** 질문의 답이 든 문단을 먼저 써 넣고 다른 문단을 계속 써 넣으며 정답률을 쟀다. §4.5 (PDF p.7): "Our findings indicate that the model retains knowledge even after 20 updates. However, it falls short of the exponential decay curve representing the upper bound." 숫자는 그림 5에만 있고 나는 그림을 열어 보지 않았다(UNVERIFIED). memory를 계속 갱신해도 망가지지 않는지 보는 실험(§4.6, PDF p.8)은 "We continue running for up to 650,000 steps for 3 days"이다. 초록은 "nearly a million memory updates"라고 써서 본문의 650,000과 다르다. arXiv HTML에는 "33 days"로 보이는데, 이는 수식 변환 오류로 숫자가 두 번 찍힌 것이고 PDF는 "3 days"이다.

같은 사실의 옛 값과 새 값이 둘 다 memory에 있을 때 어느 쪽을 답하는지 보는 실험은 논문에 없다. 오래된 내용을 지우는 방식은 내용과 상관없는 무작위 삭제다. 논문의 "MemoryLLM only forgets stale knowledge at an exponential decay rate"(§3.1.2, PDF p.3)에서 stale은 "먼저 써 넣은 것"이라는 뜻이고 "값이 틀리게 된 것"이라는 뜻이 아니다.

### 2.4 우리 논문과의 관계

MemoryLLM은 업데이트를 weight 학습이 아니라 memory token에 글을 써 넣는 일로 처리하는 다른 설계다. 우리 기억 모델은 생성 질문으로 weight를 fine-tuning하고, 우리가 시험한 "reading"은 기억 모델이 검색된 새 문장을 문맥으로 읽는 것이다. MemoryLLM의 CounterFactual 결과는 문맥에 가까운 memory에 새 사실을 넣으면 Llama2가 pretraining에서 배운 원래 답을 98.5% 이기고 새 답을 낸다는 것이다. 우리 결과에서는 옛 값을 fine-tuning으로 막 외운 기억 모델이 새 문장을 읽어도 옛 값을 자주 낸다. 두 결과를 나란히 쓰면 "pretraining 지식은 문맥으로 쉽게 덮이지만, 질문으로 막 외운 값은 잘 덮이지 않는다"는 대비가 된다. 다만 모델, 데이터, 편집 방식이 모두 달라서 이것은 가설로만 쓸 수 있다 **[우리 해석]**. Related Work에서는 "self-updating memory 구조(MemoryLLM)는 편집 benchmark에서 새 사실 하나를 써 넣은 직후를 평가했고, 옛 값을 학습한 memory를 고치는 상황은 다루지 않았다"로 인용하는 것이 안전하다.

---

## 3. Gekhman et al. 2024, "Does Fine-Tuning LLMs on New Knowledge Encourage Hallucinations?"

### 3.1 서지 (확인함)

- 저자는 Zorik Gekhman, Gal Yona, Roee Aharoni, Matan Eyal, Amir Feder, Roi Reichart, Jonathan Herzig이다. Technion과 Google Research 소속이다.
- 출판처는 Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (EMNLP 2024), pages 7765–7784, Miami, Florida, USA, November 2024, ACL이다. ACL Anthology ID는 `2024.emnlp-main.444`, DOI는 `10.18653/v1/2024.emnlp-main.444`이다. main conference long paper이고, arXiv v3 comment에 "Accepted as a long paper at EMNLP 2024"라고 적혀 있다.
- arXiv:2405.05904는 v1이 2024년 5월 9일, v3가 2024년 10월 1일이다.

### 3.2 무엇을 하는가

PaLM 2-S base model과 EntityQuestions(Wikidata의 (subject, relation, object)를 질문으로 바꾼 closed-book QA)의 12개 relation을 쓴다. 먼저 학습 예제마다 모델이 이미 그 답을 아는지 잰다. 4-shot prompt 10개로 greedy 답 1개와 temperature 0.5 sample 16개씩을 뽑고, 맞힌 비율에 따라 HighlyKnown, MaybeKnown, WeaklyKnown, Unknown으로 나눈다(SliCK, §3). Unknown은 greedy와 sampling 어느 쪽으로도 한 번도 정답을 내지 못한 예제다. 그다음 학습 set 크기는 고정하고 Unknown 비율만 바꿔 가며 full fine-tuning을 50 epoch까지 한다(learning rate 1e-5, batch 128, 부록 E). test set은 학습 set과 겹치지 않는 사실로 만들었으므로, test 정확도가 떨어지면 원래 알던 사실을 틀리게 답한 것, 즉 hallucination이 늘어난 것으로 해석한다(부록 B.2).

### 3.3 주요 결과와 인용

**모르는 사실은 느리게 학습된다.** 초록 (PDF p.1): "We demonstrate that large language models struggle to acquire new factual knowledge through fine-tuning, as fine-tuning examples that introduce new knowledge are learned significantly slower than those consistent with the model's knowledge." §4.3 (PDF p.5): dev 성능이 가장 높은 early_stop 시점(5~10 epoch)에 모델은 Known 예제의 대부분을 맞히지만 Unknown은 "only a small fraction"만 맞힌다(그림 1, 그림 4).

**결국 학습되면 hallucination이 선형으로 는다.** 초록: "as the examples with new knowledge are eventually learned, they linearly increase the model's tendency to hallucinate." §4.4의 선형 모델에서 test 정확도는 학습한 Known 예제 비율에 계수 7.3, 학습한 Unknown 예제 비율에 계수 −8.3으로 움직였고 R²는 0.86이었다(표 1). 학습에 쓰지 않은 7개 relation의 test에서도 계수가 3.2와 −3.0, R²가 0.95로 같은 방향이었다(§4.5). early_stop에서는 Unknown 예제를 빼도 결과가 거의 같아 "neutral effect"였지만, 50 epoch까지 학습하면 Unknown 비율에 비례해 나빠졌다(§4.2, PDF p.5). 50% Unknown 학습 set에서 Unknown 예제의 답을 "I don't know"로 바꾸면 답한 질문의 정확도가 early_stop 43.0%에서 61.8%가 되고, 50 epoch에서도 61.8%를 유지했다(§7, 표 3, PDF p.8).

**지식 업데이트는 일부러 뺐다.** 부록 F (PDF p.18): 실존 subject에 가짜 object를 붙이는 방식은 "may compromise our study as in many cases this will introduce knowledge updates and not new knowledge"라서 쓰지 않았고, "since the original (correct) triplet may be known to the model we essentially do not simulate introducing new factual knowledge but updating existing knowledge."라고 설명한다.

**한계.** §11 (PDF p.9): "Our experiments were conducted using a single LLM, and thus it is unclear whether results will vary with different LLMs." Unknown으로 분류된 test 예제의 학습 후 정확도는 3.2% 이하였다(표 2).

### 3.4 우리 논문과의 관계

우리 기억 모델은 새 문서의 사실, 즉 모델이 원래 모르는 사실을 생성 질문 fine-tuning으로 넣는다. Gekhman et al.의 Unknown 예제 학습과 같은 상황이므로, "fine-tuning으로 새 사실을 넣으면 느리고 부작용이 있다"는 배경 문장에 이 논문을 인용해야 한다. 두 연구가 재는 것은 다르다. 이 논문은 사실 하나를 질문 하나로 학습하고, 다른 사실에 대한 test 질문의 정확도를 잰다. 학습한 사실을 다른 표현으로 물었을 때 답하는지는 재지 않는다. 우리는 학습 질문을 96~100% 맞히게 학습한 뒤, 같은 사실을 처음 보는 표현으로 물어 정확도를 잰다. 그래서 "학습 질문은 다 맞혀도 새 표현으로는 못 꺼낸다"는 우리 결과는 이 논문과 겹치지 않는다. 또 이 논문은 지식 업데이트를 실험에서 명시적으로 뺐으므로, 우리의 바뀐 사실 실험은 이 논문이 남긴 경우를 다룬다. 우리는 기억 모델이 학습한 사실 바깥의 질문에서 틀린 답이 늘었는지는 재지 않았다. 이 논문을 인용하면 reviewer가 그 점을 물을 수 있으니 Limitations에 한 줄 두는 것이 좋다 **[우리 해석]**.

---

## 4. Lin et al. 2026, "Learning Facts at Scale with Active Reading"

### 4.1 서지 (확인함)

- 저자는 Jessy Lin, Vincent-Pierre Berges, Xilun Chen, Wen-Tau Yih, Gargi Ghosh, Barlas Oğuz이다. ICLR PDF 서명란에는 모두 FAIR at Meta로 적혀 있고, arXiv HTML에는 Jessy Lin이 UC Berkeley로 적혀 있다.
- 출판처는 ICLR 2026이다. ICLR proceedings 페이지와 그곳의 BibTeX에서 pages 120605–120620을 확인했다. PDF 머리말은 "Published as a conference paper at ICLR 2026"이고, OpenReview forum `mRi2cJDtIS`의 venue는 "ICLR 2026 Poster"이다.
- arXiv:2508.09494v1은 2025년 8월 13일에 올라왔고 v1 하나뿐이다. reviewer가 쓴 "Lin et al. 2025"는 arXiv 연도다. 출판본으로 인용하면 2026이 된다.
- 이름 표기가 서로 다르다. ICLR proceedings 페이지와 BibTeX은 "Scott Yih", "Barlas Oguz"로 쓰고, PDF 서명란과 arXiv는 "Wen-Tau Yih", "Barlas Oğuz"로 쓴다. BibTeX에는 PDF 서명란을 따랐다.
- arXiv HTML 머리말에 "date: August 24, 2026"이라는 문구가 있는데, 제출일(2025년 8월)과 맞지 않는다. LaTeX의 오늘 날짜가 다시 찍힌 것으로 보인다 **[우리 해석]**. 서지에는 쓰지 않는다.

**arXiv v1과 ICLR 출판본의 차이.** 표와 숫자는 같다. 문장 몇 곳이 달라졌다. arXiv §2는 "Our method encompasses all these methods and outperform them due to increased diversity in generation"이라고 단정했는데, ICLR §2 (PDF p.3)는 "Our method is a superset of these specific data generation methods, and we hypothesize that we outperform them due to increased diversity in generation"으로 낮춰 썼다. "Meta WikiExpert"는 "WikiExpert"가 되었고, 참고문헌에 Park et al. (2025)이 추가되었다. 인용은 ICLR 판 문장으로 한다.

### 4.2 무엇을 하는가와 데이터 생성 방식

학습시킬 문서마다 두 단계로 synthetic data를 만든다(§3, 그림 1, PDF p.2~4). 첫 단계에서 모델에게 그 문서를 공부할 전략 목록을 만들게 한다. 예시는 수상자 연표 만들기, 이름으로 노래 만들기, 아는 사람과 연결하기 같은 것이다. 둘째 단계에서 전략 하나와 문서를 함께 주고 "Apply this strategy to the following document"라고 해서 문서를 다시 쓰게 한다. 전략 prompt는 두 가지다. task-agnostic prompt는 "What are some strategies specific to this document that I can use to help me learn and remember all of the information contained?"라고 묻는다(부록 D.3.1). task-specific prompt는 "I need to study for a trivia competition. Generate a list of questions that covers every piece of information in this document."로 시작해서, 질문을 먼저 만들고 질문 종류마다 공부 전략을 만들게 한다(부록 D.3.2). 데이터는 학습할 모델 자신(Llama 3.1 8B)이 만든다. 비교 대상은 raw 문서 반복(repeat), 문서 paraphrase(부록 D.1), 문서에서 답할 수 있는 모든 질문과 답을 나열하는 synthetic QA(부록 D.2)이다. 방법마다 약 4B 단어를 만들었다. 실제로는 paraphrase 3,486,858,220, synthetic QA 3,694,833,139, task-agnostic 4,000,262,090, task-specific 4,000,330,802 단어다(부록 A, PDF p.13).

학습은 Llama 3.1 8B base에서 20,000 step, batch 128, sequence 4,096, learning rate 1e-5로 하고 DCLM pretraining data를 10% 섞는다(§4.1, 부록 A). 2,000 step마다 평가해서 가장 좋은 checkpoint의 값을 보고한다. 어느 set으로 checkpoint를 골랐는지는 적혀 있지 않다(UNVERIFIED). SimpleWikiQA는 SimpleQA 질문 가운데 참고 문서가 Wikipedia인 3,449개이고, 그 Wikipedia 문서들이 학습 corpus이다. 채점은 GPT-4o(2024-06-01)가 한다.

### 4.3 SimpleQA와 FinanceBench 숫자

표 1 (ICLR PDF p.4). FinanceBench는 information-extraction 질문만 모은 info와 전체 all로 나눴다.

| 방법 | SimpleWikiQA | FinanceBench info | FinanceBench all |
|---|---|---|---|
| Llama 3.1 8B Base | 7.42 | 3.93 | 6.00 |
| repeat (raw 문서로 fine-tuning) | 15.92 | 18.43 | 10.49 |
| paraphrase | 25.74 | 43.87 | 17.64 |
| synth QA | 47.87 | 44.23 | 17.16 |
| Active Reading (task-agnostic) | 63.33 | 66.18 | 26.83 |
| Active Reading (task-specific) | 66.25 | 61.49 | 25.16 |
| paraphrase + synth QA + Active Reading | 66.66 | 64.45 | 26.12 |
| gold context (Llama 3.1 8B Base가 문서를 읽음) | 65.85 | 84.71 | 44.36 |
| gold context ceiling (Llama 3.1 70B Instruct) | 90.55 | 92.49 | 57.43 |

초록의 "66% on a Wikipedia-grounded subset of SimpleQA (+313% relative over vanilla finetuning) and 26% on FinanceBench (+160% relative over vanilla finetuning)"는 이 표의 숫자다. 서론은 같은 SimpleQA 개선을 "312% relative"로 써서 초록과 1이 다르다. 15.92에서 66.25로 오른 것은 계산하면 +316%이다 **[우리 해석]**. FinanceBench 26%는 task-agnostic의 all 26.83이고, 비교 대상 repeat는 10.49이다.

모델 크기(표 3, PDF p.8)를 바꾸면 Llama 70B base는 7.42가 아니라 75.76에서 시작하고, 70B가 만든 데이터로 학습하면 77.14가 된다. 8B 모델은 70B가 만든 데이터(62.26)보다 자기가 만든 데이터(66.25)로 더 잘 배웠다. Wikipedia 전체로 늘린 WikiExpert-8B(Active Reading으로 만든 1T token의 Wikipedia data와 1T token의 pretraining data를 4 epoch, 모두 8T token 학습)는 원래 SimpleQA 전체에서 23.5를 얻었다. Llama 3.1 8B는 7.3, Llama 405B는 17.1, DeepSeekV3 671B는 24.9이다(표 2, PDF p.8).

### 4.4 다양성이나 변형 수가 중요하다는 근거가 있는가

저자들은 다양성을 효과의 원인으로 제시하지만, 근거는 상관관계이고 변형 수만 바꾸는 통제 실험은 없다.

**같은 학습 step에서 data 크기를 늘린 곡선(그림 2, PDF p.5).** 부록 A에 따르면 그림 2의 모든 점은 같은 20,000 step으로 학습했고, 4B 단어에서 정해진 양만큼 뽑아 학습 set을 만들었다. 학습량은 그대로이고 서로 다른 synthetic text의 양만 바뀐다. 즉 왼쪽 점일수록 같은 text를 더 여러 번 반복해서 본다 **[우리 해석]**. 그림에서 눈으로 읽은 값은 다음과 같다. task-specific Active Reading은 약 0.125B 단어에서 ≈0.37, 1B에서 ≈0.59, 4B에서 ≈0.66으로 계속 오른다. synthetic QA는 0.125B에서 ≈0.42로 시작해 1B에서 ≈0.47이 되고 3.7B에서도 ≈0.48에 머문다. paraphrase는 ≈0.23에서 ≈0.28 사이에 머문다. 가장 작은 크기에서는 synthetic QA(≈0.42)가 task-specific Active Reading(≈0.37)보다 높다. 모든 값은 그림에서 읽은 것이라 ±0.01 정도 오차가 있다. 본문 해석은 "Active Reading outperforms other methods across data scales, and maintains a stronger scaling trend, likely due to higher data diversity. In particular, paraphrasing saturates quickly, likely due to the limited number of ways a model can find to paraphrase a particular document."이다(§4.1, PDF p.5). "likely"로 쓴 추정이다.

**답이 들어 있는지와 다양성(그림 5, 그림 6, §5.1, PDF p.8~9).** SimpleWikiQA 질문 100개를 골라, 만든 synthetic 문서 조각들 가운데 하나라도 그 질문에 답할 수 있는지 Llama 3.1 70B Instruct에게 판정하게 했다. "Synthetic QA data exhibit the highest coverage, despite underperforming Active Reading." 모든 방법이 문서 조각 75개쯤에서 거의 모든 질문을 덮었고, 저자 결론은 "the differences between the methods are not primarily accounted for by coverage of the target answers."이다. 그다음 같은 문서에서 만든 synthetic 문서끼리의 self-BLEU를 쟀다. 그림 6에서 읽으면 paraphrase ≈95~98, synthetic QA ≈90~95, task-agnostic Active Reading ≈66~80, task-specific Active Reading ≈46~69이다. 값이 낮을수록 서로 덜 겹친다. 저자 문장은 "We hypothesize that Active Reading data is more effective because it is more diverse, which may improve knowledge incorporation and learning."이다. 가설이라고 스스로 밝혔다.

**변형 수를 통제한 실험은 없다.** 사실 하나 또는 질문 하나에 대해 서로 다른 변형을 몇 개 주는지 바꾸는 실험은 없다. 같은 변형을 반복한 것과 서로 다른 변형을 같은 횟수만큼 준 것을 비교하는 실험도 없다. repeat 기준선은 raw 문서를 반복하는 것이고, 사실 단위로 반복 횟수를 맞춘 비교가 아니다.

**문서 수가 늘면 정확도가 떨어진다(그림 3, §4.2.1, PDF p.6).** 같은 fine-tuning 설정에서 학습 문서에 다른 Wikipedia 문서를 4배, 16배 섞자 SimpleWikiQA 성능이 "substantial" 하게 떨어졌다. 그림 3의 y축은 SimpleQA F1이라서 표 1의 GPT-4o 채점 정확도와는 다른 지표다. learning rate를 3e-4로 올리고 pretraining data를 많이 섞으면 회복되었다(그림 4).

### 4.5 우리 논문과의 관계

Active Reading은 "생성한 data로 fine-tuning해 사실을 넣을 때 다양성이 중요하다"는 주장의 가장 최근 대규모 근거이므로 우리 §Why와 Related Work에서 인용해야 한다. 우리 결과와 맞는 점이 두 가지 있다 **[우리 해석]**. 첫째, synthetic QA는 답이 든 질문을 가장 많이 만들었는데도 정확도가 47.87%에서 멈췄고 self-BLEU는 90 이상이었다. 질문이 있어도 거의 같은 질문의 반복이면 새 표현에 답하지 못한다는 우리 결과와 같은 방향이다. 우리에게서는 한 질문을 6번 반복하면 59.5%, 서로 다른 paraphrase 6개면 78.2%였다. 둘째, 같은 학습 step에서 distinct한 data가 많을수록 Active Reading 정확도가 오른다.

우리가 보태는 점도 분명하다. Active Reading은 변형 수를 사실 단위로 통제하지 않았고, 반복과 distinct 변형을 같은 노출 횟수에서 비교하지 않았으며, 다양성의 효과는 가설로 남겼다. 우리 실험은 문장당 질문 6개로 학습량을 고정하고, 물을 attribute를 겨냥한 distinct paraphrase 수 k를 0, 1, 2, 4, 6으로 바꾸며, 같은 질문 6번 반복과 비교한다. 또 Active Reading의 데이터 양은 우리와 차원이 다르다. 3,449개 질문의 문서에 약 4B 단어를 만들었다. 이는 "물을 사실을 모르면 모든 사실을 여러 표현으로 덮어야 해서 비싸다"는 우리 비용 논리를 뒷받침하는 예로 쓸 수 있다. task-specific prompt는 "trivia competition"이라는 과제 종류를 알려 줄 뿐이고, 어느 attribute를 물을지는 알려 주지 않는다. 그러므로 우리의 targeted 조건과 같지 않다. 오히려 "every piece of information"을 덮으라는 점에서 우리의 untargeted 조건을 많이 늘린 것에 가깝다. 바뀐 사실이나 업데이트는 이 논문에 없다.

---

## 5. main.tex에 반영할 때 주의할 점

main.tex는 고치지 않았다. 아래는 제안이다.

1. Active Reading은 `lin2025activereading` key로 인용하더라도 BibTeX의 연도와 출판처는 ICLR 2026으로 둔다. 본문에서 "Lin et al. (2025)"로 나오면 reviewer가 쓴 연도와는 맞지만 출판본과 어긋난다. key 이름은 요청대로 두었다.
2. Active Reading을 인용할 때 "diversity causes better fact learning"처럼 인과로 쓰지 않는다. 저자도 ICLR 판에서 "we hypothesize"로 낮췄다. "Active Reading reports that more diverse synthetic data (lower self-BLEU) keeps improving recall at a fixed number of training steps while synthetic QA plateaus, and attributes this to diversity" 정도가 원문 범위 안이다.
3. Gekhman et al.은 "fine-tuning learns unknown facts slowly and fitting them increases hallucination on other facts"로 인용한다. 이 논문이 "fine-tuning으로 새 사실을 꺼낼 수 없다"를 보였다고 쓰면 틀린다. 이 논문은 학습한 사실의 일반화를 재지 않았다.
4. MemoryLLM은 "edits a memory pool without gradient updates and reports 98.5% efficacy on CounterFactual right after injecting the new fact"까지가 원문 범위다. 연속 편집이나 옛 값과의 충돌을 평가했다고 쓰면 안 된다.
5. StreamingQA는 "adding new documents to the index gives most of the gain; updating the generator adds a little; conflicting updated knowledge was left to future work"로 인용한다.
