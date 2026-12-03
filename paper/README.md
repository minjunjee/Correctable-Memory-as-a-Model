# 논문 원고: A Memory Model Knows What It Was Asked (ACL 형식)

branch `minjunjee/paper-draft`, worktree `/home/minjun_dev/Introduction_LLM/cmm-paper`. 실험 코드와 결과는 실험 checkout(`/home/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model`, branch `minjunjee/wake-write-check`)에 있다. 두 곳을 따로 두는 이유: 실험 쪽 `publish_dashboard.sh`가 `git add -A`를 해서, 같은 checkout에 두면 반쯤 쓴 원고가 대시보드 커밋에 섞인다.

## 지금의 구도 (12월 3일 다시 씀)

12월 1일의 원고(Mix-Review로 고치는 비용 비교)는 버리고 git 기록(커밋 `2aa57b3`까지)에만 남겼다. 12월 3일 03:3x KST부터 네 주장으로 처음부터 다시 썼다.

1. 합치기는 바뀐 값을 넣지 못한다(MQuAKE-Remastered, MeMo식 합치기 다섯 가지 모두 바뀐 답 사례 2.4 ~ 7.3%). 실험 15 v1.1, 실험 21-나.
2. 고치지 않은 기억은 새 사실을 읽어도 옛 값을 자주 말한다(58.0% 대 학습 전 모델 93.4%, 메모를 따르라고 해도 53.1%). 실험 15 v1.3, 실험 21-가. Longpre(2021), Xie(2024)가 보인 지식 충돌의 기억 모델판이다.
3. 실제 변경(HoH-QA)에서 고친 기억이 낡은 저장소를 읽는 9B를 돕는 것은 학습 질문을 시험 정답으로 만들 때(오라클)뿐이다(47.1 → 72.7%). 그렇지 않으면 최선 52.7 ~ 57.7%(유지 0.5 ~ 2.2점 손해), 날짜 거르기는 기억 없이 76.6%. 실험 17, 19.
4. 원인: 같은 학습량에서 시험 속성을 묻는 서로 다른 말바꿈 수만 바꾸면 9.0 → 78.2%(0.8B), 15.8 → 81.0%(2B), 같은 질문 6번 59.5%. 유출 대조(낱말 겹침, 의미 유사도) 뒤에도 남는다(실험 20). 같은 문장 2,000개에서 시험 정답 없이 만들 수 있는 질문 집합(표 4): 정답 없이 6개 46.8%(Claude Haiku가 만들어도 47.4%), 12개 50.9%, 자주 묻는 속성 목록 50개 52.4%, 사실마다 말바꿈 4개 63.7%(FLOPs 2.54배), 문장마다 시험 속성 이름 67.8%, 오라클 78.2%. 문장 사이 전이 없음(8.6 대 9.0). 실험 22 ~ 25.

새 방법을 내세우지 않는 분석 논문이다. 원리 자체(말바꿈이 필요)는 Allen-Zhu & Li, Ovadia 등이 이미 보였고, 우리 몫은 "물을 것을 모를 때 문장의 질문 예산이 여러 사실에 나뉘어 병목이 된다"는 것을 같은 비용에서 잰 것이다.

## 파일

| 파일 | 내용 |
|---|---|
| `main.tex` | 본문. `\note{}`는 문단 앞 회색 메모(무엇을 왜 쓰는지), `\tbd{}`는 아직 나오지 않은 결과(주황). 메모를 끄려면 `\notestrue`를 `\notesfalse`로 |
| `refs.bib` | `tools/merge_bib.py`가 `litcheck/*.bib`(본문을 확인한 항목)을 합친다 |
| `litcheck/` | 선행 연구를 에이전트가 본문까지 읽고 남긴 노트와 검증된 BibTeX. A1 기억 모델, A2 지식 추출, A3 갱신과 충돌, A4 합치기와 state, A5 Mecklenburg, A6 리뷰어가 권한 넷 |
| `critique/` | Gemini 비평 요청문(04, 11: 최신, 사용자가 붙여 넣음), 숫자 대조(05, 08), 독립 리뷰(06, 07 편집자, 09 심사자, 10 영역 책임자) |
| `figures/fig_targets.py` | 그림 1(실험 20 곡선). 실험 checkout의 `results/exp20_targets.json`을 읽는다. matplotlib은 `Square_Attention/.venv/bin/python`에 있다 |
| `build.sh`, `tools/clean_pages.sh` | `bash build.sh`로 `main.pdf`. `bash tools/clean_pages.sh`는 메모를 끈 판을 `/tmp/cmm_clean`에 빌드하고 본문(결론 마지막 문장의 label `bodyend`)이 끝나는 쪽을 알려 준다. ACL 본문 한도는 8쪽이고 Limitations, Ethics, 참고문헌, 부록은 쪽수에 들지 않는다 |
| `tools/texput.py`, `tools/tex2plain.py`, `tools/paper2plain.py`, `tools/make_gemini_request.py` | 절 뒤에 본문 넣기, 한 절을 평문으로, 원고 전체(표 포함)를 평문으로, Gemini 요청문 만들기(`python3 tools/make_gemini_request.py 12 > critique/12_full_request.md`) |

## 쓰는 과정

사용자 지시(12월 1일): abstract → 뼈대(절마다 회색 메모) → 문단(문단마다 회색 메모) 순서로, 단계마다 커밋. Gemini 비평은 사용자가 따로 돌려 채팅으로 준다(요청문은 `critique/`에). 12월 3일에는 autoresearch로 12:00 KST까지 대조, 윤문, 보강 실험을 반복했다. 커밋 메시지마다 무엇을 바꿨는지 적었다.

## 남은 것 (12월 3일 10시대 기준)

- 본문의 `\tbd{}`는 모두 채웠다. 본문은 8쪽에서 끝난다(`bash tools/clean_pages.sh`). 메모를 끈 제출용 PDF는 `main_clean.pdf`.
- 검토 기록: 숫자 대조 세 번(critique/05, 08, 12), 독립 리뷰 세 번(06 + 07, 09, 10). Gemini 비평 요청문은 최신이 `critique/` 안의 번호가 가장 큰 `*_full_request.md`이고, 사용자가 붙여 넣어 받은 답을 주면 반영한다.
- 기억 크기: 0.8B, 2B는 그림 1의 모든 점이 두 seed다. 4B는 k = 1, 6, 반복이 두 seed이고 k = 2, 4는 seed 1이 돌고 있었다(10:55 KST쯤 끝). k = 0은 돌리지 않았다.
- 리뷰가 권했지만 하지 않은 것: HoH 전체 시스템(9B 읽기 + 근거 확인)을 속성 이름이나 속성 목록 질문으로 다시 돌리기(표 4는 기억 혼자의 통제 실험이다), 처음 기억과 업데이트 질문 종류를 엇갈린 2×2, 옛 문장과 새 문장을 함께 보여 주는 변경 질문 생성(두 판을 짝지을 수 있으면 저장소에서 옛 문장을 지울 수 있다는 논리를 토론에 적었다), 편집 방법(MEMIT 등) 기준선, MQuAKE 11.6% 예산 행과 3,000·6,334 편집 분할(부록에 없다), 표 5에 없는 HoH 변형 몇 개(critique/12의 I4).
- 표 1(MQuAKE)과 표 6은 seed 하나다.
