# 발표자료: A Memory Model Knows Only What It Was Asked

`index.html` 한 파일이 발표자료 전체다. 글꼴까지 안에 들어 있어서 인터넷 없이 브라우저로 열면 된다. `script.md`는 한국어 대본, `slides.pdf`는 슬라이드마다 마지막 화면을 담은 예비용 PDF다.

## 조작

| 키 | 동작 |
|---|---|
| 오른쪽 화살표, Space, 화면 클릭 | 다음 단계 |
| 왼쪽 화살표, 화면 왼쪽 끝 클릭 | 이전 단계 |
| 위, 아래 화살표 | 슬라이드 단위로 이동 |
| N | 대본 보기 (아래에 그 슬라이드의 대본과 예정 시각이 뜬다) |
| F | 전체 화면 |

주소 끝의 `#s13-3`은 13번 슬라이드의 3번째 단계라는 뜻이다. 그대로 열면 그 화면에서 시작한다.

## 구성

청중은 학부 2학년으로 잡았다. 본 발표 19장(대본 추정 약 21분, 청중에게 묻는 멈춤 두 번 30초와 클릭 대기 2분 30초 포함)과 질의응답용 예비 10장이다.

1. Title
2. Question 1 (지난주에 바꾼 비밀번호)
3. Looking up and memorizing (문서의 지식을 쓰는 두 방법)
4. Memory as a model (학습 질문으로 외우게 하는 방법)
5. A fact changes (발표 내내 쓰는 예시: Luka Dumančić의 소속 팀)
6. What we did (실험의 네 단계: 만들기, 바꾸기, 고치기, 시험. 시험에서 재는 두 점수가 뒤의 모든 그림의 두 축이다)
7. Two testbeds (두 실험 환경이 무엇이 다른지: 첫 번째는 사실마다 학습 질문 여섯, 두 번째는 시험에 나올 사실을 한 번 묻거나 묻지 않는다)
8. Testbed 1: one fact per sentence (두 축 그림이 처음 나온다)
9. Fix 1: merge in the changes
10. Fix 2: let it read the new fact
11. Fix 3: train again, with replay
12. Question 2 (연습 문제가 다루지 않은 내용)
13. Several facts in one sentence
14. Questions per tested fact
15. Testbed 2: a reader, a store, a memory
16. Main result
17. When to use such a memory
18. Limitations
19. Back to question 1
20. 예비: initial memory and updates (처음 만든 memory와 매달의 갱신을 엇갈린 실험)
21. 예비: combining the two answers
22. 예비: what the question generator knows
23. 예비: why merging fails
24. 예비: a standard Transformer
25. 예비: systems on HoH-QA
26. 예비: is it word overlap?
27. 예비: checks
28. 예비: how often is the tested fact asked? (시험에 나올 사실을 학습 질문이 몇 번 묻는가: 논문 부록 F)
29. References

화면을 짠 원칙은 하나다. 클릭할 때마다 그 순간 말하는 것이 본문에서 가장 크게 보인다(제목은 키우지 않는다). 크기는 뒷줄 기준으로 잡았다. 핵심 숫자는 150px에서 220px, 핵심 문장은 60px에서 146px이다. 화면을 4분의 1로 줄여서 읽히는지로 확인했다.

결과 그림은 가로가 "바뀐 것을 묻는 질문의 정답률", 세로가 "바뀌지 않은 것을 묻는 질문의 정답률"이고 오른쪽 위가 목표다. 검은 점은 고치기 전, 파란 점은 고친 뒤, 빈 파란 고리는 untargeted question으로 학습한 것, 마름모는 memory가 없거나 외운 것이 없는 기준, 회색 점은 그 밖의 방법이다. 파란 칠은 새 값에만 쓰고, 시험이 묻는 칸은 굵은 검은 테두리로 표시한다. 축 이름은 "% correct"로 쓴다("right"는 방향과 헷갈린다).

## 시간이 모자랄 때

전체는 약 21분이다(슬라이드별 시간은 `script.md`에 있다). 아래 시간은 그 추정에서 뺀 값이다.

