#!/usr/bin/env python
"""대시보드를 만든다. 숫자는 results/*.json에서 읽고, 글은 이 파일에 적는다.

dashboard/index.html : 그대로 열거나 다른 프로젝트의 대시보드처럼 올릴 수 있는 완전한 문서
dashboard/page.html  : 같은 내용에서 html, head, body 태그를 뺀 것 (Claude artifact로 올릴 때 쓴다)

글을 쓸 때의 규칙 (2026-12-01, 사용자가 처음 읽고 대부분을 이해하지 못했다):
- 연구하면서 붙인 이름(바퀴, 굳힌다, 깨어 있는 쓰기, 내보내기 등)을 제목이나 칸 이름으로 쓰지 않는다. 하는 일을 풀어서 쓴다.
- 숫자마다 무엇을 잰 것인지, 높아야 좋은지 낮아야 좋은지, 견줄 값이 무엇인지를 함께 적는다.
- 용어는 '저장소, 외우기, 문장 없이, 정정, 복습, 처음부터 다시 학습'으로 통일하고 개요의 용어 표에 뜻을 둔다.
"""
import json, os, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
J = lambda name: json.load(open(os.path.join(ROOT, "results", name), encoding="utf-8"))
E = lambda name: os.path.exists(os.path.join(ROOT, "results", name))
p1 = lambda v: round(100 * v, 1)


