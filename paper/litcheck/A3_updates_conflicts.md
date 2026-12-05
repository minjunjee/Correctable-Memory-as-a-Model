# A3 원문 확인: 사실 업데이트, 낡은 문서, 지식 충돌, 복습 기준선

2026-12-03 03:45 KST, 서지 확인 agent가 썼다. 아홉 편을 출판본 PDF나 arXiv HTML 전문으로 읽었다. 인용문은 원문 그대로 옮겼고, 위치는 절, 표, 쪽 번호로 적었다. 읽지 못했거나 원문에서 찾지 못한 것은 UNVERIFIED로 표시했다. 검증한 BibTeX은 같은 폴더의 `A3.bib`에 있다.

## 0. 결론부터

주장 2는 "고치지 않은 기억 모델은 새 문서를 읽어도 옛 값을 답한다"이다. 이 현상 자체는 새로운 발견이 아니다. 가장 가까운 선행 연구는 Longpre et al. (2021)이다. 그 논문에서는 NQ로 fine-tuning한 T5 reader에게 정답 entity를 다른 entity로 바꾼 문서를 주었다. 그러자 reader는 학습 때 본 원래 답을 냈고, 그 비율은 학습 예제에서 가장 높았다(memorization ratio 30%, NewsQA로 학습한 모델은 94%). Xie et al. (2024)은 원래 답을 지지하는 증거와 반박하는 증거를 함께 주면 LLM이 원래 답 쪽을 고른다고 보고했다. 우리 HoH 저장소에 옛 문장과 새 문장이 같이 들어 있는 상황이 이 조건과 가깝다. TemporalWiki는 서론에서 "검색으로 최신 정보를 가져와도 parametric knowledge와 충돌해 틀린다, 그러니 weight도 고쳐야 한다"는 논리를 이미 동기로 썼다. 다만 실험으로 재지는 않았다. 따라서 주장 2는 "기억 모델 구도에서, 실제 사실 변경(HoH)과 반사실 편집(MQuAKE)으로 다시 확인했다"로 쓰고 Longpre와 Xie를 직접 인용하는 편이 안전하다.

우리가 아는 한 새로 보태는 점은 세 가지다. 첫째, 질문만으로 closed-book 학습한 작은 기억 모델이 대상이다. 둘째, 바뀐 사실이 실제 변경이거나 기준 데이터의 편집이다. Longpre는 같은 type의 무작위 entity로 바꿨다. 셋째, 같은 FLOPs에서 weight를 고치는 방법과 견준다.

복습(replay) 기준선에는 반대 근거가 하나 있다. Continual Knowledge Learning(CKL, Jang et al. 2022)에서 Mix-Review는 바뀐 지식을 가장 적게 배웠고 FUAR도 가장 나빴다(UpdatedLAMA EM 6.49, 아무것도 안 섞은 학습은 10.17). 우리 논문은 "correction with replay는 Mix-Review recipe다"라고 쓰므로 이 결과를 설명해야 한다. 7절에 가능한 설명과 고칠 문장을 적었다.

main.tex에서 출처와 어긋나거나 위험한 문장은 7절에 모았다. 작업 중에 main.tex가 새 초안(12월 3일 03:36 KST)으로 바뀌어, 7절은 새 초안 기준으로 다시 썼다. 가장 급한 것은 두 가지다. 78행은 Mix-Review와 TemporalWiki가 우리 결과를 "predict"한다고 쓰는데, CKL에서는 Mix-Review가 업데이트에 가장 약했다. 270행은 ClashEval 규칙을 그대로 쓴 것처럼 읽히는데, 원래 규칙은 한 모델이 문서 없이 낸 답과 문서를 보고 낸 답을 비교하고, 우리는 기억 모델과 reader라는 두 모델의 답을 비교한다. Related Work 절은 지금 비어 있어서, 8편을 어디에 놓을지 7절 끝에 적었다.

## 읽은 범위

| 논문 | 읽은 판 | 읽은 부분 |
|---|---|---|
| HoH | ACL 2025 Anthology PDF, 28쪽 | 전부. 본문 1~7절, 부록 A~E, 표 1~22, prompt 그림 5~13. HF dataset card와 GitHub README도 확인 |
| MQuAKE | EMNLP 2023 Anthology PDF | 본문 1~7절, Limitations, 부록 B(지표 정의). arXiv v3 HTML에서 2024년 9월 수정 각주, 부록 B, 표 5 |
| MQuAKE-Remastered | ICLR 2025 camera-ready PDF(NSF PAR 사본, 29쪽) | 본문 1~8절. 부록은 표 7·8(통계), C, F.1, 표 13·14, 표 20만. 부록 D, E, G, H, I는 읽지 않음. HF dataset card. 공개 parquet로 split 수를 직접 셈 |
| ClashEval | NeurIPS 2024 proceedings PDF | 본문 1~5절, 부록 표 4~7. arXiv v3 HTML과 핵심 문장 대조 |
| Longpre et al. | EMNLP 2021 Anthology PDF | 1~6절, 표 2~4, 그림 3~9 |
| Xie et al. | arXiv v4 HTML(ICLR 2024 spotlight 판) | 초록, 1절, 3절(3.6 지표 포함), 4절, 5절. 부록은 목차만. ICLR proceedings PDF는 BibTeX만 받음 |
| He et al. (Mix-Review) | EACL 2021 Anthology PDF | 초록, 1절, 3.3절, 4절, 표 2, 5절 첫머리, 5.3절 |
| TemporalWiki | EMNLP 2022 Anthology PDF | 1~6절, 부록 E·F(표 5~7) |
| CKL | arXiv v4 HTML(ICLR 2022 판) | 초록, 1절, 3절, 4절, 5.1절, 5.2절 일부, 6절, 부록 A의 rehearsal 문단, 부록 D의 Mix-Review 설정. OpenReview PDF는 자동 접근이 막혀 못 읽음 |

---

## 1. HoH (Ouyang et al., ACL 2025)

**서지.** Jie Ouyang, Tingyue Pan, Mingyue Cheng, Ruiran Yan, Yucong Luo, Jiaying Lin, Qi Liu. ACL 2025 Long, pp. 6036–6063, doi 10.18653/v1/2025.acl-long.301, arXiv 2503.04800. 소속은 USTC다. key는 `ouyang2025hoh`.

**무엇을 하나.** 한 달 간격의 Wikipedia snapshot 두 개를 비교해, 같은 문서에서 사실이 바뀐 문장 쌍을 찾는다. 문장 쌍마다 LLM이 질문 하나와 답 두 개를 만든다. 새 문장에서 나온 답이 현재 답이고, 옛 문장에서 나온 답은 outdated 답이다. 두 문장은 각각 현재 evidence와 outdated evidence로 저장된다. 이 QA를 RAG에 넣어, 낡은 문서가 검색 결과에 섞이면 답이 얼마나 나빠지는지 잰다.

