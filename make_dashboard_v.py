#!/usr/bin/env python
"""버전별 대시보드 (2026-12-01부터). dashboard/index.html 한 장을 만든다. 표와 막대는 모두 여기서 HTML로 만들고, 탭을 바꾸는 데만 script를 쓴다.

글쓰기 규칙 (사용자 요청):
- 버전마다 탭 하나. 탭을 열면 "무엇을 보고 싶나, 무엇과 무엇을 견주나, 지금 상태, 결과와 판정"이 이 순서로 보인다.
- 숫자는 견줄 수 있는 것만 싣는다. 같은 표의 숫자는 같은 조건에서 잰 것이다. 조건이 다르면 표를 나눈다.
- 방법 이름 앞에 (ours) (paper) (mixed)를 붙인다.
"""
import html, json, os, re, time

ROOT = os.path.dirname(os.path.abspath(__file__))
RUN15 = os.path.join(ROOT, "runs", "exp15")
LOG15 = os.path.join(ROOT, "logs", "exp15")
E = html.escape


def J(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def pct(x):
    return None if x is None else round(100 * x, 1)


def tag(name):
    m = re.match(r"^\((ours|paper|mixed)\)\s*(.*)$", name)
    if not m:
        return E(name)
    return f'<b class="tg tg-{m.group(1)}">({m.group(1)})</b> {E(m.group(2))}'


def chip(state):
    lab = {"done": "끝", "run": "진행 중", "plan": "계획", "wait": "기다림", "ok": "통과", "no": "미달", "na": "아직 모름"}[state]
    cls = {"done": "ok", "run": "part", "plan": "base", "wait": "base", "ok": "ok", "no": "no", "na": "base"}[state]
    return f'<span class="chip {cls}">{lab}</span>'


def bar(v, color="", ref=None):
    if v is None:
        return '<div class="bar"><span class="na">아직 없음</span></div>'
    r = f'<i style="left:{ref}%"></i>' if ref is not None else ""
    return f'<div class="bar"><div class="f {color}" style="width:{max(v, 0.5)}%"></div>{r}</div>'


# ------------------------------------------------------------------ v1.0 자료
V10_ROWS = [
    ("base", "(paper) 학습 전 0.8B가 원래 알던 것만으로 답함", "0", "기억 없음"),
    ("base-read", "(paper) 학습 전 0.8B가 지금 유효한 사실 저장소에서 문장 5개를 찾아 읽고 답함 (MeLLo 같은 찾아 읽기)", "0", "찾아 읽기"),
    ("world", "(paper) 세상 사실을 외우고, 바뀐 사실은 고치지 않음", "고치는 비용 0", "고치지 않음"),
    ("retrain", "(paper) 바뀐 뒤의 사실 전체를 처음부터 다시 외움 (MeMo식 다시 외우기)", "100%", "다시 외우기"),
    ("samecost", "(paper) 바뀐 뒤의 사실 전체를, (ours)와 같은 예시 수만큼만 이어서 학습 (같은 비용의 MeMo식)", "(ours)와 같음", "같은 비용 MeMo식"),
    ("ft", "(paper) 바뀐 사실만 이어서 학습, 복습 없음", "", "복습 없이 고치기"),
    ("ours", "(ours) 바뀐 사실을 학습하면서, 바뀌지 않은 사실의 질문을 섞어 복습", "", "복습과 함께 고치기"),
]


TRAINED = ("world", "retrain", "ft", "ours", "samecost", "editonly", "merge_a0.25", "merge_a0.5", "mergeft_a0.25", "mergeft_a0.5")

V11_ROWS = [
    ("world", "(paper) 세상 사실을 외우고, 바뀐 사실은 고치지 않음", "고치는 비용 0", "고치지 않음"),
    ("merge_a0.25", "(paper) 바뀐 사실만 따로 외운 모델을 만들어 원래 모델과 0.25만큼 섞음 (MeMo식 합치기, WikiBigEdit의 값)", "", "합치기 0.25"),
    ("merge_a0.5", "(paper) 같은 두 모델을 반반 섞음", "", "합치기 0.5"),
    ("mergeft_a0.25", "(paper) 원래 모델에서 바뀐 사실만 이어서 학습한 모델을 원래 모델과 0.25만큼 섞음 (WikiBigEdit의 LoRA-Merge 방식, 결과를 본 뒤 더한 행)", "", "이어서 학습 후 섞기 0.25"),
    ("mergeft_a0.5", "(paper) 같은 두 모델을 반반 섞음 (결과를 본 뒤 더한 행)", "", "이어서 학습 후 섞기 0.5"),
    ("ours", "(ours) 바뀐 사실을 학습하면서, 바뀌지 않은 사실의 질문을 섞어 복습", "", "복습과 함께 고치기"),
]


V13_ROWS = [
    ("base-read", "(paper) 학습 전 0.8B가 지금 유효한 사실 저장소에서 문장 5개를 찾아 읽고 답함", "0", "찾아 읽기만"),
    ("world-read", "(paper) 옛 사실을 외운 모델이 바뀐 저장소를 읽음 (고치지 않음)", "고치는 비용 0", "옛 기억 + 읽기"),
    ("retrain-read", "(paper) 다시 외운 모델이 저장소를 읽음", "", "다시 외우기 + 읽기"),
    ("ours-read", "(ours) 복습과 함께 고친 모델이 저장소를 읽음", "", "고치기 + 읽기"),
]


def v10_state(spec=None):
    spec = spec or V10_ROWS
    rows, tr = [], {}
    for mode in TRAINED:
        t = J(os.path.join(RUN15, f"train_{mode}.json"))
        if t:
            tr[mode] = t
    base_cost = tr.get("retrain", {}).get("examples")
    for key, name, cost, short in spec:
        ev = J(os.path.join(RUN15, f"eval_{key}.json"))
        mode = key.split("-")[0]
        if ev and "multihop_edited" in ev:
            st = "done"
        elif os.path.exists(os.path.join(LOG15, f"eval_{key.replace('-read', '')}{'_read' if 'read' in key else ''}.log")) or \
                (mode in TRAINED and os.path.exists(os.path.join(LOG15, f"train_{mode}.log" if not mode.startswith("merge") else f"eval_{mode}.log"))):
            st = "run"
        else:
            st = "wait"
        c = cost
        if mode in tr and base_cost and mode not in ("world",):
            c = f"{round(100 * tr[mode]['examples'] / base_cost)}% ({tr[mode]['examples']:,}개)"
        elif mode in tr and mode == "world":
            c = f"고치는 비용 0 (외우는 데 {tr[mode]['examples']:,}개)"
        rows.append({"key": key, "name": name, "short": short, "cost": c, "state": st,
                     "ed": pct((ev or {}).get("multihop_edited")), "un": pct((ev or {}).get("multihop_unedited")),
                     "hop_ed": pct((ev or {}).get("hop_edited")), "hop_un": pct((ev or {}).get("hop_unedited"))})
    return rows


def paired(a, b, kind):
    """두 행의 사례별 정답(세 질문 가운데 하나라도 맞음)을 짝지어 차이와 95% 구간을 낸다."""
    import random
    def load(name):
        p = os.path.join(RUN15, f"chains_{name}.jsonl")
        t = os.path.join(RUN15, f"hops_{name}.jsonl")
        if not (os.path.exists(p) and os.path.exists(t)):
            return None
        tests = [json.loads(l) for l in open(t, encoding="utf-8")]
        ok = {}
        from exp1_wake_write import norm
        for l in open(p, encoding="utf-8"):
            c = json.loads(l)
            g = tests[c["t"]]
            h = any(norm(x) and norm(x) in norm(c["final"] or "") for x in g["gold"])
            ok[g["case_id"]] = ok.get(g["case_id"], False) or h
        return {g["case_id"]: ok.get(g["case_id"], False) for g in tests if g["kind"] == kind}
    A, B = load(a), load(b)
    if not A or not B:
        return None
    ids = sorted(set(A) & set(B))
    d = [int(A[i]) - int(B[i]) for i in ids]
    rng = random.Random(0)
    bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(2000))
    return round(100 * sum(d) / len(d), 1), round(100 * bs[50], 1), round(100 * bs[1949], 1)


