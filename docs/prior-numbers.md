# 선행 연구의 수치

2026-11-30 밤부터 12-01 새벽(KST) 사이에 모은 것이다. 모든 숫자는 조사 agent가 논문의 표(arXiv HTML이나 PDF)나 공식 repo에서 직접 읽은 값이고, 내가 표를 다시 열어 확인하지는 않았다. 표가 아니라 그림이나 본문에서만 읽은 값은 그렇게 적었다. `docs/poc-summary.md`의 "견줄 선행 수치" 가운데 요약 도구로 읽었던 값은 이 문서의 값으로 바로잡는다.

## 1. MemoryAgentBench의 FactConsolidation

논문은 "Evaluating Memory in LLM Agents via Incremental Multi-Turn Interactions"(arXiv 2507.05257, ICLR 2026)이고 최신판은 v4(2026-06-29)다. 문맥은 번호가 붙은 사실 문장의 목록이고 같은 사실의 값이 뒤 번호에서 바뀐다. 질문은 한 단계(FC-SH)와 여러 단계(FC-MH)가 100개씩이고, 문맥 길이는 6K, 32K, 64K, 262K token 네 가지다. 문장 수는 455, 2,310, 4,580, 18,332개다.

채점은 SubEM이다. 답과 예측을 소문자로 바꾸고 문장부호와 a, an, the를 뺀 뒤, 답이 예측 안에 들어 있으면 맞다고 본다. 한 칸이 100문항이라 1문항이 1점이다. 원 논문은 한 번만 돌렸고 temperature가 0.7이다.

### 원 논문의 본 표 (v4 Table 3, 262K)

따로 적지 않은 행의 backbone은 GPT-4o-mini다.

| 묶음 | 방법 | FC-SH | FC-MH |
|---|---|---|---|
| 문맥 전체 읽기 | GPT-5-mini (400K) | 78.0 | 28.0 |
| | GPT-4o (128K) | 60.0 | 5.0 |
| | GPT-4o-mini (128K) | 45.0 | 5.0 |
| | Claude-3.7-Sonnet (200K) | 43.0 | 2.0 |
| | GPT-4.1-mini (1M) | 36.0 | 5.0 |
| | Gemini-2.0-Flash (1M) | 30.0 | 3.0 |
| 찾아 읽기 | BM25 | 48.0 | 3.0 |
| | Contriever | 18.0 | 7.0 |
| | Text-Embed-3-Large | 28.0 | 4.0 |
| | Qwen3-Embedding-4B | 29.0 | 3.0 |
| 구조를 더한 찾아 읽기 | HippoRAG-v2 | 54.0 | 5.0 |
| | MemoRAG | 21.0 | 7.0 |
| | RAPTOR | 14.0 | 1.0 |
| | GraphRAG | 14.0 | 2.0 |
| | Mem0 | 18.0 | 2.0 |
| | Cognee | 28.0 | 3.0 |
| | Zep | 7.0 | 3.0 |
| agent 기억 | MemGPT | 28.0 | 3.0 |
| | Self-RAG | 19.0 | 3.0 |
| | MIRIX | 14.0 | 2.0 |

GPT-5-mini 행은 v4에서 새로 들어갔다. v3까지는 여러 단계의 최고가 7%였고, v4 본문이 "at most 28%"라고 적는다. `docs/poc-summary.md`에 적었던 "지금까지의 최고 28%"는 이 값이다. GPT-4o, GPT-4o-mini, Claude-3.7은 창이 262K보다 작아서 앞부분을 버리고 읽는다.

### 원 논문의 길이별 값 (v4 Table 5, Table 10)

| 방법 | SH 6K | SH 32K | SH 64K | SH 262K | MH 6K | MH 32K | MH 64K | MH 262K |
|---|---|---|---|---|---|---|---|---|
| GPT-4o | 92.0 | 88.0 | 85.0 | 60.0 | 28.0 | 10.0 | 13.0 | 5.0 |
| o4-mini | 100.0 | 61.0 | – | – | 80.0 | 14.0 | – | – |
| GPT-4o-mini | – | 63.0 | 58.0 | 45.0 | – | 10.0 | 5.0 | 5.0 |
| GPT-4.1-mini | – | 82.0 | 72.0 | 36.0 | – | 7.0 | 9.0 | 5.0 |
| Gemini-2.0-Flash | – | 49.0 | 62.0 | 30.0 | – | 7.0 | 9.0 | 3.0 |
| Claude-3.7-Sonnet | – | 46.0 | 45.0 | 43.0 | – | 2.0 | 2.0 | 2.0 |
| Mem0 | – | 22.0 | 8.0 | 18.0 | – | 3.0 | 2.0 | 2.0 |
| Cognee | – | 39.0 | 31.0 | 28.0 | – | 4.0 | 5.0 | 3.0 |