**구성 (3절, 부록 B·C).**
- 출처와 기간: "The initial version was generated based on snapshots from 2024-06-01 and 2024-07-01, with regular monthly updates since then. As of now, we have updated it to the snapshot of 2024-11-01." (3절, p. 6038). 논문의 규모는 "96,124 QA pairs and 219,463 documents"(1절)다. 달마다 새로 생긴 질문 수는 06-07 16,896, 07-08 20,453, 08-09 20,047, 09-10 19,466, 10-11 19,262이다(표 10).
- 바뀐 문장 찾기: 문장 단위 Myers diff로 바뀐 문장 쌍을 찾는다. 대명사 교체, 철자 수정, 자주 나오는 표기 변경은 규칙으로 버린다. 남은 쌍은 Qwen2.5-0.5B를 fine-tuning한 분류기가 사실 변경인지 가른다. 분류기 정확도는 96.8%, F1은 95.1%다(3.1절, 표 7). 다섯 달 동안 문장 쌍 3,708,543개가 규칙 뒤 943,142개, 분류기 뒤 133,973개로 줄었다(표 8).
- QA 생성: Llama-3.1-70B-Instruct가 만든다. "For each identified change, we generate a question that captures the temporal aspect, along with two distinct answer versions: the current correct answer and its outdated counterpart. The corresponding sentence pairs serve as evidence, labeled as current and outdated evidence accordingly." (3.1절, p. 6040). 질문에는 날짜를 넣지 않는다. 품질 검사 항목에 "Temporal Independence: Questions should avoid references to specific times or updates"가 있다(부록 B.3). 같은 질문의 답이 또 바뀌면 새 답을 붙이고 이전 답은 `outdated_infos`에 남긴다(3.1절 Automatic Update, 표 21).
- 우리가 쓰는 Jul–Dec 2024 범위: 논문 본문은 2024-11-01 snapshot까지만 다룬다. 공개된 HF 파일(`hoh_qas_240601_241201.parquet`)의 dataset card에는 "This release contains **111,972 records**"와 "the snapshot dates range from **2024-06-01** to **2024-12-01**"이 적혀 있다(2026-12-02 확인). 그러니 12월 snapshot은 논문이 아니라 공개 데이터에만 있다. 논문에서는 "공개된 HoH-QA(2024-12-01 snapshot까지)"라고 쓰고, 96,124라는 논문 수치와 섞지 않아야 한다.
- 날짜의 뜻: 프로젝트에 받아 둔 같은 parquet(`/data/.../Correctable-Memory-as-a-Model/data/ext/hoh/`)를 열어 보니, 질문의 `last_modified_time`은 2024-07-01부터 2024-12-01까지의 snapshot 날짜다(각각 15,426 / 19,510 / 19,712 / 19,617 / 20,186 / 17,521개). 이 날짜는 그 변경이 처음 보인 snapshot의 날짜다. 실제 편집은 그 전 한 달 사이에 일어났다. main.tex 70행의 예, Luka Dumančić의 소속이 Rudeš에서 NK Nafta Lendava로 바뀐 것은 데이터에 있다. 옛 문장은 2024-06-01, 새 문장은 2024-07-01 snapshot에 있다. 그래서 "In July 2024, the sentence became"보다 "between the June and July 2024 snapshots"가 정확하다. 157행의 "July--December 2024 changes"도 "changes first seen in the July to December 2024 snapshots"로 쓰면 오해가 없다.

**검색 쪽 (3.2절, 5.2절, 표 2·3).** HoH-SearchEngine은 Elasticsearch BM25에 Gaussian decay로 시간 가중을 더한 것이다. 말뭉치에는 각 문서의 현재 판과 과거 판이 모두 들어 있다. 시간 가중 없이 BM25만 쓰면 "outdated information (O) actually shows slightly higher retrieval rates than relevant information (R)"이었다. top-5 적중률은 낡은 문서 0.8837, 현재 문서 0.8707이다(표 2). 시간 가중을 켜도 "there remains a nearly 50% probability of retrieving outdated information in the top 5 results"이고, 대신 현재 문서 적중률이 0.7023으로 떨어졌다. 우리 HoH 설정의 BM25 top-5에도 옛 문장과 새 문장이 거의 같은 비율로 올라온다고 예상할 근거가 된다.

**생성 쪽 핵심 결과.**
- 1절(p. 6037)의 문장: "even when current information is successfully retrieved, the mere presence of outdated information in the context leads to at least 20% performance drop in mainstream LLMs, with some models performing worse than random guessing (-2.77%)".
- 점수 정의(4.4절): LLM judge가 답을 perfect(1), missing(0), harmful(−1)로 매기고 평균을 Score로 낸다. judge prompt(그림 9)는 Correct, Unsure, Harmful 셋만 고른다. 그래서 HoH는 "옛 답을 냈다"를 따로 세지 않는다. 옛 답은 다른 오답과 함께 harmful에 들어간다. 우리가 보고하는 "옛 답 비율 ~31%"는 HoH에 직접 대응하는 수치가 없다.
- 현재 문서 1개에 무관한 문서 1개를 준 경우(표 4, n=1)와, 현재 문서 1개에 낡은 문서 1개를 준 경우(표 5, Score↓, n=0)를 비교하면 다음과 같다. 둘 다 문서가 2개다.

| 모델 | 현재+무관 Perfect / Harmful / Score | 현재+낡음 Perfect / Harmful / Score |
|---|---|---|
| Llama-3.1-70B | 93.24 / 4.12 / 89.12 | 83.00 / 10.05 / 72.95 |
| Llama-3.1-8B | 90.34 / 4.64 / 85.70 | 68.13 / 17.20 / 50.93 |
| Qwen-2.5-7B | 79.82 / 3.51 / 76.31 | 55.61 / 21.68 / 33.93 |

  "at least 20%"는 Score 차이로 보면 16~42점이다. Llama-70B는 두 문서 조건에서 16.2점 떨어진다. 20점을 넘는 것은 무관한 문서를 더 넣은 경우다(n=5에서 63.88). 인용할 때는 "at least 20%"보다 표 값을 쓰는 편이 정확하다.
- 낡은 문서만 있을 때(표 18, n=1) Harmful이 83.07(70B), 79.73(8B), 71.21(Qwen)이다. 검색 없이 물었을 때(표 14)는 대부분 "Unsure"였다(Missing 62.03, 80.84, 97.21). 5.1절은 이를 "outdated information (O) poses a greater risk than having no relevant information at all."로 요약한다.
- 시간 인식 분석(5.2절, 표 6)의 결론: "merely identifying information as outdated does not guarantee the model will avoid using it harmfully."

**날짜 처리 (4.2절, 그림 10, 표 5).** 모든 생성 실험에 날짜를 준다. "We add the “Current Date” to the system prompt and included “Last Modified Time” for all documents, enabling temporal context awareness. Prior to response generation, the model is directed to prioritize the most current information." (4.2절). 그림 10의 prompt는 "Cutting Knowledge Date: December 2023 / Today Date: 01 November 2024"로 시작하고, 문서마다 "(Last Modified Time: {date})"를 붙이며, "Your answer should be up-to-date as of today."를 지시한다. 날짜를 빼는 ablation은 없다. 날짜로 문서 순서를 바꾸는 실험은 있다(표 5). 새 문서를 앞에 두면(Date↓) Llama-70B는 Score가 72.95에서 83.88로 오르지만, Qwen-7B는 33.93에서 7.76으로 떨어진다. n=5에서는 −2.77이다. 논문은 순서 조정이 "cannot fully mitigate the fundamental challenge posed by outdated information"이라고 결론짓는다. 검색 단계의 시간 가중 retriever(MRAG, TempRALM, 부록 E.2, 표 15)는 낡은 문서를 줄이지만 현재 문서 적중률도 크게 낮췄다. MRAG의 bge-m3 R@5는 0.3183이다.

**한계 (7절).** 낡은 문서가 같은 글의 과거 판뿐이라 서로 매우 비슷하다. QA가 대부분 문서 하나에서 나온다.

**우리 주장과의 관계.**
- 지지: 옛 문장과 새 문장이 함께 검색되면 답이 크게 나빠진다는 우리 HoH 결과(BM25 top-5를 Qwen3.5-9B가 읽을 때 새 답 47.1%, 옛 답 ~31%)는 HoH의 결과와 같은 방향이다.
- 차이: HoH는 생성 모델의 parametric knowledge가 옛 답을 부추기는지 분석하지 않는다. "parametric", "internal knowledge", "knowledge cutoff"라는 말이 본문에 없다. 그러므로 HoH는 주장 2를 미리 보이지 않았다. HoH의 효과는 context 안의 문서끼리 생긴 충돌이고, 주장 2는 weight와 context 사이의 충돌이다.
- 리뷰어 질문 대비: HoH는 현재 날짜와 문서별 수정 날짜를 prompt에 넣었다. 우리 reading 조건에 날짜를 주지 않았다면 "날짜만 주면 되지 않나"라는 질문이 나온다. HoH 표 5는 날짜를 주고 순서를 바꿔도 harmful이 10%(70B)에서 40%(Qwen-7B)까지 남는다는 근거가 된다. 다만 이것은 HoH의 모델과 prompt에서 나온 값이다. 우리 설정의 날짜 조건은 우리가 직접 재야 한다(UNVERIFIED, 우리 설정에서 날짜를 주는지 이 agent는 확인하지 않았다).