def v10_criteria(rows):
    R = {r["key"]: r for r in rows}
    out = []
    p = paired("ours", "samecost", "edited")
    if p:
        out.append(("같은 비용에서 MeMo식보다 나은가 (주 질문)", f"(ours) {R['ours']['ed']}% 대 같은 비용 MeMo식 {R['samecost']['ed']}%, 차이 {p[0]:+} (95% 구간 {p[1]:+} ~ {p[2]:+})",
                    "ok" if p[1] > 0 else "no", "바뀐 답 사례에서 (ours)가 높고 구간이 0을 넘으면 통과"))
    else:
        out.append(("같은 비용에서 MeMo식보다 나은가 (주 질문)", "두 행이 다 끝나면 채워진다", "na", "바뀐 답 사례에서 (ours)가 높고 구간이 0을 넘으면 통과"))
    tr_o, tr_r = J(os.path.join(RUN15, "train_ours.json")), J(os.path.join(RUN15, "train_retrain.json"))
    if R["ours"]["ed"] is not None and R["retrain"]["ed"] is not None and tr_o and tr_r:
        ratio = 100 * tr_o["examples"] / tr_r["examples"]
        ok = R["ours"]["ed"] >= R["retrain"]["ed"] - 3 and ratio <= 40
        out.append(("다시 외우기에 견줄 만한가", f"(ours) {R['ours']['ed']}% 대 다시 외우기 {R['retrain']['ed']}%, 학습 비용 {ratio:.0f}%", "ok" if ok else "no",
                    "3점 넘게 낮지 않고 비용이 40% 이하면 통과"))
    else:
        out.append(("다시 외우기에 견줄 만한가", "두 행이 다 끝나면 채워진다", "na", "3점 넘게 낮지 않고 비용이 40% 이하면 통과"))
    if R["ours"]["un"] is not None and R["ft"]["un"] is not None:
        out.append(("복습이 다른 사실을 지키는가", f"원래 답 사례에서 (ours) {R['ours']['un']}% 대 복습 없이 {R['ft']['un']}%",
                    "ok" if R["ours"]["un"] > R["ft"]["un"] + 5 else "no", "5점 넘게 높으면 통과"))
    else:
        out.append(("복습이 다른 사실을 지키는가", "두 행이 다 끝나면 채워진다", "na", "5점 넘게 높으면 통과"))
    return out


