# 논문 초안: Correctable Memory as a Model (ACL 형식)

branch `minjunjee/paper-draft`. 실험 checkout(`minjunjee/wake-write-check`)과 따로 둔 worktree `/home/minjun_dev/Introduction_LLM/cmm-paper`에서 쓴다. 실험 쪽 `publish_dashboard.sh`가 `git add -A`를 하므로, 같은 checkout에 두면 반쯤 쓴 논문이 대시보드 커밋에 섞인다.

## 파일

| 파일 | 내용 |
|---|---|
| `main.tex` | 본문. `\note{}`는 문단 앞의 회색 메모(무엇을 쓰려는지, 왜 이 자리인지), `\inote{}`는 문단을 끊지 않는 메모(출처 확인할 것 등), `\tbd{}`는 아직 나오지 않은 결과(주황). 메모를 모두 끄려면 `\notestrue`를 `\notesfalse`로 바꾼다 |
| `refs.bib` | 37개. 서지 확인 agent가 arXiv, ACL Anthology, PMLR, NeurIPS, ICLR 페이지에서 확인했다(12월 1일). 항목마다 출처 주석이 있다 |
| `acl.sty`, `acl_natbib.bst` | github.com/acl-org/acl-style-files 에서 가져옴 |
| `figures/make_figures.py` | 그림을 실험 결과 파일(`results/exp15_mquake.json`)에서 그린다. 이 서버에서는 `Square_Attention/.venv/bin/python`에 matplotlib가 있다 |
| `critique/` | Gemini 비평 요청문(`NN_*_request.md`)과 처리 내역(`NN_*_response.md`). 사용자가 Gemini에 넣고 답을 채팅으로 준다 |
| `tools/tex2plain.py` | 한 절을 메모 없이 평문으로 뽑는다. 비평 요청문을 만들 때 쓴다 |

## 컴파일

서버에서는 `bash paper/build.sh`로 `main.pdf`를 만든다. tectonic 0.15.0(XeTeX)과 한국어 글꼴 NotoSansKR는 사용자가 12월 1일 `/data/minjun_dev/tools`에 받아 두었다. XeTeX에서는 Times 대신 TeX Gyre Termes를 쓴다. Overleaf에 올릴 때는 pdfLaTeX로 컴파일하고, 회색 메모는 `kotex`로 찍힌다. `main.pdf`도 커밋해 두어 GitHub에서 바로 볼 수 있다.

남은 경고: tectonic이 "TeX rerun seems needed, but stopping at 6 passes"를 낸다. 풀리지 않은 참조(??)와 빠진 글자는 없다.

## 쓰는 과정 (사용자 지시, 12월 1일 21:50 KST쯤)

처음부터 쭉 쓰지 않고, 사람이 쓰는 순서를 따른다. 단계마다 커밋했다.

1. abstract만 먼저 쓴다. 논문 전체가 지킬 약속이다. (`c42a5c6`)
2. 뼈대: 절과 소절, 절마다 무엇을 왜 그 자리에 두는지 회색 메모. (`aa73d3f`)
3. 살: 문단마다 앞에 회색 메모. 1~3절(`eb99061`), 4~5절(`0c82029`), 6~8절과 부록(`41ef30f`).
4. 비평과 고쳐 쓰기: Gemini 비평 1(abstract)을 받아 고쳤다(`41ef30f`, 처리 내역 `critique/01_abstract_response.md`). 같은 지적을 Intro에도 적용(`eb5a360`). 비평 2는 Intro만 요청했는데(`critique/02_intro_request.md`) 원고 전체에 대한 답이 왔고, 처리 내역은 `critique/02_full_response.md`다. 이때 6.2를 부록 E로 옮기고 6절을 "남은 오류가 어디서 오나" 하나로 줄였다. 6절의 인상 문장을 세어 보니 원인이 달라서(묻는 모델이 반사실적 답을 의심함) 숫자로 바꿨다.

## 아직 비어 있는 것 (TBD)

실험 결과를 기다리는 것. 실험은 다른 세션이 `docs/exp15-mquake.md`의 계획대로 돌리고 있다.

| 자리 | 기다리는 결과 | 실험 쪽 이름 |
|---|---|---|
| 5.4 | 비용을 5.8~32.8%로 바꾼 곡선 | v1.5 (`ours_r1e1` 등과 짝) |
| 5.5, 표 3 | 편집 100, 3,000, 6,334개 | v1.2 |
| 5.6 | 열 번에 나눠 고치기 | v1.6 (`seq_*`) |
| 4절 | seed 1 | `ours_s1`, `samecost_s1`, `ft_s1` |

사용자가 정할 것.

- 비평 2에서 나온 실험 셋(`critique/02_full_response.md` 끝): 읽기에 "쪽지를 따르라" 지시를 넣어 다시 재기, 보간 비율 0.6~0.9와 TIES/DARE, 묻는 모델이 문서를 직접 읽는 행.
- 기준선을 더할지: ROME/MEMIT/AlphaEdit 같은 weight 편집, 묻는 큰 LLM이 문서를 직접 읽는 행, TIES/DARE 같은 다른 합치기. 셋 다 비평에서 심사자가 물을 것으로 지적됐다.
- 6.2(기억이 무엇이 바뀌었는지 스스로 아는가)를 MQuAKE에서 다시 잴지. GPU 없이는 못 하고, 한 번의 forward로 끝난다.
- 부록 D(MuSiQue에서 MeMo와 견줌)에 어느 채점(Gemini, 32B, Claude Haiku)의 숫자를 쓸지.

출처를 다시 확인할 것(본문의 `\inote`): MeMo Table 2(48.3, 42.2)와 Table 6(26.85, 15.81), MQuAKE의 MEMIT 5.4, TemporalWiki의 결론, 2026년 preprint 넷의 실험 범위, Contract Memory Compiler의 MQuAKE-MemStream이 우리 설정과 겹치는지.

## 주장이 바뀐 곳 (12월 1일 23:00 KST)

같은 FLOPs와 같은 데이터로 맞춘 이어서 학습(`samecost_mix`)이 바뀐 답 96.9%, 원래 답 97.3%였다. 바뀐 사실을 골라 복습과 함께 학습한 방법(97.4%, 97.4%)과 차이가 +0.5(95% CI [−0.5, +1.5])로 갈리지 않는다. 그래서 abstract, 1절, 5.1, 결론의 주장을 "고르기보다 바뀐 것과 안 바뀐 것을 함께 학습하는 것이 중요하다"로 바꿨다. 실험 쪽이 이 방법을 continual knowledge learning의 Mix-Review(He et al., EACL 2021)와 같다고 정리해서, 논문에서도 "(ours)"를 떼고 Mix-Review로 밝혔다. 실험 16(`docs/exp16-evolvingqa.md`, 달마다 들어오는 실제 변경)이 Mix-Review보다 나은 방법을 찾으면 논문의 중심을 그 결과로 옮길지 사용자와 정한다.