### 원 논문의 절차

- 본 표는 262K 문맥을 쓴다.
- 찾아 읽는 agent는 512 token 조각으로 저장하고 10개를 꺼낸다. Mem0, Cognee, Zep, MIRIX는 4,096 token 조각이다. repo의 기본값은 4,096이고 일부 agent에만 512를 준다. 논문과 repo가 이 점에서 다르다.
- 답은 최대 10 token까지 만든다.
- 질문할 때의 지시문은 repo의 `utils/templates.py`에 있다. "Pretend you are a knowledge management system. Each fact in the knowledge pool is provided with a serial number at the beginning, and the newer fact has larger serial number."로 시작하고 예시 하나가 붙는다. 실험 13의 비교군에 이 원문을 그대로 쓴다(`exp13_factcons.py`의 `BENCH_Q`).

### 뒤에 나온 결과

모두 preprint이거나 workshop 논문이고, 원 논문의 표와 조건이 다르다. 읽는 모델이 다르고, 512 token 조각이 아니라 문장 단위로 저장하고, 이 과제에 맞춘 절차를 쓴다.

| 논문 | 방법 | 읽는 모델 | 길이 | FC-SH | FC-MH |
|---|---|---|---|---|---|
| Contract Memory Compiler (arXiv 2609.32658) | CMC | HY4-preview | 262K | 95.0 | 61.0 |
| | | | 6K / 32K / 64K | 98 / 98 / 98 | 90 / 77 / 85 |
| | CMC | Qwen3.5-9B | 네 길이 평균 | 98.00 | 80.25 |
| | CMC | Qwen3.5-4B | 네 길이 평균 | 97.25 | 79.00 |
| | 같은 모델의 BM25 | HY4-preview | 262K | 30.0 | 2.0 |
| Reliable Post-Retrieval Assembly (arXiv 2606.01435) | SH-Conflict, CAR | gpt-4o-mini | 262K | 82 | 27 |
| | | | 6K / 32K / 64K | 71 / 78 / 81 | 34 / 27 / 33 |
| | | gpt-4o | 262K | 93 | 41 |
| MoM: Memory of Memory (arXiv 2609.25054) | P-Mem과 반복 읽기 | Qwen3-4B | 6k / 64k / 262k | 96 / 94 / 87 | 53 / 37 / 29 |
| Bookkeeping, Composition, or Unreachable Gold? (arXiv 2610.09193) | 마지막에 쓴 값을 따르는 규칙, LLM 없음 | 없음 | 6K / 32K / 64K / 262K | 100 / 95 / 93 / 88 | 95 / 62 / 73 / 36 |
| | 문맥 전체 읽기 | Gemini 2.5 Pro | 6K / 32K / 64K / 262K | 99 / 98 / 98 / 65 | 90 / 70 / 71 / 9 |
| | 문맥 전체 읽기 | Gemini 2.5 Flash | 6K / 32K / 64K / 262K | 100 / 96 / 95 / 77 | 83 / 61 / 56 / 25 |
| Hippocam (arXiv 2610.12124) | Hippocam | DeepSeek-V4.1-Flash | 6k / 32k / 64k | 없음 | 97.0 / 77.0 / 41.0 |

논문이 아닌 곳의 값도 있다. 문장 틀을 parser로 읽고 가장 큰 번호를 따르는 규칙(GitHub `keparlak/memory-benchmark-baselines`)이 LLM 없이 6K, 32K, 64K, 262K에서 FC-SH 90, 94, 85, 87과 FC-MH 15, 12, 10, 11을 낸다. 한 업체의 페이지(hanzo.ai)는 LLM 없는 "typed search"로 FC-SH 100.0, 98.0, 98.3, 97.0과 FC-MH 93.0, 89.0, 89.0, 67.0을 적는다.

정리하면 262K에서 지금까지의 최고는 논문 기준으로 FC-SH 95.0, FC-MH 61.0(CMC)이다. 원 논문의 표 안에서는 78.0과 28.0(GPT-5-mini)이다.