def v12_tab():
    """편집 수마다 world, retrain, samecost, ours의 바뀐 답 사례 정답률과 학습 비용."""
    shares = [("1000", "26%", RUN15), ("3000", "49%", os.path.join(RUN15, "e3000")), ("6334", "62%", os.path.join(RUN15, "e6334"))]
    keys = [("world", "(paper) 고치지 않음"), ("retrain", "(paper) 처음부터 다시 외우기"), ("samecost", "(paper) 같은 비용 MeMo식"), ("ours", "(ours) 복습과 함께 고치기")]
    head = "".join(f"<th>{E(n)}개 편집 (바뀌는 몫 {sh})</th>" for n, sh, _ in shares)
    body, any_res, all_res = "", False, True
    for k, nm in keys:
        cells = ""
        for n, sh, d in shares:
            ev, trn, base = J(os.path.join(d, f"eval_{k}.json")), J(os.path.join(d, f"train_{k}.json")), J(os.path.join(d, "train_retrain.json"))
            if ev and "multihop_edited" in ev:
                any_res = True
                c = f" · 비용 {round(100 * trn['examples'] / base['examples'])}%" if trn and base and k not in ("world",) else ""
                cells += f'<td class="n"><b>{pct(ev["multihop_edited"])}%</b><span class="sm"> / 원래 답 {pct(ev.get("multihop_unedited"))}%{c}</span></td>'
            else:
                all_res = False
                cells += '<td class="n">–</td>'
        hl = ' class="hl"' if k == "ours" else ""
        body += f"<tr{hl}><td class=\"nm2\">{tag(nm)}</td>{cells}</tr>"
    st = "done" if all_res else ("run" if any_res or os.path.exists(os.path.join(LOG15, "train_e3000_world.log")) or os.path.exists(os.path.join(LOG15, "train_e6334_world.log")) else "plan")
    html_ = f"""<section id="t-v1.2" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">v1.2</span> {chip(st)}</div><h2>바뀌는 사실이 많아지면</h2>
      <p class="lead"><b>보고 싶은 것.</b> 외운 사실 가운데 바뀌는 몫이 26%, 49%, 62%로 늘 때, 조금씩 고치기(ours)가 언제까지 다시 외우기에 견줄 만하고 언제부터 다시 외우기가 나은가. 지난 FactConsolidation에서는 10%쯤에서는 고치기가, 절반쯤에서는 다시 외우기가 나았다.</p>
      <p class="cond"><b>같은 조건.</b> v1.0과 같다. 편집 수마다 사례 묶음이 달라서 세상 사실 외우기부터 따로 한다. 숫자는 바뀐 답 사례의 여러 단계 정답률이고, 옆의 작은 글씨는 원래 답 사례의 정답률과 학습 비용(다시 외우기를 100%로)이다.</p></div>
    <div class="card"><h2>결과</h2><div class="tw"><table><thead><tr><th>행</th>{head}</tr></thead><tbody>{body}</tbody></table></div>
      <p class="note">판정하지 않고 적기만 한다. 편집 6,334개 설정은 원래 답 사례가 63개뿐이라 그 값은 흔들림이 크다.</p></div></section>"""
    line = "편집 3,000개와 6,334개를 돌리는 중" if st == "run" else ("v1.0의 학습이 끝나는 대로 시작" if st == "plan" else "끝")
    return html_, st, line


def v13_criteria(rows):
    R = {r["key"]: r for r in rows}
    out = []
    p = paired("ours-read", "base-read", "edited")
    out.append(("외우기가 찾아 읽기에 더하는 것이 있는가",
                f"(ours) 고치기 + 읽기 {R['ours-read']['ed']}% 대 찾아 읽기만 {R['base-read']['ed']}%, 차이 {p[0]:+} (95% 구간 {p[1]:+} ~ {p[2]:+})" if p else "행이 다 끝나면 채워진다",
                ("ok" if p[1] > 0 else "no") if p else "na", "바뀐 답 사례에서 (ours) 고치기 + 읽기가 높고 구간이 0을 넘으면 통과"))
    p = paired("world-read", "base-read", "edited")
    out.append(("고치지 않은 옛 기억이 읽기를 방해하는가",
                f"옛 기억 + 읽기 {R['world-read']['ed']}% 대 찾아 읽기만 {R['base-read']['ed']}%, 차이 {p[0]:+} (95% 구간 {p[1]:+} ~ {p[2]:+})" if p else "행이 다 끝나면 채워진다",
                ("ok" if p[2] < 0 else "no") if p else "na", "옛 기억 + 읽기가 낮고 구간이 0 아래면 방해한다고 본다"))
    return out


