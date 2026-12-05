# 05. main.tex 숫자와 사실 확인

2026-12-02 KST에 확인했다. 대상은 `paper/main.tex`의 영어 본문, 표, 캡션, 그림(`figures/fig_targets.py`)이다. 회색 `\note`는 보지 않았다. `\tbd`와 `\tbdc` 자리는 아직 숫자가 없으므로 확인하지 않았다.

근거는 실험 repo(`/home/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model`)의 문서, 결과 파일, 코드다. 두 가지는 직접 다시 계산했다.

- MQuAKE 바뀐 단계의 새 값·옛 값 비율. `runs/exp15/hops_*.jsonl`에서 edited 사례의 단계 가운데 cloze가 `runs/exp15/edits.jsonl`에 있는 것 1,986개를 골라, 예측이 새 정답(`gold`)과 맞는지, 옛 값(`old`)과 맞는지를 `exp15_mquake.hit`로 셌다. 논문의 숫자(99.4, 87.4, 9.0, 96.1, 72.4, 19.8)가 모두 그대로 나왔다.
- 문장당 서로 다른 답의 수. `runs/exp17u12/qa.jsonl`과 `runs/exp17u/qa.jsonl`의 `amap` 답을 소문자 낱말 집합(관사 제외)으로 세었다. 이 값은 논문과 다르게 나왔다(아래 1번).

심각도는 셋으로 나눈다. **틀림**은 출처와 숫자나 정의가 다른 것이다. **부정확**은 숫자는 맞지만 범위, 조건, 이름이 어긋나 독자가 잘못 읽을 수 있는 것이다. **확인 불가**는 출처에서 근거를 찾지 못한 것이다. 증거보다 강하게 쓴 문장은 따로 **과장**으로 묶었다. 줄 번호는 지금의 main.tex 기준이다.

---

## 1. 틀림

**1. "5.3 distinct answers" (Table 1 135행과 캡션 140행, 5절 398행, 초록 54행 "about five", 서론 87행 "about five facts").** 논문은 9B에게 문장마다 질문 12개를 요청했을 때 서로 다른 답이 평균 5.3개, 중앙값 5개, 81%의 문장에서 4개 이상이었다고 쓴다. `runs/exp17u12/qa.jsonl`(12개 요청, 13,547문장)을 직접 세면 평균 6.5개, 중앙값 7개, 4개 이상인 문장 88.7%다. 대소문자만 무시한 문자열로 세어도 6.56개다. 반면 질문 6개를 요청한 `runs/exp17u/qa.jsonl`에서는 서로 다른 답이 평균 4.57개, 중앙값 5개, 4개 이상 80.6%이고, 문장당 질문 수가 평균 5.30개다(`results/exp19_workload.json`의 `unaware6.q_per_sentence`도 5.3). 그러니 논문의 세 숫자는 6개 요청 파일의 "질문 수 평균"과 "서로 다른 답의 중앙값과 비율"이 섞인 것으로 보인다. 이것은 내 추측이고, 5.3을 어떻게 셌는지 적은 기록은 docs 어디에도 없다. 이 숫자에 기대는 5절 399행의 계산도 바뀐다. 12개 요청 기준(6.5개)이면 문장당 26 ~ 39개, 아는 경우의 4.3 ~ 6.5배다. 6개 요청 기준(4.6개)이면 18 ~ 27개, 3.0 ~ 4.6배다.

**2. retention의 정의 (2.2절 162행 "accuracy on 1,000 unchanged facts (retention)", Table 3 캡션 311행 "Retention: 1,000 unchanged facts").** HoH-QA의 모든 유지 숫자는 바뀌지 않는 사실 1,000개만의 정답률이 아니다. `exp17_v35.py`의 `summ()`은 유지를 두 값의 평균으로 낸다. 하나는 아직 바뀌지 않은 시험용 바뀔 사실에서 옛 값을 맞힌 비율(바뀌기 전 달들의 평균)이고, 다른 하나는 바뀌지 않는 사실 1,000개의 정답률(모든 달의 평균)이다. 같은 정의가 `exp17_pair.py` 11 ~ 12행 docstring과 `docs/exp17-hoh.md` 261행에 있다. Table 3, Table 4, 4절 본문의 유지 숫자가 모두 이 정의다.