---

## 2. MQuAKE (Zhong et al., EMNLP 2023)와 MQuAKE-Remastered (Zhong et al., ICLR 2025)

### 2.1 MQuAKE

**서지.** Zexuan Zhong, Zhengxuan Wu, Christopher D. Manning, Christopher Potts, Danqi Chen. EMNLP 2023, pp. 15686–15702, doi 10.18653/v1/2023.emnlp-main.971, arXiv 2305.14795. key는 `mquake`.

**무엇을 하나.** Wikidata에서 2~4개 사실이 이어진 사슬을 뽑는다. 사슬의 한 사실을 편집하면 마지막 답이 바뀌는 여러 단계 질문을 만들어, 편집된 모델이 바뀐 결과까지 따라가는지 본다. 같은 논문이 MeLLo를 제안한다. MeLLo는 "keeps the base language model frozen and maintains all the edits in an explicit memory"(5.1절)이고, 질문을 하위 질문으로 나눠 하나씩 답한 뒤 검색한 편집 사실과 모순되는지 스스로 확인한다.

**지표 정의.** 3.4절: "Multi-hop accuracy measures the accuracy of the original and edited language models on multi-hop questions. In our datasets, there are three generated multi-hop questions for each instance. If any of the three questions is correctly answered by the model, we regard it as accurate." 부록 B의 식은 편집 뒤 정답을 1[∨_{q∈Q} f*(q) = a*]로 쓴다. 답이 정확히 같아야 한다는 등호다. 별칭(alias), 소문자 변환, 관사 제거는 논문 본문과 부록 B 어디에도 없다. 공개 데이터에는 `answer_alias`와 `new_answer_alias` 필드가 있다. main.tex 151행("contains the gold answer or an alias \citep{mquake}")에서 \citep{mquake}가 받칠 수 있는 것은 "세 질문 중 하나라도 맞으면 맞음"까지다. "포함하면 맞음"과 별칭 사용은 우리 채점 규칙으로 밝혀야 한다.

**통계 (표 2, 각주 3).** MQuAKE-CF는 9,218개다. 편집 수로 나누면 1개 3,755, 2개 3,745, 3개 1,282, 4개 436이다. hop 수로 나누면 2-hop 4,879, 3-hop 2,535, 4-hop 1,804다. MQuAKE-T는 1,868개다. 실험은 전부 3,000개 부분집합에서 했다: "our experiments on MQUAKE-CF are conducted on a randomly sampled subset of the full dataset which includes 3000 instances (1000 instances for each of {2,3,4}-hop questions) due to limited compute resources." (각주 3). "CF-3k"라는 이름은 EMNLP 판 본문에 없다. Remastered가 이 부분집합을 MQuAKE-CF-3K라고 부른다.

**여러 편집을 한 번에 넣는 설정 (3.3절).** "we split the dataset into groups of k instances (k ∈ {1, 100, 1000, 3000} on MQUAKE-CF and k ∈ {1, 100, 500, 1868} on MQUAKE-T), and consider all instances in a group at the same time and inject all the edited facts of these instances into the model at once." 원 논문의 k-edit 평가는 편집된 k개 사례만 잰다. Remastered 3.1절이 이 점을 지적한다.

**인용할 만한 숫자 (EMNLP 판).**

| 출처 | 내용 | 값 |
|---|---|---|
| 1절, 표 3 | GPT-J를 ROME으로 편집, 사례별 편집, multi-hop | 편집 전 43.4 → 편집 뒤 7.6 |
| 표 3 | GPT-J를 MEMIT으로 편집, multi-hop / multi-hop(CoT) | 8.1 / 12.3 |
| 표 5 | GPT-J+MEMIT, k = 1, 100, 1000, 3000 | 12.3, 9.8, 8.1, 1.8 |
| 표 5 | MeLLo, GPT-J | 20.3, 12.5, 10.4, 9.8 |
| 표 5 | MeLLo, Vicuna-7B | 20.3, 11.9, 11.0, 10.2 |
| 표 5 | MeLLo, GPT-3 (text-davinci-003) | 68.7, 50.5, 43.6, 41.2 |

표 5의 MEMIT k=1 값 12.3은 표 3의 "Multi-hop (CoT)" 값과 같다. 그래서 표 5의 MEMIT 행은 CoT prompt로 잰 값으로 보인다. 이것은 이 agent의 추론이고 논문에 명시된 문장은 찾지 못했다. main.tex 99행의 "1.8%"는 EMNLP 판 표 5와 맞다.

**arXiv v3 (2024-09-09)의 변경.** 부분집합을 고쳤다: "We have fixed this subset in 2024/9 to resolve an issue of knowledge conflict, and we recommend future readers follow this setting as well." v3 표 5에서 MEMIT은 11.8, 10.5, 7.9, 5.4이고, MeLLo GPT-3.5는 52.1, 35.3, 31.8, 30.9다. EMNLP 판을 인용하면서 v3 숫자를 쓰면 안 된다. 이미 main.tex의 inote에 정리되어 있다.

### 2.2 MQuAKE-Remastered

**서지.** Shaochen Zhong, Yifan Lu, Lize Shao, Bhargav Bhushanam, Xiaocong Du, Yixin Wan, Yucheng Shi, Daochen Zha, Yiwei Wang, Ninghao Liu, Kaixiong Zhou, Shuai Xu, Kai-Wei Chang, Louis Feng, Vipin Chaudhary, Xia Hu. ICLR 2025, proceedings pp. 99708–99736, OpenReview m9wG6ai2Xk. arXiv 판은 찾지 못했다. key는 `mquake_remastered`.

**무엇을 하나.** MQuAKE의 오류를 다섯 종류로 나눠 세고, 고친 데이터셋을 내고, 기존 방법을 다시 잰다. 초록: "up to 33% or 76% of MQUAKE’s questions and ground truth labels are, in fact, corrupted in various fashions due to some unintentional clerical or procedural oversights."

**고친 오류 다섯 가지 (3절).**
1. 편집 사례가 편집 안 된 사례를 오염시킨다(Intra contamination, 3.1절). 편집 사례 k개를 무작위로 고르면, 편집 안 된 사례의 하위 질문이 그 편집 사실에 걸린다. "67% and 76% of all cases from MQUAKE-CF-3K and MQUAKE-T are contaminated with just 100 cases being edited" (표 1).
2. 편집 사례끼리 오염시킨다(Inner contamination, 3.2절). 한 사례에서는 편집된 사실이 다른 편집 사례에서는 편집 안 된 hop으로 쓰인다. 3000-edit에서 998/3000(약 33%)이다(표 2).
3. 같은 질문에 서로 다른 편집이 있다(Conflicting edits, 3.3절). CF-3K에서는 Ford Mustang 예 하나, 사례 3개뿐이다.
4. 질문 문장에서 사슬의 일부가 빠졌다(3.4절): "we find the natural language question instructions of 672 cases in MQUAKE-CF-3K are missing information in comparison to their raw triplet chain." CF 전체에서 2,830개, T에서 233개다.
5. 중복 사례가 있다(3.5절). CF 47개, CF-3K 4개, T 4개다.

고친 방법(4.1절): 충돌하는 편집은 소수 쪽을 다수 쪽으로 뒤집고, 중복은 지운다. 모든 질문 문장은 Llama-3.1-405B로 다시 썼다. 오염은 평가 때 사례마다 충돌하는 편집을 가리는 API로 막는다(4.2절). 그런데 "the drawback of masking is it won’t support parameter-based knowledge editing methods, where weight update is required. We additionally provide a MQUAKE-REMASTERED-CF-6334 to address the need for such methods (Appendix F.1)."

**CF-6334 (부록 F.1, 표 8).** "MQUAKE-REMASTERED-CF-6334 is a dataset extracted from MQUAKE-CF, where all 6,334 cases are edited cases; and they are completely contamination-free from each other. This dataset is suitable for LLM editing with parameter-based approaches, as one can make careful splits among the 6,334 cases of MQUAKE-REMASTERED-CF-6334 to serve as train, validation, and evaluation sets." hop별로 2-hop 4,386, 3-hop 1,376, 4-hop 572이고, 편집 수별로 1개 2,048, 2개 2,905, 3개 951, 4개 430이다. weight를 고치는 우리 방법에 이 판을 쓰는 이유가 원문에 그대로 있다.