def data():
    e3 = J("exp3.json")["rows"]
    e4 = {"v1": J("exp4.json")["models"], "v2": J("exp4_v2.json")["models"], "v3": J("exp4_v3.json")["models"]}
    e8 = J("exp8_v2.json")
    e10 = J("exp10.json")
    sleeps = [(k, name) for k, name in [("base", "학습 전"), ("qa", "질문과 답만 학습"),
                                         ("qa_read_text", "+ 문장을 보고 답하는 예시, 문장 글"),
                                         ("final_readk", "+ 질문에 주어를 밝혀 씀, 보여 주는 문장 수를 섞음"),
                                         ("qa6_readk_text", "+ 사실 하나에 질문 6가지"),
                                         ("qa10_readk_text", "+ 사실 하나에 질문 10가지"),
                                         ("cov_readk_text", "+ 묻는 내용의 범위를 넓힘")] if k in e3]
    D = {"sleeps": [{"key": k, "name": n, "closed": p1(e3[k]["mq_closed_A"][0]), "read": p1(e3[k]["mq_note_B"][0])} for k, n in sleeps],
         "read_ref": p1(e3["base"]["mq_note_A"][0])}
    corr = []
    for suite, label in (("v1", "학습 방법 1: 기본"), ("v2", "학습 방법 2: 질문에 주어를 밝혀 씀"), ("v3", "학습 방법 3: 사실 하나에 질문 6가지")):
        m = e4[suite]
        rows = []
        for key, name in (("M1", "고치기 전"), ("corr_only", "바뀐 사실만 추가 학습"), ("corr_replay", "바뀐 사실 + 옛 사실 복습"),
                          ("refresh", "처음부터 전부 다시 학습")):
            if key in m:
                x = m[key]
                tr = x.get("train") or {}
                rows.append({"key": key, "name": name, "new": p1(x["fix_held_new"][0]), "old": p1(x["fix_held_old"][0]), "kept": p1(x["kept_held"][0]),
                             "read": p1(x["mq_read_B"][0]) if x.get("mq_read_B") else None,
                             "ex": tr.get("examples_seen"), "sec": round(tr["train_seconds"]) if tr.get("train_seconds") else None})
        corr.append({"suite": label, "rows": rows})
    D["corr"] = corr
    scale = {}
    for tag in ("replay", "replay_s1", "replay_s2", "replay_x4", "noreplay", "refresh"):
        if E(f"exp11_{tag}.json"):
            scale[tag] = [{"sleep": r["round"] + 1, "new": p1(r["done_new"][0]) if "done_new" in r else None,
                           "first": p1(r["first_round_new"][0]) if "first_round_new" in r and r["round"] >= 0 else None,
                           "never": p1(r["never_corrected"][0]) if "never_corrected" in r else None,
                           "read": p1(r["read_B"][0]) if "read_B" in r else None,
                           "ex": r.get("examples_seen")} for r in J(f"exp11_{tag}.json")["rounds"]]
    D["scale"] = scale
    D["route"] = {k: {"rule": v["rule"], "all": {a: p1(v["sets"]["all"][a][0]) for a in ("weights_only", "store_only", "routed", "either")}}
                  for k, v in e8.items()}
    D["hop"] = [{"name": n, "final": p1(e10[k]["final"]), "hop": p1(e10[k]["per_hop"])} for k, n in
                (("wake_gold", "학습 전 모델에 정답 문단을 바로 줌"), ("wake_only", "학습 전 모델이 저장소에서 찾아 읽음"),
                 ("sleep_only", "외운 모델이 문장 없이 답함"), ("wheel", "외운 모델이 외운 것과 저장소 가운데 고름")) if k in e10]
    D["updated"] = subprocess.run(["date", "+%Y-%m-%d %H:%M KST"], capture_output=True, text=True, env={**os.environ, "TZ": "Asia/Seoul"}).stdout.strip()
    c1 = e4["v1"]["corr_replay"]
    H = {"value": p1(c1["fix_held_new"][0]), "old": p1(c1["fix_held_old"][0]), "old0": p1(e4["v1"]["M1"]["fix_held_old"][0]),
         "kept0": p1(e4["v1"]["M1"]["kept_held"][0]), "kept": p1(c1["kept_held"][0]), "kept_only": p1(e4["v1"]["corr_only"]["kept_held"][0]),
         "cost": round(100 * c1["train"]["examples_seen"] / e4["v1"]["refresh"]["train"]["examples_seen"]),
         "refresh": p1(e4["v1"]["refresh"]["fix_held_new"][0])}
    D["hero"] = H
    closed = {r["key"]: r["closed"] for r in D["sleeps"]}
    best_closed, base_closed = closed.get("qa6_readk_text"), closed.get("base")
    routed = D["route"]["corr_replay"]["all"]

    D["exps"] = [
        ["1", "학습 없이 저장만 해 두고 찾아 읽으면 답하는가", "기준 미달", "찾아 읽은 정답률 29.4%. 정답 문단을 바로 주면 65.1%. 모델이 예측하지 못한 문장만 골라 저장하면 무작위로 고를 때보다 2.2점 낮다", "exp1-wake-write.md"],
        ["1b", "문장을 찾는 방법을 바꾸면 (문장 하나를 vector 하나로 견주는 대신 token마다 견줌)", "기준 미달", "41.0%로 오르지만 기준 70%에 못 미친다. 낱말이 겹치는 문장을 찾는 BM25는 42.8%", "exp1-wake-write.md"],
        ["2", "질문과 답만으로 학습시키면 외우는가", "기준 미달", "문장 없이 답한 정답률 9.2% → 25.3%. 대신 문장을 보여 줘도 읽지 못하게 된다, 68.6% → 16.9%", "exp2-first-sleep.md"],
        ["3", "학습에 '문장을 보고 답하는 예시'와 문장 글 자체를 섞으면", "일부 통과", "문장 없이 32.1%, 문장을 보고 55.3%. 문장 글만 학습하면 외우지 못한다, 8.8%", "exp3-sleep-with-replay.md"],
        ["4", "외운 사실의 값이 바뀌면 고칠 수 있는가", "통과", "새 값으로 답함 96.0%, 옛 값으로 답함 1.3%, 바꾸지 않은 사실 90.2% → 88.2%. 학습량은 처음부터 다시 학습하는 것의 14%", "exp4-correction.md"],
        ["5", "고치기에 딸린 것 셋: 들어온 문장의 종류 가려내기, 옛 문장을 저장소에 남겨 두면, 세 번에 나눠 고치면", "통과", "종류 가려내기 93.6%. 옛 문장을 남겨 두면 새 값으로 답하는 비율이 68.7% → 28.0%. 세 번에 나눠 고쳐도 92.0%", "exp5-followups.md"],
        ["6", "'보고 답하는 예시'에서 보여 주는 문장 수를 1, 3, 5개로 섞으면", "통과", "문장을 보고 답하는 정답률 55.3% → 66.4%. 학습 때는 늘 3문장, 시험 때는 1문장이던 것이 원인이었다", "exp6-reading-replay.md"],
        ["7", "학습 질문을 주어가 드러나게 고쳐 쓰면", "통과", "만든 질문의 61%가 누구에 대한 질문인지 밝히지 않았다. 고쳐 쓰니 문장 없이 32.1% → 39.8%", "exp7-self-contained-questions.md"],
        ["8", "답할 때 외운 것과 저장소 가운데 고르면", "일부 통과", "고친 뒤의 모델에서 56.1% → 60.5%. 처음 학습한 모델에서는 56.7% → 58.3%", "exp8-routing.md"],
        ["9", "사실 하나에 학습 질문을 여러 표현으로 만들면", "통과", "2가지 37.3% → 6가지 47.4%. 10가지는 49.4%로 더 오르지 않는다", "exp9-more-questions.md"],
        ["10", "여러 단계 질문(MuSiQue)은 어느 정도인가", "기준선", "정답 문단을 바로 주면 55.0%, 저장소에서 찾아 읽으면 22.0%, 외운 모델 17.5%", "exp10-multihop-baseline.md"],
        ["11", "값이 바뀌는 사실을 1,000개로 늘리면", "기준 미달", "1,000개를 고친 뒤 새 값으로 답함: seed에 따라 81.1%, 88.4%, 92.7%. 처음부터 다시 학습하면 95.6%이고 학습량도 더 적다", "exp11-scale.md"],
        ["12", "학습 질문이 묻는 내용의 범위를 넓히면", "음성", "47.4%로 그대로다", "exp12-coverage.md"],
    ]
    D["paper"] = [
        ["많이 바뀔 때도 고치기", "201개(전체의 10%)일 때는 새 값으로 답함 93~96%, 바꾸지 않은 사실 2점 하락. 1,000개(47%)일 때는 seed에 따라 81%, 88%, 93%",
         "1,000~3,000개를 차례로 고쳐도 새 값으로 답함 90% 이상, 바꾸지 않은 사실 3점 안",
         "weight를 직접 고치는 방법들. ZsRE 1,000개에서 고친 질문 / 표현을 바꾼 질문: WISE 0.77 / 0.72, MEMOIR 0.94 / 0.85, GRACE 0.93 / 0.08, ROME 0.01 / 0.01. 7B~8B 모델이고 재는 방식이 다르다"],
        ["값이 바뀐 사실을 거치는 여러 단계 질문", "재는 중", "가장 긴 목록에서 60% 이상, 그리고 외운 모델이 목록 없이 같은 수준",
         "FactConsolidation의 가장 긴 목록에서 원 논문 표의 최고 28%(GPT-5-mini), 그 뒤 논문의 최고 61%(CMC, preprint)"],
        ["처음부터 다시 학습하는 것과 견줘", "10%가 바뀔 때 4점 안에서 같고 학습량 14%. 학습용 질문을 만드는 비용은 세지 않았다", "같은 수준을 문서 수천 개 규모에서 유지하고, 질문 만드는 비용까지 센다",
         "MeMo는 문서 묶음 둘을 따로 학습해 합치면 15.81, 처음부터 함께 학습하면 26.85 (NarrativeQA)"],
        ["외운 사실을 다른 표현의 질문으로 물었을 때", "47~49%", "60% 이상. 같은 질문에 문장을 보여 줬을 때의 62%에 닿아야 한다", "없음"],
        ["MuSiQue 과제 전체", "17~22%, 큰 LLM 없이", "같은 크기 기억 모델의 MeMo와 5점 안", "MeMo 48.30(기억 14B), 42.90(기억 1.5B), HippoRAG2 42.17. Qwen2.5-32B가 묻고 LLM이 채점"],
    ]

    # ---- 공개 벤치마크. 선행 수치는 docs/prior-numbers.md에서 옮긴 것이다. 순서는 6K, 32K, 64K, 262K이고 None은 없는 칸이다.
    N = None
    pub = lambda name, model, sh, mh: {"name": "(paper) " + name, "model": model, "sh": sh, "mh": mh}
    groups = [
        {"name": "벤치마크를 낸 원 논문의 표", "note": "MemoryAgentBench, ICLR 2026, arXiv 2507.05257v4. 본 표는 가장 긴 목록만 싣는다", "rows": [
            pub("목록 전체를 prompt에 넣고 읽기", "GPT-5-mini", [N, N, N, 78.0], [N, N, N, 28.0]),
            pub("목록 전체를 prompt에 넣고 읽기", "GPT-4o", [92.0, 88.0, 85.0, 60.0], [28.0, 10.0, 13.0, 5.0]),
            pub("목록 전체를 prompt에 넣고 읽기", "o4-mini", [100.0, 61.0, N, N], [80.0, 14.0, N, N]),
            pub("낱말이 겹치는 조각을 찾아 읽기 (BM25)", "GPT-4o-mini", [N, N, N, 48.0], [N, N, N, 3.0]),
            pub("HippoRAG-v2", "GPT-4o-mini", [N, N, N, 54.0], [N, N, N, 5.0]),
            pub("Mem0", "GPT-4o-mini", [N, 22.0, 8.0, 18.0], [N, 3.0, 2.0, 2.0]),
            pub("MemGPT", "GPT-4o-mini", [N, N, N, 28.0], [N, N, N, 3.0])]},
        {"name": "그 뒤에 나온 논문", "note": "모두 preprint이거나 workshop 논문이다. 문장 단위로 저장하고 이 과제에 맞춘 절차를 쓴다", "rows": [
            pub("CMC (arXiv 2609.32658)", "HY4-preview", [98.0, 98.0, 98.0, 95.0], [90.0, 77.0, 85.0, 61.0]),
            pub("SH-Conflict, CAR (arXiv 2606.01435)", "gpt-4o-mini", [71.0, 78.0, 81.0, 82.0], [34.0, 27.0, 33.0, 27.0]),
            pub("MoM (arXiv 2609.25054)", "Qwen3-4B", [96.0, N, 94.0, 87.0], [53.0, N, 37.0, 29.0]),
            pub("가장 뒤 번호의 값을 따르는 규칙 (arXiv 2610.09193)", "LLM 없음", [100.0, 95.0, 93.0, 88.0], [95.0, 62.0, 73.0, 36.0]),
            pub("목록 전체를 prompt에 넣고 읽기 (같은 논문)", "Gemini 2.5 Flash", [100.0, 96.0, 95.0, 77.0], [83.0, 61.0, 56.0, 25.0])]}]
    if E("exp13_factcons.json"):
        e13 = J("exp13_factcons.json")
        R = e13["rows"]
        sz = ["6k", "32k", "64k", "262k"]

        def ours(key, name, model, sh_key=None):
            cell = lambda k, t: [p1(R[k][f"{t}_{z}"]["acc"]) if k in R and f"{t}_{z}" in R[k] else None for z in sz]
            return {"name": name, "model": model, "sh": cell(sh_key or key, "sh"), "mh": cell(key, "mh"), "key": key}
        base = [ours("lc9", "(paper) 목록 전체를 prompt에 넣고 읽기", "9B"), ours("lc08", "(paper) 목록 전체를 prompt에 넣고 읽기", "0.8B"),
                ours("rag9", "(paper) 낱말이 겹치는 10문장을 찾아 읽기 (BM25)", "9B"), ours("rag08", "(paper) 낱말이 겹치는 10문장을 찾아 읽기 (BM25)", "0.8B"),
                ours("chain_rag", "(paper) 여러 단계 질문을 한 단계씩 나눠 묻고 찾아 읽기. 값이 바뀐 옛 문장을 빼지 않음", "9B가 묻고 0.8B가 읽음", "rag08")]
        mine = [ours("store", "(ours) 저장만 (학습 없음): 값이 바뀐 옛 문장은 저장소에서 빼고, 찾아 읽고 답함", "9B가 묻고 0.8B가 읽음"),
                ours("store_oracle", "(ours) 위와 같되, 어느 문장이 옛 문장인지를 정답으로 알려 줌", "9B가 묻고 0.8B가 읽음"),
                ours("chain_store9", "(ours) 위의 '저장만'에서 읽는 모델을 9B로 바꿈", "9B가 묻고 9B가 읽음"),
                ours("sleep-end-closed", "(ours) 외우기: 목록을 한 번에 학습한 뒤, 목록 없이 답함", "9B가 묻고 0.8B가 답함"),
                ours("sleep-inc-closed", "(ours) 나눠 외우기: 목록을 네 토막으로 나눠 차례로 학습. 앞에서 외운 사실의 값이 뒤 토막에서 바뀌면 복습과 함께 고침. 목록 없이 답함", "9B가 묻고 0.8B가 답함"),
                ours("sleep-inc_noreplay-closed", "(ours) 나눠 외우기에서 복습을 뺌", "9B가 묻고 0.8B가 답함"),
                ours("sleep-end_all-closed", "(paper) 기존 방식을 흉내 냄: 옛 값과 새 값을 가리지 않고 전부 외움 (고치는 장치가 없을 때)", "9B가 묻고 0.8B가 답함"),
                ours("sleep-end-store", "(ours) 한 번에 외운 모델이 저장소도 찾아 읽고 답함", "9B가 묻고 0.8B가 읽음"),
                ours("sleep-inc-store", "(ours) 나눠 외운 모델이 저장소도 찾아 읽고 답함", "9B가 묻고 0.8B가 읽음")]
        keep = lambda rows: [r for r in rows if any(v is not None for v in r["sh"] + r["mh"])]
        groups.append({"name": "기존 방식을 우리 모델로 다시 돌린 것", "note": "벤치마크 repo의 지시문 원문을 줬다. 문장 단위로 저장했다", "rows": keep(base)})
        groups.append({"name": "우리 방법", "note": "6K는 지시문을 정하는 데 쓴 길이라 성적으로 치지 않는다", "rows": keep(mine), "ours": True})
        D["gate"] = e13.get("gate", {})
    D["bench"] = groups
    ps = subprocess.run(["pgrep", "-af", r"exp13_factcons\.py (sleep|answer|gate|genqa)"], capture_output=True, text=True).stdout
    mode_ko = {"end": "한 번에 외우기", "inc": "네 토막으로 나눠 외우며 고치기", "inc_noreplay": "나눠 외우기, 복습 없음", "end_all": "옛 값과 새 값을 전부 학습"}
    row_ko = {"lc9": "목록 전체 읽기(9B)", "lc08": "목록 전체 읽기(0.8B)", "rag9": "찾아 읽기(9B)", "rag08": "찾아 읽기(0.8B)",
              "chain_rag": "나눠 묻고 찾아 읽기", "store": "저장만", "store_oracle": "저장만(정답 판정)", "store9": "저장만(9B가 한 번에 읽음)",
              "chain_store9": "저장만(9B가 읽음)", "store_think": "저장만(생각하고 묻기)"}
    nsent = {"6K": "455", "32K": "2,310", "64K": "4,580", "262K": "18,332"}
    run = []
    for line in ps.splitlines():
        w = line.split()
        if len(w) < 4 or "bash" in w[1] or "exp13_factcons.py" not in " ".join(w[1:3]):
            continue
        arg = lambda k, d="": w[w.index(k) + 1] if k in w else d
        st, size = w[3], arg("--size", "6k").upper()
        where = f"문장 {nsent.get(size, size)}개 목록"
        if st == "sleep":
            run.append(f"{where}, {mode_ko.get(arg('--mode', 'end'), arg('--mode'))}" + (f" (seed {arg('--seed')})" if "--seed" in w else ""))
        elif st == "answer":
            run.append(f"{where}, {row_ko.get(arg('--row'), arg('--row'))}, {'여러 단계' if arg('--task') == 'mh' else '한 단계'} 질문")
        elif st == "gate":
            run.append(f"{where}, 값이 바뀐 문장 알아채기")
        elif st == "genqa":
            run.append(f"{where}, 학습 질문 만들기")
    D["running"] = run
    allr = [r for g in groups for r in g["rows"]]
    get = lambda key, t, i: next((r[t][i] for r in allr if r.get("key") == key), None)
    f0 = lambda v: "–" if v is None else f"{v:.0f}%"
    names = ["store", "chain_rag", "sleep-end-closed", "sleep-inc-closed", "sleep-inc_noreplay-closed", "sleep-end_all-closed"]
    B = {k: [[get(k, t, i) for i in range(4)] for t in ("sh", "mh")] for k in names}
    D["bsum"] = B
    S, C, SE, SI = B["store"], B["chain_rag"], B["sleep-end-closed"], B["sleep-inc-closed"]
    have = S[0][1] is not None
    if have:
        D["exps"].append(["13", "공개 벤치마크(FactConsolidation)에서 기존 방법과 견주면", "통과",
                          f"학습 없이 저장만: 문장 2,310개 목록에서 한 단계 {f0(S[0][1])} / 여러 단계 {f0(S[1][1])}, 4,580개에서 {f0(S[0][2])} / {f0(S[1][2])}, "
                          f"18,332개에서 {f0(S[0][3])} / {f0(S[1][3])}. 값이 바뀐 옛 문장을 빼지 않으면 여러 단계 {f0(C[1][1])}, {f0(C[1][2])}, {f0(C[1][3])}. "
                          f"목록을 외운 뒤 목록 없이: 2,310개에서 {f0(SE[0][1])} / {f0(SE[1][1])}. "
                          f"네 토막으로 나눠 외우며 고치면 {f0(SI[0][1])} / {f0(SI[1][1])}, 복습을 빼면 {f0(B['sleep-inc_noreplay-closed'][0][1])} / {f0(B['sleep-inc_noreplay-closed'][1][1])}",
                          "exp13-factconsolidation.md"])
        D["paper"][1][1] = (f"FactConsolidation의 여러 단계 질문. 학습 없이 저장만: 문장 2,310개 목록 {f0(S[1][1])}, 4,580개 {f0(S[1][2])}, 18,332개 {f0(S[1][3])}. "
                            f"목록을 외운 뒤 목록 없이: 2,310개 목록 {f0(SE[1][1])}")

    # ---- 하는 일마다 어디까지 됐나
    D["stages"] = [
        {"name": "저장해 두고 찾아 읽기", "chip": "부분", "state": "part",
         "what": "학습은 하지 않는다. 문서의 문장 18,091개를 글 그대로 저장소에 넣어 두고, 질문이 오면 관련 문장 5개를 찾아 읽고 답한다.",
         "measure": "질문 정답률", "val": "41.0%", "ref": "정답이 든 문장을 바로 주면 65.1%다. 맞는 문장을 찾는 데서 24점을 잃는다."},
        {"name": "외우기", "chip": "부분", "state": "part",
         "what": "저장한 문장 586개로 질문과 답을 만들어 모델을 학습시킨다. 그 뒤에는 문장을 보여 주지 않고 묻는다.",
         "measure": "학습을 마친 뒤, 문장 없이 물은 정답률", "val": f"{best_closed}%",
         "ref": f"학습 전에는 {base_closed}%였다. 같은 질문에 문장을 보여 주면 {D['read_ref']}%다. 외워서 답하는 것이 보고 답하는 것보다 15점 낮다. 질문은 학습에 쓰지 않은 MuSiQue의 원래 질문이다."},
        {"name": "새로 들어온 문장이 어떤 종류인지 가려내기", "chip": "됨", "state": "ok",
         "what": "외운 뒤에 새 문장이 오면 셋 가운데 무엇인지 가린다. 이미 외운 내용, 외운 사실인데 값이 바뀐 것, 처음 보는 내용. 값이 바뀐 것을 알아채야 고칠 수 있다.",
         "measure": "맞게 가린 비율 (질문 정답률이 아니다)", "val": "93.6%",
         "ref": "학습 방법을 바꾼 다른 모델에서도 96.9%였다. 가리는 규칙은 결과를 본 뒤에 정한 것이라 새 data로 다시 확인해야 한다."},
        {"name": "값이 바뀐 사실 고치기 (정정)", "chip": "됨", "state": "ok",
         "what": "외운 사실 201개의 값이 바뀌었다. 처음부터 다시 학습하지 않고, 바뀐 사실에 옛 사실의 복습을 섞어 짧게 추가 학습한다.",
         "measure": "바뀐 사실에 새 값으로 답한 비율", "val": f"{H['value']}%",
         "ref": f"고치기 전에는 {H['old0']}%가 옛 값으로 답했다. 처음부터 다시 학습하면 {H['refresh']}%이고 학습량이 7배다. seed 셋, 학습 방법 셋에서 93%에서 96%였다."},
        {"name": "값이 많이 바뀔 때", "chip": "한계", "state": "no",
         "what": "사실 2,109개 가운데 1,000개를 200개씩 다섯 번에 나눠 같은 방법으로 고친다.",
         "measure": "1,000개를 고친 뒤 새 값으로 답한 비율", "val": "81~93%",
         "ref": "seed 셋의 값이 81%, 88%, 93%로 갈렸다. 처음부터 다시 학습하면 95.6%이고 학습량도 더 적다. 절반이 바뀔 때는 다시 학습하는 쪽이 낫다."},
        {"name": "답할 때 외운 것과 저장소 가운데 고르기", "chip": "부분", "state": "part",
         "what": "질문마다 외운 것으로 바로 답할지, 저장소에서 찾아 읽고 답할지 정한다. 모델이 자기 답을 95% 넘게 확신할 때만 외운 답을 쓴다.",
         "measure": "질문 1,361개의 정답률", "val": f"{routed['routed']}%",
         "ref": f"늘 저장소에서 찾아 읽으면 {routed['store_only']}%다. 4점 오른다. 고르기를 완벽하게 하면 {routed['either']}%까지 가능하다."},
        {"name": "다 외운 문장을 저장소에서 지우기", "chip": "안 됨", "state": "no",
         "what": "저장소가 계속 커지지 않게, 외운 문장은 지우려 한다. 그러려면 정말 외웠는지 확인하는 시험이 있어야 한다.",
         "measure": "믿을 만한 시험이 있는가", "val": "없음",
         "ref": "시험 문제는 9B 모델이 만드는데 학습 질문도 그 모델이 만들었다. 그 모델이 표현만 바꾼 질문에는 91%를 맞히고, MuSiQue의 원래 질문에는 47%만 맞힌다. 우리 시험이 실제보다 후하다."},
    ]

    # ---- 맨 위의 결론
    F = [
        {"chip": "됨", "state": "ok", "t": "조금 바뀐 것은 싸게 고친다",
         "b": f"외운 사실 가운데 201개(전체의 10%쯤)의 값을 바꾸고 짧게 추가 학습했다. 바뀐 사실을 물으면 {H['value']}%가 새 값으로 답한다. "
              f"옛 값으로 답하는 비율은 {H['old0']}%에서 {H['old']}%로 줄었다. 바꾸지 않은 사실의 정답률은 {H['kept0']}%에서 {H['kept']}%로 2점 내렸다. "
              f"학습량은 처음부터 다시 학습하는 것의 {H['cost']}%다."},
        {"chip": "한계", "state": "no", "t": "많이 바뀌면 처음부터 다시 학습하는 쪽이 낫다",
         "b": "사실 2,109개 가운데 1,000개를 다섯 번에 나눠 고치면, 새 값으로 답하는 비율이 seed에 따라 81%, 88%, 93%로 갈린다. "
              "처음부터 다시 학습하면 95.6%이고 학습량도 더 적다. 이 방법의 이득은 바뀐 것이 적을 때에만 있다."},
        {"chip": "약함", "state": "part", "t": "외우기 자체가 아직 절반이다",
         "b": f"외운 사실을 학습 때와 다른 표현의 질문(MuSiQue의 원래 질문)으로 물으면 {best_closed}%를 맞힌다. 같은 질문에 문장을 보여 주면 {D['read_ref']}%다. "
              "MuSiQue의 질문은 틀에 끼워 만든 어색한 것이 많아서 문장을 보여 줘도 62%에 그친다. 그래서 47%를 62%와 견준다."},
    ]
    if have:
        k = max(i for i in range(4) if S[0][i] is not None and S[1][i] is not None)
        zn = ["6K", "32K", "64K", "262K"][k]
        txt = f"값이 바뀌는 사실을 묻는 공개 벤치마크에서, 문장 {nsent[zn]}개짜리 목록을 저장해 두고 물으면 한 단계 질문 {f0(S[0][k])}, 여러 단계 질문 {f0(S[1][k])}를 맞힌다. "
        if k == 3:
            txt += "같은 목록에서 벤치마크 원 논문 표의 최고는 78%와 28%, 그 뒤에 나온 논문의 최고는 95%와 61%다. 원 논문보다 높고 최고 기록보다 낮다."
        if SE[0][1] is not None:
            txt += f" 목록을 외우게 한 뒤 목록 없이 물으면, 문장 2,310개 목록에서 {f0(SE[0][1])}와 {f0(SE[1][1])}다."
        if SI[0][1] is not None:
            NR = B["sleep-inc_noreplay-closed"]
            txt += (f" 같은 목록을 네 토막으로 나눠 차례로 외우게 하면 앞에서 외운 사실의 값이 뒤 토막에서 바뀐다. 이때도 {f0(SI[0][1])}와 {f0(SI[1][1])}다."
                    + (f" 복습을 빼면 {f0(NR[0][1])}와 {f0(NR[1][1])}로 내린다." if NR[0][1] is not None else ""))
        F.append({"chip": "부분", "state": "part", "t": "공개 벤치마크에서는 원 논문보다 위, 최고 기록보다 아래다", "b": txt})
    if E("exp14_repro_local.json"):
        L14 = J("exp14_repro_local.json")
        C14 = J("exp14_repro_claude.json") if E("exp14_repro_claude.json") else {}
        g = lambda k: L14.get(k + "_q500")
        if g("memo15") and g("memo08_all_store") and g("ours_readfb"):
            ms, of = g("memo08_all_store"), g("ours_readfb")
            runs = [round(100 * ms["runs"][r]["acc"], 1) for r in sorted(ms["runs"])]
            c, c2 = ms["vs_memo15"], of["vs_memo15"]
            sg = lambda x: ("+" if x > 0 else "") + f"{100 * x:.1f}"
            txt = ("MeMo(작은 모델을 기억으로 쓰는 선행 연구)가 쓴 MuSiQue 500문항을 MeMo의 평가 코드로 쟀다. 사실 둘에서 넷을 이어야 답이 나오는 질문이고, "
                   "Qwen2.5-32B가 기억에 여러 번 물은 뒤 답한다. 높을수록 좋다. "
                   f"MeMo가 공개한 1.5B 기억 모델은 {100 * g('memo15')['mean']:.1f}%다. MeMo와 같은 학습 자료를 0.8B에 외우게 하고, 문단을 찾아 읽는 0.8B를 그 앞에 두면 "
                   f"{' / '.join(str(x) + '%' for x in runs)}다" + (f" (평균 {100 * c['ours']:.1f}%)" if len(runs) > 1 else " (한 번 돌린 값)")
                   + f". MeMo와의 차이는 {sg(c['diff'])}점이고 95% 구간은 {sg(c['lo'])}에서 {sg(c['hi'])}다. "
                   + (f"같은 답을 Claude Haiku 5.5로 채점하면 차이가 {sg(C14['memo08_all_store_q500']['vs_memo15']['diff'])}점(구간 {sg(C14['memo08_all_store_q500']['vs_memo15']['lo'])}에서 {sg(C14['memo08_all_store_q500']['vs_memo15']['hi'])})이고, "
                      if C14.get("memo08_all_store_q500", {}).get("vs_memo15") else "")
                   + (f"채점 모델 없이 최종 답에 정답이 글자로 들어 있는지만 세면 {sg(ms['vs_memo15_em']['diff'])}점(구간 {sg(ms['vs_memo15_em']['lo'])}에서 {sg(ms['vs_memo15_em']['hi'])})이다. "
                      "셋을 함께 보면 MeMo의 1.5B와 적어도 같은 수준이고, 넘는다고는 말할 수 없다. " if ms.get("vs_memo15_em") else "")
                   + "다만 그 학습 자료의 80%는 시험 문항마다의 근거 문단끼리 묶어서 만든 것이라 실제로는 쓸 수 없다. "
                   f"그것 없이 만든 우리 쪽은 {100 * c2['ours']:.1f}%로 MeMo보다 {abs(100 * c2['diff']):.1f}점 낮다. "
                   "논문의 채점(Gemini)은 채점 계정의 잔액이 떨어져 아직 하지 못했다. 위의 정답률은 채점 모델만 Qwen2.5-32B로 바꾼 임시 채점의 값이고, Gemini보다 3점쯤 높게 나온다.")
            F.append({"chip": "부분", "state": "part", "t": "MuSiQue에서 MeMo와 같은 조건으로: 같은 자료를 쓰면 MeMo 1.5B와 같거나 조금 높고, 시험 문항 정보 없이는 낮다", "b": txt})
    F.append({"chip": "안 됨", "state": "no", "t": "다 외운 문장을 저장소에서 지우는 일은 못 한다",
              "b": "정말 외웠는지 확인할 믿을 만한 시험이 없다. 우리가 만든 시험 문제에는 91%를 맞히지만 남이 쓴 질문에는 47%만 맞힌다."})
    D["findings"] = F

    D["glossary"] = [
        ["기억 모델", "큰 LLM이 물으면 답해 주는 작은 모델. 이 연구에서는 Qwen3.5-0.8B다. 연구의 대상은 이 모델이고, 묻는 큰 LLM은 주어진 것으로 둔다."],
        ["저장소", "문서의 문장을 글 그대로 모아 둔 목록. 모델 밖에 있고, 넣는 데 학습이 필요 없다."],
        ["찾아 읽기", "질문이 오면 저장소에서 관련 문장 몇 개를 찾아 prompt에 넣고 답하는 것. RAG와 같은 방식이다."],
        ["외우기", "저장소의 문장으로 질문과 답을 만들어 모델을 fine-tuning하는 것. 끝나면 문장을 보여 주지 않아도 답한다. repo의 문서에서는 이 단계를 '잠', 외운 것을 '굳힌' 것이라고 적었다."],
        ["문장 없이", "문장을 보여 주지 않고, 모델이 외운 것만으로 답하게 했다는 뜻."],
        ["정정", "이미 외운 사실의 값이 바뀌었다고 알려 주는 새 문장 하나. '정정 201개'는 값을 바꾼 사실이 201개라는 뜻이다."],
        ["복습", "바뀐 사실을 추가 학습할 때, 바뀌지 않은 옛 사실의 질문도 섞어 다시 학습시키는 것. 빼면 옛 사실을 잊는다. 논문에서는 replay라고 하고 repo의 문서에서는 '재생'이라고 적었다."],
        ["처음부터 다시 학습", "바뀐 것을 반영한 전체 문장으로, 학습 전 모델에서 다시 시작하는 것. 결과는 좋지만 비용이 기억 전체의 크기에 비례한다."],
        ["한 단계 / 여러 단계 질문", "사실 하나로 답하는 질문 / 사실 둘에서 넷을 이어야 답하는 질문."],
        ["9B", "Qwen3.5-9B. 학습용 질문을 만들고, 여러 단계 질문을 한 단계씩 나눠 기억 모델에게 묻는 큰 LLM 노릇을 한다."],
        ["seed", "학습의 무작위 순서를 정하는 수. seed만 바꿔 다시 돌렸을 때 결과가 비슷해야 믿을 수 있다."],
    ]
    D["edit"] = [  # ZsRE, 1,000개를 하나씩 차례로 편집. 고친 질문 / 표현을 바꾼 질문 / 무관한 질문
        ["FT-EWC", "LLaMA-2-7B", "0.76", "0.69", "0.08", "WISE 논문 Table 2"],
        ["ROME", "LLaMA-2-7B", "0.01", "0.01", "0.00", "WISE 논문 Table 2"],
        ["MEMIT-MASS", "LLaMA-2-7B", "0.69", "0.65", "0.62", "WISE 논문 Table 2"],
        ["GRACE", "LLaMA-2-7B", "0.93", "0.08", "1.00", "WISE 논문 Table 2"],
        ["WISE", "LLaMA-2-7B", "0.77", "0.72", "1.00", "WISE 논문 Table 2"],
        ["MEMOIR", "LLaMA-3-8B", "0.94", "0.85", "1.00", "arXiv 2506.07899 Table 1"],
        ["HoReN", "LLaMA-3.1-8B", "0.99", "0.93", "0.99", "arXiv 2605.08143 Table 1, preprint"],
        ["AlphaEdit, 2,000개", "LLaMA3-8B", "0.94", "0.91", "0.33 (편집 전 0.32)", "arXiv 2410.02355 Table 1"]]
    D["edit"] = [["(paper) " + r[0]] + r[1:] for r in D["edit"]]
    D["memo"] = [["정답 문서를 바로 줬을 때 (상한)", "62.83"], ["MeMo, 기억 모델 14B", "48.30"], ["MeMo, 기억 모델 1.5B", "42.90"], ["HippoRAG2", "42.17"],
                 ["NV-Embed-V2로 찾아 읽기", "37.47"], ["BM25로 찾아 읽기", "20.00"], ["문서 없이", "17.03"]]
    D["memo"] = [["(paper) " + n, v] for n, v in D["memo"]]
    # ---- 실험 14: MuSiQue에서 MeMo와
    mu = {"ours": [], "repro": []}
    if E("exp14_memo_musique.json"):
        r14 = J("exp14_memo_musique.json")
        names = {"noctx": "(paper) 기억 없음: 묻는 9B가 혼자 답함", "store08": "(paper) 찾아 읽기: 문단을 찾아 학습 전의 0.8B가 읽음",
                 "memo15": "(paper) MeMo가 공개한 기억 모델 (1.5B, 66만 쌍으로 학습)", "store9": "(paper) 찾아 읽기: 문단을 찾아 9B가 읽음"}
        for k in ("noctx", "store08", "memo15", "store9"):
            v = next((x for x in r14.values() if x["row"] == k), None)
            if v:
                mu["ours"].append({"name": names[k], "acc": p1(v["acc"]), "lo": p1(v["lo"]), "hi": p1(v["hi"]), "n": v["n"], "memo": k == "memo15"})
    if E("exp14_repro.json"):
        labels = {"memo15": "(paper) MeMo가 공개한 기억 모델 (1.5B)",
                  "memo08_all": "(paper) MeMo의 방법 그대로, 모델만 0.8B로: 같은 66만 쌍을 외움 (2 epoch 모델)",
                  "memo08_single": "(paper) MeMo의 방법에서 문서를 엮은 쌍을 뺌: 0.8B가 13만 쌍만 외움",
                  "store08": "(paper) 찾아 읽기: 문단을 찾아 학습 전의 0.8B가 읽음",
                  "idk": "(paper) 기억 없음: 기억이 무엇을 물어도 모른다고 답함",
                  "memo08_single_store": "(mixed) 13만 쌍을 외운 0.8B + 저장소",
                  "ours_readfb": "(mixed) 읽도록 학습한 0.8B가 문단을 찾아 읽고, 모른다고 하면 MeMo식으로 13만 쌍을 외운 0.8B가 답함",
                  "memo08_all_store": "(mixed) 읽도록 학습한 0.8B가 문단을 찾아 읽고, 모른다고 하면 MeMo의 66만 쌍을 외운 0.8B(3 epoch 모델)가 답함",
                  "ours_read": "(ours) 읽도록 학습한 0.8B가 문단을 찾아 읽고, 모르면 모른다고 함",
                  "ours_read_b": "(ours) 읽도록 학습한 0.8B(두 번째 모델)가 문단을 찾아 읽고, 모르면 모른다고 함"}
        mu["pairs"] = []
        gem = {}
        for k, v in J("exp14_repro.json").items():
            if v["n_questions"] < 500:   # 20문항 시험은 싣지 않는다
                continue
            runs = [p1(v["runs"][r]["acc"]) for r in sorted(v["runs"])]
            if v["n_questions"] == 500:
                if v.get("vs_memo15"):
                    gem[v["name"]] = p1(v["vs_memo15"]["ours"])
                    gem["memo15"] = p1(v["vs_memo15"]["memo15"])
                continue
            mu["repro"].append({"name": labels.get(v["name"], v["name"]), "nq": v["n_questions"], "runs": runs, "mean": round(sum(runs) / len(runs), 1)})
        cla = J("exp14_repro_claude.json") if E("exp14_repro_claude.json") else {}
        if E("exp14_repro_local.json"):
            loc = J("exp14_repro_local.json")
            for k, v in loc.items():
                runs = [p1(v["runs"][r]["acc"]) for r in sorted(v["runs"])]
                c = v.get("vs_memo15")
                mu["pairs"].append({"name": labels.get(v["name"], v["name"]), "runs": runs, "ours": round(sum(runs) / len(runs), 1), "ref": v["name"] == "memo15",
                                    "diff": p1(c["diff"]) if c else None, "lo": p1(c["lo"]) if c else None, "hi": p1(c["hi"]) if c else None,
                                    "gem": gem.get(v["name"]),
                                    "cl": round(100 * cla[k]["mean"], 1) if k in cla else None,
                                    "cl_diff": p1(cla[k]["vs_memo15"]["diff"]) if k in cla and cla[k].get("vs_memo15") else None,
                                    "cl_lo": p1(cla[k]["vs_memo15"]["lo"]) if k in cla and cla[k].get("vs_memo15") else None,
                                    "cl_hi": p1(cla[k]["vs_memo15"]["hi"]) if k in cla and cla[k].get("vs_memo15") else None,
                                    "em": round(100 * sum(sum(r["em"].values()) / len(r["em"]) for r in v["runs"].values() if "em" in r) / max(1, sum("em" in r for r in v["runs"].values())), 1),
                                    "em_diff": p1(v["vs_memo15_em"]["diff"]) if v.get("vs_memo15_em") else None,
                                    "em_lo": p1(v["vs_memo15_em"]["lo"]) if v.get("vs_memo15_em") else None,
                                    "em_hi": p1(v["vs_memo15_em"]["hi"]) if v.get("vs_memo15_em") else None})
            mu["pairs"].sort(key=lambda r: (not r["ref"], -r["ours"]))
    if E("exp14_hk.json"):   # 묻는 모델을 Claude Haiku 5.5로 바꾼 행 (논문의 조건이 아니다)
        hk, cl = J("exp14_hk.json"), (J("exp14_repro_claude.json") if E("exp14_repro_claude.json") else {})
        hl = {"idk": "(paper) 기억 없음: 기억이 무엇을 물어도 모른다고 답함", "store08": "(paper) 찾아 읽기: 문단을 찾아 학습 전의 0.8B가 읽음",
              "ours_readfb": "(mixed) 읽는 0.8B + MeMo식으로 13만 쌍을 외운 0.8B", "memo08_all": "(paper) MeMo의 방법 그대로, 모델만 0.8B로 (2 epoch)",
              "memo15": "(paper) MeMo가 공개한 기억 모델 (1.5B)", "memo08_all_store": "(mixed) 읽는 0.8B + MeMo의 66만 쌍을 외운 0.8B (3 epoch)"}
        mu["hk"] = []
        for nm in ("idk", "store08", "ours_readfb", "memo08_all", "memo15", "memo08_all_store"):
            v = hk.get(f"{nm}_q500")
            if not v:
                continue
            c = v.get("vs_memo15")
            mu["hk"].append({"name": hl[nm], "acc": round(100 * v["mean"], 1), "em": round(100 * v["vs_memo15_em"]["ours"], 1) if v.get("vs_memo15_em") else None,
                             "diff": p1(c["diff"]) if c else None, "lo": p1(c["lo"]) if c else None, "hi": p1(c["hi"]) if c else None,
                             "q32": round(100 * cl[f"{nm}_q500"]["mean"], 1) if f"{nm}_q500" in cl else None, "ref": nm == "memo15"})
    if E("exp14_trace.json"):
        tl = {"memo15": "(paper) MeMo가 공개한 기억 모델 (1.5B)", "store08": "(paper) 찾아 읽기: 학습 전의 0.8B가 읽음",
              "memo08_all": "(paper) MeMo의 방법 그대로, 모델만 0.8B로 (2 epoch)", "memo08_single": "(paper) MeMo의 방법에서 문서를 엮은 쌍을 뺌 (13만 쌍)",
              "ours_readfb": "(mixed) 읽는 0.8B + MeMo식으로 13만 쌍을 외운 0.8B", "memo08_all_store": "(mixed) 읽는 0.8B + MeMo의 66만 쌍을 외운 0.8B (3 epoch)",
              "ours_read_b": "(ours) 읽는 0.8B(두 번째 모델), 모르면 모른다고 함", "ours_read": "(ours) 읽는 0.8B, 모르면 모른다고 함"}
        mu["trace"] = []
        for tag, v in J("exp14_trace.json").items():
            nm, run = tag.replace("local:", "").rsplit("_q", 1)[0], tag.rsplit("_run", 1)[1]
            mu["trace"].append({"name": tl.get(nm, nm) + f", 반복 {run}", "acc": p1(v["acc"] / 100), "first": p1(v["gold_in_first"] / 100), "any": p1(v["gold_in_any"] / 100),
                                "if_any": p1(v["acc_if_any"] / 100), "if_none": p1(v["acc_if_none"] / 100), "asks": round(v["asks"], 1)})
    if E("exp14_direct_dev.json"):
        dd = J("exp14_direct_dev.json")
        dn = [("memo15", "(paper) MeMo가 공개한 기억 모델 (1.5B, 66만 쌍으로 학습)", True),
              ("all3_wrapper", "(paper) MeMo의 방법 그대로, 모델만 0.8B로: 같은 66만 쌍을 외움 (3 epoch)", False),
              ("link_bare", "(mixed) 13만 쌍에, 시험 문항 없이 이은 문단 쌍에서 만든 질문 1만 개를 더 외운 0.8B", False),
              ("single_bare", "(paper) MeMo의 방법에서 문서를 엮은 쌍을 뺌: 0.8B가 13만 쌍만 외움", False),
              ("rdrb_read", "(ours) 읽도록 학습한 0.8B가 문단 3개를 찾아 읽음 (두 번째 모델)", False),
              ("rdr_read", "(ours) 읽도록 학습한 0.8B가 문단 3개를 찾아 읽음 (첫 모델)", False)]
        mu["direct"] = [{"name": n, "acc": p1(dd["rows"][k]["all"]), "memo": m} for k, n, m in dn if k in dd["rows"]]
        mu["direct_n"] = dd["n"]
    if E("exp14_hops_dev.json"):
        h = J("exp14_hops_dev.json")
        hn = [("memo15", "(paper) MeMo가 공개한 기억 모델 (1.5B, 66만 쌍으로 학습)", True),
              ("rdr_read+all3_bare", "(mixed) 읽도록 학습한 0.8B가 3문단을 찾아 읽고, 모른다고 하면 MeMo의 66만 쌍을 외운 0.8B가 답함", False),
              ("rdr_read+single_bare", "(mixed) 읽도록 학습한 0.8B가 3문단을 찾아 읽고, 모른다고 하면 MeMo식으로 13만 쌍을 외운 0.8B가 답함", False),
              ("all3_bare", "(paper) MeMo의 방법 그대로, 모델만 0.8B로: 66만 쌍을 외움 (3 epoch, 문단 없이 답함)", False),
              ("store", "(paper) 찾아 읽기: 3문단을 찾아 학습 전의 0.8B가 읽음", False),
              ("ours_read", "(mixed) 실패한 첫 시도: 13만 쌍을 외운 0.8B에 읽기를 이어서 가르침", False),
              ("single_bare", "(paper) MeMo의 방법에서 문서를 엮은 쌍을 뺌: 13만 쌍만 외운 0.8B (문단 없이 답함)", False)]
        mu["hops"] = [{"name": n, "acc": p1(h["rows"][k]), "memo": m} for k, n, m in hn if k in h["rows"]]
        mu["hops_n"] = h["n"]
    D["exps"].append(["14", "MuSiQue에서 MeMo와 같은 문항으로 견주면", "일부 통과",
                      "MeMo가 공개한 1.5B 모델과 같은 문항에서 잰다. 논문과 같은 조건으로 MeMo를 다시 재면 39.0%와 43.5%(논문 42.90). "
                      "사실 하나를 묻는 질문에서는 MeMo 62.5%, 우리(읽는 0.8B + 외운 0.8B) 61.0%로 같은 수준이다. "
                      "여러 사실을 이어야 하는 질문을 그대로 물으면 MeMo 36.6%, 우리 15% 안팎으로 MeMo가 크게 앞선다. "
                      "논문 조건의 같은 500문항에서 우리(읽는 0.8B + 13만 쌍을 외운 0.8B)는 34.4%, MeMo는 41.2%다. 차이 −6.8점 [−11.0, −2.7]로 MeMo가 높다. "
                      "10시 40분부터 채점 계정의 잔액이 없어 그 뒤의 행은 32B로 임시 채점한다(Gemini보다 3점쯤 높게 나온다). 임시 채점으로 MeMo 1.5B 44.1%, "
                      "MeMo와 같은 66만 쌍을 외운 0.8B 40.2%, 거기에 읽는 0.8B를 붙이면 48.9%다. 두 번 돌려 48.6%와 49.2%이고, MeMo와의 차이는 +4.8점 [+0.9, +8.5]다. 같은 답을 Claude Haiku 5.5로 채점하면 +2.2점 [−1.7, +6.1], 채점 모델 없이 글자 맞춤으로 세면 +2.1점 [−1.5, +5.7]. MeMo의 1.5B와 적어도 같은 수준이고, 넘는다고는 말할 수 없다", "exp14-memo-musique.md"])
    D["musique"] = mu
    D["next"] = ["많이 바뀔 때 결과가 seed마다 갈리는 까닭을 찾는다. 전체의 몇 %가 바뀌면 처음부터 다시 학습하는 쪽이 나은지 잰다",
                 "MuSiQue의 행들을 원래의 채점(Gemini)으로 다시 채점한다. 채점 계정의 잔액이 떨어져 지금 값은 임시 채점이다. 답 기록은 저장돼 있다",
                 "여러 사실을 잇는 질문에 시험 문항의 정보 없이 답하게 한다. 문단 쌍마다 질문 4개를 만들어 외우게 한 첫 시험은 오르지 않았다. 쌍마다 질문을 수십 개로 늘리는 것과, 외우지 않고 두 문단을 함께 읽게 하는 것을 본다",
                 "여러 단계 질문을 올린다. 큰 LLM이 질문을 나눠 묻는 방식과 저장소에서 문장을 찾는 방식이 약하다",
                 "weight를 직접 고치는 방법(WISE, MEMOIR 등)과 같은 data에서 견준다. 지금은 논문의 숫자를 나란히 놓기만 했다",
                 "비용에 학습용 질문을 만드는 몫을 넣어 다시 센다. 지금의 14%는 학습 예시 수만 센 값이다",
                 "외우기를 다른 표현의 질문에서 60%까지 올린다. 그래야 외운 문장을 저장소에서 지울 수 있다"]
    return D