**3. "what matters is that changed and unchanged facts are trained together, not that the changes are singled out" (3.3절 251행).** 이 결론은 FLOPs 28.5%로 한 번에 고칠 때만 맞다. `docs/exp15-mquake.md` 311 ~ 318행(v1.5)에서 FLOPs 5.8%로 줄이면, 바뀐 사실에 복습을 섞은 학습이 바뀐 답 사례 93.2%, 전체에서 고르게 뽑은 같은 FLOPs·같은 데이터의 학습이 65.9%다(차이 +27.3, 구간 +24.4 ~ +30.3). 322 ~ 335행(v1.6)에서 변경을 10번에 나눠 넣으면 93.4% 대 86.2%다(+7.2, 구간 +4.8 ~ +9.6). 두 결과 모두 논문에 없다. 바뀐 사실을 따로 챙기는 것이 중요하지 않다는 일반 결론은 출처와 반대다.

**4. "whose answers share no word with the tested answer" (5절 371행).** `exp20_targets.py`의 `untargeted()`는 낱말이 겹치지 않을 것을 요구하지 않는다. 두 답 가운데 어느 쪽의 낱말 집합도 다른 쪽에 다 들어 있지 않으면 통과시킨다. 낱말이 일부 겹치는 답도 "다른 속성의 질문"으로 들어간다.

**5. "Running the same system on this filtered store reaches 80.7%" (4.2절 318행).** 80.7%는 Table 3의 체계(근거 확인 + 날짜 없는 9B 읽기)가 아니다. 기억의 답이 쪽지에 없을 때 9B가 날짜 붙은 쪽지를 읽는 변형(문서의 후보 J)을 거른 저장소에 쓴 값이다. Table 3과 같은 체계를 거른 저장소에 쓰면 80.4%다(`docs/exp17-hoh.md` 627 ~ 628행). 함께 적은 "+2.8, 95% CI [+1.3, +4.4]"도 후보 J와 날짜 붙은 거른 저장소의 차이다(631행). 재현 표본의 82.6%도 후보 J의 값이다(656행).

**6. "2,000 resamples" (2.3절 170행).** MQuAKE의 구간은 2,000번 다시 뽑았다(`docs/exp15-mquake.md` 146행). HoH-QA의 구간은 10,000번이다(`exp17_v35.py`의 `boot(n=10000)`, `exp17_pair.py`의 `--n` 기본값 10000). 4절의 모든 구간이 여기에 해당한다. 심각도는 부정확에 가깝지만 방법 서술이 틀렸으므로 여기 둔다.

## 2. 과장 (증거보다 강한 문장)

**7. 기여 목록 마지막 항목 (96행) "All comparisons match training FLOPs and data; we wrote every success criterion before seeing test results and report every configuration we tried".** 세 부분 모두 출처와 맞지 않는다.

FLOPs와 데이터를 맞추지 않은 비교가 있다. Table 4의 정답 없는 질문 12개 행은 처음 기억 학습에 6.12×10^17 FLOPs를 썼고, 정답을 보여 준 6개 행은 3.69×10^17이다(`docs/exp17-hoh.md` 770행, 363행). "twice the update budget" 행은 고치는 FLOPs가 두 배다. 5절의 k = 6은 k = 0보다 FLOPs가 13% 많다(논문도 387행에 적음).

판정 기준을 시험 결과 전에 다 적은 것도 아니다. Table 3의 중심 결과(v3.7)의 기준은 9B + 읽기의 시험용 값(새 답 46 ~ 47%, 옛 답 35 ~ 36%)을 본 뒤에 적었다고 `docs/exp17-hoh.md` 400행이 밝힌다. Table 2의 "Merging with fine-tuned copy" 두 행은 결과를 본 뒤 더했고 판정하지 않는다고 적혀 있다(`docs/exp15-mquake.md` 133 ~ 142행). 후보 L은 시험용 오류 분석을 보고 만들었다(Table 5에는 적혀 있음).

