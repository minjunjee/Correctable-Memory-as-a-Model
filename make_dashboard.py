#!/usr/bin/env python
"""대시보드를 만든다. 숫자는 results/*.json에서 읽고, 글은 이 파일에 적는다.

dashboard/index.html : 그대로 열거나 다른 프로젝트의 대시보드처럼 올릴 수 있는 완전한 문서
dashboard/page.html  : 같은 내용에서 html, head, body 태그를 뺀 것 (Claude artifact로 올릴 때 쓴다)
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
    sleeps = [(k, name) for k, name in [("base", "잠 전"), ("qa", "질문과 답만"), ("qa_read_text", "+ 읽기 예시와 글"),
                                         ("final_readk", "+ 질문 고쳐 쓰기"), ("qa6_readk_text", "+ 사실마다 질문 6개"),
                                         ("qa10_readk_text", "+ 사실마다 질문 10개"), ("cov_readk_text", "+ 묻는 사실의 범위 넓히기")] if k in e3]
    D = {"sleeps": [{"name": n, "closed": p1(e3[k]["mq_closed_A"][0]), "read": p1(e3[k]["mq_note_B"][0])} for k, n in sleeps],
         "read_ref": p1(e3["base"]["mq_note_A"][0])}
    corr = []
    for suite, label in (("v1", "첫 잠: 실험 3의 잠"), ("v2", "첫 잠: 질문 고쳐 쓰기"), ("v3", "첫 잠: 사실마다 질문 6개")):
        m = e4[suite]
        rows = []
        for key, name in (("M1", "첫 잠 모델"), ("corr_only", "정정만"), ("corr_replay", "정정 + 재생"), ("refresh", "다시 읽기")):
            if key in m:
                x = m[key]
                rows.append({"name": name, "new": p1(x["fix_held_new"][0]), "old": p1(x["fix_held_old"][0]), "kept": p1(x["kept_held"][0]),
                             "read": p1(x["mq_read_B"][0]) if x.get("mq_read_B") else None,
                             "mq_new": p1(x["mq_closed_corrected_fact_new_value"][0]) if x.get("mq_closed_corrected_fact_new_value") else None,
                             "ex": x.get("train", {}).get("examples_seen")})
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
                (("wake_gold", "잠 전 모델에 근거 문단을 바로 줌"), ("wake_only", "잠 전 모델이 저장소에서 꺼내 읽음"),
                 ("sleep_only", "첫 잠 모델이 문장 없이 답함"), ("wheel", "첫 잠 모델이 weight와 저장소 가운데 고름")) if k in e10]
    D["updated"] = subprocess.run(["date", "+%Y-%m-%d %H:%M KST"], capture_output=True, text=True, env={**os.environ, "TZ": "Asia/Seoul"}).stdout.strip()
    c1 = e4["v1"]["corr_replay"]
    D["hero"] = {"value": p1(c1["fix_held_new"][0]), "old": p1(c1["fix_held_old"][0]),
                 "kept0": p1(e4["v1"]["M1"]["kept_held"][0]), "kept": p1(c1["kept_held"][0]),
                 "cost": round(100 * c1["train"]["examples_seen"] / e4["v1"]["refresh"]["train"]["examples_seen"]),
                 "mq": p1(e4["v3"]["corr_replay"]["mq_closed_corrected_fact_new_value"][0])}
    sc = scale.get("replay", [])
    g = lambda s, k: next((r[k] for r in sc if r["sleep"] == s), None)
    D["stages"] = [
        {"name": "깨어 있는 쓰기", "state": "part", "val": "41.0%", "desc": "전부 저장하고 5문장을 꺼내 읽히면 41.0%. 답이 든 문장을 바로 주면 65.1%. surprise로 골라 쓰기는 무작위보다 나쁘다"},
        {"name": "잠", "state": "part", "val": f"{D['sleeps'][-3]['closed']}%", "desc": "굳힌 사실을 따로 만든 질문으로, 문장 없이 물었을 때. 질문만으로 자면 24.1%, 질문을 손보면 47.4%. 같은 질문에 문장을 주면 62.2%"},
        {"name": "잠 뒤의 쓰기", "state": "ok", "val": "93.6%", "desc": "문장을 이미 아는 것, 값이 바뀐 것, 처음 보는 것으로 가른 비율. 첫 잠을 바꾼 모델에서는 96.9%"},
        {"name": "정정", "state": "ok", "val": f"{D['hero']['value']}%", "desc": "정정 201개를 재생과 함께 굳힌 뒤 문장 없이 새 값으로 답함. seed 셋, 첫 잠 모델 셋에서 93%에서 96%"},
        {"name": "정정의 규모", "state": "part", "val": "81~93%", "desc": "사실 2,109개 가운데 1,000개를 다섯 번에 나눠 고친 뒤 새 값으로 답함. seed 셋의 값이고 기준은 하나만 넘었다. 다시 학습하면 95.6%"},
        {"name": "질의", "state": "part", "val": f"{D['route']['corr_replay']['all']['routed']}%", "desc": "답의 확신으로 weight와 저장소를 고른 전체 정답률. 늘 저장소를 읽으면 56.1%. 여러 단계 질문은 17.5%"},
        {"name": "내보내기", "state": "no", "val": "아직", "desc": "굳었는지를 알려 주는 기준이 없다. 같은 모델이 바꿔 쓴 질문은 91%, 따로 만든 질문은 47%"},
    ]
    D["exps"] = [
        ["1", "학습 없이 저장소만으로 답하는가", "기준 미달", "전부 저장, 문장 평균 주소 29.4%. 근거 문단을 주면 65.1%. surprise로 골라 쓰면 무작위보다 2.2점 낮다", "exp1-wake-write.md"],
        ["1b", "주소를 token 단위 비교로 바꾸면", "기준 미달", "41.0%로 오르지만 기준 70%에는 못 미친다. BM25는 42.8%", "exp1-wake-write.md"],
        ["2", "질문과 답만으로 잠을 자면", "기준 미달", "문장 없이 9.2% → 25.3%. 문장을 줘도 읽지 못하게 된다, 68.6% → 16.9%", "exp2-first-sleep.md"],
        ["3", "잠에 읽기 예시와 글을 넣으면", "일부 통과", "문장 없이 32.1%, 읽기 55.3%. 글만으로는 굳지 않는다, 8.8%", "exp3-sleep-with-replay.md"],
        ["4", "굳은 사실을 고칠 수 있는가", "통과", "새 값 96.0%, 옛 값 1.3%, 다른 사실 90.2% → 88.2%, 다시 읽기 비용의 14%", "exp4-correction.md"],
        ["5", "쓰기 단계의 세 부류 가르기, 옛 문장과 새 문장, 세 번에 나눈 정정", "통과", "가르기 93.6%. 옛 문장을 두면 새 값 68.7% → 28.0%. 세 번에 나눠도 92.0%", "exp5-followups.md"],
        ["6", "읽기 예시의 문장 수를 섞으면", "통과", "읽기 55.3% → 66.4%. 형식이 시험과 어긋난 것이 원인이었다", "exp6-reading-replay.md"],
        ["7", "학습 질문을 고쳐 쓰면", "통과", "질문의 61%가 대상을 밝히지 않았다. 고쳐 쓰니 32.1% → 39.8%", "exp7-self-contained-questions.md"],
        ["8", "weight로 답할지 저장소를 읽을지 정하기", "일부 통과", "정정 뒤 모델에서 56.1% → 60.5%. 첫 잠 모델에서는 56.7% → 58.3%", "exp8-routing.md"],
        ["9", "사실마다 학습 질문의 표현을 늘리면", "통과", "2개 37.3% → 6개 47.4%. 10개는 49.4%로 더 오르지 않는다", "exp9-more-questions.md"],
        ["10", "여러 단계 질문의 기준선", "기준선", "근거를 바로 주면 55.0%, 저장소에서 꺼내면 22.0%, 잠을 잔 모델 17.5%", "exp10-multihop-baseline.md"],
        ["11", "정정을 1,000개로 늘리면", "기준 미달", "1,000개 뒤 새 값이 seed에 따라 81.1%, 88.4%, 92.7%. 기준을 넘은 seed는 하나. 다시 학습하면 95.6%이고 비용도 덜 든다", "exp11-scale.md"],
        ["12", "묻는 사실의 범위를 넓히면", "음성", "47.4%로 그대로. 답이 같아도 묻는 관계가 다르면 소용이 없다", "exp12-coverage.md"],
    ]
    D["paper"] = [
        ["정정의 규모", "201개: 새 값 93~96%, 다른 사실 2점 하락. 1,000개: seed에 따라 81%, 88%, 93%. 기준을 넘은 seed는 셋 중 하나", "1,000~3,000개를 차례로 고쳐도 새 값 90% 이상, 다른 사실 3점 안", "WISE 1,000개 편집에서 0.77. ROME, MEMIT 0.01~0.03"],
        ["고친 뒤의 여러 단계 질문", "재지 않음", "FactConsolidation 여러 단계에서 40% 이상", "지금까지의 최고 28%"],
        ["다시 읽기 대비", "고칠 것이 10%일 때 4점 안에서 같고 비용 14%", "같은 수준을 수천 문서에서 유지", "MeMo는 합치면 11점 하락"],
        ["굳힌 사실을 따로 만든 질문으로", "47~49%", "60% 이상. 같은 질문에 문장을 줬을 때의 62%에 닿아야", "없음"],
        ["끝에서 끝까지 MuSiQue", "17~22%, 큰 LLM 없이", "같은 크기 기억 모델의 MeMo와 5점 안", "MeMo 48.3%, HippoRAG2 42.2%"],
    ]
    # 선행 수치는 docs/prior-numbers.md에서 옮긴 것이다. 순서는 6K, 32K, 64K, 262K이고 None은 보고되지 않은 칸이다.
    N = None
    pub = lambda name, model, sh, mh: {"name": name, "model": model, "sh": sh, "mh": mh}
    groups = [
        {"name": "원 논문의 표", "note": "MemoryAgentBench, ICLR 2026, arXiv 2507.05257v4. 본 표는 262K만 싣는다", "rows": [
            pub("문맥 전체 읽기", "GPT-5-mini", [N, N, N, 78.0], [N, N, N, 28.0]),
            pub("문맥 전체 읽기", "GPT-4o", [92.0, 88.0, 85.0, 60.0], [28.0, 10.0, 13.0, 5.0]),
            pub("문맥 전체 읽기", "o4-mini", [100.0, 61.0, N, N], [80.0, 14.0, N, N]),
            pub("BM25로 찾아 읽기", "GPT-4o-mini", [N, N, N, 48.0], [N, N, N, 3.0]),
            pub("HippoRAG-v2", "GPT-4o-mini", [N, N, N, 54.0], [N, N, N, 5.0]),
            pub("Mem0", "GPT-4o-mini", [N, 22.0, 8.0, 18.0], [N, 3.0, 2.0, 2.0]),
            pub("MemGPT", "GPT-4o-mini", [N, N, N, 28.0], [N, N, N, 3.0])]},
        {"name": "뒤에 나온 결과", "note": "모두 preprint이거나 workshop 논문이다. 문장 단위로 저장하고 이 과제에 맞춘 절차를 쓴다", "rows": [
            pub("CMC (arXiv 2609.32658)", "HY4-preview", [98.0, 98.0, 98.0, 95.0], [90.0, 77.0, 85.0, 61.0]),
            pub("SH-Conflict, CAR (arXiv 2606.01435)", "gpt-4o-mini", [71.0, 78.0, 81.0, 82.0], [34.0, 27.0, 33.0, 27.0]),
            pub("MoM (arXiv 2609.25054)", "Qwen3-4B", [96.0, N, 94.0, 87.0], [53.0, N, 37.0, 29.0]),
            pub("마지막에 쓴 값을 따르는 규칙 (arXiv 2610.09193)", "LLM 없음", [100.0, 95.0, 93.0, 88.0], [95.0, 62.0, 73.0, 36.0]),
            pub("문맥 전체 읽기 (같은 논문)", "Gemini 2.5 Flash", [100.0, 96.0, 95.0, 77.0], [83.0, 61.0, 56.0, 25.0])]}]
    if E("exp13_factcons.json"):
        e13 = J("exp13_factcons.json")
        R = e13["rows"]
        sz = ["6k", "32k", "64k", "262k"]

        def ours(key, name, model, sh_key=None):
            cell = lambda k, t: (p1(R[k][f"{t}_{z}"]["acc"]) if k in R and f"{t}_{z}" in R[k] else None for z in sz)
            return {"name": name, "model": model, "sh": list(cell(sh_key or key, "sh")), "mh": list(cell(key, "mh")), "key": key}
        base = [ours("lc9", "문맥 전체 읽기", "Qwen3.5-9B"), ours("lc08", "문맥 전체 읽기", "Qwen3.5-0.8B"),
                ours("rag9", "BM25로 10문장을 찾아 읽기", "Qwen3.5-9B"), ours("rag08", "BM25로 10문장을 찾아 읽기", "Qwen3.5-0.8B"),
                ours("chain_rag", "한 단계씩 나눠 묻고 찾아 읽기 (대체 표시 없음)", "9B가 묻고 0.8B가 읽음", "rag08")]
        mine = [ours("store", "저장소에 쓰고 대체된 문장을 뺌 (잠 없음)", "9B가 묻고 0.8B가 읽음"),
                ours("store_oracle", "같음, 대체 판정을 정답으로 바꿈", "9B가 묻고 0.8B가 읽음"),
                ours("chain_store9", "같음, 읽는 모델을 9B로", "9B가 묻고 9B가 읽음"),
                ours("sleep-end-closed", "한 번 잔 뒤 저장소 없이 답함", "9B가 묻고 0.8B가 답함"),
                ours("sleep-inc-closed", "네 번에 나눠 자며 굳은 사실을 고침, 저장소 없이", "9B가 묻고 0.8B가 답함"),
                ours("sleep-inc_noreplay-closed", "같음, 재생 없음", "9B가 묻고 0.8B가 답함"),
                ours("sleep-end_all-closed", "대체 표시 없이 전부 굳힘 (정정 수단이 없는 경우)", "9B가 묻고 0.8B가 답함"),
                ours("sleep-end-store", "한 번 잔 모델이 저장소를 읽고 답함", "9B가 묻고 0.8B가 읽음"),
                ours("sleep-inc-store", "네 번 잔 모델이 저장소를 읽고 답함", "9B가 묻고 0.8B가 읽음")]
        keep = lambda rows: [r for r in rows if any(v is not None for v in r["sh"] + r["mh"])]
        groups.append({"name": "같은 모델로 다시 돌린 비교군", "note": "벤치마크 repo의 지시문 원문을 줬다. 문장 단위로 저장했다", "rows": keep(base)})
        groups.append({"name": "우리 방법", "note": "6K는 설계에 쓴 길이다. 32K부터가 판정용이다", "rows": keep(mine), "ours": True})
        D["gate"] = e13.get("gate", {})
    D["bench"] = groups
    allr = [r for g in groups for r in g["rows"]]
    get = lambda key, t, i: next((r[t][i] for r in allr if r.get("key") == key), None)
    f0 = lambda v: "–" if v is None else f"{v:.0f}%"
    D["bsum"] = {"store": [[get("store", t, i) for i in range(4)] for t in ("sh", "mh")],
                 "chain": [get("chain_rag", "mh", i) for i in range(4)],
                 "sleep_end": [[get("sleep-end-closed", t, i) for i in range(4)] for t in ("sh", "mh")],
                 "sleep_inc": [[get("sleep-inc-closed", t, i) for i in range(4)] for t in ("sh", "mh")],
                 "sleep_nr": [[get("sleep-inc_noreplay-closed", t, i) for i in range(4)] for t in ("sh", "mh")],
                 "sleep_all": [[get("sleep-end_all-closed", t, i) for i in range(4)] for t in ("sh", "mh")]}
    B = D["bsum"]
    if B["store"][0][1] is not None:
        last = max(i for i in range(4) if B["store"][0][i] is not None)
        zn = ["6K", "32K", "64K", "262K"][last]
        D["stages"].append({"name": "공개 벤치마크", "state": "part", "val": f"{f0(B['store'][0][last])} · {f0(B['store'][1][last])}",
                            "desc": f"FactConsolidation {zn}에서 잠 없이 저장소만 쓴 값. 앞이 한 단계, 뒤가 여러 단계 질문. "
                                    f"원 논문 표의 최고는 262K에서 78%와 28%, 뒤 논문의 최고는 95%와 61%"})
        D["exps"].append(["13", "공개 벤치마크 FactConsolidation에서 비교군과 견주면", D.get("e13_verdict", "진행 중"),
                          f"잠 없이 저장소만: 32K {f0(B['store'][0][1])} / {f0(B['store'][1][1])}, 64K {f0(B['store'][0][2])} / {f0(B['store'][1][2])}, "
                          f"262K {f0(B['store'][0][3])} / {f0(B['store'][1][3])} (한 단계 / 여러 단계). 대체 표시가 없으면 여러 단계 "
                          f"{f0(B['chain'][1])}, {f0(B['chain'][2])}, {f0(B['chain'][3])}. 한 번 잔 뒤 저장소 없이 32K {f0(B['sleep_end'][0][1])} / {f0(B['sleep_end'][1][1])}",
                          "exp13-factconsolidation.md"])
        D["paper"][1] = ["고친 뒤의 여러 단계 질문", f"FactConsolidation 여러 단계: 32K {f0(B['store'][1][1])}, 64K {f0(B['store'][1][2])}, 262K {f0(B['store'][1][3])} (잠 없이 저장소만). "
                         f"한 번 잔 뒤 저장소 없이 32K {f0(B['sleep_end'][1][1])}", "262K에서 60% 이상, 그리고 잠을 잔 모델이 저장소 없이 같은 수준",
                         "262K에서 원 논문 표의 최고 28%(GPT-5-mini), 뒤 논문의 최고 61%(CMC, preprint)"]
    D["paper"][0][3] = "ZsRE 1,000개 편집에서 고친 질문 / 바꿔 쓴 질문: WISE 0.77 / 0.72, MEMOIR 0.94 / 0.85, GRACE 0.93 / 0.08, ROME 0.01 / 0.01. 7B~8B 모델이고 채점 방식이 다르다"
    D["paper"][2][3] = "MeMo는 문서 묶음 둘을 따로 학습해 합치면 NarrativeQA 15.81, 처음부터 함께 학습하면 26.85"
    D["paper"][4][3] = "MeMo 48.30(기억 14B), 42.90(기억 1.5B), HippoRAG2 42.17. Qwen2.5-32B가 묻고 LLM이 채점"
    D["edit"] = [  # ZsRE, 1,000개를 하나씩 차례로 편집. 고친 질문 / 바꿔 쓴 질문 / 무관한 질문
        ["FT-EWC", "LLaMA-2-7B", "0.76", "0.69", "0.08", "WISE 논문 Table 2"],
        ["ROME", "LLaMA-2-7B", "0.01", "0.01", "0.00", "WISE 논문 Table 2"],
        ["MEMIT-MASS", "LLaMA-2-7B", "0.69", "0.65", "0.62", "WISE 논문 Table 2"],
        ["GRACE", "LLaMA-2-7B", "0.93", "0.08", "1.00", "WISE 논문 Table 2"],
        ["WISE", "LLaMA-2-7B", "0.77", "0.72", "1.00", "WISE 논문 Table 2"],
        ["MEMOIR", "LLaMA-3-8B", "0.94", "0.85", "1.00", "arXiv 2506.07899 Table 1"],
        ["HoReN", "LLaMA-3.1-8B", "0.99", "0.93", "0.99", "arXiv 2605.08143 Table 1, preprint"],
        ["AlphaEdit, 2,000개", "LLaMA3-8B", "0.94", "0.91", "0.33 (편집 전 0.32)", "arXiv 2410.02355 Table 1"]]
    D["memo"] = [["정답 문서를 준 상한", "62.83"], ["MeMo, 기억 14B", "48.30"], ["MeMo, 기억 1.5B", "42.90"], ["HippoRAG2", "42.17"],
                 ["NV-Embed-V2", "37.47"], ["BM25", "20.00"], ["문서 없이", "17.03"]]
    D["next"] = ["정정이 쌓일 때 꺾이는 까닭을 가른다. seed를 늘리고, 고칠 것이 전체의 몇 %를 넘으면 다시 학습이 나은지 잰다",
                 "정정의 시험을 9B가 바꿔 쓴 질문 밖으로 옮긴다. FactConsolidation, 큰 LLM이 직접 묻기",
                 "굳히기를 따로 만든 질문에서 60%까지. MuSiQue 질문과 같은 관계를 묻는지를 판정해 진짜로 덮은 사실부터 잰다",
                 "규모를 키운다. 굳히는 문장 수천 개, 첫 잠부터 seed 셋",
                 "꺼내기를 고친다. 여러 단계 질문이 55%에서 22%로 내리는 자리",
                 "순수 recurrent 모델(GDN-2 1.3B)에서 같은 바퀴, 선행 방법과 같은 표 비교"]
    return D


CSS = """
:root { --bg:#f5f6f8; --panel:#fff; --ink:#0f1115; --ink2:#454b55; --muted:#868c96; --faint:#b9bec6; --line:#e6e8ec; --soft:#f2f3f6;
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
"""

BODY = """
<div class="wrap">
  <header>
    <div>
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h1>Correctable Memory as a Model</h1><button class="pb" id="sit" type="button">현 상황 정리</button></div>
      <p>큰 LLM의 기억을 맡는 작은 언어 모델이, 이미 굳힌 사실을 나중에 고칠 수 있게 한다</p>
    </div>
    <div class="hr" id="pills"></div>
  </header>
  <nav class="tabs" id="tabs" role="tablist" aria-label="연구 대시보드"></nav>
  <div id="panes"></div>
</div>
<div class="modal" id="modal" hidden><div class="mbox" role="dialog" aria-label="현 상황 정리"><button class="mx" id="mx" type="button" aria-label="닫기">×</button><div id="mbody"></div></div></div>
"""

JS = r"""
const D = __DATA__;
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const CH = {ok:"됨", part:"부분", no:"안 됨", base:"기준선"};
const VC = {"통과":"ok", "일부 통과":"part", "기준 미달":"no", "음성":"no", "기준선":"base", "진행 중":"base"};
const bar = (v, cls, ref) => `<div class="bar" title="${v}%"><div class="f ${cls||""}" style="width:${Math.max(0, Math.min(100, v))}%"></div>${ref!=null?`<div class="ref" style="left:${ref}%" title="문장을 줬을 때 ${ref}%"></div>`:""}</div>`;

function overview() {
  const h = D.hero;
  return `<div class="grid-top">
    <div class="card hero"><div class="eyebrow">굳은 사실을 고친 뒤, 문장 없이 새 값으로 답함</div>
      <div class="big">${h.value}<small>%</small></div>
      <div class="who">정정 201개 · 두 번째 잠에 재생을 넣음</div><div class="note">고치기 전에는 같은 질문의 92.0%에 옛 값으로 답했다</div>
      <div class="tiles">
        <div class="tile"><div class="k">옛 값으로 답함</div><div class="v">${h.old}<small>%</small></div></div>
        <div class="tile"><div class="k">고치지 않은 사실</div><div class="v">${h.kept}<small>% · 전 ${h.kept0}%</small></div></div>
        <div class="tile"><div class="k">다시 읽기 대비 비용</div><div class="v">${h.cost}<small>%</small></div></div>
        <div class="tile"><div class="k">따로 만든 질문으로 본 정정</div><div class="v">${h.mq}<small>%</small></div></div>
      </div></div>
    <div class="card board"><h2>바퀴의 단계마다</h2><div class="sub">기억 모델은 Qwen3.5-0.8B, 문서는 MuSiQue 300문항의 문장 18,091개, 굳힌 문장은 586개다</div>
      ${D.stages.map((s) => `<div class="st"><div class="nm">${esc(s.name)}</div><div><span class="chip ${s.state}">${CH[s.state]}</span></div><div class="val">${esc(s.val)}</div><div class="ds">${esc(s.desc)}</div></div>`).join("")}
    </div></div>
  <div class="card sec"><h2>다음에 할 것</h2><div class="sub">위에서부터 먼저</div><ol class="next">${D.next.map((x) => `<li>${esc(x)}</li>`).join("")}</ol></div>`;
}

function exps() {
  return `<div class="card sec"><h2>실험 ${D.exps.length}개</h2><div class="sub">2026-11-30 16:27 KST부터. 판정은 결과 전에 적어 둔 기준에 비춘 것이다. 문서는 repo의 docs 폴더에 있다</div>
    <div class="tw"><table><thead><tr><th>번호</th><th>물은 것</th><th>판정</th><th>핵심 숫자</th><th>문서</th></tr></thead><tbody>
    ${D.exps.map((e) => `<tr><td class="n"><span class="ver">${esc(e[0])}</span></td><td>${esc(e[1])}</td><td><span class="chip ${VC[e[2]]}">${esc(e[2])}</span></td><td>${esc(e[3])}</td><td style="color:var(--muted);font-size:12px">${esc(e[4])}</td></tr>`).join("")}
    </tbody></table></div></div>`;
}

function lineChart(title, key, sub) {
  const S = D.scale, W = 520, H = 250, L = 44, R = 96, T = 16, B = 34;
  const x = (s) => L + (W - L - R) * s / 5, y = (v) => T + (H - T - B) * (1 - v / 100);
  let o = `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="${esc(title)}">`;
  for (const t of [0, 25, 50, 75, 100]) o += `<line x1="${L}" y1="${y(t)}" x2="${W - R}" y2="${y(t)}" stroke="#e6e8ec" stroke-width="1"/><text x="${L - 8}" y="${y(t) + 4}" font-size="11" text-anchor="end" fill="#868c96">${t}%</text>`;
  for (let s = 0; s <= 5; s++) o += `<text x="${x(s)}" y="${H - 12}" font-size="11" text-anchor="middle" fill="#868c96">${s === 0 ? "시작" : s * 200}</text>`;
  const line = (rows, color, label, dash) => {
    const pts = rows.filter((r) => r[key] != null).map((r) => [x(r.sleep), y(r[key]), r]);
    if (!pts.length) return "";
    let s = pts.length > 1 ? `<polyline points="${pts.map((p) => p[0] + "," + p[1]).join(" ")}" fill="none" stroke="${color}" stroke-width="2" ${dash ? 'stroke-dasharray="4 3"' : ""}/>` : "";
    s += pts.map((p) => `<circle cx="${p[0]}" cy="${p[1]}" r="4.5" fill="${color}" stroke="#fff" stroke-width="2"><title>${label}: ${p[2].sleep * 200}개 뒤 ${p[2][key]}%</title></circle>`).join("");
    return s;
  };
  if (S.noreplay) o += line(S.noreplay, "#eb6834", "재생 없음");
  for (const k of ["replay_s1", "replay_s2"]) if (S[k]) o += line(S[k], "#2a78d6", "재생 있음, 다른 seed", true);
  if (S.replay) o += line(S.replay, "#2a78d6", "재생 있음");
  const last = (rows) => rows.filter((r) => r[key] != null).slice(-1)[0];
  const ends = [];
  if (S.replay) ends.push([last(S.replay), "재생 있음", "#0f1115"]);
  if (S.noreplay) ends.push([last(S.noreplay), "재생 없음", "#0f1115"]);
  if (S.refresh) { const r = last(S.refresh); o += `<rect x="${x(5) - 5}" y="${y(r[key]) - 5}" width="10" height="10" fill="#1baf7a" stroke="#fff" stroke-width="2" transform="rotate(45 ${x(5)} ${y(r[key])})"><title>처음부터 다시 학습: ${r[key]}%</title></rect>`; ends.push([r, "다시 학습", "#0f1115"]); }
  ends.sort((a, b) => b[0][key] - a[0][key]);
  let py = -99;
  for (const [r, lab] of ends) { let yy = y(r[key]) + 4; if (yy - py < 13) yy = py + 13; py = yy; o += `<text x="${x(5) + 10}" y="${yy}" font-size="11.5" fill="#0f1115">${lab} ${r[key]}%</text>`; }
  return `<div class="card sec"><h2>${esc(title)}</h2><div class="sub">${esc(sub)}</div>${o}</svg>
    <div class="legend"><span><i style="background:#2a78d6"></i>재생 있음 (점선은 seed를 바꾼 반복)</span><span><i style="background:#eb6834"></i>재생 없음</span><span><i style="background:#1baf7a"></i>처음부터 다시 학습</span></div></div>`;
}

function perf() {
  const sl = `<div class="card sec"><h2>잠을 고쳐 가며</h2><div class="sub">굳힌 사실을 따로 만든 MuSiQue 질문으로, 문장 없이 물었을 때의 정답률. 점선은 같은 질문에 문장을 줬을 때의 ${D.read_ref}%</div>
    <div class="bars">${D.sleeps.map((s) => `<div class="nm">${esc(s.name)}</div>${bar(s.closed, "", D.read_ref)}<div class="v">${s.closed}%</div>`).join("")}</div></div>`;
  const rd = `<div class="card sec"><h2>잠 뒤에 저장소를 읽는 능력</h2><div class="sub">안 잔 문장을 prompt에 줬을 때의 MuSiQue 정답률. 잠 전은 68.0%</div>
    <div class="bars">${D.sleeps.map((s) => `<div class="nm">${esc(s.name)}</div>${bar(s.read, "g")}<div class="v">${s.read}%</div>`).join("")}</div></div>`;
  const co = `<div class="card sec"><h2>굳은 사실을 고치기</h2><div class="sub">정정 201개, 고친 사실 150개와 고치지 않은 사실 600개로 잼. 문장 없이 묻는다. 첫 잠을 다르게 한 세 모델에서 반복</div>
    <div class="tw"><table><thead><tr><th>첫 잠</th><th>모델</th><th>새 값으로 답함</th><th>옛 값으로 답함</th><th>고치지 않은 사실</th><th>문장을 줬을 때</th><th>따로 만든 질문, 새 값</th><th>학습 예시</th></tr></thead><tbody>
    ${D.corr.map((c) => c.rows.map((r, i) => `<tr>${i === 0 ? `<td rowspan="${c.rows.length}" style="font-weight:700">${esc(c.suite)}</td>` : ""}<td>${esc(r.name)}</td><td class="n">${r.new}%</td><td class="n">${r.old}%</td><td class="n">${r.kept}%</td><td class="n">${r.read == null ? "" : r.read + "%"}</td><td class="n">${r.mq_new == null ? "" : r.mq_new + "%"}</td><td class="n">${r.ex ? r.ex.toLocaleString() : ""}</td></tr>`).join("")).join("")}
    </tbody></table></div></div>`;
  const sc = `<div class="two">${lineChart("정정을 1,000개까지: 고친 사실에 새 값으로 답함", "new", "가로는 지금까지 고친 사실 수. 200개씩 다섯 번에 나눠 잠을 잤다")}${lineChart("정정을 1,000개까지: 끝까지 고치지 않는 사실", "never", "고치지 않는 사실 300개의 정답률. 시작은 97.0%")}</div>`;
  const rt = D.route.corr_replay ? `<div class="two"><div class="card sec"><h2>weight로 답할지 저장소를 읽을지</h2><div class="sub">정정 뒤 모델, 질문 1,361개. 답의 첫 token 확률이 95%를 넘을 때만 weight의 답을 쓴다</div>
    <div class="bars">${[["늘 weight로 답함", "weights_only"], ["늘 저장소를 읽음", "store_only"], ["확신으로 고름", "routed"], ["둘 중 하나라도 맞음", "either"]].map(([n, k]) => `<div class="nm">${n}</div>${bar(D.route.corr_replay.all[k])}<div class="v">${D.route.corr_replay.all[k]}%</div>`).join("")}</div></div>
    <div class="card sec"><h2>여러 단계 질문의 기준선</h2><div class="sub">MuSiQue 2~4단계 질문 200개. 기억에 하위 질문을 차례로 묻고 앞 답을 뒤에 넣는다</div>
    <div class="bars">${D.hop.map((r) => `<div class="nm">${esc(r.name)}</div>${bar(r.final, "o")}<div class="v">${r.final}%</div>`).join("")}</div></div></div>` : "";
  return sl + co + sc + rt + rd;
}

function paper() {
  return `<div class="card sec"><h2>논문이 되려면</h2><div class="sub">선행 수치는 논문의 표에서 읽은 값이고 repo의 docs/prior-numbers.md에 출처와 함께 있다. 어느 선이면 논문이 되는지는 내 판단이다</div>
    <div class="tw"><table><thead><tr><th>무엇을</th><th>지금</th><th>논문이 되려면</th><th>견줄 선행 수치</th></tr></thead><tbody>
    ${D.paper.map((r) => `<tr><td style="font-weight:700">${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td><td style="color:var(--ink2)">${esc(r[3])}</td></tr>`).join("")}
    </tbody></table></div>
    <p style="color:var(--ink2);font-size:13px;margin:14px 0 0">위 세 줄이 "고칠 수 있다"는 주장을 정한다. 아래 두 줄은 기억 자체가 너무 약하다는 반박을 막는 최소선이다. 여기에 모델 둘 이상, 문서 묶음 둘 이상, seed 셋, 선행 방법과의 같은 표 비교가 필요하다.</p></div>`;
}

function compare() {
  const SZ = ["6K", "32K", "64K", "262K"];
  const cell = (v, best) => `<td class="n" style="text-align:right${v != null && v === best ? ";color:var(--accent)" : ""}">${v == null ? '<span style="color:var(--muted);font-weight:400">–</span>' : v.toFixed(0)}</td>`;
  const all = D.bench.flatMap((g) => g.rows);
  const best = (t, i) => Math.max(...all.map((r) => r[t][i]).filter((v) => v != null));
  const bsh = SZ.map((_, i) => best("sh", i)), bmh = SZ.map((_, i) => best("mh", i));
  const body = D.bench.map((g) => `<tr><td colspan="10" style="background:var(--bg);font-weight:800;font-size:12.5px">${esc(g.name)} <span style="font-weight:400;color:var(--ink2)">· ${esc(g.note)}</span></td></tr>` +
    g.rows.map((r) => `<tr${g.ours ? ' style="background:var(--accent-bg)"' : ""}><td style="font-weight:${g.ours ? 700 : 500}">${esc(r.name)}</td><td style="color:var(--ink2);font-size:12px">${esc(r.model)}</td>${r.sh.map((v, i) => cell(v, bsh[i])).join("")}${r.mh.map((v, i) => cell(v, bmh[i])).join("")}</tr>`).join("")).join("");
  const tbl = `<div class="card sec"><h2>값이 바뀐 사실을 묻는 공개 벤치마크: FactConsolidation</h2>
    <div class="sub">문맥은 번호가 붙은 사실 문장의 목록이고, 같은 사실의 값이 뒤 번호에서 바뀐다. 예: 216번 "basketball was created in the country of United States of America." 348번 "… Soviet Union." 질문은 바뀐 뒤의 값을 묻는다. 한 단계 질문은 사실 하나를, 여러 단계 질문은 사실 둘에서 넷을 이어야 한다. 칸은 100문항의 정답률(%)이고, 답이 예측 안에 들어 있으면 맞다고 본다. 파란 숫자는 그 열의 최고값이다</div>
    <div class="tw"><table><thead><tr><th rowspan="2">방법</th><th rowspan="2">읽는 모델</th><th colspan="4" style="text-align:center">한 단계 질문</th><th colspan="4" style="text-align:center">여러 단계 질문</th></tr>
    <tr>${SZ.concat(SZ).map((z) => `<th style="text-align:right">${z}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table></div>
    <p style="color:var(--ink2);font-size:13px;margin:14px 0 0">원 논문과 뒤 논문의 값은 논문의 표에서 읽은 것이고 읽는 모델과 저장 단위가 우리와 다르다. 같은 조건의 비교는 "같은 모델로 다시 돌린 비교군"과 "우리 방법" 사이에서만 된다. 문장이 틀에 맞춰 만들어진 벤치마크라서 LLM 없이 틀을 읽는 규칙만으로도 높은 값이 나온다는 보고가 있다. 262K 여러 단계 문항의 3분의 1은 공개된 정답이 마지막 값을 따라가서는 닿지 않는다는 보고도 있다(arXiv 2610.09193).</p></div>`;
  const pick = (key, t, i) => { const r = all.find((x) => x.key === key); return r ? r[t][i] : null; };
  const bars = (t, i, title) => {
    const rows = [["원 논문 표의 최고 (GPT-5-mini)", t === "sh" ? 78.0 : 28.0, "g"], ["뒤 논문의 최고 (CMC)", t === "sh" ? 95.0 : 61.0, "g"],
      ["다시 돌린 비교군: 찾아 읽기 (9B)", pick("rag9", t, i), "o"], ["다시 돌린 비교군: 나눠 묻고 찾아 읽기", pick("chain_rag", t, i), "o"],
      ["우리: 저장소에 쓰고 대체된 문장을 뺌", pick("store", t, i), ""]].filter((r) => r[1] != null);
    return `<div class="card sec"><h2>${title}</h2><div class="sub">262K 문맥, 문장 18,332개</div><div class="bars">${rows.map(([n, v, c]) => `<div class="nm">${n}</div>${bar(v, c)}<div class="v">${v.toFixed(0)}%</div>`).join("")}</div></div>`;
  };
  const has262 = pick("store", "sh", 3) != null || pick("rag9", "sh", 3) != null;
  const two = has262 ? `<div class="two">${bars("sh", 3, "262K에서: 한 단계 질문")}${bars("mh", 3, "262K에서: 여러 단계 질문")}</div>` : "";
  const g = D.gate ? Object.entries(D.gate).map(([k, v]) => `<tr><td class="n">${k.toUpperCase()}</td><td class="n">${v.n_facts.toLocaleString()}</td><td class="n">${v.keys_with_two_facts.toLocaleString()}</td><td class="n">${(100 * v.pair_precision).toFixed(1)}%</td><td class="n">${(100 * v.pair_recall_in_cand).toFixed(1)}%</td><td class="n">${v.wrongly_dead}</td><td class="n">${v.wrongly_live}</td></tr>`).join("") : "";
  const gate = g ? `<div class="card sec"><h2>정정을 알아채기</h2><div class="sub">새 문장이 들어올 때 앞 문장 가운데 가까운 3개와 견줘 "옛 문장을 대체하는가"를 9B가 판정한다. 0.8B 기억 모델에게 시키면 AUC 0.55에서 0.64로 실패했다. 아래는 문장 틀로 구한 정답 짝에 비춘 값이고, 6K는 설계에 쓴 길이다</div>
    <div class="tw"><table><thead><tr><th>문맥</th><th>문장</th><th>값이 바뀐 사실</th><th>정밀도</th><th>재현</th><th>잘못 뺀 문장</th><th>빼지 못한 문장</th></tr></thead><tbody>${g}</tbody></table></div></div>` : "";
  const ed = `<div class="card sec"><h2>weight를 고치는 방법들과</h2><div class="sub">아래는 ZsRE에서 편집 1,000개를 하나씩 차례로 넣은 뒤의 값이고 논문의 표에서 읽었다. 우리 값과는 data, 모델 크기, 채점 방식이 달라서 나란히 놓을 수만 있다. 같은 data로 잰 비교는 아직 없다</div>
    <div class="tw"><table><thead><tr><th>방법</th><th>모델</th><th>고친 질문</th><th>바꿔 쓴 질문</th><th>무관한 질문</th><th>출처</th></tr></thead><tbody>
    ${D.edit.map((r) => `<tr><td style="font-weight:600">${esc(r[0])}</td><td style="color:var(--ink2)">${esc(r[1])}</td><td class="n">${r[2]}</td><td class="n">${r[3]}</td><td class="n">${r[4]}</td><td style="color:var(--muted);font-size:12px">${esc(r[5])}</td></tr>`).join("")}
    <tr style="background:var(--accent-bg)"><td style="font-weight:700">우리: 정정 201개를 재생과 함께 한 번에</td><td style="color:var(--ink2)">Qwen3.5-0.8B</td><td class="n">재지 않음</td><td class="n">0.96</td><td class="n">고치지 않은 사실 0.90 → 0.88</td><td style="color:var(--muted);font-size:12px">실험 4, MuSiQue 문장</td></tr>
    <tr style="background:var(--accent-bg)"><td style="font-weight:700">우리: 정정 1,000개를 다섯 번에 나눠</td><td style="color:var(--ink2)">Qwen3.5-0.8B</td><td class="n">재지 않음</td><td class="n">0.81 ~ 0.93</td><td class="n">고치지 않은 사실 0.97 → 0.88 ~ 0.95</td><td style="color:var(--muted);font-size:12px">실험 11, seed 셋</td></tr>
    </tbody></table></div>
    <p style="color:var(--ink2);font-size:13px;margin:14px 0 0">셋째 칸의 뜻이 다르다. WISE, MEMOIR, HoReN의 값은 무관한 질문에서 편집 전 모델과 같은 답을 내는 비율이라, 틀린 답이 그대로 틀려도 1이다. 우리 값은 고치지 않은 사실의 정답률이다. 또 위 논문들은 정답 token을 입력에 넣어 주고 다음 token을 맞히는지로 재고, 우리는 모델이 만든 답으로 잰다. 만든 답으로 재면 Llama-3-8B에 1,000개를 고친 뒤 AlphaEdit 0.19, WISE 0.04, GRACE 0.06이라는 보고가 있다(arXiv 2512.04753 Table 1).</p></div>`;
  const mm = `<div class="card sec"><h2>작은 모델을 기억으로 쓰는 방법과: MeMo</h2><div class="sub">MeMo 논문(arXiv 2605.15156) Table 2와 4의 MuSiQue 값. Qwen2.5-32B가 묻고, 1,000문항과 문서 5,296개, LLM이 채점한다. 우리 MuSiQue 값(17%에서 22%)은 300문항, 0.8B 기억, 큰 LLM 없이 잰 것이라 아직 견줄 수 없다. MeMo에는 사실을 고치는 실험이 없다</div>
    <div class="bars">${D.memo.map(([n, v]) => `<div class="nm">${esc(n)}</div>${bar(parseFloat(v), "g")}<div class="v">${v}%</div>`).join("")}</div></div>`;
  return tbl + two + gate + ed + mm;
}

const TABS = [["overview", "개요", overview], ["compare", "선행 방법과 비교", compare], ["experiments", "실험", exps], ["metrics", "성능 지표", perf], ["paper", "논문이 되려면", paper]];
function show(id) {
  const t = TABS.find((x) => x[0] === id) || TABS[0];
  $("#tabs").innerHTML = TABS.map((x) => `<button type="button" role="tab" aria-selected="${x[0] === t[0]}" data-t="${x[0]}">${x[1]}</button>`).join("");
  $("#panes").innerHTML = t[2]();
}
$("#tabs").addEventListener("click", (e) => { const b = e.target.closest("button[data-t]"); if (b) { show(b.dataset.t); try { location.hash = b.dataset.t; } catch (_) {} } });
window.addEventListener("hashchange", () => show(location.hash.slice(1)));
$("#pills").innerHTML = `<span class="pill"><span class="dot"></span>실험 ${D.exps.length}개</span><span class="pill">GPU 5 · 6 · 7</span><span class="pill">갱신 ${esc(D.updated)}</span>`;
$("#mbody").innerHTML = `<h2 style="font-size:18px">현 상황</h2>
  <p><b>목표.</b> 큰 LLM이 묻고 작은 언어 모델이 기억으로서 답한다. 이 작은 모델이 문서를 읽어 저장소에 쓰고, 잠에서 weight로 굳히고, 나중에 바뀐 사실을 고칠 수 있게 한다.</p>
  <p><b>된 것.</b> 이미 굳은 사실을 고치는 일이 작은 규모에서 된다. 새 문장을 저장소에 넣으면 곧바로 3분의 2가 새 값으로 답하고, 몇 분짜리 두 번째 잠 뒤에는 문장 없이 93%에서 96%가 새 값으로 답한다. 옛 내용을 함께 재생하면 다른 사실은 2점 안에서 그대로이고, 비용은 처음부터 다시 학습하는 것의 14%다.</p>
  <p><b>한계가 보인 곳.</b> 고칠 것이 굳힌 사실의 절반에 이르면 불안정하다. 1,000개를 다섯 번에 나눠 고친 뒤 새 값으로 답하는 비율이 seed에 따라 81%, 88%, 93%였고, 그때는 처음부터 다시 학습하는 쪽이 96%로 더 낫고 비용도 덜 든다. 재생을 늘려도 낫지 않았다.</p>
  <p><b>아직 약한 것.</b> 굳힌 사실을 따로 만든 질문으로 물으면 47%에서 49%만 맞힌다. 같은 질문에 문장을 주면 62%다. 그래서 저장소에서 항목을 내보내는 일은 아직 못 한다. 여러 단계 질문은 저장소에서 꺼내기가 한계다.</p>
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
