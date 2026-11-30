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