시도한 구성을 다 보고하지도 않는다. 논문에 없는 결과: MQuAKE v1.5(비용 수준별), v1.6(나눠 고치기), 예시 수만 맞춘 행(96.4%)과 FLOPs만 맞춘 행(96.9%), 고친 기억이 읽는 행(97.6%, 97.8%), seed 1 반복(`results/exp15_mquake.json`의 `ours_s1` 96.8 / 97.6, `ft_s1` 78.8 / 40.0). HoH의 읽는 모델 크기(2B, 4B)와 예산 곡선(v3.11, `docs/exp17-hoh.md` 583 ~ 593, 664 ~ 676행), 문턱 없이 차이 구간만 쓴 구성(v3.19, 55.4 / 67.5, 701 ~ 714행), 실험 19의 과거 질문을 보고 12개(72.4%, 아래 20번). Table 5 캡션 537행의 "Every other configuration evaluated on HoH-QA"도 같은 이유로 맞지 않는다.

**8. "An Outdated Memory Overrides What It Reads" (3.2절 제목 231행), "an outdated memory overrides retrieved new facts" (기여 목록 93행).** 직접 다시 센 값으로, 고치지 않은 기억이 새 사실을 읽으면 바뀐 단계 1,986개 가운데 72.4%에서 새 값, 19.8%에서 옛 값을 말한다. 다섯 번에 한 번꼴로 옛 값이 이기는 것이지 늘 이기는 것은 아니다. 같은 현상은 Longpre et al.(2021)이 fine-tuning한 reader에서 이미 보였다(`litcheck/A3_updates_conflicts.md` 283행).

**9. "weight merging does not insert changed values" (93행), "in this setting, merging is not a way to change memorized values" (229행), 결론 469행 "Merging and reading cannot update a memory".** 지금 잰 것은 선형 보간 α = 0.25, 0.5뿐이다. task arithmetic, TIES, DARE, α = 0.6 ~ 0.9는 아직 TBD다. MeMo 자신의 실험에서 가장 나은 합치기는 TIES였다(`litcheck/A1_memory_models.md` 97 ~ 99행). "reading cannot update"는 학습 전 모델이 읽으면 93.4%라는 Table 2와 어긋난다. 읽기가 실패하는 것은 옛 값을 외운 기억이 읽을 때다.

**10. "more questions, a larger memory or past questions do not close the gap" (기여 목록 94행).** 큰 기억은 탐색 한 번이다. 사실 4,800개의 작은 처음 기억을 2B로 외워 개발용 질문에 답하는 비율만 쟀고, 고치기와 판정은 하지 않았다(`docs/exp17-hoh.md` 752 ~ 766행). 353행도 이 조건을 적지 않는다. 과거 질문은 학습 전에 덮는 비율만 쟀고 기억을 학습하지 않았다(`docs/exp19-workload-questions.md`). 질문을 12개로 늘리면 처음 기억이 아는 비율이 33 ~ 36%에서 41 ~ 47%로 올라 차이가 일부 줄었다.

**11. "Without Them, the Gain Disappears" (4.3절 제목 321행), "the memory stops helping" (323행), 초록 52행 "at most 52.7% without harming other facts".** 가장 나은 정답 없는 구성(v3.21)은 9B + 읽기보다 새 답 +5.6(구간 +3.6 ~ +7.6)이다(`docs/exp17-hoh.md` 784행). 이득이 +25.6에서 +5.6으로 줄었지, 없어지지 않았다. 같은 구성의 유지는 −0.5(구간 −0.9 ~ −0.1)로, 작지만 구간이 0 아래다. "without harming"보다 "losing less than one point"가 출처에 맞다. 서론 84행의 "the best memory that does not hurt other facts"도 같다.

**12. "Retraining works there because every MQuAKE sentence states a single fact" (서론 81행), 초록 51행 "when, as there, each sentence states one fact", 3.3절 255 ~ 257행.** MQuAKE 안에서 이 원인을 시험한 실험은 없다. 문장 하나에 사실이 여럿인 MQuAKE 변형을 만들어 본 적이 없으므로 해석으로 써야 한다.