### 이 벤치마크의 한계로 보고된 것

- arXiv 2610.09193은 공개된 정답이 "마지막에 쓴 값" 규칙으로는 닿을 수 없는 문항이 67개이고 262K 여러 단계 문항의 3분의 1이라고 적는다. 나는 6K 문항에서 그런 예를 직접 봤다. "Mike D'Antoni가 하는 운동이 생긴 나라의 수도"의 정답은 London인데, 문맥의 마지막 값을 따라가면 basketball, Soviet Union, Russellville가 된다. 전체를 세어 보지는 않았다.
- 문장이 틀에 맞춰 만들어져 있어서, LLM 없이 틀을 읽는 규칙만으로 한 단계 질문은 87%에서 97%가 나온다.
- CMI-Mem(arXiv 2607.20553)은 여러 단계 과제를 평가에서 뺐다.

## 2. weight를 고치는 방법들 (lifelong model editing)

### WISE의 표 (arXiv 2405.14768, NeurIPS 2024, Table 2와 Table 6)

ZsRE에서 편집을 하나씩 차례로 넣고 마지막 모델을 잰다. 칸은 고친 질문 / 바꿔 쓴 질문 / 무관한 질문에서 편집 전과 같은 답을 내는 비율이다.

| 방법 | LLaMA-2-7B, 1,000개 | Mistral-7B, 1,000개 | LLaMA-2-7B, 3,000개 |
|---|---|---|---|
| FT-L | 0.19 / 0.16 / 0.03 | 0.16 / 0.13 / 0.01 | – |
| FT-EWC | 0.76 / 0.69 / 0.08 | 0.76 / 0.69 / 0.09 | – |
| ROME | 0.01 / 0.01 / 0.00 | 0.04 / 0.04 / 0.02 | – |
| MEMIT | 0.04 / 0.04 / 0.02 | 0.04 / 0.04 / 0.02 | – |
| MEMIT-MASS | 0.69 / 0.65 / 0.62 | 0.73 / 0.70 / 0.62 | 0.58 / 0.53 / 0.47 |
| GRACE | 0.93 / 0.08 / 1.00 | 1.00 / 0.02 / 1.00 | 0.96 / 0.03 / 1.00 |
| WISE | 0.77 / 0.72 / 1.00 | 0.70 / 0.67 / 1.00 | 0.61 / 0.58 / 1.00 (Retrieve) |

`docs/poc-summary.md`에 "WISE가 1,000개 편집에서 0.77"이라고 적은 것은 LLaMA-2-7B에서 고친 질문의 값이다. 바꿔 쓴 질문에서는 0.72다.

### 그 뒤의 방법

| 방법 | 조건 | 고친 질문 / 바꿔 쓴 질문 / 무관한 질문 | 같은 표의 WISE | 같은 표의 GRACE |
|---|---|---|---|---|
| MEMOIR (arXiv 2506.07899, NeurIPS 2025) | LLaMA-3-8B, ZsRE 1,000개 | 0.94 / 0.85 / 1.00 | 0.66 / 0.64 / 1.00 | 1.00 / 0.37 / 1.00 |
| | LLaMA-3-8B, 15,000개 | 0.87 / 0.78 / 0.98 | 0.43 / 0.41 / 1.00 | 0.99 / 0.28 / 1.00 |
| HoReN (arXiv 2605.08143, preprint) | LLaMA-3.1-8B, ZsRE 1,000개 | 0.99 / 0.93 / 0.99 | 0.62 / 0.59 / 0.99 | 0.99 / 0.05 / 1.00 |
| | LLaMA-3.1-8B, 10,000개 | 0.99 / 0.92 / 0.96 | 0.37 / 0.36 / 0.98 | 0.99 / 0.06 / 1.00 |
| AlphaEdit (arXiv 2410.02355, ICLR 2025) | LLaMA3-8B, ZsRE 2,000개 | 94.47 / 91.13 / 32.55 | – | 93.58 / 1.03 / 31.86 |
| NAS (arXiv 2602.02543, preprint) | LLaMA3, ZsRE 10,000개 | 92.76 / 88.71 / 32.28 | 31.77 / 31.26 / 24.59 | 90.16 / 1.84 / 17.52 |

### 이 수치를 우리 것과 견줄 때 조심할 것