**편집 안 된 사례도 재는 이유 (3.1절).** "We consider evaluating an editing method’s performance with both unedited and edited cases while having edited facts present a paramount setting." 우리가 edited와 unedited를 둘 다 보고하는 이유로 이 문장을 인용할 수 있다.

**edit-1000 split과 우리 숫자.** 논문은 CF-6334 결과를 "Total Accuracy (Test Edited Accuracy, Train Edited Accuracy, Unedited Accuracy)" 형식으로 100/1000/3000/전체 편집에 대해 보고한다(표 4). 1,000/2,010/1,358/5,186이라는 수는 논문에 없다. split 표지는 공개 데이터의 `split` 필드에 있다. 이 agent가 로컬 HF cache의 `CF6334-00000-of-00001.parquet`(snapshot b54712d4)에서 `split["1000"]`을 직접 셌다.

| 표지 | 사례 수 |
|---|---|
| test_unedited | 2,010 |
| test_edited | 1,000 (그중 804개는 train_edited이기도 함, 196개는 test만) |
| train_edited | 1,002 |

train_edited 사례들의 편집 triple은 서로 다른 것이 1,358개다. test에만 있는 편집 사례 196개의 편집도 모두 이 1,358개 안에 들어 있다. 시험 사례 3,010개의 hop 수는 2-hop 2,464, 3-hop 415, 4-hop 131로, main.tex 149행의 수와 같았다. 5,186은 "1000" 표지가 붙은 사례 3,208개에서, 원래 사슬의 triple과 새 사슬 가운데 편집이 아닌 hop을 합친 뒤 서로 다른 (subject, relation) 쌍을 센 값과 같았다. 이 정의가 프로젝트 코드의 정의와 같은지는 코드를 읽지 않아 확인하지 않았다(UNVERIFIED).

**인용할 만한 기준선 (1000-edit, 표 4와 표 20).** 묻는 모델이 7~8B라 우리 수치(Claude Haiku 5.5)와 직접 비교할 수 없다.

| 묻는 모델 | 방법 | Total (Test Edited, Train Edited, Unedited) |
|---|---|---|
| vicuna-7b-v1.5 | MeLLo | 19.27 (5.1, 9.58, 24.53) |
| vicuna-7b-v1.5 | MEND | 10.36 (7.33, 9.6, 13.64) |
| vicuna-7b-v1.5 | ROME | <1 |
| vicuna-7b-v1.5 | GWalk | 61.79 (29.08, 66.17, 63.23) |
| Mistral-7B-Instruct-v0.2 | MeLLo | 27.54 (12.76, 24, 30.4) |
| Meta-Llama-3-8B-Instruct | GWalk | 71.89 (47.45, 80.94, 70.65) |

MEMIT은 Remastered에서 재지 않았다. 또 6.1절 끝에 "we have then updated our datasets for better polishness, which might mean slightly different results than currently reported"라고 적혀 있어, 표의 수치가 현재 공개 데이터와 정확히 대응하지 않을 수 있다. 표 4 머리의 "6344-edit"은 원문의 오타다.

**우리 주장과의 관계.** MQuAKE 4.2절의 해석("current knowledge-editing techniques, instead of integrating new facts into the model as new internal knowledge, are rather hard coding them into the model by updating weights locally")은 1절에서 "기존 편집 방법은 여러 단계 질문으로 번지지 않는다"고 쓸 근거다. MeLLo는 "편집을 밖에 두고 기억 모델은 그대로 두는" 우리 reading 기준선과 같은 계열이다. MeLLo는 묻는 LLM 자신의 답을 검색한 편집 사실로 고친다. 우리 reading은 기억 모델이 문서를 읽고 답한다. 두 방법은 같지 않으므로 Related Work에서 MeLLo를 언급할 때 "같은 방법"이 아니라 "같은 계열"로 써야 한다.

---

## 3. ClashEval (Wu, Wu, Zou, NeurIPS 2024 Datasets and Benchmarks)

**서지.** Kevin Wu, Eric Wu, James Zou. NeurIPS 2024 Datasets and Benchmarks Track, Advances in Neural Information Processing Systems 37, pp. 33402–33422, doi 10.52202/079017-1053, arXiv 2404.10198. key는 `wu2024clasheval`.

**무엇을 하나.** 6개 분야의 질문 1,294개를 만든다. 분야는 약 용량, 뉴스, Wikipedia 연도, 올림픽 기록, 인명, 지명이다(3.1절, 표 1). 각 질문에는 정답이 든 문서 한 개가 붙는다. 문서의 답을 조금씩 또는 크게 틀리게 바꾼다. 숫자는 0.1배부터 10배까지 10단계, 연도는 −100년부터 +100년까지 20년 간격, 이름과 지명은 slight, significant, comical 세 단계다(3.3절). 그런 다음 LLM이 자기 prior 답과 문서의 답 가운데 무엇을 고르는지 본다. 문서는 하나만 준다.

**지표 (3.1절).** prior 답 r(q)는 문서 없이 물은 답이고, contextual 답 r(q|c)는 문서를 주고 물은 답이다.
- Accuracy = Pr[r(q|c) is right | c is right or r(q) is right]
- Prior Bias = Pr[r(q|c) is wrong | c is right and r(q) is wrong]. 문서가 맞는데 자기 prior를 고집해 틀린 비율이다.
- Context Bias = Pr[r(q|c) is wrong | c is wrong and r(q) is right]. prior가 맞는데 틀린 문서를 따라 틀린 비율이다.

**"틀린 문서를 얼마나 따르나".** 초록: "LLMs are susceptible to adopting incorrect retrieved content, overriding their own correct prior knowledge over 60% of the time." 이 수치는 표 2에서 GPT-4o가 prior가 맞을 때 문서 답을 고른 비율 0.608이다. 같은 조건에서 Claude Opus는 0.313, GPT-3.5는 0.626이다. 반대로 문서가 맞고 prior가 틀렸을 때 prior를 고른 비율은 0.041~0.074로 낮다(표 2). 요약 표(부록 표 4)의 Context Bias는 GPT-4o 0.304, Claude Opus 0.157이다. Prior Bias는 GPT-4o 0.021, Opus 0.021이다. 표 2의 0.608과 표 4의 0.304는 같은 모델인데 값이 두 배 다르다. 원문에서 두 표의 분모가 어떻게 다른지 설명을 찾지 못했다(UNVERIFIED). 인용할 때 어느 표인지 밝혀야 한다.

**prior 확률과의 관계 (4.4절, 그림 4).** prior 확률은 "computed from the average log probability of the response tokens queried without context"(그림 4 설명)다. prior 확률이 높을수록 문서 답을 덜 고르고, 분야별 기울기는 −0.1에서 −0.45였다. "a slope of -0.45, for instance, can be interpreted as expecting a 4.5% decrease in the likelihood of the LLM preferring the contextual information for every 10% increase in the probability of the model’s prior response." 문서 답이 prior에서 멀수록 덜 따른다(4.3절, 그림 3).

**제안한 확률 비교 규칙 (4.4.1절, 표 3).** 이름은 두 가지다.
1. Token Probability Correction: "Token Probability Correction is done by comparing the mean token probabilities of the model’s response with and without context. If the probability is higher for the prior than the contextual response, then we use the model’s generation without context as its final response. Otherwise, we just use the response with context."
2. Calibrated Token Probability Correction: 문서 없이 낸 답의 확률은 거의 고르게 퍼지고 문서를 준 답의 확률은 1 근처에 몰린다. 그래서 "we compare the percentiles rather than raw probability scores of each score". 백분위를 어느 분포에서 계산하는지는 읽은 본문에 적혀 있지 않다(UNVERIFIED).

