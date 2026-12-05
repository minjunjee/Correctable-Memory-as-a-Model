# 발표자료: A Memory Model Knows Only What It Was Asked

`index.html` 한 파일이 발표자료 전체다. 글꼴까지 안에 들어 있어서 인터넷 없이 브라우저로 열면 된다. `script.md`는 한국어 대본, `slides.pdf`는 슬라이드마다 마지막 화면을 담은 예비용 PDF다.

`outline.md`는 클릭마다 화면에서 가장 크게 나오는 문구를 글자 크기와 함께 한 줄씩 적은 목록이다(`check_emphasis.py`가 만든다). 연습할 때 대본 옆에 두고 보면 된다.

발표 시간이 15분이면 `index_short.html`과 `script_short.md`를 쓴다. 같은 슬라이드로 만든 짧은 판이고 대본 추정이 약 14분 45초다. 9번(Fix 1), 10번(Fix 2), 18번(Limitations)이 마무리 슬라이드 뒤의 예비로 내려가고, 나머지 화면은 같은데 대본이 짧다.

## 조작

| 키 | 동작 |
|---|---|
| 오른쪽 화살표, Space, Enter, PageDown, 화면 클릭 | 다음 단계 |
| 왼쪽 화살표, Backspace, PageUp, 화면 왼쪽 끝 클릭 | 이전 단계 |
| 위, 아래 화살표 | 슬라이드 단위로 이동 |
| Home, End | 첫 슬라이드, 마지막 슬라이드 |
| N | 대본 보기 (아래에 그 슬라이드의 대본과 시계가 뜬다) |
| P | 발표자 보기 (슬라이드는 위에 작게, 대본은 아래에 크게. 지금 말할 문단만 진하게 보이고, 시계가 대본 위에 나온다) |
| F | 전체 화면 |

시계는 대본 위 한 줄이다. 예: `this part planned 17:48 to 18:30 · elapsed 17:50 · on time`. 앞의 두 시각은 지금 말하는 문단의 예정 시작과 끝이고(슬라이드의 예정 시간을 문단 길이로 나눈 값), `elapsed`는 지난 시간이며 1초마다 바뀐다. 지난 시간이 그 구간보다 5초 넘게 이르면 `ahead`, 늦으면 `behind`가 붙는다. 시계는 첫 클릭에서 시작하고, 그 클릭이 여는 문단의 예정 시각에 맞춰진다(제목 슬라이드에서 말한 11초가 포함된다). 연습한 뒤 시계를 되돌리려면 창을 새로 고친다.

발표자 창을 따로 쓰려면 같은 파일을 브라우저 창 두 개로 연다. 한 창은 프로젝터 화면으로 옮겨 F를 누르고, 다른 창에서는 P로 발표자 보기를 켠다. 어느 창에서 넘겨도 두 창이 같이 넘어가고, 나중에 연 창은 먼저 연 창의 위치에서 시작한다(같은 브라우저의 창끼리만 된다).

발표용 리모컨은 대개 PageDown과 PageUp을 보내므로 그대로 쓸 수 있다. 화면은 1920×1080 기준으로 그리고 창 크기에 맞춰 줄이거나 키운다. 800×600부터 2560×1440까지 열 가지 크기에서 잘리지 않는 것을 확인했다. 4:3이나 16:10 화면에서는 위아래에 회색 띠가 남는다.

주소 끝의 `#s13-3`은 13번 슬라이드의 3번째 단계라는 뜻이다. 그대로 열면 그 화면에서 시작한다.

Chrome 계열과 Firefox에서 모든 클릭 화면을 렌더해 같은 화면이 나오는 것을 확인했다. Safari는 이 서버에서 엔진을 띄울 수 없어 확인하지 못했다(쓰는 기능은 모두 표준이지만, Safari로 발표한다면 한 번 넘겨 보기를 권한다).

슬라이드의 글은 모두 영어이고 글꼴이 파일 안에 들어 있다. 대본 보기(N)의 한글은 발표하는 컴퓨터의 한글 글꼴로 나온다(macOS, Windows는 그대로 되고, 한글 글꼴이 없는 Linux에서는 대본만 빈칸으로 보인다. 그때는 `script.md`를 따로 연다).

## 구성

청중은 학부 2학년으로 잡았다. 본 발표 19장(대본 추정 약 21분, 청중에게 묻는 멈춤 두 번 30초와 클릭 50번의 대기 약 2분 포함)과 질의응답용 예비 10장이다.