CSS = """:root { --bg:#f5f6f8; --panel:#fff; --ink:#0f1115; --ink2:#454b55; --muted:#868c96; --faint:#b9bec6; --line:#e6e8ec; --soft:#f2f3f6;
  --accent:#3b5bdb; --accent-bg:#edf1fd; --good:#12a26f; --good-bg:#e6f6ef; --bad:#d9483b; --bad-bg:#fcebe9; --warn:#c98208; --warn-bg:#fcf3e1;
  --s1:#2a78d6; --s2:#eb6834; --s3:#1baf7a; --r:16px; color-scheme: light; }
* { box-sizing:border-box; }
body { word-break:keep-all; overflow-wrap:anywhere; margin:0; background:var(--bg); color:var(--ink); font:14px/1.55 "Noto Sans KR", -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; -webkit-font-smoothing:antialiased; }
.wrap { max-width:1280px; margin:0 auto; padding-block:28px 56px; padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); }
header { display:flex; align-items:center; gap:20px; flex-wrap:wrap; margin-bottom:20px; }
header h1 { font-size:22px; font-weight:800; letter-spacing:-.03em; margin:0; }
header p { margin:2px 0 0; color:var(--muted); font-size:13px; }
.hr { margin-left:auto; display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
.pill { display:inline-flex; align-items:center; gap:6px; font-size:12.5px; font-weight:600; color:var(--ink2); background:var(--panel); border:1px solid var(--line); padding:5px 11px; border-radius:999px; }
.pill .dot { width:7px; height:7px; border-radius:50%; background:var(--good); box-shadow:0 0 0 3px var(--good-bg); }
.pb { font:inherit; font-size:12.5px; font-weight:700; color:var(--accent); background:var(--accent-bg); border:0; padding:5px 12px; border-radius:999px; cursor:pointer; }
.pb:focus-visible, .tabs button:focus-visible, .mx:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
.tabs { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:18px; }
.tabs button { font:inherit; font-size:13.5px; font-weight:700; color:var(--ink2); background:transparent; border:0; padding:7px 14px; border-radius:10px; cursor:pointer; }
.tabs button[aria-selected="true"] { background:var(--ink); color:var(--panel); }
.card { background:var(--panel); border:1px solid var(--line); border-radius:var(--r); min-width:0; }
.grid-top { display:grid; grid-template-columns:minmax(0, 360px) minmax(0, 1fr); gap:16px; margin-bottom:22px; }
.hero { padding:22px 24px; }
.eyebrow { font-size:12px; font-weight:700; color:var(--muted); }
.big { font-size:56px; font-weight:800; letter-spacing:-.05em; line-height:1; margin:12px 0 6px; font-variant-numeric:tabular-nums; }
.big small { font-size:18px; font-weight:700; margin-left:4px; }
.who { font-size:14px; font-weight:700; } .note { font-size:12.5px; color:var(--muted); margin-top:2px; }
.tiles { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-top:18px; }
.tile { background:var(--soft); border-radius:12px; padding:11px 13px; }
.tile .k { font-size:11.5px; color:var(--muted); font-weight:600; }
.tile .v { font-size:20px; font-weight:800; letter-spacing:-.02em; margin-top:2px; font-variant-numeric:tabular-nums; }
.tile .v small { font-size:12px; color:var(--muted); font-weight:600; }
.board { padding:20px 24px 18px; }
h2 { font-size:15px; font-weight:800; margin:0; letter-spacing:-.01em; }
.sub { font-size:12.5px; color:var(--muted); margin:3px 0 14px; }
.st { display:grid; grid-template-columns:minmax(0, 130px) 92px minmax(0, 150px) minmax(0, 1fr); gap:6px 14px; align-items:baseline; padding:9px 0; border-top:1px solid var(--line); }
.st:first-of-type { border-top:0; }
.st .nm { font-weight:700; } .st .val { font-weight:800; font-variant-numeric:tabular-nums; } .st .ds { color:var(--ink2); font-size:12.5px; }
.tg { font-weight:800; } .tg-ours { color:var(--accent); } .tg-paper { color:var(--muted); } .tg-mixed { color:var(--warn); }
.lg { font-size:12.5px; color:var(--ink2); margin:0 0 12px; line-height:1.7; }
.chip { display:inline-block; font-size:11.5px; font-weight:800; padding:1px 8px; border-radius:6px; white-space:nowrap; }
.chip.ok { color:var(--good); background:var(--good-bg); } .chip.part { color:var(--warn); background:var(--warn-bg); } .chip.no { color:var(--bad); background:var(--bad-bg); } .chip.base { color:var(--ink2); background:var(--soft); }
.sec { padding:20px 24px; margin-bottom:16px; }
.two { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:16px; }
.bars { display:grid; grid-template-columns:minmax(0, 220px) minmax(0, 1fr) 56px; gap:9px 12px; align-items:center; }
.bars .nm { font-size:13px; font-weight:600; } .bars .v { font-size:13px; font-weight:800; text-align:right; font-variant-numeric:tabular-nums; }
.bar { position:relative; height:12px; background:var(--soft); border-radius:6px; }
.bar .f { position:absolute; inset:0 auto 0 0; border-radius:6px; background:var(--s1); }
.bar .f.o { background:var(--s2); } .bar .f.g { background:var(--s3); }
.bar .ref { position:absolute; top:-4px; bottom:-4px; width:0; border-left:2px dotted var(--ink2); }
.legend { display:flex; gap:16px; flex-wrap:wrap; font-size:11.5px; color:var(--ink2); margin-top:12px; }
.legend i { display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:5px; vertical-align:-1px; }
.tw { overflow-x:auto; }
table { border-collapse:collapse; width:100%; font-size:13px; }
th { text-align:left; font-size:11.5px; color:var(--muted); font-weight:700; padding:6px 10px; border-bottom:1px solid var(--line); white-space:nowrap; }
td { padding:8px 10px; border-bottom:1px solid var(--line); vertical-align:top; }
td.n { font-variant-numeric:tabular-nums; font-weight:700; white-space:nowrap; }
td .ver { font-weight:800; color:var(--accent); background:var(--accent-bg); padding:1px 8px; border-radius:6px; font-variant-numeric:tabular-nums; }
ol.next { margin:0; padding-left:20px; } ol.next li { margin:6px 0; }
svg text { font-family:inherit; }
.modal { position:fixed; inset:0; background:rgba(15,17,21,.45); display:flex; align-items:flex-start; justify-content:center; padding:6vh 16px; z-index:20; }
.mbox { background:var(--panel); border-radius:var(--r); max-width:720px; width:100%; padding:26px 28px; position:relative; max-height:86vh; overflow:auto; }
.mx { position:absolute; top:10px; right:12px; border:0; background:transparent; font-size:22px; cursor:pointer; color:var(--muted); }
.mbox p { margin:10px 0; }
@media (max-width:860px) { .grid-top, .two { grid-template-columns:minmax(0, 1fr); } .st { grid-template-columns:minmax(0, 1fr) auto; } .st .ds { grid-column:1 / -1; } .bars { grid-template-columns:minmax(0, 120px) minmax(0, 1fr) 50px; } .big { font-size:44px; } }
.lead { font-size:14.5px; line-height:1.7; margin:0 0 14px; max-width:86ch; }
.steps { display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:12px; }
.step { background:var(--soft); border-radius:12px; padding:13px 15px; min-width:0; }
.step .t { font-weight:800; font-size:13.5px; } .step .d { font-size:13px; color:var(--ink2); margin-top:4px; }
.step .e { font-size:12.5px; margin-top:9px; padding-top:9px; border-top:1px dashed var(--faint); }
.step .e q { quotes:none; font-style:italic; }
.find { display:grid; grid-template-columns:58px minmax(0, 1fr); gap:2px 12px; padding:11px 0; border-top:1px solid var(--line); align-items:baseline; }
.find:first-of-type { border-top:0; padding-top:2px; }
.find .t { font-weight:800; font-size:14px; } .find .b { color:var(--ink2); font-size:13px; margin-top:2px; max-width:96ch; }
.dir { display:block; font-size:11px; font-weight:600; color:var(--muted); }
td.us, th.us { background:var(--accent-bg); }
.job { display:grid; grid-template-columns:minmax(0, 1fr) minmax(0, 1.2fr); gap:6px 28px; padding:14px 0; border-top:1px solid var(--line); }
.job:first-of-type { border-top:0; }
.job .nm { font-weight:800; font-size:14px; } .job .nm .chip { margin-left:8px; vertical-align:1px; }
.job .wh { color:var(--ink2); font-size:13px; margin-top:4px; }
.job .mv { display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; }
.job .val { font-size:20px; font-weight:800; letter-spacing:-.02em; font-variant-numeric:tabular-nums; }
.job .ms { font-size:12.5px; color:var(--muted); font-weight:600; } .job .rf { font-size:13px; color:var(--ink2); margin-top:4px; }
dl.gl { display:grid; grid-template-columns:minmax(0, 170px) minmax(0, 1fr); gap:9px 18px; margin:0; font-size:13px; }
dl.gl dt { font-weight:800; } dl.gl dd { margin:0; color:var(--ink2); }
.exbox { background:var(--soft); border-radius:10px; padding:10px 14px; font-size:13px; line-height:1.7; margin-bottom:10px; }
.exbox .m { color:var(--muted); }
@media (max-width:860px) { .steps, .job { grid-template-columns:minmax(0, 1fr); } dl.gl { grid-template-columns:minmax(0, 1fr); gap:2px 0; } dl.gl dd { margin-bottom:9px; } .find { grid-template-columns:minmax(0, 1fr); } }
"""

