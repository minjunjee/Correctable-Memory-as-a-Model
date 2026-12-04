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

주소 끝의 `#s12-3`은 12번 슬라이드의 3번째 단계라는 뜻이다. 그대로 열면 그 화면에서 시작한다.

## 구성

본 발표 19장(대본 추정 약 16분 30초)과 질의응답용 예비 4장이다.

1. Title
2. Memory as a model
3. Question 1 (친구의 바뀐 전화번호)
4. A fact changes (발표 내내 쓰는 예시: Luka Dumančić의 소속 팀)
5. Fix 1: merge in the changes
6. Fix 2: let it read the new fact
7. Fix 3: train again, with replay
8. Question 2 (연습 문제가 다루지 않은 내용)
9. Several facts in one sentence
10. Testbed 2: a reader, a store, a memory
11. Main result
12. Combining the two answers
13. Questions per tested attribute
14. Initial memory and updates
15. Without the oracle
16. When to use such a memory
17. Limits
18. Back to question 1
19. References
20. 예비: why merging fails
21. 예비: a standard Transformer
22. 예비: systems on HoH-QA
23. 예비: checks

## 시간이 모자랄 때

- 15분: 17번(Limits)을 한 문장으로 줄이고 14번(Initial memory and updates)의 마지막 클릭 설명을 짧게 한다.
- 10분: 8번(Question 2), 14번, 17번을 건너뛰고, 5번은 첫 클릭과 두 번째 클릭만 설명한다. 위, 아래 화살표로 슬라이드 단위로 넘기면 된다.

## 숫자의 출처

모든 숫자는 `../paper/main.tex`의 표와 본문에서 왔다. 슬라이드 아래 각주에 표 번호를 적었다. `check_numbers.py`가 슬라이드의 숫자 가운데 논문 원고에 글자 그대로 없는 것을 찾아 준다(반올림했거나 계산한 값은 그 파일의 `KNOWN`에 이유를 적었다). 9번 슬라이드의 질문들은 `runs/exp17u/qa.jsonl`, `runs/exp17/qa.jsonl`에 있는 실제 생성 결과다.

## 다시 만들기

```
PY=/data/minjun_dev/sites/deckenv/bin/python
$PY build.py                                   # index.html, script.md
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY check.py          # 모든 단계 렌더, 글자 겹침 검사, shots/
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY check_motion.py   # 애니메이션이 제자리에서 끝나는지
PLAYWRIGHT_BROWSERS_PATH=/data/minjun_dev/sites/pw $PY export_pdf.py     # slides.pdf
$PY check_numbers.py
```

- `deck_a.py`, `deck_b.py`, `deck_c.py`: 슬라이드(각 슬라이드의 CSS가 바로 옆에 있다). `parts.py`: 공용 도형. `notes.py`: 대본.
- 발표자 이름은 `deck_a.py`의 `PRESENTER`.
- 엔진(`engine.css`, `engine.js`)은 "Do World Models Understand?" 발표자료의 것을 그대로 썼다.