1. Title
2. Question 1 (지난주에 바꾼 비밀번호)
3. Looking up and memorizing (문서의 지식을 쓰는 두 방법)
4. Memory as a model (학습 질문으로 외우게 하는 방법)
5. A fact changes (발표 내내 쓰는 예시: Luka Dumančić의 소속 팀)
6. What we did (실험의 네 단계: 만들기, 바꾸기, 고치기, 시험. 시험에서 재는 두 점수가 뒤의 모든 그림의 두 축이다)
7. Two testbeds (두 실험 환경이 무엇이 다른지: 첫 번째는 사실마다 학습 질문 여섯, 두 번째는 시험에 나올 사실을 대개 한 번 묻거나 묻지 않는다)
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

화면을 짠 원칙은 하나다. 클릭할 때마다 그 순간 말하는 것이 본문에서 가장 크게 보인다(제목은 키우지 않는다). 크기는 뒷줄 기준으로 잡았다. 핵심 숫자는 150px에서 210px, 핵심 문장은 60px에서 146px이다. 화면을 4분의 1로 줄여서 읽히는지로 확인했다.

결과 그림은 가로가 "바뀐 것을 묻는 질문의 정답률", 세로가 "바뀌지 않은 것을 묻는 질문의 정답률"이고 오른쪽 위가 목표다. 검은 점은 고치기 전, 파란 점은 고친 뒤, 빈 파란 고리는 untargeted question으로 학습한 것, 마름모는 memory가 없거나 외운 것이 없는 기준, 회색 점은 그 밖의 방법이다. 파란 칠은 새 값에만 쓰고, 시험이 묻는 칸은 굵은 검은 테두리로 표시한다. 축 이름은 "% correct"로 쓴다("right"는 방향과 헷갈린다).

## 이름 읽는 법

대본에 여러 번 나오는 고유명사다. 크로아티아어와 슬로베니아어 철자 규칙으로 읽으면 이렇다(č와 ć는 ㅊ, š는 영어의 sh).

- Luka Dumančić: 루카 두만치치
- Rudeš: 루데시
- NK Nafta Lendava: 엔케이 나프타 렌다바
- The French Lieutenant's Woman (John Fowles의 소설): 한국어판 제목은 "프랑스 중위의 여자"
- C-130J Super Hercules: 씨 백삼십 제이 (수송기)

## 시간이 모자랄 때

- 약 21분: `index.html` (슬라이드별 시간은 `script.md`에 있다).
- 약 15분: `index_short.html`과 `script_short.md`를 쓴다. merging과 읽기 두 방법은 한 문장으로 줄이고("weight를 합치면 옛 값이 남았고, 새 사실을 읽게 해도 58%에 그쳤습니다". 화면은 예비 17, 18번에 있다), 한계 슬라이드는 예비 19번으로 내렸다. 나머지 슬라이드는 화면이 같고 설명만 짧다. 청중에게 손을 들게 하는 것은 첫 질문 한 번뿐이다.
- 약 18분: 긴 판에서 9번과 10번을 건너뛰고 11번을 시작할 때 "새 사실만 외운 모델과 weight를 합치면 옛 값이 남았고, 새 사실을 읽게 해도 58%에 그쳤습니다"라고 말한다(2분). "둘 다 실패했다"고 줄이면 논문보다 센 말이 된다(읽히는 방법은 58%까지는 간다). 18번을 건너뛰고(25초), 14번의 둘째 클릭과 16번의 다섯째 클릭은 화면만 넘긴다(25초).
- 15분보다 짧게는 줄이지 않는 편이 낫다. 13번, 14번, 16번은 서로 기대고 있어서 하나를 빼면 결론의 이유가 사라진다.
- 시간이 남으면 긴 판의 20번(initial memory and updates)을 16번 뒤에 보여 준다. 예상과 반대였던 결과이고 1분 20초쯤 걸린다.
- 긴 판에서 뺀 것은 예비에 있다. merging의 다른 방법 세 가지는 23번과 27번, 아홉 배 큰 모델의 값(질문 하나 65.1%, 여섯 82.8%)은 24번의 각주, 시험에 나올 사실을 학습 질문이 몇 번 묻는지는 28번이다. (짧은 판에서도 예비 20번부터 29번은 번호가 같다. 본 발표 번호만 다르다: replay 9번, k 곡선 12번, testbed 2 13번, main result 14번, limitations 19번.)
- 위, 아래 화살표로 슬라이드 단위로 넘길 수 있다.

## 예상 질문과 답

질의응답에서 나올 만한 질문과, 그때 띄울 슬라이드다. 번호는 긴 판 기준이다. 숫자는 대부분 그 슬라이드에 있고, 없는 것은 답에 출처를 적었다.