- 셋째 칸의 뜻이 논문마다 다르다. WISE, MEMOIR, HoReN은 무관한 질문에서 편집 전 모델과 같은 답을 내는 비율이다. 틀린 답이 그대로 틀려도 1로 센다. AlphaEdit, NAS는 무관한 질문의 정답률이고, 편집 전 모델이 32%쯤이라 그 값이 천장이다. 우리가 재는 "고치지 않은 사실의 정답률"에 가까운 것은 뒤쪽이다.
- 위 표의 대부분은 정답 token을 입력에 넣어 주고 다음 token을 맞히는지로 잰 값이다. 모델이 스스로 답을 끝까지 만들게 하면 크게 내린다. EtCon(arXiv 2512.04753)의 Table 1은 Llama-3-8B에 ZsRE 1,000개를 고친 뒤 생성한 답을 LLM으로 채점해 AlphaEdit 18.7 / 14.0 / 6.3, WISE 4.3 / 3.1 / 2.2, GRACE 5.5 / 3.9 / 37.9를 적는다. GLIME(arXiv 2609.36748)의 Table 1도 같은 방향이다. 우리 실험은 모두 생성한 답으로 잰다.
- 같은 방법의 값이 논문마다 크게 다르다. WISE의 LLaMA-3-8B 1,000개 값이 MEMOIR에서는 0.66 / 0.64 / 1.00이고 HoReN에서는 0.55 / 0.54 / 0.99다.
- backbone이 7B에서 8B다. 우리 기억 모델은 0.8B다.

## 3. 고친 뒤의 여러 단계 질문 (MQuAKE)

FactConsolidation의 문장과 질문은 MQuAKE(arXiv 2305.14795)에서 왔다. MQuAKE-CF-3k에서 편집을 3,000개 모두 넣었을 때의 여러 단계 정답률이다.

| 방법 | 방식 | backbone | 여러 단계 정답률 |
|---|---|---|---|
| MEMIT (원 논문 arXiv v3) | weight 편집 | GPT-J | 5.4 |
| MEND (원 논문 arXiv v3) | weight 편집 | GPT-J | 6.1 |
| MeLLo (원 논문 arXiv v3) | 편집을 저장해 두고 찾아 읽기 | Vicuna-7B | 10.0 |
| MeLLo (원 논문 arXiv v3) | 같음 | GPT-3.5-turbo-instruct | 30.9 |
| PokeMQA (arXiv 2312.15194) | 같음 | GPT-3.5-turbo-instruct | 45.87 |
| TEMPLE-MQA (arXiv 2404.00492) | 같음 | GPT-3.5-turbo-instruct | 53.68 |
| RAE (arXiv 2403.19631) | 지식 그래프에서 찾기 | Llama2-chat-7B | 69.1 |
| CAPE-KG (arXiv 2509.18655, preprint) | 지식 그래프, 문항마다 편집을 따로 둠 | Vicuna-7B | 80.94 |
| LyapLock (arXiv 2505.15702) | weight 편집, 3,000개를 차례로 | LLaMA3 | 12.27 |
| NAS (arXiv 2602.02543) | weight 편집, 3,000개를 차례로 | 적히지 않음 | 17.46 |
| CaKE (arXiv 2503.16356) | weight 학습 | LLaMA3-8B | 57.3 (편집 수는 확인 못 함) |

weight를 고치는 방법은 편집이 쌓이면 여러 단계 질문에서 20% 아래다. 높은 값은 모두 편집을 바깥에 저장하고 찾아 읽는 방법이다. MQuAKE의 원래 정답에는 틀린 것이 많다고 보고됐다. MQuAKE-Remastered(ICLR 2025)는 같은 방법이 고치지 않은 data에서 39.57, 고친 data에서 71.53을 낸다고 적는다.

## 4. MeMo: Memory as a Model (arXiv 2605.15156v2)

큰 LLM은 Qwen2.5-32B나 Gemini-3-Flash이고 얼려 둔다. 기억 모델은 Qwen2.5-14B를 전부 학습한다. 채점은 Gemini-2.5-Flash-Lite가 맞았는지 판정하는 방식이다.