- 약 17분: 9번(Fix 1)과 10번(Fix 2)을 건너뛰고 11번을 시작할 때 "섞는 방법과 읽히는 방법도 해 봤지만 둘 다 실패했습니다"라고 한 문장만 말한다(2분 줄어든다). 17번(When to use)과 18번(Limitations)을 건너뛴다(1분 10초). 14번의 둘째 클릭(같은 질문을 여섯 번)과 16번의 다섯째 클릭(네 가지 추가 시도)은 화면만 넘긴다(25초). 8번의 둘째 클릭(사실을 이어 묻는 시험)은 한 문장으로 줄인다.
- 약 15분 30초: 위에 더해 4번(Memory as a model)을 "큰 LLM이 문장으로 연습 문제를 만들고, 작은 모델이 그 문제와 문장을 외웁니다" 두 문장으로 줄이고(40초), 3번의 둘째와 셋째 클릭을 이어서 넘기고(20초), 12번은 손을 들게 하지 않고 묻기만 한다(15초). 15번 첫 화면의 저장소 설명을 두 문장으로 줄인다(15초).
- 이보다 짧게는 줄이지 않는 편이 낫다. 13번, 14번, 16번은 서로 기대고 있어서 하나를 빼면 결론의 이유가 사라진다.
- 시간이 남으면 20번(initial memory and updates)을 16번 뒤에 보여 준다. 예상과 반대였던 결과이고 1분 20초쯤 걸린다.
- 본 발표에서 뺀 것은 예비에 있다. merging의 다른 방법 세 가지는 23번과 27번, 아홉 배 큰 모델의 같은 곡선은 24번, 시험에 나올 사실을 학습 질문이 몇 번 묻는지는 28번이다.
- 위, 아래 화살표로 슬라이드 단위로 넘길 수 있다.

## 숫자의 출처

모든 숫자는 `../paper/main.tex`의 표와 본문에서 왔다. 본 발표 슬라이드에는 각주를 두지 않았고(뒷줄에서 읽히지 않는다), 예비 슬라이드의 각주에만 표 번호를 적었다. `check_numbers.py`가 슬라이드의 숫자 가운데 논문 원고에 글자 그대로 없는 것을 찾아 준다(반올림했거나 계산한 값은 그 파일의 `KNOWN`에 이유를 적었다). 13번 슬라이드의 질문 수와 내용(untargeted question 넷은 이름, 생년월일, 국적, 직업을 묻고, targeted question 다섯은 모두 소속 팀을 묻는다)은 실험 repo의 `runs/exp17u/qa.jsonl`, `runs/exp17/qa.jsonl`에 있는 이 문장의 실제 생성 결과다.

## 다시 만들기

```
PY=/data/minjun_dev/sites/deckenv/bin/python
$PY build.py                                   # index.html, script.md
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY check.py          # 모든 단계 렌더, 글자 겹침 검사, shots/
$PY check_margin.py                           # 어느 화면에서든 내용이 좌우 여백을 넘거나 바닥 줄에 닿지 않는지 (check.py가 만든 화면을 읽는다)
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY check_emphasis.py # 클릭마다 새로 나온 글이 본문에서 가장 큰지 (화면별로 가장 큰 글과 새로 나온 글의 크기를 적어 준다)
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY check_motion.py   # 애니메이션이 제자리에서 끝나는지
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY export_pdf.py     # slides.pdf
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY export_pdf.py --steps   # slides_steps.pdf: 클릭 화면마다 한 쪽 (HTML을 열 수 없을 때 PDF로 발표하는 용도)
$PY check_numbers.py
```

- `deck_a.py`, `deck_b.py`, `deck_c.py`: 슬라이드(각 슬라이드의 CSS가 바로 옆에 있다). `parts.py`: 공용 도형. `notes.py`: 대본.
- 발표자 이름은 `deck_a.py`의 `PRESENTER`.
- 엔진(`engine.css`, `engine.js`)은 "Do World Models Understand?" 발표자료의 것을 그대로 썼다.