**13. "as known continual-learning recipes predict" (서론 78행).** CKL에서는 Mix-Review가 바뀐 지식을 가장 적게 배웠다(UpdatedLAMA 6.49, 그냥 이어서 학습 10.17). He et al.은 대화 모델의 생성 능력 망각을 다뤘다(`litcheck/A3_updates_conflicts.md` 283행 표의 78행 항목). 선행 결과는 엇갈린다.

**14. "replay suffices when the training questions cover the asked facts" (관련 연구 446행).** HoH-QA는 정답을 보여 준 질문, 곧 시험 속성을 덮는 질문을 썼는데도 Mix-Review 기억 혼자 새 답 45.8%, 유지 67.0%였다(`docs/exp17-hoh.md` 416행). 근거 확인을 붙여도 52.6%였다(426행). 같은 예산에서는 복습 없이 고친 기억이 더 나았다(65.8%, 70.9%). 복습이 충분했던 곳은 MQuAKE에서 FLOPs 28.5%를 쓸 때다.

**15. "the trained questions themselves are always answered" (서론 86행).** 학습한 질문 정답률은 95.7 ~ 99.7%다(`results/exp20_targets.json`, k0의 `trained_untargeted_acc` 95.72). 그림 캡션 379행과 386행의 "96–100%"도 반올림으로 96이 된 값이라 95.7을 포함한다고 적는 편이 정확하다.

**16. "A controlled experiment explains why" (초록 53행), "This curve accounts for §4" (391행).** 5절 394행이 스스로 적듯 4절의 기억은 곡선보다 덜 알고, 그 차이의 원인은 시험하지 않았다. 통제 실험은 읽기 예시 없이 바뀌지 않는 문장 2,000개로 했다. 세 점의 순서가 같다는 것까지가 증거다. "is consistent with"가 맞다.

**17. "This is close to the 75.3% the reader reaches on a clean store" (4.2절 287행).** 72.7%와 깨끗한 저장소 75.3%의 차이는 −2.7(구간 −5.1 ~ −0.3)로 구간이 0 아래다(`docs/exp17-hoh.md` 502행). 두 번째 독립 검토가 "깨끗한 저장소 수준"이라는 표현을 넘친다고 짚은 곳이다(601행). 차이와 구간을 함께 적어야 한다.

**18. "A training-free memory does not escape the problem" (6절 425행).** 부록 D의 RWKV 실험은 질문을 겨누는 문제를 재지 않는다. state는 글을 읽어 쓰므로 학습 질문이 없다. 실패한 것은 앞 메모를 잊는 것과 따로 읽은 전이를 합성하는 것이다. 제목이 앞 절의 문제와 같은 문제를 가리키는 것처럼 읽힌다.

**19. "pre-registered criterion" (4.3절 326행).** 기준은 결과 전에 내부 기록(`docs/exp17-hoh.md`)에 적었지만 외부에 등록하지 않았다. "a criterion we wrote before seeing the result"가 정확하다.

## 3. 부정확

**20. 4.4절 361행에 과거 질문을 보고 만든 12개가 빠졌다.** `results/exp19_workload.json`의 `wa12_v2.cover`는 72.4%로, 정답 없이 12개(67.4%)보다 5점 높다. 무작위 과거 질문 12개 대조는 없고 짧은 답 지시도 함께 바뀌어 원인은 가를 수 없지만, 6개의 결과만 보고하면 선택해서 보고한 것으로 읽힌다.

**21. 67.0%와 67.4% (353 ~ 354행과 361행).** 같은 양, 곧 정답 없이 12개를 만들었을 때 시험 속성을 학습 답으로 담은 문장의 비율이 두 절에서 다르게 나온다. 67.4%는 실험 19의 관문 문장 1,000개 값이고, 67.0%는 실험 19 문서 41행이 실험 17 전체 문장에서 다시 센 값이다. 실험 17 문서 740행에는 67.2%(11,755개 가운데 7,896개)로 적혀 있다. 하나로 맞추고 분모를 적어야 한다.