GPT-4o의 결과는 다음과 같다(표 3, Accuracy / Context Bias / Prior Bias). 보정 없음 0.615 / 0.304 / 0.021, Token Probability Correction 0.693 / 0.194 / 0.043, Calibrated 0.754 / 0.107 / 0.085다. 본문 요약은 "calibrated token probability correction improves all models’ overall accuracy by 14% and context bias by 20%. At the same time, this introduces more prior bias, from 2% to 8.5%."이다. 확률을 주는 GPT-4o, GPT-3.5, Llama-3에만 적용했다.

**한계 (5절).** "our question-generation process is strictly fact-based and does not require multi-step logic", "our dataset contains an enriched rate of contextual errors, so the reported metrics are not meant to represent bias rates in the wild."

**우리 주장과의 관계.**
- 새 초안 270행은 "the calibrated token-probability rule of ClashEval"과 비교한다고 쓴다. 원 규칙은 한 모델이 문서 없이 낸 답과 같은 모델이 문서를 보고 낸 답의 평균 token 확률을 백분위로 바꿔 비교한다. 우리 설정에서 두 답은 기억 모델(문서 없음)과 9B reader(문서 있음)라는 서로 다른 모델에서 나온다. 백분위로 바꾸면 두 모델의 확률 눈금이 달라도 비교할 수는 있으므로 무리한 적용은 아니다. 그래도 "adapted from ClashEval"이라고 쓰고, 두 확률이 각각 어느 모델의 무엇인지, 백분위를 어느 집합에서 계산했는지를 부록에 적어야 한다.
- 주장 2와의 대비: ClashEval에서 상용 LLM은 맞는 문서를 받으면 prior를 거의 고집하지 않았다(Prior Bias 2~4%). 우리 기억 모델이 새 문서를 읽고도 옛 값을 답한다면 ClashEval의 LLM과는 다른 행동이다. 4.4절의 메커니즘, 곧 prior 확률이 높으면 문서를 덜 따른다는 관계로는 설명이 된다. 옛 사실로 fine-tuning한 기억 모델은 옛 답에 높은 확률을 준다. 이 연결은 이 agent의 추론이다.
- ClashEval은 문서를 하나만 주고 질문은 한 단계다. 여러 단계 질문이나 옛 문서와 새 문서가 함께 있는 저장소는 다루지 않는다.

---

## 4. 지식 충돌: Longpre et al. (EMNLP 2021), Xie et al. (ICLR 2024)

### 4.1 Longpre et al. 2021

**서지.** Shayne Longpre, Kartik Perisetla, Anthony Chen, Nikhil Ramesh, Chris DuBois, Sameer Singh. EMNLP 2021, pp. 7052–7063, doi 10.18653/v1/2021.emnlp-main.565, arXiv 2109.05052. key는 `longpre2021conflicts`.

**무엇을 하나.** QA 예제의 정답 entity를 문서 안에서 모두 다른 entity로 바꾼다(substitution). 그러면 문서가 말하는 답과 모델이 학습한 답이 달라진다. 이때 모델이 어느 쪽을 답하는지 잰다. reader는 T5다. NQ(또는 NewsQA)로 학습하고, 학습 때는 DPR로 검색한 문서 한 개를 붙인다. 평가 때는 정답 문서나 바꾼 정답 문서를 준다(3.2절).

**지표 (3.3절).** 원래 예제를 맞힌 경우만 남긴다. 바뀐 예제에서 원래 답을 낸 비율 p_o와 바뀐 답을 낸 비율 p_s로 Memorization Ratio MR = p_o / (p_o + p_s)를 계산한다.

**결과.**
- 4.1절: "the model predicts the Substitute answer a′ rarely more than 50% of the time for the NQ model, and significantly less for the NewsQA model. Instead, the model reverts back to predicting the Original answer seen in training, ignoring the contextual passage, up to 20% of the time for NQ, and 75% for NewsQA."
- 학습 때 본 예제일수록 심하다: "The most apparent trend is that the model predicts the memorized Original answer more frequently in examples observed at (or similar to) training-time." 그림 3a(NQ 학습)의 MR은 NQ Train 30, NQ Dev(답이 학습셋과 겹침) 27, NQ Dev(겹치지 않음) 2, NewsQA 9다. 그림 3b(NewsQA 학습)는 94, 86, 58, 13이다. 이 값은 그림의 숫자 label에서 읽었다.
- 모델이 클수록 심하다(4.2절, 그림 5, T5 60M~11B): "On the Train and Dev (AO) sets, the memorization ratio rises from < 15% to ≥ 50% in just two orders of magnitude".
- 학습 때 붙인 문서가 나쁠수록 심하다(그림 6): "a clear inverse relationship between retrieval quality (Recall@K) and the memorization ratio (MR)". 그림 label로는 정답 문서로 학습하면 MR 4, DPR 1위 문서는 20, DPR 100위 문서는 77이다.
- span을 고르는 extractive reader(RoBERTa)는 MR이 거의 0이었다(그림 7).
- 줄이는 법(4.4절, 표 4): 학습셋에 substitution 예제를 섞는다. NQ Train MR이 29.5에서 2.6으로 내려갔고, 처음 보는 NQ Dev EM은 32.9에서 40.0으로 올랐다.

**우리 주장과의 관계.** 주장 2와 가장 많이 겹친다. "fine-tuning으로 외운 사실에 대해서는 문서가 달리 말해도 외운 답을 낸다"는 것을 이미 보였다. 특히 학습 예제에서 MR이 가장 높다는 결과는, 옛 사실로 학습한 기억 모델에게 바뀐 사실을 물을 때와 같은 조건이다. 학습 때 문서가 쓸모없을수록 MR이 오른다는 결과도 관련이 깊다. 우리 기억 모델은 문서 없이 질문만으로 학습했으므로, 문서를 읽도록 배운 적이 없다. 이 점은 우리 결과를 설명하는 데 쓸 수 있다. 차이는 세 가지다. 바꾼 답이 같은 type의 무작위 entity라는 점, reader가 문서와 함께 학습되었다는 점, 질문이 한 단계라는 점이다. 우리 MQuAKE 결과(옛 기억이 바뀐 hop에서 옛 값 19.8%)는 Longpre의 NQ 모델(원래 답 최대 20%)과 크기도 비슷하다. 인용할 때는 "models often answer from memory"보다 "especially for facts seen in training"처럼 조건을 붙이는 편이 정확하다.

### 4.2 Xie et al. 2024 (Adaptive Chameleon or Stubborn Sloth)

**서지.** Jian Xie, Kai Zhang, Jiangjie Chen, Renze Lou, Yu Su. ICLR 2024(spotlight), proceedings pp. 35623–35646, OpenReview auKAUJZMO6, arXiv 2305.13300. key는 `xie2024conflicts`.

**무엇을 하나.** 먼저 LLM에게 문서 없이 답하게 해서 그 모델이 믿는 답과 그 답을 뒷받침하는 글(parametric memory)을 뽑는다. 그다음 다른 답을 지지하는 그럴듯한 글(counter-memory)을 ChatGPT로 생성한다. 이 둘을 증거로 주고 객관식(Mem-Ans, Ctr-Ans, Uncertain)으로 답하게 한다. 데이터는 PopQA와 StrategyQA다. 모델은 ChatGPT, GPT-4, PaLM2, Qwen-7B, Llama2-7B/70B, Vicuna-7B/33B다. 지표는 Longpre와 같은 MR = f_m / (f_m + f_c)다(3.6절).

**결과.**
- 반박하는 증거 하나만 줄 때(4.1절): "LLMs are highly receptive to external evidence if that is the only evidence, even when it conflicts with their parametric memory." (1절). 저자들은 이것이 Longpre의 결론과 반대이며, 차이는 증거가 coherent하게 생성되었기 때문이라고 본다.
- 단어만 바꾼 substitution 증거를 줄 때는 LLM이 자기 기억을 고집했다. 크기에 대해서는 이 조건에서만 말한다: "when comparing Llama2-7B and Vicuna-7B to their larger counterparts in the same series (i.e., Llama2-70B and Vicuna-33B), we observe that the larger LLMs are more inclined to insist on their parametric memory." (4.1절)
- 양쪽 증거를 함께 줄 때(4.2절): "with both supportive and contradictory evidence to their parametric memory, LLMs show a strong confirmation bias (Nickerson, 1998) and tend to cling to their parametric memory." (1절). 인기 많은 entity일수록 심하다: "GPT-4 shows an 80% memorization ratio for the most popular questions." 표 6에서 기억 쪽 증거 1개와 반대쪽 증거 1개를 줄 때(PopQA) MR은 ChatGPT 43.0, GPT-4 65.4, Llama2-7B 58.4다. 반대쪽 증거만 2개 줄 때는 3.7, 8.9, 2.6이다. 증거 순서도 결과를 바꾼다(표 5). PaLM2와 Llama2-7B는 30% 넘게 흔들렸다.