BODY = """
<div class="wrap">
  <header>
    <div>
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h1>Correctable Memory as a Model</h1><button class="pb" id="sit" type="button">세 줄 요약</button></div>
      <p>큰 LLM의 기억 노릇을 하는 작은 모델이, 이미 외운 사실이 바뀌었을 때 처음부터 다시 학습하지 않고 고칠 수 있는가</p>
    </div>
    <div class="hr" id="pills"></div>
  </header>
  <nav class="tabs" id="tabs" role="tablist" aria-label="연구 대시보드"></nav>
  <div id="panes"></div>
</div>
<div class="modal" id="modal" hidden><div class="mbox" role="dialog" aria-label="세 줄 요약"><button class="mx" id="mx" type="button" aria-label="닫기">×</button><div id="mbody"></div></div></div>
"""

JS = r"""
const D = __DATA__;
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
// 이름 앞의 (ours) (paper) (mixed)를 굵게 칠한다. 글자는 그대로 둔다
const tn = (s) => esc(s).replace(/^\((ours|paper|mixed)\)/, '<b class="tg tg-$1">($1)</b>');
const LEGEND = `<p class="lg"><b class="tg tg-ours">(ours)</b> 우리 방법 &nbsp;·&nbsp; <b class="tg tg-paper">(paper)</b> 기존 방법. 논문에 실린 숫자이거나, 기존 방법을 우리가 다시 돌린 것 &nbsp;·&nbsp; <b class="tg tg-mixed">(mixed)</b> 우리 것에 기존 방법을 섞은 것. 새로움이 적다</p>`;
const VC = {"통과":"ok", "일부 통과":"part", "기준 미달":"no", "음성":"no", "기준선":"base", "진행 중":"base"};
const NS = {"6K": 455, "32K": 2310, "64K": 4580, "262K": 18332};
const bar = (v, cls, ref) => `<div class="bar" title="${v}%"><div class="f ${cls||""}" style="width:${Math.max(0, Math.min(100, v))}%"></div>${ref!=null?`<div class="ref" style="left:${ref}%" title="문장을 보여 줬을 때 ${ref}%"></div>`:""}</div>`;
const pct = (v) => v == null ? "–" : v + "%";

function intro() {
  return `<div class="card sec"><h2>무엇을 하는 연구인가</h2><div class="sub">예시 하나로 처음부터</div>
    <p class="lead">작은 모델 하나(Qwen3.5-0.8B)가 큰 LLM의 기억 노릇을 한다. 큰 LLM이 물으면 이 모델이 답한다. 이 모델이 문서의 내용을 답할 수 있게 되는 길은 둘이다. 문장을 목록에 <b>저장</b>해 두고 찾아 읽거나, 문장을 학습해서 <b>외운다</b>. 연구가 묻는 것은 그다음이다. <b>외운 사실의 값이 나중에 바뀌면, 처음부터 다시 학습하지 않고 고칠 수 있는가.</b> 큰 LLM은 주어진 것으로 두고 건드리지 않는다.</p>
    <div class="steps">
      <div class="step"><div class="t">1. 저장한다 (학습 없음)</div><div class="d">문서의 문장을 글 그대로 목록에 넣어 둔다. 이 목록이 저장소다. 질문이 오면 관련 문장을 찾아 읽고 답한다.</div>
        <div class="e">저장소에 <q>…the event's purpose was to commemorate <b>the fall of the Berlin Wall</b>.</q>가 들어간다.</div></div>
      <div class="step"><div class="t">2. 외운다 (학습)</div><div class="d">저장한 문장으로 질문과 답을 만들어 모델을 학습시킨다. 이제 문장을 보여 주지 않아도 답한다.</div>
        <div class="e"><q>What event is being commemorated?</q>라고 문장 없이 물으면 <b>the fall of the Berlin Wall</b>이라고 답한다.</div></div>
      <div class="step"><div class="t">3. 고친다 (짧은 추가 학습)</div><div class="d">값이 바뀐 문장이 새로 온다. 이것이 정정이다. 바뀐 사실에 옛 사실의 복습을 섞어 짧게 학습한다.</div>
        <div class="e">새 문장은 <q>…commemorate <b>the signing of the Magna Carta</b>.</q>다. 같은 질문에 이제 이 값으로 답해야 한다.</div></div>
    </div></div>`;
}

function findings() {
  return `<div class="card sec"><h2>지금까지의 결론</h2><div class="sub">된 것, 한계가 보인 것, 약한 것, 못 하는 것 순서</div>
    ${D.findings.map((f) => `<div class="find"><div><span class="chip ${f.state}">${esc(f.chip)}</span></div><div><div class="t">${esc(f.t)}</div><div class="b">${esc(f.b)}</div></div></div>`).join("")}</div>`;
}

function core() {
  const rows = D.corr[0].rows, col = (k) => rows.find((r) => r.key === k) || {};
  const cols = [["M1", "고치기 전"], ["corr_only", "바뀐 사실만<br>추가 학습"], ["corr_replay", "바뀐 사실 + 옛 사실 복습<br>(이 연구의 방법)"], ["refresh", "처음부터 전부<br>다시 학습"]];
  const line = (label, dir, f) => `<tr><td style="font-weight:700">${label}<span class="dir">${dir}</span></td>${cols.map(([k]) => `<td class="n${k === "corr_replay" ? " us" : ""}" style="text-align:right">${f(col(k))}</td>`).join("")}</tr>`;
  const h = D.hero;
  return `<div class="card sec"><h2>핵심 실험: 외운 사실 201개의 값이 바뀌었을 때</h2>
    <div class="sub">모델이 사실 2,000개쯤을 외운 상태에서 그 가운데 201개의 값을 바꿨다. 아래는 네 가지 경우에 같은 질문을 문장 없이 물은 결과다</div>
    <div class="tw"><table><thead><tr><th>잰 것</th>${cols.map(([k, n]) => `<th class="${k === "corr_replay" ? "us" : ""}" style="text-align:right;white-space:normal">${n}</th>`).join("")}</tr></thead><tbody>
      ${line("바뀐 사실에 새 값으로 답한 비율", "높을수록 좋다", (r) => pct(r.new))}
      ${line("바뀐 사실에 옛 값으로 답한 비율", "낮을수록 좋다", (r) => pct(r.old))}
      ${line("바꾸지 않은 사실의 정답률", "고치기 전보다 떨어지면 나쁘다", (r) => pct(r.kept))}
      ${line("든 학습량", "적을수록 싸다", (r) => r.ex ? `${r.ex.toLocaleString()}개 · ${r.sec}초` : "–")}
    </tbody></table></div>
    <p style="font-size:13.5px;line-height:1.65;margin:14px 0 0;max-width:96ch"><b>읽는 법.</b> 파란 칸이 이 연구의 방법이다. 처음부터 다시 학습한 것과 4점 안에서 같은 결과를 학습량 ${h.cost}%로 얻었다. 복습을 빼고 바뀐 사실만 학습하면 새 값은 잘 답하지만, 바꾸지 않은 사실의 정답률이 ${h.kept0}%에서 ${h.kept_only}%로 15점 내린다.</p>
    <p style="font-size:13px;line-height:1.65;margin:8px 0 0;max-width:96ch;color:var(--ink2)"><b style="color:var(--ink)">이 표의 한계.</b> 시험 질문은 9B가 만든 것이다. 학습에 쓴 질문과 표현은 다르지만 만든 모델이 같다. 남이 쓴 질문(MuSiQue의 원래 질문)으로 같은 것을 재 보려 했지만 제대로 재지 못했다. 맞는 문항이 55개뿐이고, 읽어 보니 그 가운데 여럿이 우리가 바꾼 것과 다른 사실을 묻고 있었다. 남이 쓴 질문으로 한 확인은 아래의 공개 벤치마크가 대신한다. 학습량에는 학습용 질문을 만드는 비용이 들어 있지 않다.</p></div>`;
}

function jobs() {
  return `<div class="card sec"><h2>기억 모델이 하는 일마다 어디까지 됐나</h2><div class="sub">일마다 재는 것이 다르다. 숫자가 무엇을 잰 것인지는 숫자 옆에 적었다. 문서는 MuSiQue 300문항에 딸린 문장 18,091개다</div>
    ${D.stages.map((s) => `<div class="job"><div><div class="nm">${esc(s.name)}<span class="chip ${s.state}">${esc(s.chip)}</span></div><div class="wh">${esc(s.what)}</div></div>
      <div><div class="mv"><span class="val">${esc(s.val)}</span><span class="ms">${esc(s.measure)}</span></div><div class="rf">${esc(s.ref)}</div></div></div>`).join("")}</div>`;
}

function benchIntro() {
  return `<p style="margin:0 0 10px;font-size:13.5px;line-height:1.6;max-width:96ch">MemoryAgentBench의 FactConsolidation 과제다. 번호가 붙은 사실 문장의 목록을 기억시킨다. 같은 사실의 값이 뒤 번호에서 바뀌고, 질문은 바뀐 뒤의 값을 묻는다.</p>
    <div class="exbox">
      <div><span class="m">216번</span> basketball was created in the country of <b>United States of America</b>.</div>
      <div><span class="m">348번</span> basketball was created in the country of <b>Soviet Union</b>. <span class="m">← 뒤 번호가 맞는 값</span></div>
      <div style="margin-top:4px"><span class="m">한 단계 질문</span> Which country was basketball created in? <span class="m">정답</span> Soviet Union</div>
      <div><span class="m">여러 단계 질문</span> 사실 둘에서 넷을 이어야 답이 나온다. 예: 어떤 선수가 하는 운동이 생긴 나라의 수도</div>
    </div>
    <p style="margin:0;font-size:13px;line-height:1.6;color:var(--ink2);max-width:96ch"><b style="color:var(--ink)">6K, 32K, 64K, 262K</b>는 목록의 길이(token 수)다. 문장으로는 455개, 2,310개, 4,580개, 18,332개이고 그 가운데 3분의 1쯤이 뒤에서 값이 바뀐다. 길수록 어렵다. 벤치마크를 낸 원 논문의 본 표는 가장 긴 262K를 쓴다. <b style="color:var(--ink)">퍼센트</b>는 길이마다 100문항 가운데 맞힌 비율이다. 6K는 지시문을 정하는 데 쓴 길이라 성적으로 치지 않는다.</p>`;
}

function benchCard() {
  const B = D.bsum; if (!B || B.store[0][1] == null) return "";
  const SZ = ["6K", "32K", "64K", "262K"], f = (v) => v == null ? "–" : v.toFixed(0);
  const lastOf = (m) => { let k = -1; m[0].forEach((v, i) => { if (v != null && m[1][i] != null && i > 0) k = i; }); return k; };
  const pair = (a, b) => `<div class="v" style="font-size:17px"><span style="font-size:11.5px;font-weight:600;color:var(--muted)">한 단계</span> ${a}<small>%</small> <span style="font-size:11.5px;font-weight:600;color:var(--muted);margin-left:6px">여러 단계</span> ${b}<small>%</small></div>`;
  const tile = (k, m, i) => `<div class="tile"><div class="k">${tn(k)}</div>${pair(f(m[0][i]), f(m[1][i]))}<div class="k" style="margin-top:2px">문장 ${NS[SZ[i]].toLocaleString()}개 목록 (${SZ[i]})</div></div>`;
  const ks = lastOf(B.store), ke = lastOf(B["sleep-end-closed"]), ki = lastOf(B["sleep-inc-closed"]);
  let t = tile("(ours) 저장만: 학습 없이 저장소에 넣고 찾아 읽음", B.store, ks);
  if (ke > 0) t += tile("(ours) 외우기: 목록을 학습한 뒤 목록 없이 답함", B["sleep-end-closed"], ke);
  if (ki > 0) t += tile("(ours) 나눠 외우기: 외운 사실의 값이 도중에 바뀌면 고침", B["sleep-inc-closed"], ki);
  t += `<div class="tile"><div class="k">${tn("(paper) 벤치마크 원 논문 표의 최고: GPT-5-mini가 목록 전체를 읽음")}</div>${pair(78, 28)}<div class="k" style="margin-top:2px">문장 18,332개 목록 (262K)</div></div>`;
  t += `<div class="tile"><div class="k">${tn("(paper) 그 뒤에 나온 논문의 최고: CMC (preprint)")}</div>${pair(95, 61)}<div class="k" style="margin-top:2px">문장 18,332개 목록 (262K)</div></div>`;
  const run = D.running && D.running.length ? `<p style="margin:12px 0 0;font-size:12.5px;color:var(--ink2)"><span class="chip part">지금 도는 실험</span> ${D.running.map(esc).join(" · ")}</p>` : "";
  return `<div class="card sec"><h2>공개 벤치마크에서 기존 방법과 견주면</h2><div class="sub">2026-12-01 새벽에 추가했다. 모든 길이와 방법의 표는 "기존 방법과 비교" 탭에 있다</div>${LEGEND}${benchIntro()}
    <div class="tiles" style="grid-template-columns:repeat(auto-fit,minmax(240px,1fr))">${t}</div>
    <p style="font-size:13px;color:var(--ink2);margin:12px 0 0;max-width:96ch">칸마다 목록의 길이가 다르니 같은 길이끼리만 견줘야 한다. 나눠 외우기는 아직 가장 긴 목록까지 돌리지 못했다. 여러 단계 질문의 점수에는 큰 LLM(9B)이 질문을 얼마나 잘 나눠 묻는지도 섞여 있다.</p>${run}</div>`;
}

function glossary() {
  return `<div class="card sec"><h2>이 페이지에서 쓰는 말</h2><div class="sub">연구하면서 붙인 이름이 섞여 있어서 뜻을 적어 둔다</div>
    <dl class="gl">${D.glossary.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}</dl></div>`;
}

function overview() {
  return intro() + findings() + core() + jobs() + benchCard() + glossary() +
    `<div class="card sec"><h2>다음에 할 것</h2><div class="sub">위에서부터 먼저</div><ol class="next">${D.next.map((x) => `<li>${esc(x)}</li>`).join("")}</ol></div>`;
}

function exps() {
  return `<div class="card sec"><h2>실험 ${D.exps.length}개</h2><div class="sub">2026-11-30 16:27 KST부터. 판정은 결과를 보기 전에 적어 둔 기준을 넘었는지다. "문장 없이"는 문장을 보여 주지 않고 외운 것만으로 답하게 했다는 뜻이다. 문서는 repo의 docs 폴더에 있다</div>
    <div class="tw"><table><thead><tr><th>번호</th><th>물은 것</th><th>판정</th><th>나온 것</th><th>문서</th></tr></thead><tbody>
    ${D.exps.map((e) => `<tr><td class="n"><span class="ver">${esc(e[0])}</span></td><td>${esc(e[1])}</td><td><span class="chip ${VC[e[2]]}">${esc(e[2])}</span></td><td>${esc(e[3])}</td><td style="color:var(--muted);font-size:12px">${esc(e[4])}</td></tr>`).join("")}
    </tbody></table></div></div>`;
}

function lineChart(title, key, sub) {
  const S = D.scale, W = 520, H = 250, L = 44, R = 118, T = 16, B = 34;
  const x = (s) => L + (W - L - R) * s / 5, y = (v) => T + (H - T - B) * (1 - v / 100);
  let o = `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="${esc(title)}">`;
  for (const t of [0, 25, 50, 75, 100]) o += `<line x1="${L}" y1="${y(t)}" x2="${W - R}" y2="${y(t)}" stroke="#e6e8ec" stroke-width="1"/><text x="${L - 8}" y="${y(t) + 4}" font-size="11" text-anchor="end" fill="#868c96">${t}%</text>`;
  for (let s = 0; s <= 5; s++) o += `<text x="${x(s)}" y="${H - 12}" font-size="11" text-anchor="middle" fill="#868c96">${s === 0 ? "시작" : s * 200 + "개"}</text>`;
  const line = (rows, color, label, dash) => {
    const pts = rows.filter((r) => r[key] != null).map((r) => [x(r.sleep), y(r[key]), r]);
    if (!pts.length) return "";
    let s = pts.length > 1 ? `<polyline points="${pts.map((p) => p[0] + "," + p[1]).join(" ")}" fill="none" stroke="${color}" stroke-width="2" ${dash ? 'stroke-dasharray="4 3"' : ""}/>` : "";
    s += pts.map((p) => `<circle cx="${p[0]}" cy="${p[1]}" r="4.5" fill="${color}" stroke="#fff" stroke-width="2"><title>${label}: ${p[2].sleep * 200}개를 고친 뒤 ${p[2][key]}%</title></circle>`).join("");
    return s;
  };
  if (S.noreplay) o += line(S.noreplay, "#eb6834", "복습 없음");
  for (const k of ["replay_s1", "replay_s2"]) if (S[k]) o += line(S[k], "#2a78d6", "복습 있음, 다른 seed", true);
  if (S.replay) o += line(S.replay, "#2a78d6", "복습 있음");
  const last = (rows) => rows.filter((r) => r[key] != null).slice(-1)[0];
  const ends = [];
  if (S.replay) ends.push([last(S.replay), "복습 있음"]);
  if (S.noreplay) ends.push([last(S.noreplay), "복습 없음"]);
  if (S.refresh) { const r = last(S.refresh); o += `<rect x="${x(5) - 5}" y="${y(r[key]) - 5}" width="10" height="10" fill="#1baf7a" stroke="#fff" stroke-width="2" transform="rotate(45 ${x(5)} ${y(r[key])})"><title>처음부터 다시 학습: ${r[key]}%</title></rect>`; ends.push([r, "다시 학습"]); }
  ends.sort((a, b) => b[0][key] - a[0][key]);
  let py = -99;
  for (const [r, lab] of ends) { let yy = y(r[key]) + 4; if (yy - py < 13) yy = py + 13; py = yy; o += `<text x="${x(5) + 10}" y="${yy}" font-size="11.5" fill="#0f1115">${lab} ${r[key]}%</text>`; }
  return `<div class="card sec"><h2>${esc(title)}</h2><div class="sub">${esc(sub)}</div>${o}</svg>
    <div class="legend"><span><i style="background:#2a78d6"></i>옛 사실 복습을 섞어 고침 (점선은 seed만 바꾼 반복)</span><span><i style="background:#eb6834"></i>복습 없이 고침</span><span><i style="background:#1baf7a"></i>처음부터 다시 학습</span></div></div>`;
}

function perf() {
  const sl = `<div class="card sec"><h2>외우기: 학습 방법을 고쳐 가며</h2><div class="sub">학습을 마친 뒤 문장을 보여 주지 않고 물었을 때의 정답률. 높을수록 좋다. 질문은 학습에 쓰지 않은 MuSiQue의 원래 질문이다. 점선은 같은 질문에 문장을 보여 줬을 때의 ${D.read_ref}%이고, 외우기가 닿아야 할 선이다. 아래로 갈수록 방법을 하나씩 더했다</div>
    <div class="bars">${D.sleeps.map((s) => `<div class="nm">${esc(s.name)}</div>${bar(s.closed, "", D.read_ref)}<div class="v">${s.closed}%</div>`).join("")}</div></div>`;
  const rd = `<div class="card sec"><h2>학습한 뒤에도 문장을 보고 답할 수 있는가</h2><div class="sub">외우지 않은 문장을 prompt에 보여 주고 물었을 때의 정답률. 높을수록 좋다. 학습 전은 68.0%다. 학습이 이 능력을 깎으면 저장소에서 찾아 읽는 길을 못 쓰게 된다. 질문과 답만 학습했을 때 크게 깎였고, 문장을 보고 답하는 예시를 섞어 되돌렸다</div>
    <div class="bars">${D.sleeps.map((s) => `<div class="nm">${esc(s.name)}</div>${bar(s.read, "g")}<div class="v">${s.read}%</div>`).join("")}</div></div>`;
  const co = `<div class="card sec"><h2>외운 사실의 값이 바뀌었을 때 고치기</h2><div class="sub">값을 바꾼 사실 201개 가운데 150개와, 바꾸지 않은 사실 600개로 쟀다. 문장 없이 묻는다. 처음 외울 때의 학습 방법을 셋으로 바꿔 되풀이했다. 파란 줄이 이 연구의 방법이다</div>
    <div class="tw"><table><thead><tr><th>처음 외울 때</th><th>경우</th><th>새 값으로 답함<span class="dir">높을수록 좋다</span></th><th>옛 값으로 답함<span class="dir">낮을수록 좋다</span></th><th>바꾸지 않은 사실<span class="dir">떨어지면 나쁘다</span></th><th>외우지 않은 문장을<br>보여 줬을 때</th><th>학습 예시 수</th></tr></thead><tbody>
    ${D.corr.map((c) => c.rows.map((r, i) => `<tr${r.key === "corr_replay" ? ' style="background:var(--accent-bg)"' : ""}>${i === 0 ? `<td rowspan="${c.rows.length}" style="font-weight:700;background:var(--panel)">${esc(c.suite)}</td>` : ""}<td>${tn(r.name)}</td><td class="n">${r.new}%</td><td class="n">${r.old}%</td><td class="n">${r.kept}%</td><td class="n">${r.read == null ? "" : r.read + "%"}</td><td class="n">${r.ex ? r.ex.toLocaleString() : ""}</td></tr>`).join("")).join("")}
    </tbody></table></div></div>`;
  const sc = `<div class="two">${lineChart("값이 바뀌는 사실을 1,000개까지 늘리면: 바뀐 사실에 새 값으로 답한 비율", "new", "가로는 그때까지 값을 바꾼 사실 수다. 사실 2,109개 가운데 200개씩 다섯 번에 나눠 고쳤다. 높을수록 좋다")}${lineChart("같은 실험에서: 한 번도 바꾸지 않은 사실의 정답률", "never", "바꾸지 않은 사실 300개. 시작은 97.0%다. 내려가면 고치는 학습이 다른 기억을 망가뜨린 것이다")}</div>`;
  const rt = D.route.corr_replay ? `<div class="two"><div class="card sec"><h2>답할 때 외운 것과 저장소 가운데 고르기</h2><div class="sub">고친 뒤의 모델, 질문 1,361개의 정답률. 외운 사실과 외우지 않은 사실이 섞여 있다. 모델이 답의 첫 token에 준 확률이 95%를 넘을 때만 외운 답을 쓴다</div>
    <div class="bars">${[["늘 외운 것으로 답함", "weights_only"], ["늘 저장소에서 찾아 읽음", "store_only"], ["확신할 때만 외운 답을 씀", "routed"], ["둘 중 하나라도 맞음 (완벽히 골랐을 때)", "either"]].map(([n, k]) => `<div class="nm">${n}</div>${bar(D.route.corr_replay.all[k])}<div class="v">${D.route.corr_replay.all[k]}%</div>`).join("")}</div></div>
    <div class="card sec"><h2>여러 단계 질문 (MuSiQue)</h2><div class="sub">사실 둘에서 넷을 이어야 하는 질문 200개의 정답률. 기억 모델에 한 단계씩 차례로 묻고 앞의 답을 다음 질문에 넣는다. 맨 위가 상한이다</div>
    <div class="bars">${D.hop.map((r) => `<div class="nm">${tn(r.name)}</div>${bar(r.final, "o")}<div class="v">${r.final}%</div>`).join("")}</div></div></div>` : "";
  const note = `<div class="card sec" style="padding-bottom:6px"><p class="lg" style="margin:0 0 6px">이 탭의 그림은 모두 <b class="tg tg-ours">(ours)</b>, 곧 우리 방법을 고쳐 가며 잰 것이다. 기존 방법과 나란히 놓은 값은 "기존 방법과 비교" 탭에 있다.</p></div>`;
  return note + co + sc + sl + rd + rt;
}

function paper() {
  return `<div class="card sec"><h2>논문이 되려면</h2><div class="sub">"지금"은 이 연구의 값, "견줄 값"은 다른 논문의 표에서 읽은 값이다. 출처는 repo의 docs/prior-numbers.md에 있다. 어느 선이면 논문이 되는지는 내 판단이다</div>
    <div class="tw"><table><thead><tr><th>무엇을</th><th>지금</th><th>논문이 되려면</th><th>견줄 값</th></tr></thead><tbody>
    ${D.paper.map((r) => `<tr><td style="font-weight:700">${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td><td style="color:var(--ink2)">${esc(r[3])}</td></tr>`).join("")}
    </tbody></table></div>
    <p style="color:var(--ink2);font-size:13px;margin:14px 0 0;max-width:96ch">위 세 줄이 "외운 사실을 고칠 수 있다"는 주장을 받친다. 아래 두 줄은 "기억 자체가 너무 약하다"는 반박을 막는 최소선이다. 여기에 모델 둘 이상, 문서 묶음 둘 이상, seed 셋, 그리고 다른 방법과 같은 data에서 잰 비교가 더 필요하다.</p></div>`;
}

function compare() {
  const SZ = ["6K", "32K", "64K", "262K"];
  const cell = (v, best) => `<td class="n" style="text-align:right${v != null && v === best ? ";color:var(--accent)" : ""}">${v == null ? '<span style="color:var(--muted);font-weight:400">–</span>' : v.toFixed(0)}</td>`;
  const all = D.bench.flatMap((g) => g.rows);
  const best = (t, i) => Math.max(...all.map((r) => r[t][i]).filter((v) => v != null));
  const bsh = SZ.map((_, i) => best("sh", i)), bmh = SZ.map((_, i) => best("mh", i));
  const body = D.bench.map((g) => `<tr><td colspan="10" style="background:var(--bg);font-weight:800;font-size:12.5px">${esc(g.name)} <span style="font-weight:400;color:var(--ink2)">· ${esc(g.note)}</span></td></tr>` +
    g.rows.map((r) => `<tr${g.ours ? ' style="background:var(--accent-bg)"' : ""}><td style="font-weight:${g.ours ? 700 : 500};min-width:230px">${tn(r.name)}</td><td style="color:var(--ink2);font-size:12px">${esc(r.model)}</td>${r.sh.map((v, i) => cell(v, bsh[i])).join("")}${r.mh.map((v, i) => cell(v, bmh[i])).join("")}</tr>`).join("")).join("");
  const tbl = `<div class="card sec"><h2>값이 바뀌는 사실을 묻는 공개 벤치마크</h2><div class="sub">무엇을 재는 과제인지부터</div>${benchIntro()}
    <h2 style="margin-top:22px">방법마다, 목록의 길이마다</h2>
    <div class="sub">칸은 100문항의 정답률(%)이고 높을수록 좋다. 답이 모델의 출력 안에 들어 있으면 맞다고 본다. 파란 숫자는 그 열의 최고값이다. –는 그 길이에서 보고되지 않았거나 아직 돌리지 않은 칸이다. "9B"는 Qwen3.5-9B, "0.8B"는 기억 모델인 Qwen3.5-0.8B다</div>
    <div class="tw"><table><thead><tr><th rowspan="2">방법</th><th rowspan="2">쓰는 모델</th><th colspan="4" style="text-align:center">한 단계 질문</th><th colspan="4" style="text-align:center">여러 단계 질문</th></tr>
    <tr>${SZ.concat(SZ).map((z) => `<th style="text-align:right">${z}<div style="font-weight:400;font-size:10.5px;color:var(--muted)">${NS[z].toLocaleString()}문장</div></th>`).join("")}</tr></thead><tbody>${body}</tbody></table></div>
    <p style="color:var(--ink2);font-size:13px;margin:14px 0 0;max-width:96ch"><b style="color:var(--ink)">견줄 때 조심할 것.</b> 원 논문과 뒤 논문의 값은 논문의 표에서 읽은 것이고, 쓰는 모델과 저장하는 단위가 우리와 다르다. 조건이 같은 비교는 아래 두 묶음("기존 방식을 우리 모델로 다시 돌린 것"과 "우리 방법") 사이에서만 된다. 여러 단계 질문의 점수에는 묻는 큰 LLM이 질문을 얼마나 잘 나누는지가 섞여 있다. 이 벤치마크는 문장이 정해진 틀로 만들어져 있어서, LLM 없이 틀을 읽는 규칙만으로도 높은 값이 나온다는 보고가 있다. 가장 긴 목록의 여러 단계 문항 3분의 1은 공개된 정답이 "가장 뒤 번호의 값"을 따라가서는 나오지 않는다는 보고도 있다(arXiv 2610.09193).</p></div>`;
  const pick = (key, t, i) => { const r = all.find((x) => x.key === key); return r ? r[t][i] : null; };
  const bars = (t, i, title) => {
    const rows = [["(paper) 원 논문 표의 최고 (GPT-5-mini)", t === "sh" ? 78.0 : 28.0, "g"], ["(paper) 그 뒤 논문의 최고 (CMC)", t === "sh" ? 95.0 : 61.0, "g"],
      ["(paper) 다시 돌린 기존 방식: 찾아 읽기 (9B)", pick("rag9", t, i), "o"], ["(paper) 다시 돌린 기존 방식: 나눠 묻고 찾아 읽기", pick("chain_rag", t, i), "o"],
      ["(ours) 저장만", pick("store", t, i), ""]].filter((r) => r[1] != null);
    return `<div class="card sec"><h2>${title}</h2><div class="sub">가장 긴 목록(문장 18,332개)에서 100문항의 정답률</div><div class="bars">${rows.map(([n, v, c]) => `<div class="nm">${tn(n)}</div>${bar(v, c)}<div class="v">${v.toFixed(0)}%</div>`).join("")}</div></div>`;
  };
  const has262 = pick("store", "sh", 3) != null || pick("rag9", "sh", 3) != null;
  const two = has262 ? `<div class="two">${bars("sh", 3, "가장 긴 목록에서: 한 단계 질문")}${bars("mh", 3, "가장 긴 목록에서: 여러 단계 질문")}</div>` : "";
  const g = D.gate ? Object.entries(D.gate).map(([k, v]) => `<tr><td class="n">${NS[k.toUpperCase()].toLocaleString()}개 (${k.toUpperCase()})</td><td class="n">${v.keys_with_two_facts.toLocaleString()}</td><td class="n">${(100 * v.pair_precision).toFixed(1)}%</td><td class="n">${(100 * v.pair_recall_in_cand).toFixed(1)}%</td><td class="n">${v.wrongly_dead}</td><td class="n">${v.wrongly_live}</td></tr>`).join("") : "";
  const gate = g ? `<div class="card sec"><h2>값이 바뀐 문장을 알아채기</h2><div class="sub">새 문장이 들어올 때, 앞에 들어온 문장 가운데 가까운 3개와 견줘 "이 문장이 저 옛 문장의 값을 바꾸는가"를 9B가 판정한다. 그렇다고 하면 옛 문장을 저장소에서 뺀다. 기억 모델(0.8B)에게 같은 판정을 시켰을 때는 거의 가려내지 못했다. 아래는 정답 짝에 비춘 값이다</div>
    <div class="tw"><table><thead><tr><th>목록의 문장 수</th><th>값이 바뀌는 사실</th><th>"바꾼다"고 한 것 가운데 맞은 비율</th><th>진짜 바뀐 것 가운데 찾은 비율</th><th>잘못 뺀 문장</th><th>빼지 못한 옛 문장</th></tr></thead><tbody>${g}</tbody></table></div></div>` : "";
  const ed = `<div class="card sec"><h2>weight를 직접 고치는 방법들과</h2><div class="sub">외운 사실을 고치는 다른 계열의 연구다. 아래는 ZsRE라는 data에서 사실 1,000개를 하나씩 차례로 고친 뒤의 값이고 논문의 표에서 읽었다. 1에 가까울수록 좋다. 우리 값과는 data, 모델 크기, 재는 방식이 달라서 나란히 놓을 수만 있다. 같은 data에서 잰 비교는 아직 없다</div>
    <div class="tw"><table><thead><tr><th>방법</th><th>모델</th><th>고친 그 질문</th><th>표현을 바꾼 질문</th><th>상관없는 질문</th><th>출처</th></tr></thead><tbody>
    ${D.edit.map((r) => `<tr><td style="font-weight:600">${tn(r[0])}</td><td style="color:var(--ink2)">${esc(r[1])}</td><td class="n">${r[2]}</td><td class="n">${r[3]}</td><td class="n">${r[4]}</td><td style="color:var(--muted);font-size:12px">${esc(r[5])}</td></tr>`).join("")}
    <tr style="background:var(--accent-bg)"><td style="font-weight:700">${tn("(ours) 201개를 복습과 함께 한 번에 고침")}</td><td style="color:var(--ink2)">Qwen3.5-0.8B</td><td class="n">재지 않음</td><td class="n">0.96</td><td class="n">바꾸지 않은 사실 0.90 → 0.88</td><td style="color:var(--muted);font-size:12px">실험 4, MuSiQue 문장</td></tr>
    <tr style="background:var(--accent-bg)"><td style="font-weight:700">${tn("(ours) 1,000개를 다섯 번에 나눠 고침")}</td><td style="color:var(--ink2)">Qwen3.5-0.8B</td><td class="n">재지 않음</td><td class="n">0.81 ~ 0.93</td><td class="n">바꾸지 않은 사실 0.97 → 0.88 ~ 0.95</td><td style="color:var(--muted);font-size:12px">실험 11, seed 셋</td></tr>
    </tbody></table></div>
    <p style="color:var(--ink2);font-size:13px;margin:14px 0 0;max-width:96ch">"상관없는 질문" 칸의 뜻이 다르다. WISE, MEMOIR, HoReN의 값은 상관없는 질문에 고치기 전과 같은 답을 내는 비율이라, 틀린 답이 그대로 틀려도 1이다. 우리 값은 바꾸지 않은 사실의 정답률이다. 또 위 논문들은 정답을 입력에 넣어 주고 다음 token을 맞히는지로 재고, 우리는 모델이 스스로 만든 답으로 잰다. 스스로 만든 답으로 재면 Llama-3-8B에 1,000개를 고친 뒤 AlphaEdit 0.19, WISE 0.04, GRACE 0.06이라는 보고가 있다(arXiv 2512.04753 Table 1).</p></div>`;
  const M = D.musique || {ours: [], repro: []};
  const hkt = (M.hk || []).length ? `<h2 style="margin-top:20px">묻는 모델을 Claude Haiku 5.5로 바꾸면</h2>
    <div class="sub">빨리 돌려 보는 용도로 묻는 모델을 Qwen2.5-32B에서 Claude Haiku 5.5로 바꿨다. 평가 코드와 문항(짝수 번째 500문항)은 같다. 여섯 행을 한꺼번에 돌려 58분이 걸렸다(32B로는 다섯 시간쯤). 채점도 Claude Haiku 5.5다. 높을수록 좋다. 논문의 조건이 아니므로 논문의 표와 나란히 놓으면 안 된다</div>
    <div class="tw"><table><thead><tr><th>기억 노릇을 하는 것</th><th>Haiku가 묻고 채점</th><th>글자 맞춤</th><th>MeMo 1.5B와의 차이 (95% 구간)</th><th>32B가 물었을 때 (같은 Haiku 채점)</th></tr></thead><tbody>
    ${M.hk.map((r) => `<tr${r.ref ? ' style="background:var(--accent-bg)"' : ""}><td style="font-weight:600">${tn(r.name)}</td><td class="n">${r.acc}%</td><td class="n">${r.em == null ? "" : r.em + "%"}</td><td class="n">${r.diff == null ? "기준" : (r.diff > 0 ? "+" : "") + r.diff + " (" + (r.lo > 0 ? "+" : "") + r.lo + " ~ " + (r.hi > 0 ? "+" : "") + r.hi + ")"}</td><td class="n">${r.q32 == null ? "없음" : r.q32 + "%"}</td></tr>`).join("")}
    </tbody></table></div>
    <p style="font-size:13px;color:var(--ink2);margin:10px 0 0;max-width:96ch">Haiku가 물으면 모든 행이 12~18점 오른다. 큰 차이의 순서는 32B가 물을 때와 같다. 기억이 없으면 26%로 35점 낮고, 찾아 읽기와 읽는 0.8B 행은 MeMo보다 10점쯤 낮으며, MeMo와 같은 자료를 쓴 두 행은 MeMo와 같은 수준이다. 작은 차이는 바뀐다. 32B가 물을 때 찾아 읽기보다 4~8점 높던 (mixed) 13만 쌍 행이 Haiku 아래서는 찾아 읽기와 같다. 그래서 Haiku로 돌린 결과는 5점이 넘는 차이의 방향을 보는 데만 쓴다. 행마다 한 번 돌린 값이다.</p>` : "";
  const trc = (M.trace || []).length ? `<h2 style="margin-top:20px">차이가 어디서 나는가: 기억이 답을 내놓았는가</h2>
    <div class="sub">위 실행들의 기록에서, 기억이 한 답 어디에든 최종 정답이 글자로 나온 문항을 셌다. 같은 500문항이다. "나왔을 때 정답률"은 그런 문항 가운데 묻는 모델이 끝까지 맞힌 비율이다. 정답률은 위 표와 같은 임시 채점(32B)의 값이다</div>
    <div class="tw"><table><thead><tr><th>기억 노릇을 하는 것</th><th>정답률</th><th>기억의 답에 정답이 나온 문항: 첫 물음에서</th><th>어느 물음에서든</th><th>나왔을 때 정답률</th><th>안 나왔을 때 정답률</th><th>문항당 물은 횟수</th></tr></thead><tbody>
    ${M.trace.map((r) => `<tr><td style="font-weight:600">${tn(r.name)}</td><td class="n">${r.acc}%</td><td class="n">${r.first}%</td><td class="n">${r.any}%</td><td class="n">${r.if_any}%</td><td class="n">${r.if_none}%</td><td class="n">${r.asks}</td></tr>`).join("")}
    </tbody></table></div>
    <p style="font-size:13px;color:var(--ink2);margin:10px 0 0;max-width:96ch">정답이 기억의 답에 나오기만 하면 묻는 모델이 끝까지 맞히는 비율은 우리 쪽이 MeMo보다 낮지 않다. 차이는 기억이 답을 한 번도 내놓지 못한 문항의 수에서 난다. 그런 문항에서 우리 쪽의 외운 모델은 모른다고 하지 않고 없는 이름을 지어내서 답하고, 묻는 모델은 그 이름을 따라가다 물음을 다 쓴다.</p>` : "";
  const rp = M.repro.length ? `<h2 style="margin-top:20px">논문과 같은 조건으로 다시 잰 것</h2>
    <div class="sub">MeMo의 공개 평가 코드를 그대로 썼다. Qwen2.5-32B가 묻고, Gemini-2.5-Flash-Lite가 채점한다. 논문의 값은 기억 모델 1.5B에서 42.90 ± 1.39, 14B에서 48.30 ± 1.25다. 반복마다의 정답률과 평균이다</div>
    <div class="tw"><table><thead><tr><th>기억 노릇을 하는 것</th><th>문항 수</th><th>반복마다의 정답률</th><th>평균</th></tr></thead><tbody>
    ${M.repro.map((r) => `<tr><td style="font-weight:600">${tn(r.name)}</td><td class="n">${r.nq.toLocaleString()}</td><td class="n">${r.runs.map((x) => x + "%").join(", ")}</td><td class="n">${r.mean}%</td></tr>`).join("")}
    </tbody></table></div>
    <h2 style="margin-top:20px">같은 500문항에서 MeMo 1.5B와</h2>
    <div class="sub">위와 같은 평가 코드로, 1,000문항 가운데 짝수 번째 500문항만 돌렸다. 높을수록 좋다. "차이"는 MeMo 1.5B(두 반복의 평균)에서 뺀 값이고, 구간은 문항을 다시 뽑아 구한 95% 구간이다. 구간이 0을 걸치면 어느 쪽이 높다고 말할 수 없다. 같은 것을 두 번 돌려도 4.5점이 달랐으므로 한 번만 돌린 행은 그만큼 흔들린다</div>
    <p style="font-size:13px;color:var(--ink2);margin:8px 0 10px;max-width:96ch"><span class="chip part">임시 채점</span> 10시 40분부터 채점에 쓰는 OpenRouter 계정의 잔액이 떨어져 Gemini로 채점할 수 없게 됐다. 그래서 이 표는 채점 모델만 Qwen2.5-32B로 바꿔 다시 채점한 값이다. 채점 지시문과 절차는 그대로다. Gemini 채점이 있는 세 실행으로 견주면 두 채점은 문항의 90~96%에서 같고, 32B 채점이 2.8~3.0점씩 높게 나온다. 마지막 칸이 Gemini로 채점한 값이다. 답 기록은 모두 저장해 두었으므로 잔액이 생기면 Gemini로 다시 채점한다. "Claude Haiku 5.5 채점" 칸은 같은 답 기록을 같은 지시문으로, 채점 모델만 Claude Haiku 5.5로 바꿔 채점한 값이다. 세 채점 가운데 가장 후하다. "글자 맞춤" 칸은 채점 모델 없이, 최종 답에 정답이 글자로 들어 있는 문항의 비율만 센 것이다. 채점 모델이 한쪽에 후한지 확인하려고 같이 적는다. 맨 윗줄(우리 쪽이 MeMo보다 높게 나온 행)의 차이는 32B 채점에서만 구간이 0을 넘고, Claude 채점과 글자 맞춤에서는 0을 걸친다</p>
    ${(M.pairs || []).length ? `<div class="tw"><table><thead><tr><th>기억 노릇을 하는 것</th><th>반복마다의 정답률 (32B 채점)</th><th>평균</th><th>MeMo 1.5B와의 차이</th><th>95% 구간</th><th>Claude Haiku 5.5 채점</th><th>그 차이와 구간</th><th>글자 맞춤으로 본 정답률</th><th>그 차이와 구간</th><th>Gemini 채점</th></tr></thead><tbody>
    ${M.pairs.map((r) => `<tr${r.ref ? ' style="background:var(--accent-bg)"' : ""}><td style="font-weight:600">${tn(r.name)}</td><td class="n">${r.runs.map((x) => x + "%").join(", ")}</td><td class="n">${r.ours}%</td><td class="n">${r.diff == null ? "기준" : (r.diff > 0 ? "+" : "") + r.diff}</td><td class="n">${r.diff == null ? "" : (r.lo > 0 ? "+" : "") + r.lo + " ~ " + (r.hi > 0 ? "+" : "") + r.hi}</td><td class="n">${r.cl == null ? "없음" : r.cl + "%"}</td><td class="n">${r.cl_diff == null ? "" : (r.cl_diff > 0 ? "+" : "") + r.cl_diff + " (" + (r.cl_lo > 0 ? "+" : "") + r.cl_lo + " ~ " + (r.cl_hi > 0 ? "+" : "") + r.cl_hi + ")"}</td><td class="n">${r.em}%</td><td class="n">${r.em_diff == null ? "" : (r.em_diff > 0 ? "+" : "") + r.em_diff + " (" + (r.em_lo > 0 ? "+" : "") + r.em_lo + " ~ " + (r.em_hi > 0 ? "+" : "") + r.em_hi + ")"}</td><td class="n">${r.gem == null ? "아직 없음" : r.gem + "%"}</td></tr>`).join("")}
    </tbody></table></div>` : `<p style="font-size:13px;color:var(--ink2);margin:10px 0 0"><span class="chip part">도는 중</span> 우리 쪽 첫 행이 돌고 있다.</p>`}
    <p style="font-size:13px;color:var(--ink2);margin:10px 0 0;max-width:96ch">우리 쪽 행은 시험 문항의 근거 묶음으로 만든 자료를 쓰지 않는다. 논문은 그 자료(문서를 엮은 53만 쌍)를 뺀 MeMo 1.5B가 24.17%라고 적었다. 같은 문항으로 잰 값은 아니다. 행은 한 줄씩 차례로 돌고 있어서 표가 늘어난다.</p>
    ${trc}${hkt}` : `<p style="font-size:13px;color:var(--ink2);margin:14px 0 0"><span class="chip part">도는 중</span> 논문과 같은 조건(Qwen2.5-32B가 묻고 Gemini가 채점)으로 MeMo의 값을 다시 얻는 실행이 돌고 있다. 끝나면 여기에 표가 생긴다.</p>`;
  const dr = M.direct ? `<h2 style="margin-top:20px">여러 사실을 이어야 하는 질문을 그대로 물었을 때</h2>
    <div class="sub">이번에는 나누지 않은 원래 질문을 기억에 한 번에 물었다. 예: "When was the person who Messi's goals in Copa del Rey compared to get signed by Barcelona?" 답 안에 최종 정답이 글자로 들어 있으면 맞다. 설계용 ${M.direct_n}문항이다. 높을수록 좋다</div>
    <div class="bars" style="grid-template-columns:minmax(0,330px) minmax(0,1fr) 56px">${M.direct.map((r) => `<div class="nm">${tn(r.name)}</div>${bar(r.acc, r.memo ? "g" : "")}<div class="v">${r.acc}%</div>`).join("")}</div>
    <p style="font-size:13px;color:var(--ink2);margin:10px 0 0;max-width:96ch">MeMo와 우리의 차이는 여기서 난다. 논문의 절차에서 Qwen2.5-32B는 첫 물음에 이런 질문을 그대로 던지는 일이 많고, MeMo의 기억 모델은 거기에 바로 답한다. 다시 잰 MeMo의 기록에서 정답 처리된 문항의 54~55%는 첫 물음의 답에 이미 최종 정답이 들어 있었다. MeMo는 이 능력을 문서 여러 개를 엮은 질문 53만 쌍으로 학습해서 얻었고, 그 53만 쌍은 시험 문항마다의 근거 문단끼리 묶어서 만든 것이다. 우리 쪽 모델은 문단 하나로 답할 수 있는 질문만 배웠다.</p>` : "";
  const mq = M.ours.length ? `<div class="card sec"><h2>MuSiQue에서 MeMo와 같은 문항으로</h2>
    <div class="sub">MeMo가 쓴 MuSiQue 문항이다. 사실 둘에서 넷을 이어야 답이 나온다. 예: "When was the person who Messi's goals in Copa del Rey compared to get signed by Barcelona?" 정답은 "June 1982". 문서는 문단 3,598개다. 아래는 그 가운데 200문항을 Qwen3.5-9B가 한 단계씩 나눠 묻게 하고, 정답이 답 안에 글자로 들어 있으면 맞다고 본 값이다. 높을수록 좋다. 가는 선은 95% 구간이다</div>
    <div class="bars" style="grid-template-columns:minmax(0,330px) minmax(0,1fr) 56px">${M.ours.map((r) => `<div class="nm">${tn(r.name)}</div><div class="bar" title="${r.acc}% (95% 구간 ${r.lo}~${r.hi})"><div class="f ${r.memo ? "g" : ""}" style="width:${r.acc}%"></div><div style="position:absolute;top:5px;height:2px;background:var(--ink);left:${r.lo}%;width:${r.hi - r.lo}%"></div></div><div class="v">${r.acc}%</div>`).join("")}</div>
    ${M.hops ? `<h2 style="margin-top:20px">한 단계씩 따로 물었을 때</h2>
    <div class="sub">위는 묻는 모델이 질문을 나눠 가며 끝까지 답한 정답률이고, 아래는 묻는 모델을 빼고 잰 것이다. MuSiQue에 딸린 정답 하위 질문 ${M.hops_n}개를 기억에 하나씩 물었다. 사실 하나를 묻는 질문이다. 정답이 답 안에 글자로 들어 있으면 맞다. 규칙을 정하는 데 쓴 설계용 문항이다</div>
    <div class="bars" style="grid-template-columns:minmax(0,330px) minmax(0,1fr) 56px">${M.hops.map((r) => `<div class="nm">${tn(r.name)}</div>${bar(r.acc, r.memo ? "g" : "")}<div class="v">${r.acc}%</div>`).join("")}</div>
    <p style="font-size:13px;color:var(--ink2);margin:10px 0 0;max-width:96ch">근거 문단은 80.5%가 찾아진다. 찾아져도 학습 전의 0.8B는 63%만 읽어 낸다. 읽도록 학습시킨 0.8B는 답을 할 때 83.5%가 맞지만 43%의 질문에 모른다고 한다. 그때 외운 모델의 답을 쓰면 합쳐서 61.0%다. 우리 쪽은 0.8B 둘이고 시험 문항의 정답 묶음을 쓰지 않았다. MeMo는 1.5B 하나이고 그 묶음으로 만든 data로 학습했다.</p>` : ""}
    ${dr}
    <p style="font-size:13px;color:var(--ink2);margin:14px 0 0;max-width:96ch"><b style="color:var(--ink)">읽는 법.</b> 초록 막대가 MeMo다. 맨 위의 200문항 막대는 우리 쪽에서 묻는 모델(9B)과 채점(글자 맞춤)을 따로 정해 잰 것이고, 논문과 같은 조건의 값은 맨 아래 표에 있다. 사실 하나를 묻는 질문에서는 우리 쪽이 MeMo와 같은 수준이고, 여러 사실을 이어야 하는 질문을 한 번에 물으면 MeMo가 20점 넘게 앞선다. MeMo의 학습 data 가운데 80%는 시험 문항의 근거 문단 묶음 안에서 만든 것이고, 그것을 빼면 논문의 값이 42.90에서 24.17로 내린다. 같은 66만 쌍을 0.8B에 외우게 하면 MeMo의 1.5B에 가까워지고, 문단을 찾아 읽는 0.8B를 앞에 두면 같거나 조금 높아진다(맨 아래 표). 시험 문항 정보 없이 문단 쌍을 골라 질문 1만 개를 만들어 외우게 한 시험에서는 오르지 않았다.</p>${rp}</div>` : "";
  const mm = mq + `<div class="card sec"><h2>작은 모델을 기억으로 쓰는 방법과: MeMo</h2><div class="sub">이 연구가 출발점으로 삼은 논문이다(arXiv 2605.15156). 묻는 큰 LLM(Qwen2.5-32B)은 그대로 두고, 기억 모델(Qwen2.5-14B)을 문서로 만든 질문과 답으로 학습시킨다. 아래는 그 논문 Table 2와 4의 MuSiQue 정답률이다. 1,000문항에 문서 5,296개이고 LLM이 채점한다. 우리의 MuSiQue 값(17%에서 22%)은 300문항, 0.8B 기억 모델, 큰 LLM 없이 잰 것이라 아직 견줄 수 없다. MeMo에는 외운 사실을 고치는 실험이 없다</div>
    <div class="bars">${D.memo.map(([n, v]) => `<div class="nm">${tn(n)}</div>${bar(parseFloat(v), "g")}<div class="v">${v}%</div>`).join("")}</div></div>`;
  const lg = `<div class="card sec" style="padding-bottom:6px"><h2>이름 앞의 꼬리표</h2>${LEGEND}</div>`;
  return lg + (mq ? (mm + tbl + two + gate + ed) : (tbl + two + gate + ed + mm));
}

const TABS = [["overview", "개요", overview], ["compare", "기존 방법과 비교", compare], ["experiments", "실험 목록", exps], ["metrics", "실험별 그림", perf], ["paper", "논문이 되려면", paper]];
function show(id) {
  const t = TABS.find((x) => x[0] === id) || TABS[0];
  $("#tabs").innerHTML = TABS.map((x) => `<button type="button" role="tab" aria-selected="${x[0] === t[0]}" data-t="${x[0]}">${x[1]}</button>`).join("");
  $("#panes").innerHTML = t[2]();
}
$("#tabs").addEventListener("click", (e) => { const b = e.target.closest("button[data-t]"); if (b) { show(b.dataset.t); try { location.hash = b.dataset.t; } catch (_) {} } });
window.addEventListener("hashchange", () => show(location.hash.slice(1)));
$("#pills").innerHTML = `${D.running && D.running.length ? `<span class="pill"><span class="dot"></span>지금 실험 ${D.running.length}개 도는 중</span>` : ""}<span class="pill">실험 ${D.exps.length}개</span><span class="pill">갱신 ${esc(D.updated)}</span>`;
$("#mbody").innerHTML = `<h2 style="font-size:18px">세 줄 요약</h2>
  <p><b>하려는 것.</b> 작은 모델이 큰 LLM의 기억 노릇을 한다. 문서를 저장해 두었다가 학습해서 외우고, 외운 사실이 나중에 바뀌면 처음부터 다시 학습하지 않고 고친다.</p>
  <p><b>된 것.</b> 외운 사실의 10%쯤이 바뀔 때는 된다. 짧은 추가 학습 뒤에 바뀐 사실의 ${D.hero.value}%에 새 값으로 답하고, 바꾸지 않은 사실은 2점만 내린다. 학습량은 처음부터 다시 학습하는 것의 ${D.hero.cost}%다.</p>
  <p><b>안 된 것.</b> 절반이 바뀌면 결과가 81%에서 93%로 흔들리고, 그때는 처음부터 다시 학습하는 쪽이 낫다. 외우기 자체도 약하다. 학습 때와 다른 표현으로 물으면 절반만 맞힌다. 공개 벤치마크에서는 원 논문의 표보다 높고 최고 기록보다 낮다.</p>
  <p style="color:var(--muted);font-size:12.5px">자세한 내용은 repo의 docs/poc-summary.md에 있다.</p>`;
$("#sit").addEventListener("click", () => { $("#modal").hidden = false; });
$("#mx").addEventListener("click", () => { $("#modal").hidden = true; });
$("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") $("#modal").hidden = true; });
show(location.hash.slice(1));
"""


def main():
    D = data()
    js = JS.replace("__DATA__", json.dumps(D, ensure_ascii=False))
    head = '<title>Correctable Memory 대시보드</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<style>' + CSS + "\n[hidden]{display:none!important}</style>\n"
    page = head + BODY + "<script>" + js + "</script>\n"
    os.makedirs(os.path.join(ROOT, "dashboard"), exist_ok=True)
    open(os.path.join(ROOT, "dashboard", "page.html"), "w", encoding="utf-8").write(page)
    full = ('<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            + head + "</head>\n<body>\n" + BODY + "<script>" + js + "</script>\n</body>\n</html>\n")
    open(os.path.join(ROOT, "dashboard", "index.html"), "w", encoding="utf-8").write(full)
    open(os.path.join(ROOT, "dashboard", "check.js"), "w", encoding="utf-8").write(js)
    print("wrote dashboard/index.html and dashboard/page.html", len(full))


if __name__ == "__main__":
    main()