| 질문 | 답 | 슬라이드 |
|---|---|---|
| merging을 다른 방식으로 하면 되지 않나? | 섞는 방식을 바꾼 세 가지도 바뀐 것을 묻는 질문에서 9%를 넘지 못했다. 옛 memory의 weight 변화가 두 배 커서 반반 섞으면 옛 쪽이 이기는데, 크기를 맞춰도 새 값이 들어오는 만큼 나머지를 잃었다. | 23, 27 |
| 모델 구조나 크기 때문 아닌가? | standard Transformer인 Qwen2.5-1.5B로 핵심 줄을 다시 돌려 같은 양상을 얻었다(두 testbed는 seed 하나로 돌렸다. 값은 다르다. 예를 들어 읽고도 옛 값을 내는 현상은 더 강했다). 주 실험 모델의 약 아홉 배인 7B에서는 학습 질문 수 실험만 했고, 질문 하나로 65%, 여섯으로 83%였다(오르는 폭은 절반). | 24 |
| 두 답을 합치는 규칙이 나빠서 그런 것 아닌가? | untargeted question 여섯 개로 만든 memory에서는 질문마다 맞는 쪽을 완벽하게 고른다고 해도 56.1%다(보완을 넣어도 64.3%에서 69.6%). 날짜로 거르면 76.6%다. 한계는 규칙이 아니라 memory가 아는 것이다. | 21 |
| 학습 질문을 더 잘 만들면? | memory 혼자의 정답률로 답한다(바뀌지 않는 문장 2,000개. 문장만 주면 46.8%, 시험의 답을 주면 78.2%). 다른 문장들의 시험 질문에 자주 나온 항목 50개의 목록을 주면 52.4%, 문장의 모든 사실마다 표현을 네 개씩 만들면 63.7%(질문 수 세 배), 문장마다 어떤 사실을 물을지 알려 주면 67.8%다. 마지막은 시험에 대한 정보를 준 것이다. 16번의 44.7%, 47.1%와는 재는 것이 다르다(그쪽은 reader와 합친 시스템이 바뀐 사실에 새 값을 답한 비율). | 22 |
| 시험에 나올 사실을 학습 질문이 실제로 몇 번 묻나? | untargeted question 여섯 개로는 한 번도 묻지 않은 문장이 28.7%, 한 번 물은 문장이 44.0%다. 열두 개로 늘려도 17.7%와 29.3%다. | 28 |
| 예시 문장도 7월 판에서는 팀을 묻지 않았나? | 맞다. 6월 문장에는 학습 질문 넷 가운데 팀을 묻는 것이 없고, 7월 문장에는 다섯 가운데 하나 있다(논문에는 없고 실험 repo의 `runs/exp17u/qa.jsonl`에 있다). 그래서 "없거나 하나뿐"이라고 말한다. 하나로는 44%다(14번). | 13, 14, 28 |
| 학습 질문과 시험 질문의 낱말이 겹쳐서 맞힌 것 아닌가? | 겹침이 적은 문장 434개만 남겨도 25.0%에서 54.5%로 오르고, 같은 질문을 여섯 번 되풀이한 35.7%보다 높다. | 26 |
| 처음에 잘 만든 memory라면 갱신이 빗나가도 괜찮지 않나? | 반대였다. targeted question으로 만든 memory를 untargeted question으로 갱신하면 28.7%로, reader 혼자보다 18 포인트 낮다. 옛 값을 잘 외웠는데 갱신이 그 사실을 묻지 않기 때문이다. | 20 |
| testbed 2에서는 왜 replay를 쓰지 않았나? | 잊은 것은 reader가 쪽지에서 되찾기 때문이다. 같은 계산량에서 replay 없는 갱신이 더 나았다(논문 4.1절과 부록: 개발 질문에서 새 값 81.2% 대 62.0%, 사실 4,800개로 만든 memory로 잰 값. 슬라이드에는 "no replay"라는 말만 있다). | 15 |
| 날짜로 거른 저장소에 memory를 얹으면? | targeted question으로 만든 memory를 얹으면 80.4%로 조금 오른다. 시험의 답을 모르고 만든 memory는 날짜로 거른 저장소에서는 오히려 낮췄다(논문 6절). | 25 |
| 채점은 어떻게 했나? | testbed 2에서는 답이 정답의 낱말을 모두 포함하면 맞은 것으로 쳤다. testbed 2의 답 600개를 뽑아 LLM 판정과 비교하니 96.3% 일치했다. testbed 1은 MQuAKE의 기준을 따랐다(질문의 세 가지 표현 가운데 하나라도 정답을 포함하면 맞음). | 27 |

처음 듣는 청중이 물을 만한 질문도 적어 둔다.

