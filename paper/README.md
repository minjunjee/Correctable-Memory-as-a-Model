# 논문 원고: A Memory Model Knows What It Was Asked (ACL 형식)

branch `minjunjee/paper-draft`, worktree `/home/minjun_dev/Introduction_LLM/cmm-paper`. 실험 코드와 결과는 실험 checkout(`/home/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model`, branch `minjunjee/wake-write-check`)에 있다. 두 곳을 따로 두는 이유: 실험 쪽 `publish_dashboard.sh`가 `git add -A`를 해서, 같은 checkout에 두면 반쯤 쓴 원고가 대시보드 커밋에 섞인다.

## 지금의 구도 (12월 3일 다시 씀)

12월 1일의 원고(Mix-Review로 고치는 비용 비교)는 버리고 git 기록(커밋 `2aa57b3`까지)에만 남겼다. 12월 3일 03:3x KST부터 네 주장으로 처음부터 다시 썼다.

1. 합치기는 바뀐 값을 넣지 못한다(MQuAKE-Remastered, MeMo식 합치기 다섯 가지 모두 바뀐 답 사례 2.4 ~ 7.3%). 실험 15 v1.1, 실험 21-나.
2. 고치지 않은 기억은 새 사실을 읽어도 옛 값을 자주 말한다(58.0% 대 학습 전 모델 93.4%, 메모를 따르라고 해도 53.1%). 실험 15 v1.3, 실험 21-가. Longpre(2021), Xie(2024)가 보인 지식 충돌의 기억 모델판이다.
3. 실제 변경(HoH-QA)에서 고친 기억이 낡은 저장소를 읽는 9B를 돕는 것은 학습 질문이 시험 속성을 겨눌 때(오라클)뿐이다(47.1 → 72.7%). 겨누지 않으면 최선 52.7%, 날짜 필터는 기억 없이 76.6%. 실험 17, 19, 22, 23.
4. 원인: 같은 학습량에서 시험 속성을 묻는 서로 다른 말바꿈 수만 바꾸면 9.0 → 78.2%(0.8B), 15.8 → 81.0%(2B), 같은 질문 6번 59.5%. 유출 대조(낱말 겹침, 의미 유사도) 뒤에도 남는다. 실험 20.

새 방법을 내세우지 않는 분석 논문이다. 원리 자체(말바꿈이 필요)는 Allen-Zhu & Li, Ovadia 등이 이미 보였고, 우리 몫은 "물을 것을 모를 때 문장의 질문 예산이 여러 사실에 나뉘어 병목이 된다"는 것을 같은 비용에서 잰 것이다.

## 파일

| 파일 | 내용 |
|---|---|
| `main.tex` | 본문. `\note{}`는 문단 앞 회색 메모(무엇을 왜 쓰는지), `\tbd{}`는 아직 나오지 않은 결과(주황). 메모를 끄려면 `\notestrue`를 `\notesfalse`로 |
| `refs.bib` | `tools/merge_bib.py`가 `litcheck/*.bib`(본문을 확인한 항목)을 합친다 |
| `litcheck/` | 선행 연구를 에이전트가 본문까지 읽고 남긴 노트와 검증된 BibTeX. A1 기억 모델, A2 지식 추출, A3 갱신과 충돌, A4 합치기와 state, A5 Mecklenburg, A6 리뷰어가 권한 넷 |
| `critique/` | 04 Gemini 비평 요청문(사용자가 붙여 넣음), 05 숫자 대조, 06 심사자 관점 리뷰, 07 편집자 문장 제안 |
| `figures/fig_targets.py` | 그림 1(실험 20 곡선). 실험 checkout의 `results/exp20_targets.json`을 읽는다. matplotlib은 `Square_Attention/.venv/bin/python`에 있다 |
| `build.sh`, `tools/clean_pages.sh` | `bash build.sh`로 `main.pdf`. `bash tools/clean_pages.sh`는 메모를 끈 판을 `/tmp/cmm_clean`에 빌드하고 Limitations가 시작하는 쪽을 알려 준다(ACL 본문 8쪽 한도: Limitations가 8쪽 안에서 시작해야 함) |
| `tools/texput.py`, `tools/tex2plain.py` | 절 뒤에 본문 넣기, 메모 없이 평문 뽑기 |

## 쓰는 과정

사용자 지시(12월 1일): abstract → 뼈대(절마다 회색 메모) → 문단(문단마다 회색 메모) 순서로, 단계마다 커밋. Gemini 비평은 사용자가 따로 돌려 채팅으로 준다(요청문은 `critique/`에). 12월 3일에는 autoresearch로 12:00 KST까지 대조, 윤문, 보강 실험을 반복했다. 커밋 메시지마다 무엇을 바꿨는지 적었다.

## 남은 것 (이 README를 쓴 때 기준)

- `\tbd{}` 자리: 실험 22(사실 단위로 다 만들기)와 23(속성 이름만 알기, 개체 사이 전이)의 결과 문장(서론, 4.3절, 5절 비용 문단, 6절).
- 표 2(MQuAKE)는 대부분 seed 하나다. 리뷰 06은 seed 3개를 권했다.
- 리뷰 06이 권했지만 하지 않은 것: MQuAKE에서 문장 하나에 사실 여럿을 담은 변형(원인 주장을 뺐으므로 필요 없어짐), 편집 방법(MEMIT 등) 기준선, 옛 문장과 새 문장을 함께 보여 주는 LLM 기반 변경 질문 생성.