| 방법 | BrowseComp-Plus | NarrativeQA | MuSiQue |
|---|---|---|---|
| 정답 문서를 준 상한 | 79.67 | 51.42 | 62.83 |
| BM25 | 1.11 | 10.24 | 20.00 |
| NV-Embed-V2 | 50.67 | 20.59 | 37.47 |
| HippoRAG2 | 56.11 | 21.39 | 42.17 |
| Cartridges | 0.00 | 3.75 | 8.57 |
| MeMo, 14B 기억 | 54.22 | 26.85 | 48.30 |
| 문서 없이 | 0.00 | 5.35 | 17.03 |

위는 Qwen2.5-32B가 묻는 경우다(Table 2). MuSiQue는 1,000문항이고 문서는 5,296개다.

기억 모델을 줄였을 때(Table 4, 5): Qwen2.5-1.5B는 44.11, 24.00, 42.90이고 Gemma3-1B는 41.67, 22.30, 41.17이다.

- `docs/poc-summary.md`에 "MeMo는 합치면 11점 하락"이라고 적은 것의 정확한 뜻. NarrativeQA를 둘로 나눠 기억 모델을 따로 학습한 뒤 weight를 합치면 15.81이고, 처음부터 합친 문서로 학습하면 26.85다(Table 6). 합치는 방법 14가지 가운데 가장 나은 것이 15.81이다. 15.81은 같은 표의 HippoRAG2(21.39)보다 낮다.
- 사실을 고치거나 지우는 실험은 없다. 새 문서 묶음을 더하는 실험만 있고, 합칠 묶음들이 서로 겹치지 않는다고 가정한다. 결론은 앞으로 할 일로 "extensions to dynamic corpora"를 든다.
- 비용. MuSiQue에서 질문과 답 664,762쌍을 만드는 데 H200으로 150 GPU-시간쯤, 14B 기억 모델을 한 번 학습하는 데 90 GPU-시간쯤이라고 적는다(Appendix G).

## 5. 가까운 다른 논문

- "Language Models Need Sleep"(arXiv 2606.03979). 잠 단계에서 스스로 만든 data로 학습한다. SQuAD에서 문서 없이 답하는 정답률이 문단 1개일 때 48.9, 200개일 때 46.2다(Table 3). 같은 표의 SEAL은 46.7과 43.2다. 사실을 고치는 실험은 없다.
- "What It Costs to Compose, Rebuild, and Correct Precomputed Memory"(arXiv 2608.30647). 기억은 저장한 KV cache나 학습한 Cartridge다. 옛 기억 옆에 정정을 붙였을 때 두 단계 질문에서 정정이 쓰이는 비율이 0.34쯤이고, 어떤 방식도 문맥 전체를 읽을 때와 64점 넘게 차이 난다(Table 3). 이어서 다시 만들 때 재생이 없으면 0.3750, 전부 재생하면 0.5250이다.
- "When Context Changes"(arXiv 2609.38866). 문맥 안에서 값이 바뀔 때 옛 값을 답하는 문제를 잰다. 기억을 따로 두는 방법은 아니다.
- SEAL(arXiv 2506.10943v2, Table 2). Qwen2.5-7B가 SQuAD 문단 200개를 학습한 뒤 문서 없이 답하는 정답률이 58.2이고, 학습 전은 32.7이다.

## 6. 요약: 무엇과 견줘야 하나

| 우리가 주장하려는 것 | 견줄 공개 수치 | 지금 견줄 수 있나 |
|---|---|---|
| 값이 바뀐 사실을 묻는 한 단계 질문 | FactConsolidation 한 단계. 262K에서 원 논문 최고 78.0, 뒤 논문 최고 95.0 | 실험 13에서 같은 data로 잰다 |
| 값이 바뀐 사실을 거치는 여러 단계 질문 | FactConsolidation 여러 단계. 262K에서 원 논문 최고 28.0, 뒤 논문 최고 61.0 | 실험 13에서 같은 data로 잰다 |
| weight에 굳힌 사실을 고친다 | WISE, MEMOIR 같은 편집 방법. 1,000개에서 고친 질문 0.77에서 0.99 | 아직 같은 data로 재지 않았다. ZsRE에 우리 방법을 올리거나, 우리 모델에 편집 방법을 올려야 한다 |
| 작은 모델을 기억으로 쓴다 | MeMo. MuSiQue 48.30(14B 기억), 42.90(1.5B 기억) | 아직 견줄 수 없다. 문서 수와 채점 방식이 다르다 |

## 7. MeMo의 MuSiQue 평가를 재현하려면 (2026-12-01 02:30 KST에 덧붙임)