| 질문 | 답 | 슬라이드 |
|---|---|---|
| 그냥 찾아 읽기만 쓰면 안 되나? | 저장소가 깨끗하면 된다. 그런데 옛 문장이 남아 있고 날짜가 없는 저장소에서는 reader 혼자 바뀐 사실의 47%에만 새 값을 답하고 31%에는 옛 값을 답한다. 날짜가 있으면 찾아 읽기만으로 76.6%다. 외우는 쪽이 내세우는 장점은 답할 때 긴 문서를 읽지 않아 계산이 적게 든다는 것이다(논문: 0.8B memory에 한 번 묻는 비용은 9B reader의 2%. 속도는 재지 않았다. testbed 2의 시스템에서는 reader가 쪽지를 읽는다). | 15, 16 |
| 큰 LLM이 답을 원래 알고 있는 것 아닌가? | 쪽지 없이 물으면 reader는 바뀐 사실의 2.7%에만 새 값을 답한다(논문 표 3의 "no notes" 줄). | 없음 |
| ChatGPT 같은 큰 모델도 질문받은 것만 아나? | 실험한 것은 LLM이 만든 학습 질문으로 작은 모델을 학습시킨 memory 한 종류다(18번의 셋째 한계). 큰 모델을 처음부터 학습시키는 경우는 보지 않았다. 다만 한 가지 표현으로만 배운 사실을 다른 표현으로 물으면 잘 꺼내지 못한다는 것은 앞선 연구들도 보고했다(Allen-Zhu and Li, 2024 등). | 18, 29 |
| memory는 왜 작은 모델인가? | 답할 때 드는 계산을 줄이려는 것이다(한 번 묻는 비용이 reader의 2%). memory는 파라미터 0.8B, reader와 학습 질문을 만드는 LLM은 9B다(9B는 25번의 각주에 있다). 1.5B의 standard Transformer로는 두 testbed와 학습 질문 수 실험을, 7B로는 학습 질문 수 실험만 다시 돌렸고 방향이 같았다. | 24 |
| replay는 바뀌지 않은 사실을 전부 다시 학습시키는 것인가? | 아니다. 바뀐 사실의 질문 하나마다 바뀌지 않은 사실의 질문 하나를 섞는다. 계산량은 처음부터 다시 학습시킬 때의 28.5%다. | 11 |

## 숫자의 출처

모든 숫자는 `../paper/main.tex`의 표와 본문에서 왔다. 본 발표 슬라이드에는 각주를 두지 않았고(뒷줄에서 읽히지 않는다), 예비 슬라이드의 각주에만 표 번호를 적었다. `check_numbers.py`가 슬라이드의 숫자 가운데 논문 원고에 글자 그대로 없는 것을 찾아 준다(반올림했거나 계산한 값은 그 파일의 `KNOWN`에 이유를 적었다). 13번 슬라이드의 질문 수와 내용(untargeted question 넷은 이름, 생년월일, 국적, 직업을 묻고, targeted question 다섯은 모두 소속 팀을 묻는다)은 실험 repo의 `runs/exp17u/qa.jsonl`, `runs/exp17/qa.jsonl`에 있는 이 문장의 실제 생성 결과다.

## 다시 만들기

한 번에: `./check_all.sh` (두 판을 빌드하고 겹침, 여백, 강조, 숫자 검사를 차례로 돌린다. `--motion`을 붙이면 클릭을 실제 속도로 재생해 보는 검사까지 한다). 하나씩 돌리려면 아래 명령을 쓴다.

```
PY=/data/minjun_dev/sites/deckenv/bin/python
$PY build.py                                   # index.html, script.md
DECK_VARIANT=short $PY build.py                # index_short.html, script_short.md (약 15분 판, 대본은 notes.py의 NOTES_SHORT)
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY check.py          # 모든 단계 렌더, 글자 겹침 검사, shots/
DECK_BROWSER=firefox DECK_SHOTS=/tmp/shots_ff PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY check.py   # 같은 검사를 Firefox 엔진으로
$PY check_margin.py                           # 어느 화면에서든 내용이 좌우 여백을 넘거나 바닥 줄에 닿지 않는지 (check.py가 만든 화면을 읽는다)
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY check_emphasis.py # 클릭마다 새로 나온 글이 본문에서 가장 큰지 (화면별로 가장 큰 글과 새로 나온 글의 크기를 적어 준다)
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY check_motion.py   # 애니메이션이 제자리에서 끝나는지 (check.py가 방금 만든 화면과 비교하므로 반드시 check.py 다음에 돌린다)
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY export_pdf.py     # slides.pdf
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY export_pdf.py --steps   # slides_steps.pdf: 클릭 화면마다 한 쪽 (HTML을 열 수 없을 때 PDF로 발표하는 용도)
$PY check_numbers.py
```

- `deck_a.py`, `deck_b.py`, `deck_c.py`: 슬라이드(각 슬라이드의 CSS가 바로 옆에 있다). `parts.py`: 공용 도형. `notes.py`: 대본.
- 발표자 이름은 `deck_a.py`의 `PRESENTER`.
- 엔진(`engine.css`, `engine.js`)은 "Do World Models Understand?" 발표자료의 것에서 출발했고, 발표자 보기(P), 두 창 동기화, 대본에서 지금 말할 문단을 표시하고 따라가는 기능을 더했다.