**22. Table 4의 "Known" 열과 캡션 (346행).** 캡션은 "share of test questions about not-yet-changed facts ... (development questions)"라고 쓴다. 33 ~ 36과 41 ~ 47은 개발용에서 잰 두 값, 곧 아직 안 바뀐 사실의 옛 값(36.3, 47.4)과 바뀌지 않은 사실(33.3, 41.1)을 범위로 적은 것이다(`docs/exp17-hoh.md` 686행, 770행). "test questions"와 "development questions"가 한 문장에 함께 있어 헷갈린다.

**23. 3.2절 238행 "a 19.8% error on the changed hops costs 35 points".** 19.8%는 옛 값을 말한 비율이다. 새 값을 말하지 못한 비율은 27.6%(100 − 72.4)다. 35점은 학습 전 모델이 읽을 때와의 차이(−35.4)다.

**24. 4.1절 275행과 부록 C 517행의 근거가 서로 다르다.** 본문은 복습 없는 고치기가 Mix-Review보다 낫다는 근거를 "development questions"라고 쓰고, 부록은 시험용 질문에서 0.8B가 읽을 때의 70.9% 대 52.6%를 든다(`docs/exp17-hoh.md` 425 ~ 426행). 9B가 읽는 체계의 값은 개발용 81.2% 대 62.0%다(461 ~ 464행). 어느 쪽을 근거로 쓰는지, 읽는 모델이 무엇인지를 맞춰야 한다.

**25. 5절 372행 "for six epochs, as in §2".** 통제 실험은 2절의 학습에서 읽기 예시를 뺐다(`docs/exp20-targeted-questions.md` 17행, `exp20_targets.py`의 학습 자료 주석). 질문 6개와 문장 글만 학습한다는 점을 적어야 한다.

**26. 5절 399행 "four to five times the six".** 21 ÷ 6 = 3.5, 32 ÷ 6 = 5.3이므로 3.5 ~ 5.3배다. 1번 문제를 고치면 범위가 다시 바뀐다. 이 비용은 계산으로 낸 추정이고, 사실마다 질문을 다 만들어 재는 실험 22는 아직 결과가 없다(`docs/exp22-exhaustive.md`).

**27. Allen-Zhu & Li 인용 (403행) "facts become extractable by questions only when their biographies are rewritten in varied forms".** 이 결론은 전기로 사전학습한 뒤 QA로 fine-tuning할 때의 것이다. QA와 전기를 함께 학습하는 mixed training에서는 증강 없이도 86.6%였다. 증강에는 다시 쓰기뿐 아니라 문장 순서 섞기와 전체 이름 넣기도 들어간다(`litcheck/A2_extraction.md` 44 ~ 56행). 우리 학습은 QA와 문장 글을 함께 학습하므로 mixed training에 가깝다(같은 파일 63행).

**28. 부록 D 551행과 6절 428행 "gives the new value as often as Qwen3.5-4B".** 메모 5, 10, 20개에서만 맞다(−2.0, +5.0, +4.5). 메모 2개에서는 RWKV 46.0% 대 Qwen 80.0%이고 옛 값만 말한 비율이 31.0% 대 7.5%로 반대다. 메모 1개에서도 75.5% 대 86.5%다(`results/exp18_state.json`의 `rwkv/hoh/M1`, `M2`, `text/hoh/M1`, `M2`). "for 5 to 20 notes"를 붙여야 한다.

**29. 부록 D 553행 "re-reading the two notes after a deletion raises agreement to 82% at 13% of the cost".** 이 값은 따로 읽은 전이가 아니라 앞 메모까지 읽은 문맥에서 잡은 전이를 쓰는 방법이고, 연쇄 과제 메모 10개에서 잰 것이다. 그 방법은 다시 읽지 않아도(w = 0) 이미 일치율 67%(상자 82, 인수 52)였다(`docs/exp18-delta-state.md` 128행, 153 ~ 164행). 문장이 따로 읽은 전이의 합성 바로 뒤에 와서, 29%에서 82%로 고친 것처럼 읽힌다.