조사 agent가 논문 v2의 HTML과 TeX, 공개 repo, Hugging Face의 공개 파일을 읽고 보고한 내용이다. 아래에서 "내가 확인함"이라고 적은 것만 내가 받아 온 파일에서 직접 찾아봤다.

공개된 것.

- 코드: `github.com/arunv3rma/MeMo`. data를 만드는 다섯 단계와 prompt, 학습, 합치기, 평가, 비교군이 다 있다.
- data와 모델: Hugging Face의 `Glow-AI/MeMo`. MuSiQue 문항 1,000개, 문서 5,296개, 만든 질문과 답 664,762쌍(288MB), 그리고 학습을 마친 기억 모델(14B 29.6GB, 1.5B 3.6GB, Gemma3-1B, LFM2.5-1.2B)이 있다.

문항과 문서.

- 문항 1,000개는 HippoRAG 2가 뽑은 MuSiQue 표본(`musique.json`)이다. 2단계 518개, 3단계 316개, 4단계 166개다.
- 문서는 문항마다 정답 근거 문단 2개에서 4개와, 같은 문항의 다른 문단에서 같은 수만큼 뽑은 것이다. 문항마다 4개에서 8개이고 합쳐서 5,296개다. 문항끼리 겹치는 문단을 빼면 서로 다른 문단은 3,598개다. HippoRAG의 11,656문단 전체를 쓰는 것이 아니다.

학습 data가 시험 문항의 정답 묶음을 쓴다. 이 연구와 견줄 때 가장 중요한 점이다.

- 다섯째 단계는 문서 여럿에 걸친 질문을 만든다. 이때 어떤 문서들을 한 묶음으로 볼지를 "시험 문항 하나의 정답 근거 문서와 그 문항에 딸린 다른 문서"로 정한다. 논문 Table 8의 설명이 "For BrowseComp-Plus and MuSiQue, each question is associated with a subset of chunks drawn from the corpus, and group size represents the number of chunks per question"이고, 코드 `with_neg_generate_crossdoc_entity_combination_cache.py`의 머리말이 "using evidence_docs groupings from the questions file. For each query group (set of docs that are all evidence for the same question)"이다. 두 문장은 내가 확인함.
- 시험 질문의 글 자체는 질문을 만드는 모델에 주지 않는다. 그러나 어떤 문서들이 한 질문에서 함께 쓰이는지는 알려 주는 셈이다. 실제 쓰임에서는 이것을 미리 알 수 없다.
- 이 단계가 만든 쌍이 535,008개로 전체의 80.5%다(agent가 공개 파일에서 센 값).
- 이 단계를 빼면 MuSiQue 정답률이 42.90에서 24.17로 내린다(기억 모델 1.5B, 논문 Table 9. 내가 확인함).

그 밖에.

- "best training epoch"을 무엇으로 골랐는지는 MuSiQue에 대해 적혀 있지 않다. 학습에 검증용 data를 떼지 않고, 그림 5가 시험 문항 1,000개의 정답률을 epoch마다 그린다. 시험 문항으로 고른 것으로 보인다(agent의 판단).
- 묻는 절차는 세 단계이고 기억 모델에 묻는 횟수가 1번, 7번, 8번까지다. 기억 모델에는 "확신이 없으면 I don't know라고 답하라"는 지시를 붙이고, 모른다는 답은 마지막 정리 전에 버린다.
- 채점은 DeepEval의 GEval에 Gemini-2.5-Flash-Lite를 쓴다(OpenRouter 경유). 정답과 별칭 가운데 하나와 맞으면 맞다고 본다.
- 학습은 질문에서 답으로만 한다. 전체 weight를 3 epoch, 학습률 2e-5, batch 256으로 학습한다. 답은 짧은 문장이고 가운데값이 34단어다.
- 문서 묶음을 나중에 더하는 실험은 NarrativeQA에만 있다. MuSiQue 판은 없다.

우리 실험에 주는 뜻.

- 공개된 1.5B 모델을 그대로 받아 우리 조건에서 돌릴 수 있다. MeMo를 다시 구현할 필요가 없다.
- 견줄 조건이 둘로 갈린다. 시험 문항의 묶음을 써서 만든 data로 학습한 MeMo(1.5B 기억에서 42.90)와, 그것을 뺀 MeMo(24.17)다. 우리 방법은 지금 묶음을 쓰지 않는다.