def v11_criteria(rows):
    R = {r["key"]: r for r in rows}
    best = max([k for k in ("merge_a0.25", "merge_a0.5") if R[k]["ed"] is not None], key=lambda k: R[k]["ed"], default=None)
    p = paired("ours", best, "edited") if best else None
    if p:
        return [("MeMo식 합치기보다 나은가", f"(ours) {R['ours']['ed']}% 대 합치기({best[7:]}) {R[best]['ed']}%, 차이 {p[0]:+} (95% 구간 {p[1]:+} ~ {p[2]:+})",
                 "ok" if p[1] > 0 else "no", "바뀐 답 사례에서 (ours)가 나은 쪽 합치기보다 높고 구간이 0을 넘으면 통과")]
    return [("MeMo식 합치기보다 나은가", "행이 다 끝나면 채워진다", "na", "바뀐 답 사례에서 (ours)가 나은 쪽 합치기보다 높고 구간이 0을 넘으면 통과")]


def version_tab(vid, state, title, want, rows, crit, extra=""):
    f = lambda x: "–" if x is None else f"{x}%"
    ot = lambda r: ' <b class="tg tg-ours">(ours)</b>' if r["key"] == "ours" else ""
    trs = "".join(f'<tr{" class=\"hl\"" if r["key"] == "ours" else ""}><td class="nm2">{tag(r["name"])}</td><td class="n">{E(r["cost"])}</td><td>{chip(r["state"])}</td>'
                  f'<td class="n big2">{f(r["ed"])}</td><td class="n big2">{f(r["un"])}</td><td class="n">{f(r["hop_ed"])}</td><td class="n">{f(r["hop_un"])}</td></tr>' for r in rows)
    bars = "".join(f'<div class="nm">{E(r["short"])}{ot(r)}</div>{bar(r["ed"], "o" if r["key"] == "ours" else "")}<div class="v">{f(r["ed"])}</div>' for r in rows)
    bars_un = "".join(f'<div class="nm">{E(r["short"])}{ot(r)}</div>{bar(r["un"], "o" if r["key"] == "ours" else "")}<div class="v">{f(r["un"])}</div>' for r in rows)
    cr = "".join(f'<div class="crit"><div class="ct">{chip(s)} <b>{E(t)}</b></div><div class="cv">{E(v)}</div><div class="cb">기준: {E(b)}</div></div>' for t, v, s, b in crit)
    return f"""<section id="t-{vid}" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">{vid}</span> {chip(state)}</div><h2>{E(title)}</h2>
      <p class="lead"><b>보고 싶은 것.</b> {want}</p>{extra}
      <p class="cond"><b>같은 조건.</b> 기억 모델 Qwen3.5-0.8B, 외우는 방법은 모든 행에 같다(9B가 사실마다 만든 질문 6개). 묻는 모델은 Claude Haiku 5.5로 모든 행에 같고, 질문을 한 단계씩 나눠 기억에 묻는다. 학습 비용은 학습 예시 수이고, 처음부터 다시 외우기를 100%로 놓는다. 벤치마크는 MQuAKE-Remastered CF-6334의 편집 1,000개 설정이다.</p></div>
    <div class="card"><h2>결과: 여러 단계 정답률</h2><div class="sub">사례마다 같은 뜻의 질문 셋 가운데 하나라도 맞으면 맞음(MQuAKE의 multi-hop accuracy). 높을수록 좋다</div>
      <h3>바뀐 답 사례 1,000개: 새 값으로 답해야 맞음</h3><div class="bars">{bars}</div>
      <h3>원래 답 사례 2,010개: 바뀌지 않은 사실로 답해야 맞음</h3><div class="bars">{bars_un}</div>
      <div class="tw" style="margin-top:16px"><table><thead><tr><th>행</th><th>고치는 학습 비용</th><th>상태</th><th>바뀐 답 사례</th><th>원래 답 사례</th><th>단계별: 바뀐 사슬</th><th>단계별: 원래 사슬</th></tr></thead><tbody>{trs}</tbody></table></div>
      <p class="note">단계별 정답률은 묻는 모델 없이 정답 사슬의 단계 질문(예: "Who is the author of The French Lieutenant's Woman?")을 기억에 바로 물은 값이다. 기억 자체가 사실을 얼마나 맞게 갖고 있는지를 본다.</p></div>
    <div class="card"><h2>판정 (결과를 보기 전에 정한 기준)</h2>{cr}</div>
    </section>"""


# ------------------------------------------------------------------ v0 (지난 실험에서 쓸 만한 것)
def v0_numbers():
    e13 = (J(os.path.join(ROOT, "results", "exp13_factcons.json"), {}) or {}).get("rows", {})
    g = lambda k, t: pct(e13.get(k, {}).get(f"{t}_32k", {}).get("acc"))
    fc = [("(ours) 나눠 외우며, 값이 바뀐 사실을 복습과 함께 고침", g("sleep-inc-closed", "sh"), g("sleep-inc-closed", "mh")),
          ("(ours) 위와 같고, 답이 되풀이되던 결함을 고쳐 다시 돌림", g("sleep-inc-stop-closed", "sh"), g("sleep-inc-stop-closed", "mh")),
          ("(ours) 위와 같고, seed만 바꿈", g("sleep-inc-s1-closed", "sh"), g("sleep-inc-s1-closed", "mh")),
          ("(paper) 나눠 외우며 고치되 복습 없음", g("sleep-inc_noreplay-closed", "sh"), g("sleep-inc_noreplay-closed", "mh")),
          ("(paper) 나눠 외우며 고치되 복습 없음, seed만 바꿈", g("sleep-inc_noreplay-s1-closed", "sh"), g("sleep-inc_noreplay-s1-closed", "mh")),
          ("(paper) 정정 없이 옛 값과 새 값을 다 외움", g("sleep-end_all-closed", "sh"), g("sleep-end_all-closed", "mh")),
          ("(paper) 정정 없이 다 외움, seed만 바꿈", g("sleep-end_all-s1-closed", "sh"), g("sleep-end_all-s1-closed", "mh")),
          ("(paper) 목록이 다 들어온 뒤 바뀐 것을 뺀 사실을 한 번에 외움", g("sleep-end-closed", "sh"), g("sleep-end-closed", "mh")),
          ("(paper) 한 번에 외움, seed만 바꿈", g("sleep-end-s1-closed", "sh"), g("sleep-end-s1-closed", "mh"))]
    return [r for r in fc if r[1] is not None]