**30. Table 5의 H, I 행 (530행).** H의 설명 "Replay only last month's changes"는 출처와 다르다. H는 지난 모든 달에 바뀐 사실을 복습했다(`docs/exp17-hoh.md` 404행). 결과 "No gain over the main system"도 정확하지 않다. ρ = 0.5에서 여섯 달 뒤 바뀐 사실 전체의 새 답은 +4.1(구간 +1.4 ~ +6.8)로 올랐고, 들어온 달의 새 답이 −10.4로 떨어져 탈락했다(448행). 맞바꿈이 있었다고 써야 한다. I의 "train only on changed facts"는 본 체계도 바뀐 사실만 학습하므로 차이가 드러나지 않는다. I는 읽기 예시와 문장 예시를 모두 질문·답 예시로 바꾼 것이다(452행).

**31. Table 5의 F, G 행 (529행).** "New 87.3%, retention −4"는 F의 값이다. G는 86.0%, 유지 −5.8(구간 −7.4 ~ −4.2)이다(`docs/exp17-hoh.md` 276행). G는 지름길을 막는 장치가 아니라, 학습 쪽지에 다른 사실의 더 새 날짜 문장을 섞은 것이다(227행).

**32. 4.3절 328행 "(68.3% against 76.6% without memory)".** 68.3%는 후보 J를 거른 저장소에 쓴 값이고, 기억이 답하지 못하면 9B가 날짜 붙은 쪽지를 읽는다(`docs/exp17-hoh.md` 691행). 같은 정보를 쓰는 기억 없는 기준선은 날짜 붙은 거른 저장소 77.9%다(625행). 결론(나빠진다)은 어느 쪽과 견줘도 같다.

**33. 6절 420행 "close to the targeted one".** 날짜 없는 저장소에서 정답을 보여 준 기억 체계는 72.7%로, 거른 저장소(76.6 ~ 77.9%)보다 낮다. 거른 저장소 위의 정답을 보여 준 기억은 80.7%다. 어느 값과 가깝다는 것인지 알 수 없다.

**34. 4.3절 327행 "indistinguishable from ClashEval's rule".** 새 답에서만 그렇다. 유지는 ClashEval보다 +11.2(구간 +9.9 ~ +12.5) 높다(`docs/exp17-hoh.md` 784행). 지금 문장은 우리 체계를 오히려 낮게 보이게 한다.

**35. 4.1절 270행 ClashEval "chooses between the same two answers".** ClashEval의 원래 규칙은 한 모델이 문서 없이 낸 답과 같은 모델이 문서를 보고 낸 답을 견준다. 여기서는 0.8B 기억과 9B reader라는 두 모델의 답에 백분위 보정을 썼다(`litcheck/A3_updates_conflicts.md` 293행). "adapted from"이 맞다.

**36. HoH 예의 날짜와 HoH 설명 (서론 70행 "In July 2024", 158행, 156행 "Wikipedia revisions", 157행 "July–December 2024 changes").** 공개 HoH 데이터에서 Luka Dumančić의 옛 문장은 2024-06-01 snapshot, 새 문장은 2024-07-01 snapshot에 있다. 편집은 그 사이에 일어났다. HoH는 개별 revision이 아니라 한 달 간격 snapshot을 비교한다. 12월 snapshot은 논문 본문이 아니라 공개 데이터에만 있다(`litcheck/A3_updates_conflicts.md` 41 ~ 42행, 281 ~ 287행).

**37. 3.2절 243행 "notes that contain both the old and the new sentence".** 쪽지는 옛 문장과 새 문장이 함께 든 저장소에서 찾은 다섯 문장이고, 모든 쪽지에 둘이 다 들어 있지는 않다. 이 55%, 45%, 37%는 작은 처음 기억(사실 4,800개), 두 달, seed 하나의 값이다(`docs/exp17-hoh.md` 178행). 조건을 적어야 한다.

**38. 2.1절 117행 "MeMo trains a 1.5B–14B memory".** MeMo는 Gemma3-1B와 LFM2.5-1.2B 기억도 보고한다(`docs/prior-numbers.md` 162행, `litcheck/A1_memory_models.md` 91행).

**39. 2.2절 151행 "contains the gold answer or an alias \citep{mquake}".** MQuAKE가 정한 것은 질문 셋 가운데 하나라도 맞으면 맞힌 것으로 센다는 것뿐이다. 포함 판정과 별칭 규칙은 우리 채점이다(`litcheck/A3_updates_conflicts.md` 표의 151행 항목).

