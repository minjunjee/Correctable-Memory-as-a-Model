# 연구 기록

시간은 모두 KST다. 새 항목을 아래에 덧붙인다.

## 2026-11-30

### 16:27 시작할 때의 상태

- 사용자가 이 repo에서 GPU 5, 6, 7로 autoresearch를 시작하자고 했다. due date는 받지 못했다. 따로 말이 없으면 오늘 23:59까지로 보고 진행한다고 사용자에게 알렸다.
- 원격 repo `github.com/minjunjee/Correctable-Memory-as-a-Model`는 비공개이고, 이 서버의 VS Code git socket이 모두 닫혀 있어 clone하지 못했다. 로컬에 새 git repo를 만들어 `minjunjee/wake-write-check` branch에 커밋한다. 원격에 닿으면 원격 main 위로 옮겨서 push한다.
- GPU 5, 6, 7은 비어 있었다. `/data` 여유는 30GB였다.
- 모델은 `Qwen/Qwen3.5-0.8B`를 새로 받았다(1.8GB). `Qwen/Qwen3.5-9B`는 이미 있었다. 2B와 4B는 폴더만 있고 weight가 없다.
- data는 MuSiQue-Ans dev(`bdsaglam/musique`)와 MemoryAgentBench의 Conflict_Resolution(`ai-hyz/MemoryAgentBench`)을 받았다.

### 16:37 결정: 몸통과 저장소의 형태

- 몸통은 Qwen3.5-0.8B로 시작한다. 이유는 셋이다. 이미 질문에 답할 줄 아는 공개 모델이라 처음부터 학습할 필요가 없다. Square_Attention의 0.19 기간 측정에서 이 모델은 문맥 속 답의 99.3%를 full attention 6개 layer로 나르고 linear attention의 state를 맞바꿔 움직이는 몫이 0.8%여서, 저장소를 linear attention state 밖에 둬야 한다는 것이 이미 알려져 있다. 순수 recurrent 공개 모델(GDN 1.3B, GDN-2 1.3B)은 100B token으로 학습한 base 모델이라 질문에 답하는 힘이 약할 것으로 본다. 순수 recurrent 모델에서의 확인은 뒤로 미룬다.
- 저장소의 항목은 activation이 아니라 원문 문장으로 둔다. 잠이 weight를 바꾸면 옛 weight로 계산한 key와 value가 새 weight와 맞지 않게 되기 때문이다. 주소 vector만 모델의 hidden state로 만들고, 잠 뒤에는 남은 문장을 다시 읽혀 주소를 새로 계산한다.

### 16:37 실험 1을 정했다

학습 없이, 깨어 있는 쓰기만으로 MuSiQue의 한 단계 질문에 답하는지 본다. 설계와 판정 기준은 `docs/exp1-wake-write.md`에 적었다. 실행 전이다.

확인 삼아 문장 하나를 모델에 넣어 보니 token별 surprise는 이름 조각에서 컸다. "He has been married to Miquette Giraudy."에서 ` Gir` 9.4, `iqu` 6.8, ` married` 5.5였고 ` to` 0.3, ` been` 1.1이었다. 같은 모델은 "Who is the spouse of Steve Hillage?"에 문맥 없이 "Sarah Hillage"라고 틀리게 답했고, 그 문장을 주면 맞게 답했다.

### 17:09 실험 1과 1b가 끝났다

모델은 MuSiQue 문서 묶음에서 573,644 token을 38초에 읽었다. 시험은 한 단계 질문 493개다. 예를 들면 "What is the spouse of Steve Hillage?"에 Miquette Giraudy라고 답해야 한다.

- 모델은 이 사실들을 거의 모른다. 아무것도 주지 않으면 8.1%, 근거 문단을 주면 65.1%, 답이 든 문장 하나만 줘도 65.1%를 맞힌다.
- 전부 저장하고 문장 평균 vector를 주소로 쓰면 29.4%다. 정한 기준인 근거 문단 정답률의 50%에 못 미쳐서 주소가 병목이라고 판정했다.
- 주소를 token 단위 비교로 바꾸자(실험 1b) 41.0%가 됐다. BM25로 꺼낸 42.8%와 비슷하고 기준 70%에는 아직 못 미친다.
- surprise가 큰 문장만 골라 담는 것은 실패했다. 전체 token의 4분의 1만 담을 때 무작위로 담은 것보다 정답률이 2.2점 낮았다. 답이 든 문장의 61%가 문단의 첫 문장이고 첫 문장은 surprise가 낮다.

결정. 쓸 때는 전부 담고, 덜어 내는 일은 잠 뒤에 한다. surprise는 문장끼리 견주는 데가 아니라 같은 문장의 잠 전과 잠 뒤를 견주는 데 써 본다. 다음은 잠을 한 번 넣는 실험 2다.


### 17:14 실험 2를 정했다

잠을 한 번 넣는다. 저장된 문장으로 9B 모델이 질문과 답을 만들고, 0.8B 모델을 그것으로 fine-tuning한다. 문장 없이 MuSiQue 질문을 맞히는지, 어느 문장을 내보내도 되는지를 빼 둔 질문·학습한 질문·surprise 변화 가운데 무엇이 가장 잘 가리는지, 잠 뒤에 surprise가 잔 문장과 안 잔 문장을 가르는지를 본다. 설계와 판정 기준은 `docs/exp2-first-sleep.md`에 있다. 실행 전이다.

### 17:42 실험 2가 끝났다

잠을 한 번 넣었다. 저장된 문장 586개에서 만든 질문·답 2,242쌍으로 0.8B 모델을 fine-tuning했다. 예를 들면 "Where was Erich Zakowski born?"에 "East Prussia"라고 답하도록 학습하고, 그 뒤에 문장 없이 MuSiQue의 "What is the place of birth of Erich Zakowski?"를 묻는다.

- 학습한 질문은 91%를 맞히지만 MuSiQue 질문은 25.3%만 맞힌다. 잠 전에는 9.2%였다. 16.1점 올라 기준 20점에 조금 못 미친다.
- 문장을 prompt에 넣어 줘도 답을 못 하게 됐다. 학습하지 않은 문장에서 68.6%이던 정답률이 16.9%가 됐다. 질문만 보고 답하는 학습이 저장소를 읽는 능력을 없앴다.
- 내보내는 기준 셋은 구별되지 않았다. 어느 기준으로 골라도 내보낸 문장의 3분의 2는 문장 없이 답하지 못한다.
- 잠 전후의 surprise 차이는 학습한 문장과 안 한 문장을 AUC 0.90으로 가른다. 다만 surprise 자체는 두 쪽 모두 올랐다.

결정. 잠에 재생을 넣는다. 재생할 것은 옛 사실이 아니라 깨어 있을 때 쓰는 두 능력, 곧 문장을 주면 그것을 읽고 답하는 능력과 보통 글을 예측하는 능력이다. 빼 둘 질문은 같은 사실을 다르게 묻는 것으로 바꾼다. 이것이 실험 3이다.


### 17:45 실험 3을 정했다

잠의 학습 data를 넷으로 견준다. 질문만, 질문과 읽기 예시, 질문과 읽기 예시와 보통 글, 읽기 예시와 보통 글이다. 읽기가 지켜지는지, 문장 없이 답하는 비율이 20점 이상 오르는지, 같은 사실을 다르게 묻는 빼 둔 질문이 굳었는지를 알려 주는지를 본다. 설계와 판정 기준은 `docs/exp3-sleep-with-replay.md`에 있다. 실행 전이다.