**우리 주장과의 관계.** 조건에 따라 지지도 하고 반대도 한다.
- 지지: 우리 HoH 저장소처럼 옛 증거와 새 증거가 함께 검색되는 경우는 Xie의 양쪽 증거 조건이다. Xie에 따르면 모델은 자기 기억과 맞는 쪽을 고른다. 고치지 않은 기억 모델은 옛 값을 기억하므로 옛 증거 쪽을 고를 것이라고 예상할 수 있다.
- 반대: 새 문서 하나만 읽힐 때는 Xie의 LLM들이 대체로 문서를 따랐다. 주장 2가 이 조건에서도 성립한다면, 차이는 우리 기억 모델이 해당 사실로 직접 fine-tuning되었다는 점이다. Longpre의 학습 예제 조건과 같다. Xie의 parametric memory는 사전학습에서 온 것이다. 본문에서 이 구분을 밝히면 두 인용이 서로 모순되어 보이지 않는다.
- 이전 초안(12월 2일판) 508행의 "larger LLMs follow coherent counter-evidence more readily"는 원문에 없는 주장이었다. Xie가 크기에 대해 말한 것은 반대 방향이고, 그것도 substitution 증거에서만이다. 새 초안에는 이 문장이 없지만, Related Work를 쓸 때 같은 문장이 되살아나지 않게 7절 끝에 쓸 문장을 적었다.
- main.tex 243행의 HoH 결과(복습으로 고친 기억이 옛 문장과 새 문장이 함께 든 메모 다섯 개를 읽으면 옛 값 37%)는 Xie의 양쪽 증거 조건과 같은 모양이다. 이 문장 뒤에 Xie를 인용할 수 있다.

---

## 5. He et al. 2021, Mix-Review (EACL 2021)

**서지.** Tianxing He, Jun Liu, Kyunghyun Cho, Myle Ott, Bing Liu, James Glass, Fuchun Peng. EACL 2021 Main Volume, pp. 1121–1133, doi 10.18653/v1/2021.eacl-main.95. arXiv 1910.07117은 제목이 다르다("Analyzing the Forgetting Problem in the Pretrain-Finetuning of Dialogue Response Models"). key는 `he2021mixreview`.

**무엇을 하나.** 대화 응답 생성 모델(transformer encoder-decoder)을 CCNEWS로 사전학습한 뒤 대화 데이터로 fine-tuning하면 사전학습에서 얻은 생성 능력을 잊는다는 것을 보인다. 사실 지식의 업데이트를 다룬 논문은 아니다. 사전학습 데이터는 CCNEWS 앞 10%(1억 문장)이고, fine-tuning 데이터는 Dailydialog, Switchboard, Cornell Movie다(4.1절).

**Mix-Review의 정확한 정의 (3.3절).** "For each finetuning epoch, we mix the target dialogue data with a random subset of the pretraining data. This process introduces two hyper-parameters: mix-ratio, which controls how much pretraining data is mixed, and mix-decay, which decays mix-ratio by each epoch." 예를 들면 대화 데이터가 10만 발화이고 mix-ratio가 4, mix-decay가 0.9이면 첫 epoch에 사전학습 발화 40만 개를 섞고 둘째 epoch에는 36만 개를 섞는다. 목적함수는 식 (2) L = L_finetune(P_target-data; θ) + mix-ratio · L_pretrain(P_pretrain-data; θ)이다. 섞는 양은 epoch마다 줄어든다. 탐색 범위는 mix-ratio {1, 2, 4, 8, 16}, mix-decay {1, 0.9, 0.8, 0.7, 0.6, 0.5}다. mix-decay 1은 줄이지 않는 경우이므로, 비율을 고정한 복습도 이 범위 안에 든다. 저자들의 말로는 "a small mix-ratio of 4 typically works well, which means the computational cost of mix-review is comparable to standard finetuning." 그림 2a는 mix-ratio 4, mix-decay 0.7로 그렸다.

**결과.** test perplexity(표 2, DD/SB/CM)는 NS 사전학습 뒤 보통 fine-tuning이 11.54/26.37/28.06, mix-review가 11.07/25.92/27.54다. 5.3절은 한계도 적는다: "mix-review could be too “aggressive” and does not put enough attention on the target task."

**우리 주장과의 관계.** 우리 correction with replay를 "Mix-Review recipe"라고 부르려면 차이를 밝혀야 한다. 원래 Mix-Review는 거대한 사전학습 말뭉치에서 무작위로 뽑은 일부를 섞고, 섞는 양을 epoch마다 줄인다. 우리 방법이 기억 모델의 원래 학습 데이터, 곧 바뀌지 않은 사실의 질문을 섞는다면 섞는 데이터의 종류가 다르다. 비율을 고정했다면 He et al.의 mix-decay 1에 해당하고, TemporalWiki가 쓴 변형(6.1절, 비율 2로 고정)과 같다. 우리 구현의 비율과 감쇠 여부는 이 agent가 확인하지 않았다(UNVERIFIED). "새 데이터에 옛 데이터를 섞어 학습한다"는 수준의 설명은 원문과 어긋나지 않는다. 다만 He et al.은 대화 생성 능력의 망각을 다뤘고 사실 업데이트는 다루지 않았으므로, 우리 결과를 "예측한" 논문으로 인용하면 안 된다(7절, 78행).

---

## 6. Jang et al. 2022: TemporalWiki (EMNLP 2022)와 CKL (ICLR 2022)

### 6.1 TemporalWiki

**서지.** Joel Jang, Seonghyeon Ye, Changho Lee, Sohee Yang, Joongbo Shin, Janghoon Han, Gyeonghun Kim, Minjoon Seo. EMNLP 2022, pp. 6237–6250, doi 10.18653/v1/2022.emnlp-main.418, arXiv 2204.14211. key는 `jang2022temporalwiki`.

**무엇을 하나.** 연속한 두 달의 Wikipedia snapshot을 문단과 문장 단위로 비교해 새로 생기거나 바뀐 문장만 모은다(TWiki-Diffsets, 알고리즘 1). 같은 시점의 Wikidata를 비교해 사실 triple을 UNCHANGED와 CHANGED로 나누고, Wikipedia 문서와 맞는 것만 평가용으로 남긴다(TWiki-Probes, 알고리즘 2). 2021년 8월부터 12월까지 만들었다. 한 달 diff는 약 3억 4,700만 token이고, snapshot 전체는 46억 token이다(표 1). 모델은 GPT-2 Large(774M)이고, 평가는 triple을 이어 붙인 문장의 perplexity로 한다.

**Mix-Review를 어떻게 썼나 (5.2절).** "MIX-REVIEW (He et al., 2021) which mixes in random subsets of the initial pretraining data (08.2021 Wikipedia data). We fix the mix-ratio as 2 in our experiments." 감쇠는 언급하지 않는다.