**40. Table 1 137행 "Reader: Claude Haiku 5.5".** MQuAKE에서 Claude Haiku 5.5는 기억에 묻는 questioner이고, 본문도 그렇게 부른다. 읽는 일은 기억이 한다. HoH의 9B와 같은 이름으로 묶으면 역할이 같은 것처럼 읽힌다.

**41. 부록 A 494 ~ 495행.** "at most 6,144 padded tokens per batch"는 HoH와 통제 실험(`exp17_hoh.py` 371행, 813행)에만 있다. MQuAKE 학습(`exp15_mquake.py`)은 길이가 비슷한 예시를 16개씩 묶을 뿐 토큰 상한이 없다. "MQuAKE updates take four [epochs]"에서 합치기에 쓴 모델(바뀐 사실만 외운 모델)은 외우기와 같은 6 epoch이다(`results/exp15_mquake.json`의 `_train.editonly.epochs`).

**42. 부록 C 514행 철자 변경 필터.** 출처의 규칙은 "숫자가 없고 글자 유사도 0.75 이상"이다(`docs/exp17-hoh.md` 23행). 논문은 숫자 조건을 뺐다. 같은 질문의 반복과 되돌린 변경(A에서 B로 갔다 A로)을 뺀 것도 부록에는 없다.

**43. 부록 E 558행 FactConsolidation "the gold answers of the rest follow old values".** 닿지 않는 37문항 가운데 옛 값을 섞어야 닿는 것이 28개이고, 9개는 어느 쪽으로도 닿지 않는다(`docs/exp13-factconsolidation.md` 191행).

**44. 부록 E 560행 WikiBigEdit "only 71 of 27,000 facts change again in a later time step".** 출처는 첫 시점의 (주어, 관계) 26,861개 가운데 71개가 둘째 시점에 다시 나온다는 것이다(`docs/exp15-mquake.md` 213행). 다시 나온 것이 값이 바뀐 것인지는 세지 않았고, 다음 시점 하나만 봤다.

**45. 5절 406행 "the asked one receives one or two".** 평균으로는 1.1개(6개)와 2.05개(12개)이지만, 6개일 때 49%의 문장은 시험 속성을 묻는 질문이 하나도 없다(`results/exp19_workload.json`의 `unaware6.cover` 51.0).

**46. 6절 413행과 4.2절 291행의 비용.** "cheap"과 "2% of the reader's cost"는 질문 하나의 추론 비용만 센 것이다. 처음 기억을 외우는 데 3.7×10^17 FLOPs, 여섯 달 고치기에 5.9×10^15 FLOPs가 들고, 9B 쪽은 학습이 없다. 한 구절로 밝혀 두는 편이 낫다.

**47. 그림 스크립트의 위험.** `fig_targets.py`는 결과 파일에 `m2b_` 키가 생기면 2B 곡선을 자동으로 그린다. 2B 실험(v5.2)은 seed 0 하나이므로(`docs/exp20-targeted-questions.md` 53행), 그 결과가 들어오면 캡션의 "mean of two seeds"가 2B 곡선에는 맞지 않게 된다. 지금 결과 파일에는 2B 키가 없어 그림은 캡션과 맞다.

## 4. 확인 불가

**48. 5.3이라는 값의 출처.** 1번에서 적었듯 어떻게 셌는지 남긴 코드나 기록을 찾지 못했다.

**49. 부록 E 558행 "a rule without any model answers 87–97% of the single-hop questions".** 우리가 잰 값이 아니라 다른 사람들의 규칙 결과다. `docs/prior-numbers.md`의 값은 keparlak 규칙 85 ~ 94, arXiv 2610.09193 규칙 88 ~ 100, hanzo.ai 97 ~ 100이고, 87 ~ 97에 딱 맞는 한 행은 없다. `docs/exp15-mquake.md` 10행이 같은 범위를 출처 없이 적는다. 어느 규칙의 어느 길이인지 밝혀야 한다.

**50. 부록 B 505행 "(MQuAKE facts use an equivalent prompt that asks for the value of the single fact.)".** MQuAKE 질문 생성 지시문은 확인하지 않았다.

---

## 확인해서 맞은 것