# ------------------------------------------------------------------ 페이지
def page():
    rows = v10_state()
    crit = v10_criteria(rows)
    n_done = sum(r["state"] == "done" for r in rows)
    v10_state_all = "done" if n_done == len(rows) else ("run" if any(r["state"] in ("run", "done") for r in rows) else "wait")
    ours = next(r for r in rows if r["key"] == "ours")
    same = next(r for r in rows if r["key"] == "samecost")
    v10_line = (f"같은 비용에서 (ours) {ours['ed']}% 대 MeMo식 {same['ed']}% (바뀐 답 사례)" if ours["ed"] is not None and same["ed"] is not None
                else f"{len(rows)}행 가운데 {n_done}행 끝")
    rows11 = v10_state(V11_ROWS)
    m11 = [r for r in rows11 if r["key"].startswith("merge_")]
    st11 = "done" if all(r["state"] == "done" for r in m11) else ("run" if any(r["state"] in ("run", "done") for r in m11) else "plan")
    o11, b11 = next(r for r in rows11 if r["key"] == "ours"), [r for r in m11 if r["ed"] is not None]
    line11 = (f"(ours) {o11['ed']}% 대 합치기 {max(r['ed'] for r in b11)}% (바뀐 답 사례)" if o11["ed"] is not None and b11
              else ("다시 외우기가 끝나면 GPU 5에서 시작" if st11 == "plan" else "도는 중"))
    rows13 = v10_state(V13_ROWS)
    st13 = "done" if all(r["state"] == "done" for r in rows13) else ("run" if any(r["state"] in ("run", "done") for r in rows13 if r["key"] != "base-read") else "plan")
    o13, b13 = next(r for r in rows13 if r["key"] == "ours-read"), next(r for r in rows13 if r["key"] == "base-read")
    line13 = (f"(ours) 고치기 + 읽기 {o13['ed']}% 대 찾아 읽기만 {b13['ed']}%" if o13["ed"] is not None and b13["ed"] is not None
              else (f"찾아 읽기만 {b13['ed']}% (바뀐 답 사례). 외운 모델 쪽은 모델이 나오는 대로" if b13["ed"] is not None else "모델이 나오는 대로"))
    v12, st12, line12 = v12_tab()
    VERS = [
        ("v1.0", "바뀐 사실을 어떻게 고치는 것이 나은가", "같은 학습 비용에서 (ours) 복습과 함께 고치기 대 (paper) MeMo식으로 전체를 다시 학습", v10_state_all, v10_line),
        ("v1.1", "MeMo가 실제로 쓰는 갱신 방식과", "(ours) 대 (paper) 바뀐 사실로 따로 학습한 모델을 원래 모델과 합치기 (MeMo, WikiBigEdit의 LoRA-Merge)", st11, line11),
        ("v1.2", "바뀌는 양이 많아지면", "바뀌는 몫 26%, 49%, 62%(편집 1,000, 3,000, 6,334개)에서 (ours) 대 다시 외우기. 어디서부터 다시 외우기가 나은가", st12, line12),
        ("v1.3", "외운 모델이 저장소도 읽으면", "(ours) 외운 답만 대 (ours) 외운 모델이 문장 5개를 읽고 답함 대 (paper) 찾아 읽기만", st13, line13),
        ("v1.4", "실제 세상의 변경을 시점 순서대로", "WikiBigEdit의 2024년 Wikidata 변경을 여덟 시점에 차례로 넣으며 (ours) 대 (paper) 이어서 학습, 합치기, 찾아 읽기", "plan", "벤치마크 준비 전"),
    ]
    ex_box = """<div class="ex"><div class="exk">예시 (MQuAKE-Remastered의 한 사례)</div>
      <p>기억 모델은 처음에 <b>"The author of The French Lieutenant's Woman is John Fowles."</b>, <b>"John Fowles is a citizen of United Kingdom."</b> 같은 사실 5,186개를 외운다. 그다음 그 가운데 1,358개의 값이 바뀐다.
      예를 들어 저자가 <b>William Gibson</b>으로 바뀐다. 그 뒤 큰 LLM이 <b>"What is the country of citizenship of the author of The French Lieutenant's Woman?"</b>라고 물으면,
      "저자는?" → William Gibson, "William Gibson의 국적은?" → <b>United States of America</b>로 이어서 답해야 맞다. 고치지 못한 기억은 John Fowles를 거쳐 United Kingdom이라고 답한다.</p></div>"""
    legend = '<p class="lg"><b class="tg tg-ours">(ours)</b> 우리 방법 · <b class="tg tg-paper">(paper)</b> 기존 방법(논문의 방법을 우리가 같은 조건으로 다시 돌린 것 포함) · <b class="tg tg-mixed">(mixed)</b> 우리 것에 기존 방법을 섞은 것</p>'
    # ---- 한눈에
    vrows = "".join(f'<tr><td class="vn"><a href="#{v}" data-go="{v}">{v}</a></td><td>{E(q)}</td><td>{tag(c) if c.startswith("(") else re.sub(r"\((ours|paper|mixed)\)", lambda m: f"<b class=\"tg tg-{m.group(1)}\">({m.group(1)})</b>", E(c))}</td><td>{chip(s)}</td><td>{E(r)}</td></tr>'
                    for v, q, c, s, r in VERS)
    ov = f"""<section id="t-ov" class="tab">
    <div class="card"><h2>이 연구가 하는 일</h2>
      <p class="lead">작은 언어 모델(Qwen3.5-0.8B)이 큰 LLM의 기억 노릇을 한다. 사실을 학습해서 외워 두고, 외운 사실의 값이 나중에 바뀌면 처음부터 다시 학습하지 않고 바뀐 것만 고친다. 견줄 것은 하나다. <b>비슷한 학습 비용에서, 고친 뒤 여러 단계 질문의 정답률이 몇 대 몇인가.</b></p>
      {ex_box}</div>
    <div class="card"><h2>버전</h2><div class="sub">탭마다 버전 하나. 무엇을 보고 싶은지, 무엇과 무엇을 견주는지, 지금 상태, 결과가 있다</div>
      <div class="tw"><table class="vt"><thead><tr><th>버전</th><th>보고 싶은 것</th><th>견주는 것</th><th>상태</th><th>결과</th></tr></thead><tbody>{vrows}
      <tr><td class="vn"><a href="#v0" data-go="v0">v0</a></td><td>지난 실험에서 쓸 만한 숫자</td><td>FactConsolidation의 정정 비교, MuSiQue에서 MeMo 재현</td><td>{chip("done")}</td><td>벤치마크를 믿기 어려워 참고로만 둔다</td></tr>
      </tbody></table></div>{legend}</div>
    <div class="card"><h2>벤치마크를 바꿨다</h2>
      <p>지금까지 쓴 <b>FactConsolidation</b>은 믿기 어렵다. 가장 긴 목록의 여러 단계 문항 100개 가운데, 바뀐 값을 바르게 따라가서 정답에 닿을 수 있는 문항이 많아야 63개다. 나머지는 정답이 옛 값을 따라 만들어져 있다. 문장에 번호가 붙어 있어 LLM 없는 규칙만으로도 한 단계 문항의 87~97%를 맞힌다.</p>
      <p>v1부터는 <b>MQuAKE-Remastered</b>(ICLR 2025)를 쓴다. 사실을 고친 뒤 여러 단계 질문으로 재는 표준 벤치마크 MQuAKE(EMNLP 2023)의 오류를 고친 판이다. 사례마다 단계별 정답 사슬이 있어 정답에 닿지 못하는 문항이 없고, 어느 사례를 바뀐 답으로, 어느 사례를 원래 답으로 채점할지 공식 나눔이 정해져 있다. 실제 세상의 변경으로 크게 재는 일은 <b>WikiBigEdit</b>(ICML 2025)로 v1.4에서 한다.</p></div>
    </section>"""
    # ---- v1.0
    v10 = version_tab("v1.0", v10_state_all, "바뀐 사실을 어떻게 고치는 것이 나은가",
                      "사실 5,186개를 외운 기억 모델에 사실 1,358개의 값이 바뀌어 들어온다. 같은 학습 비용에서 우리 방법(바뀐 것을 복습과 함께 고치기)이 MeMo식(바뀐 뒤의 사실 전체를 다시 학습)보다 여러 단계 질문을 더 맞히는가.",
                      rows, crit, ex_box)
    v11 = version_tab("v1.1", st11, "MeMo가 실제로 쓰는 갱신 방식과",
                      "MeMo는 새 문서가 들어오면 그 문서로 기억 모델을 따로 학습한 뒤 원래 모델과 합친다. 같은 일을 하면 우리 방법(복습과 함께 고치기)보다 나은가.",
                      rows11, v11_criteria(rows11))
    # ---- v1.1 ~ v1.4
    v13 = version_tab("v1.3", st13, "외운 모델이 저장소도 읽으면",
                      "학습 전 0.8B가 지금 유효한 사실 저장소를 찾아 읽기만 해도 높게 나왔다. 외운 모델이 같은 저장소를 읽으면 더 맞히는가. 고치지 않은 옛 기억은 읽기를 방해하는가.",
                      rows13, v13_criteria(rows13))
    plans = v11 + v12 + v13
    for v, q, c, s, r in [x for x in VERS[2:] if x[0] not in ("v1.2", "v1.3")]:
        plans += f"""<section id="t-{v}" class="tab" hidden><div class="card"><div class="vh"><span class="vbadge">{v}</span> {chip(s)}</div><h2>{E(q)}</h2>
          <p class="lead"><b>견줄 것.</b> {re.sub(r"\((ours|paper|mixed)\)", lambda m: f"<b class=\"tg tg-{m.group(1)}\">({m.group(1)})</b>", E(c))}</p><p><b>상태.</b> {E(r)}.</p></div></section>"""
    # ---- v0
    fc = v0_numbers()
    fcr = "".join(f'<tr><td class="nm2">{tag(n)}</td><td class="n">{sh}%</td><td class="n">{mh}%</td></tr>' for n, sh, mh in fc)
    v0 = f"""<section id="t-v0" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">v0</span> {chip("done")}</div><h2>지난 실험에서 쓸 만한 숫자</h2>
      <p class="lead">벤치마크를 믿기 어려워 참고로만 둔다. 두 가지만 남긴다.</p></div>
    <div class="card"><h2>FactConsolidation: 외운 사실의 값이 도중에 바뀔 때 (문장 2,310개 목록)</h2>
      <div class="sub">목록을 네 토막으로 나눠 차례로 외우고, 앞에서 외운 사실의 값이 뒤 토막에서 바뀐다. 다 끝난 뒤 목록 없이 물은 정답률(한 단계 100문항, 여러 단계 100문항). 묻는 모델은 Qwen3.5-9B. 높을수록 좋다</div>
      <div class="tw"><table><thead><tr><th>행</th><th>한 단계</th><th>여러 단계</th></tr></thead><tbody>{fcr}</tbody></table></div>
      <p class="note">쓸 만한 점: 복습이 있으면 고친 뒤에도 한 번에 외운 것과 같은 수준이고, 복습을 빼거나 정정이 없으면 크게 떨어진다. 한계: 이 벤치마크의 여러 단계 문항 일부는 정답이 옛 값을 따라 만들어져 있다. 그래서 v1.0에서 다른 벤치마크로 다시 잰다.</p></div>
    <div class="card"><h2>MuSiQue에서 MeMo와 (값이 바뀌지 않는 문서)</h2>
      <div class="tw"><table><thead><tr><th>무엇</th><th>값</th></tr></thead><tbody>
      <tr><td>{tag("(paper) MeMo가 공개한 1.5B를 논문과 같은 조건으로 다시 잼 (1,000문항, 두 번)")}</td><td class="n">41.25% (논문 42.90%)</td></tr>
      <tr><td>{tag("(mixed) MeMo와 같은 학습 자료를 0.8B에 외우게 하고, 문단을 찾아 읽는 0.8B를 앞에 둠")}</td><td class="n">MeMo 1.5B와 같은 수준. 차이 +2.1 ~ +4.8점 (채점 방법에 따라), 구간이 0을 걸치는 채점도 있다</td></tr>
      <tr><td>{tag("(mixed) 시험 문항 정보로 만든 자료를 빼고 같은 것을 함")}</td><td class="n">MeMo 1.5B보다 7점 낮다</td></tr>
      </tbody></table></div>
      <p class="note">MeMo 논문의 대표값은 기억 모델 14B의 48.30%다. 우리는 0.8B와 크기가 가장 가까운 1.5B와 견줬다. 이 실험은 우리 주장(정정)을 재지 않는다. MeMo의 학습 자료 80%는 시험 문항의 근거 문서끼리 묶어 만든 것이다.</p></div>
    </section>"""
    tabs = [("ov", "한눈에")] + [(v, v) for v, *_ in VERS] + [("v0", "v0 지난 실험")]
    nav = "".join(f'<button data-go="{k}">{E(t)}</button>' for k, t in tabs)
    upd = time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + 9 * 3600))
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Correctable Memory 대시보드</title><style>{CSS}</style></head><body><div class="wrap">
<header><div><h1>Correctable Memory as a Model</h1><p>작은 기억 모델이 외운 사실을 고치는 연구 · {upd} KST 갱신</p></div></header>
<nav class="tabs">{nav}</nav>
{ov}{v10}{plans}{v0}
</div><script>
const show = (k) => {{ document.querySelectorAll('.tab').forEach((s) => {{ s.hidden = s.id !== 't-' + k; }});
  document.querySelectorAll('.tabs button').forEach((b) => b.classList.toggle('on', b.dataset.go === k)); }};