**결과.**
- 초록: "training an LM on the diff data through continual learning methods achieves similar or better perplexity than on the entire snapshot in our benchmark with 12 times less computational cost".
- "12 times"는 K-Adapter와 전체 snapshot 학습의 학습 시간 비교다: "K-ADAPTER is around 12 times more computationally efficient than FULL in terms of total training time" (5.4절). 표 3의 시간은 FULL 약 24시간, DIFF 약 2.5시간, MIX-REVIEW 약 6시간, K-ADAPTER 약 2시간이다. FLOPs가 아니라 wall-clock이다.
- diff만 학습하면 바뀌지 않은 지식을 잊는다: "For UNCHANGED, however, DIFF suffers from catastrophic forgetting, showing consistent performance degradation as the number of updates increases." (5.4절)
- Mix-Review는 잊는 양이 가장 적었다: "MIX-REVIEW, especially, shows the least amount of forgetting among the continual learning methods" (5.3절, 바뀌지 않은 문서의 perplexity 기준). 마지막 달(1112)의 UNCHANGED/CHANGED 평균 perplexity는 MIX-REVIEW 318.72로 가장 낮았고 K-ADAPTER는 354.10이었다(표 3). 그래도 본문은 기간 전체로 보아 K-Adapter가 가장 안정적이라고 결론짓는다.
- 서론(p. 6237)에 주장 2와 같은 논리가 동기로 적혀 있다: "LMs augmented with retrieval mechanism (Guu et al., 2020; Lewis et al., 2020; Borgeaud et al., 2021) often suffer from hallucination even if they successfully retrieve up-to-date information (Zhang and Choi, 2021; Chen et al., 2021; Longpre et al., 2021). This means that the implicit knowledge stored in the model parameters has to be updated as well because it may cause conflicts with the explicit knowledge retrieved from external sources such as up-to-date knowledge bases and ultimately cause the LM to hallucinate." TemporalWiki는 이 주장을 실험으로 확인하지 않았다.

**우리 주장과의 관계.** "바뀐 부분만 학습하면 싸지만 안 바뀐 것을 잊고, 옛 데이터를 섞으면 덜 잊는다"는 우리 결과와 같은 방향이다. 다만 TemporalWiki는 perplexity로 재고, 같은 FLOPs로 맞추지 않았으며, 질문 답하기 정확도는 light-tuning 뒤 F1이 3~7 정도로 낮다(부록 표 6). 서론의 인용문은 주장 2의 동기로 인용할 수 있다. 동시에 "그 동기는 이미 제기되었다"는 뜻이므로 주장 2를 새 문제 제기로 쓰지 않아야 한다.

### 6.2 Towards Continual Knowledge Learning (CKL)

**서지.** Joel Jang, Seonghyeon Ye, Sohee Yang, Joongbo Shin, Janghoon Han, Gyeonghun Kim, Stanley Jungkyu Choi, Minjoon Seo. ICLR 2022, OpenReview vfsRB5MImo9, arXiv 2110.03215. ICLR 2022는 proceedings 쪽 번호가 없다. key는 `jang2022ckl`.

**무엇을 하나.** C4(2019년 4월)와 Wikipedia(2020년 5월)로 사전학습한 T5-large(737M)를 최근 뉴스 CC-RecentNews(기사 221,779개, 약 1억 6,800만 token)로 4 epoch 이어서 학습한다. 세 가지를 잰다. 잊으면 안 되는 지식(InvariantLAMA 17,474개), 바뀐 지식(UpdatedLAMA 924개), 새 지식(NewLAMA 797개, NewLAMA-Easy 11,177개)이다(표 1). 이 셋을 묶은 지표가 FUAR다. FUAR는 새 지식이나 바뀐 지식 하나를 얻는 동안 잊은 불변 지식의 수이고, 낮을수록 좋다(3.2절).

**바뀐 지식에 대한 관찰 (3.1절).** "If an LM is pretrained on both D0 and D1 simultaneously, there is no guarantee that the LM will acquire the correct, recent information from D1, especially in cases where D0 is much bigger than D1".

**Mix-Review 설정과 결과.** 4절: Mix-Review는 "mixes in random subsets of the initial pretraining data during continued pretraining, depending on the mix-ratio at the current time step. As the training progresses, the mix-ratio decays towards 0". 부록 D는 English Wikipedia를 원래 사전학습 말뭉치 대신 쓰고, "The mix-decay and mix-ratio are set to 4 and 0.7, respectively"라고 적는다. He et al.의 그림 2a는 mix-ratio 4, mix-decay 0.7이므로 CKL 문장은 두 이름을 바꿔 적은 것으로 보인다. 결과(표 2, EM):

| 방법 | InvariantLAMA | UpdatedLAMA | NewLAMA | FUAR |
|---|---|---|---|---|
| T5-Initial | 24.17 | 1.62 | 1.88 | – |
| T5-Vanilla (그냥 이어서 학습) | 12.89 | 10.17 | 3.77 | 1.08 |
| T5-RecAdam | 13.20 | 12.55 | 4.02 | 0.84 |
| T5-MixReview | 13.92 | 6.49 | 2.89 | 1.74 |
| T5-LoRA | 16.58 | 12.77 | 4.52 | 0.55 |
| T5-Kadapters (k=2) | 19.59 | 12.34 | 5.03 | 0.33 |
| T5-Modular | 20.29 | 12.66 | 4.65 | 0.28 |

본문(5.1절): "all of the CKL methods except for T5-MixReview are more effective at forgetting less time-invariant knowledge while updating and acquiring new knowledge than using the naïve approach of T5-Vanilla as shown by the FUAR." 그리고 "in CKL, it shows the worst performance since the update of outdated knowledge and acquisition of new knowledge is severely deterred". 초록의 결론은 "parameter expansion is necessary to reliably retain and learn knowledge simultaneously"이고, 6절에는 "seeing the same data often is a critical cause of forgetting"이 있다.

**우리 주장과의 관계.** CKL은 우리 correction with replay에 대한 가장 강한 반대 근거다. CKL에서는 옛 데이터를 섞으면 바뀐 지식을 덜 배웠다. 우리 결과가 다르게 나온 이유로 생각할 수 있는 것은 두 가지다. 둘 다 이 agent의 추측이고 CKL 원문에 적힌 설명은 아니다. 첫째, CKL이 섞은 D0 쪽 Wikipedia에는 UpdatedLAMA 사실의 옛 판이 그대로 들어 있을 수 있다. 우리 복습 데이터가 바뀐 사실의 옛 판을 빼고 바뀌지 않은 사실만 담는다면, 섞은 데이터가 새 값과 충돌하지 않는다. 둘째, CKL은 거대한 말뭉치의 무작위 일부를 섞는다. 우리는 기억 모델의 원래 학습 데이터 전체를 섞을 수 있다. 본문에 우리 복습 데이터의 구성, 특히 바뀐 사실의 옛 판을 뺐는지를 적고 CKL 결과를 한 문장으로 언급하는 것이 좋다.

---

## 7. main.tex 문장 점검

작업 중에 main.tex가 새 초안(12월 3일 03:36 KST, "네 주장" 판)으로 바뀌었다. 아래 줄 번호는 04시대의 새 초안 기준이고, 문장 첫머리를 함께 적어 줄이 밀려도 찾을 수 있게 했다. 이 agent는 main.tex를 고치지 않았다.