다음은 출처와 일치했다. 위에서 따로 적은 범위 문제는 빼고 숫자만 본 것이다.

- MQuAKE 데이터: 사실 5,186개, 바뀐 사실 1,358개, edited 1,000개, unedited 2,010개, 단계 수 2,464 / 415 / 131, CF-6334, 1,000-edit split.
- Table 2의 모든 숫자 칸(17행 가운데 TBD가 아닌 12행)과 FLOPs·예시 수(26.3%·98,376, 17.5%·65,584, 28.5%·131,168, 100%·374,922). `results/exp15_mquake.json`과 `docs/exp15-mquake.md`의 표와 같다.
- 바뀐 단계 비율 99.4(옛 값, 고치지 않은 기억), 87.4와 9.0(α = 0.5 합치기), 96.1(학습 전 + 읽기), 72.4와 19.8(고치지 않은 기억 + 읽기). 직접 다시 계산했다.
- 구간: −35.4 [−38.8, −32.2], +0.5 [−0.5, +1.5]. C-130J 예(정답 Rolls-Royce, 예측 Lockheed Martin)는 `runs/exp15/hops_world-read.jsonl`에 있다.
- 질문하는 모델 지시문(부록 B), 묻는 횟수 최대 6, BM25 5개, AdamW·학습률 2×10^-5·batch 16·6 epoch·cosine·30 warm-up·bf16 autocast·fp32 weight, FLOPs 식과 2 ~ 3%, 정답을 보여 준 질문과 정답 없는 질문의 지시문.
- HoH 데이터: 달마다 300개(150 / 150), 바뀌지 않는 사실 10,000개(유지 시험 1,000개), 처음 기억 11,800문장, 3.7×10^17 FLOPs, 고치기 5.9×10^15 FLOPs와 16,650개(`docs/exp17-hoh.md` 673행의 16,652), 1.6%, 추론 비용 2%.
- Table 3의 모든 칸, 72.7 대 ClashEval +2.3 [+1.0, +3.6], 9B 자신의 답에 쓴 규칙 43.6, 재현 표본 75.8 대 49.3, 처음 기억 seed 1의 73.4, 거른 저장소 76.6과 77.9.
- Table 4의 새 답과 유지 칸(72.7 / 79.1, 44.7 / 69.2, 55.0 / 76.1, 57.7 / 75.2, 52.7 / 76.9), +5.6, ClashEval 대비 +2.3 [0.0, +4.7], 차이 구간 72.3%, 2B의 +3.4 / +8.8.
- 실험 19: 과거 질문 4,500개, 8개, 관문 문장 1,000개, 59.6 / 59.8 / 51.0 / 67.4, 겨눈 질문 수 5.5 / 1.1 / 2.05.
- 실험 20: 2,000문장, k별 9.0 / 44.3 / 63.3 / 74.6 / 78.2, 되풀이 59.5, 차이 18.8과 34, seed 차이 1.4 이하, FLOPs 13%, 예시 수 동일(84,000개). 그림의 점과 라벨은 `results/exp20_targets.json`을 그대로 그린다.
- 부록 D: 메모 20개 가운데 사실 66.0 대 84.5, 따로 읽은 합성 44.5 / 37.0 / 8.5, 순서대로 66 ~ 71, 삭제 일치율 29%, 빈 메모 19.0%, 차이 −14.5 ~ −24.0.
- 선행 연구: MeMo 48.30 대 HippoRAG2 42.17, 664,762쌍, 42.90에서 24.17(1.5B, 데이터 0.195배), WikiBigEdit 49.90에서 67.36(Llama-2-7b, 가중치 0.25, 합친 weight에서 다음 학습), Mecklenburg 약 20%, Chang의 중복 대 말바꿈 방향, Ovadia의 말바꿈 결과.
- 부록 E: EvolvingQA 59.7%, 88 ~ 90% 대 91%, FactConsolidation 63/100. 부록 E 561행의 68%에서 17 ~ 37%, 59 ~ 66%(`docs/exp2-first-sleep.md` 101행, `docs/exp3-sleep-with-replay.md` 56행, `docs/exp6-reading-replay.md` 34행, 50행).