document.querySelectorAll('[data-go]').forEach((b) => b.addEventListener('click', (e) => {{ e.preventDefault(); show(b.dataset.go); try {{ history.replaceState(null, '', '#' + b.dataset.go); }} catch (_) {{}} }}));
const h = (location.hash || '').slice(1); show(document.getElementById('t-' + h) ? h : 'ov');
</script></body></html>"""


CSS = """:root { --bg:#f5f6f8; --panel:#fff; --ink:#0f1115; --ink2:#454b55; --muted:#868c96; --line:#e6e8ec; --soft:#f2f3f6;
  --accent:#3b5bdb; --accent-bg:#edf1fd; --good:#12a26f; --good-bg:#e6f6ef; --bad:#d9483b; --bad-bg:#fcebe9; --warn:#c98208; --warn-bg:#fcf3e1; color-scheme: light; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#0f1115; --panel:#171a20; --ink:#eef0f3; --ink2:#c3c8d0; --muted:#8b919b; --line:#2a2f37; --soft:#1f232a;
  --accent:#7c97ff; --accent-bg:#1e2742; --good:#3fcf95; --good-bg:#153126; --bad:#ff7a6e; --bad-bg:#3a1d1a; --warn:#f0b44c; --warn-bg:#3a2d14; color-scheme: dark; } }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.65 "Noto Sans KR", -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; word-break:keep-all; overflow-wrap:anywhere; }
.wrap { max-width:1120px; margin:0 auto; padding-block:28px 64px; padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); }
header h1 { font-size:24px; margin:0; letter-spacing:-.02em; } header p { margin:4px 0 18px; color:var(--muted); font-size:13px; }
.tabs { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:18px; position:sticky; top:0; background:var(--bg); padding-block:8px; z-index:5; }
.tabs button { font:inherit; font-size:14px; font-weight:700; color:var(--ink2); background:var(--panel); border:1px solid var(--line); padding:6px 14px; border-radius:999px; cursor:pointer; }
.tabs button.on { background:var(--accent); color:#fff; border-color:var(--accent); }
.card { background:var(--panel); border:1px solid var(--line); border-radius:16px; padding:22px 24px; margin-bottom:16px; }
.card h2 { font-size:18px; margin:0 0 6px; text-wrap:balance; } .card h3 { font-size:14px; margin:12px 0 6px; color:var(--ink2); }
.sub { color:var(--muted); font-size:13px; margin-bottom:12px; } .lead { font-size:15.5px; max-width:80ch; } .note { color:var(--ink2); font-size:13px; max-width:90ch; margin:12px 0 0; }
.cond { font-size:13.5px; color:var(--ink2); background:var(--soft); border-radius:10px; padding:10px 14px; max-width:100ch; }
.ex { background:var(--accent-bg); border-radius:12px; padding:12px 16px; margin:12px 0; } .ex p { margin:4px 0 0; font-size:14px; } .exk { font-size:12px; font-weight:800; color:var(--accent); letter-spacing:.02em; }
.vh { display:flex; align-items:center; gap:8px; margin-bottom:8px; } .vbadge { font-weight:800; font-size:13px; color:var(--accent); background:var(--accent-bg); padding:2px 10px; border-radius:8px; }
.tw { overflow-x:auto; } table { border-collapse:collapse; width:100%; font-size:14px; } th, td { text-align:left; padding:9px 10px; border-bottom:1px solid var(--line); vertical-align:top; }
th { font-size:12.5px; color:var(--muted); font-weight:700; white-space:nowrap; } td.n { font-variant-numeric:tabular-nums; white-space:nowrap; } td.big2 { font-weight:800; font-size:16px; }
tr.hl td { background:var(--accent-bg); } td.nm2 { min-width:260px; } td.vn a { font-weight:800; color:var(--accent); text-decoration:none; }
.chip { display:inline-block; font-size:12px; font-weight:800; padding:1px 9px; border-radius:7px; white-space:nowrap; }
.chip.ok { color:var(--good); background:var(--good-bg); } .chip.part { color:var(--warn); background:var(--warn-bg); } .chip.no { color:var(--bad); background:var(--bad-bg); } .chip.base { color:var(--muted); background:var(--soft); }
.tg { font-weight:800; } .tg-ours { color:var(--accent); } .tg-paper { color:var(--muted); } .tg-mixed { color:var(--warn); }
.lg { font-size:13px; color:var(--ink2); margin:12px 0 0; }
.bars { display:grid; grid-template-columns:minmax(0, 190px) minmax(0, 1fr) 64px; gap:8px 12px; align-items:center; }
.bars .nm { font-size:13.5px; } .bars .v { font-weight:800; text-align:right; font-variant-numeric:tabular-nums; }
.bar { position:relative; height:20px; background:var(--soft); border-radius:6px; overflow:hidden; } .bar .f { height:100%; background:var(--muted); border-radius:6px; } .bar .f.o { background:var(--accent); }
.bar .na { position:absolute; left:8px; top:1px; font-size:12px; color:var(--muted); }
.sm { font-weight:400; color:var(--muted); font-size:12px; }
.crit { border-top:1px solid var(--line); padding:12px 0; } .crit:first-of-type { border-top:0; } .ct { font-size:15px; } .cv { margin-top:4px; } .cb { color:var(--muted); font-size:12.5px; margin-top:2px; }
@media (max-width:640px) { .bars { grid-template-columns:minmax(0, 110px) minmax(0, 1fr) 52px; } .card { padding:18px 16px; } td.nm2 { min-width:200px; } }
"""

if __name__ == "__main__":
    out = page()
    os.makedirs(os.path.join(ROOT, "dashboard"), exist_ok=True)
    open(os.path.join(ROOT, "dashboard", "index.html"), "w", encoding="utf-8").write(out)
    print("wrote dashboard/index.html", len(out))