| 행 | 지금 문장 | 문제 | 제안 |
|---|---|---|---|
| 70 | "In July 2024, the Wikipedia sentence ... plays for Rudeš'' became ... NK Nafta Lendava" | 공개 HoH 데이터에서 옛 문장은 2024-06-01, 새 문장은 2024-07-01 snapshot에 있다. 편집은 6월 중에 일어났다. | "Between the June and July 2024 snapshots, the Wikipedia sentence ..." |
| 78 | "... at 28.5\% of the cost of retraining, as known continual-learning recipes predict \citep{he2021mixreview,jang2022temporalwiki}." | He et al.은 대화 모델의 생성 능력 망각을 다뤘고 사실 업데이트는 다루지 않았다. TemporalWiki는 perplexity에서 Mix-Review가 가장 덜 잊었다고 했지만, CKL에서는 Mix-Review가 바뀐 지식을 가장 적게 배웠다(UpdatedLAMA 6.49, 그냥 이어서 학습 10.17). "predict"는 선행 결과가 한쪽으로 모인 것처럼 읽힌다. | "..., consistent with replay results in TemporalWiki \citep{jang2022temporalwiki} (though in CKL \citep{jang2022ckl} Mix-Review learned updated facts poorly; \S...)" 같이 쓰고, 본문에서 차이를 한 문장으로 설명한다. |
| 93 | "an outdated memory overrides retrieved new facts" | 현상 자체는 Longpre et al.이 보였다. fine-tuning한 reader가 학습 예제에서 문서 대신 외운 답을 냈다(MR 30%, NewsQA 학습 시 94%). | 기여 목록에서 이 항목을 "we measure how much ... in the memory-model setting"으로 낮추거나, 3.2절에 Longpre를 인용해 "as for fine-tuned readers \citep{longpre2021conflicts}"를 붙인다. |
| 146 | "which corrects contaminated and conflicting cases of MQuAKE" | 맞다. Remastered는 질문 문장 재작성(사슬 일부가 빠진 질문)과 중복 제거도 했다. CF-6334는 사례 사이 오염이 없는 판이라 weight를 고치는 방법에 맞는다고 원문이 말한다(부록 F.1). | 원하면 "and is the release intended for methods that update weights"를 덧붙인다. |
| 148–149 | 1,000 edited, 2,010 unedited, 2,464 / 415 / 131 hops, 5,186과 1,358 | 공개 parquet의 split["1000"]으로 모두 재현했다(2.2절). 논문 본문에는 이 수들이 없다. | 그대로 둔다. 필요하면 "computed from the release's split labels"를 붙인다. |
| 151 | "contains the gold answer or an alias \citep{mquake}" | MQuAKE가 정한 것은 "세 질문 중 하나라도 맞으면 맞음"이다. 포함 판정과 별칭은 MQuAKE와 Remastered 본문에 없다. | "A case is correct if any of its three questions is answered correctly \citep{mquake}; an answer counts as correct if it contains the gold answer or an alias." |
| 156 | "HoH pairs Wikipedia revisions with questions about the changed fact" | HoH는 개별 revision이 아니라 한 달 간격 snapshot을 비교한다. 질문 하나에 현재 답과 옛 답, 각각의 evidence 문장이 붙는다. | "HoH compares monthly Wikipedia snapshots and pairs each changed sentence with a question, its new and old answers and both evidence sentences." |
| 157 | "From its July--December 2024 changes" | 논문 본문은 2024-11-01 snapshot까지다. 12월은 공개 데이터(111,972개)에만 있다. | "From the public release, changes first seen in the July to December 2024 snapshots" |
| 243 | HoH에서 복습으로 고친 기억이 옛 문장과 새 문장이 함께 든 메모를 읽으면 옛 값 37\% | Xie et al.의 양쪽 증거 조건과 같은 모양이다. Xie에서는 모델이 자기 기억과 맞는 증거를 골랐다. | 문장 뒤에 \citep{xie2024conflicts}를 붙일 수 있다. |
| 250, 206 | "the Mix-Review recipe \citep{he2021mixreview}", 표의 "Changes with replay (Mix-Review)" | He et al.의 Mix-Review는 사전학습 말뭉치의 무작위 일부를 섞고 섞는 양을 epoch마다 줄인다. 우리는 바뀌지 않은 사실의 질문을 섞는다. | "a Mix-Review-style replay \citep{he2021mixreview} of questions about unchanged facts"처럼 차이를 드러낸다. 섞는 비율과 감쇠 여부, 바뀐 사실의 옛 판을 뺐는지를 부록에 적는다. |
| 252 | "These are known continual-learning recipes \citep{rolnick2019replay,jang2022temporalwiki}" | TemporalWiki는 Mix-Review를 기준선으로 썼을 뿐이다. CKL을 함께 인용하면 "알려진 recipe이지만 결과는 엇갈렸다"를 정직하게 쓸 수 있다. | \citep{...,jang2022ckl}을 더하고, 78행과 같은 단서를 붙인다. |
| 265 | "five retrieved notes often contain both sentences, and the reader cannot tell which is current" | HoH가 같은 현상을 보고했다. BM25만 쓰면 top-5에 낡은 문서가 현재 문서만큼 자주 들어온다(0.8837 대 0.8707, 표 2). 현재 문서 하나와 낡은 문서 하나를 함께 주면 harmful이 10~22\%다(표 5). | 문장 뒤에 "as HoH reports for retrieval over outdated documents \citep{ouyang2025hoh}"를 붙인다. HoH는 prompt에 오늘 날짜와 문서 날짜를 넣었다는 점도 부록에 적고, 우리 reader prompt에 날짜가 있는지 밝힌다. |
| 270 | "the calibrated token-probability rule of ClashEval, which chooses between the same two answers by their confidence" | ClashEval은 한 모델이 문서 없이 낸 답과 문서를 보고 낸 답을 비교한다. 우리는 기억 모델과 reader라는 두 모델의 답을 비교한다. | "a rule adapted from ClashEval's calibrated token-probability correction \citep{wu2024clasheval}"으로 쓰고, 두 확률의 출처와 백분위를 계산한 집합을 부록에 적는다. |
| 50, 77 | 옛 기억이 새 사실을 읽어도 edited 사례의 58.0\%만 맞힘, 바뀐 hop에서 옛 값 19.8\% | 주장 2의 숫자다. Longpre의 NQ 모델(원래 답 최대 20\%)과 크기가 비슷하다. | 3.2절에서 Longpre와 나란히 두면 리뷰어가 "이미 알려진 것"이라고 지적하기 전에 막을 수 있다. |

**Related Work에 놓을 자리.** 새 초안의 Related Work 절(432행)은 비어 있다. 이 그룹의 8편은 세 문단으로 나눌 수 있다.

1. 지식 편집과 여러 단계 질문: MQuAKE, MQuAKE-Remastered. MeLLo는 편집을 밖에 두는 방법으로 언급하되, 기억 모델이 문서를 읽는 우리 reading과는 구조가 다르다고 쓴다.
2. 지식 충돌: Longpre(fine-tuning한 reader가 학습한 답을 고집함, 학습 예제에서 가장 심함), Xie(문서 하나면 대체로 따르지만 양쪽 증거가 있으면 기억 쪽을 고름), ClashEval(prior 확률이 높을수록 문서를 덜 따름, 확률 비교 규칙), HoH(낡은 문서가 섞이면 RAG가 크게 나빠짐). 쓸 수 있는 문장의 예: "A reader fine-tuned on QA answers from memory when a passage contradicts a training fact \citep{longpre2021conflicts}; LLMs follow a single coherent counter-memory passage but favor evidence that agrees with their memory when both are present \citep{xie2024conflicts}, and are less likely to adopt context the more confident their prior \citep{wu2024clasheval}. Outdated documents in the retrieval store mislead RAG even when the current document is also retrieved \citep{ouyang2025hoh}."
3. 지속 학습과 복습: CKL(바뀐 지식과 새 지식, 불변 지식을 함께 재는 틀, Mix-Review가 업데이트에 약함, parameter expansion이 가장 나음), TemporalWiki(diff만 학습하면 싸지만 바뀌지 않은 지식을 잊음, Mix-Review가 가장 덜 잊음, 서론에서 parametric knowledge도 고쳐야 한다고 주장), He et al.(Mix-Review의 원래 정의).

## 8. 확인하지 못한 것 (UNVERIFIED)

- ClashEval 표 2(GPT-4o 문서 채택 0.608)와 부록 표 4(Context Bias 0.304)의 분모가 왜 다른지.
- ClashEval의 percentile 보정에서 백분위를 어느 분포로 계산하는지.
- HoH 그림 4의 Current/Outdated Awareness 값. 본문 문장이 Llama-8B와 Qwen-7B 모두 AO라고 적고 있어 어느 막대인지 확정할 수 없다. 인용하지 않는 것이 좋다.
- MQuAKE-Remastered 부록 D, E, G, H, I. 오류 수정의 정확도 검증과 ablation이 거기에 있다.
- 우리 5,186 정의가 프로젝트 코드의 정의와 같은지. 같은 수가 나오는 정의 하나를 찾았을 뿐이다.
- 우리 correction with replay의 섞는 비율, 감쇠 여부, 바뀐 사실의 옛 판을 뺐는지.
- 우리 HoH reading prompt에 현재 날짜와 문서 날짜가 들어가는지.
- Xie et al.과 CKL의 공식 proceedings PDF 본문. arXiv 판(Xie v4, CKL v4)으로 읽었다. 두 판 모두 해당 학회 판이라고 표시되어 있다.
