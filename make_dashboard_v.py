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
    lab = {"done": "끝", "run": "진행 중", "plan": "계획", "wait": "기다림", "hold": "보류", "ok": "통과", "no": "미달", "na": "아직 모름", "mid": "사이"}[state]
    cls = {"done": "ok", "run": "part", "plan": "base", "wait": "base", "hold": "base", "ok": "ok", "no": "no", "na": "base", "mid": "part"}[state]
    return f'<span class="chip {cls}">{lab}</span>'


def bar(v, color="", ref=None):
    if v is None:
        return '<div class="bar"><span class="na">아직 없음</span></div>'
    r = f'<i style="left:{ref}%"></i>' if ref is not None else ""
    return f'<div class="bar"><div class="f {color}" style="width:{max(v, 0.5)}%"></div>{r}</div>'


# ------------------------------------------------------------------ v1.0 자료
V10_ROWS = [
    ("base", "(paper) 학습 전 0.8B가 원래 알던 것만으로 답한다", "0", "학습 전 모델"),
    ("base-read", "(paper) 학습 전 0.8B가 지금 유효한 사실 저장소에서 문장 5개를 찾아 읽고 답한다 (MeLLo 같은 찾아 읽기)", "0", "찾아 읽기만"),
    ("world", "(paper) 세상 사실을 외우고, 바뀐 사실은 고치지 않는다", "0", "고치지 않음"),
    ("retrain", "(paper) 바뀐 뒤의 사실 전체를 처음부터 다시 외운다 (MeMo가 문서가 바뀌면 하는 일)", "", "처음부터 다시 외우기"),
    ("samecost_mix", "(paper) 고치지 않은 모델에서, 바뀐 뒤의 사실 전체에서 고르게 뽑아 이어서 학습한다. (ours)와 예시의 종류와 개수가 같아 FLOPs와 데이터 양이 같고, 다른 것은 어떤 사실을 학습하나 하나다", "", "MeMo식, FLOPs·데이터 맞춤"),
    ("samecost_flops", "(paper) 위와 같되 FLOPs만 맞췄다. 긴 예시가 많아 예시 수는 (ours)보다 19% 적다", "", "MeMo식, FLOPs만 맞춤"),
    ("samecost", "(paper) 위와 같되 예시 수만 맞췄다. FLOPs는 (ours)보다 23% 많다 (처음 돌린 행)", "", "MeMo식, 예시 수만 맞춤"),
    ("ours", "(ours) 고치지 않은 모델에서, 바뀐 사실을 학습하면서 바뀌지 않은 사실의 질문을 섞어 복습한다", "", "복습과 함께 고치기"),
    ("ft", "(paper) 고치지 않은 모델에서, 바뀐 사실만 이어서 학습한다. 복습 없음", "", "복습 없이 고치기"),
]

V10_GROUPS = [("학습 전 모델 (참고)", ["base", "base-read"]), ("외운 뒤 고치지 않음 (참고)", ["world"]), ("처음부터 다시 외우기", ["retrain"]),
              ("같은 FLOPs, 같은 데이터에서 견주기 (주 질문)", ["samecost_mix", "ours"]), ("한쪽만 맞춘 MeMo식 (참고)", ["samecost_flops", "samecost"]),
              ("복습을 뺌", ["ft"])]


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


MERGE_SRC = {"merge_a0.25": "editonly", "merge_a0.5": "editonly", "mergeft_a0.25": "ft", "mergeft_a0.5": "ft"}


def cost_of(d, name, key="flops"):
    """학습에서 처리한 양. key는 examples, tokens, flops. 12월 1일 21시 전의 행은 학습 자료를 다시 만들어 센 값(tokens_<이름>.json)."""
    name = MERGE_SRC.get(name, name)
    t = J(os.path.join(d, f"train_{name}.json")) or {}
    c = J(os.path.join(d, f"tokens_{name}.json")) or {}
    return t.get(key) or c.get(key)


def fl(x):
    """FLOPs를 2.67×10<sup>16</sup>처럼 적는다."""
    m, e = f"{x:.2e}".split("e")
    return f"{m}×10<sup>{int(e)}</sup>"


def cost_pct(d, name):
    b, t = cost_of(d, "retrain"), cost_of(d, name)
    return (round(100 * t / b, 1), t) if b and t else (None, None)


def state_of(key):
    """eval json이 있으면 끝, 학습이나 재기 로그가 있으면 도는 중, 아니면 기다림."""
    base = key.replace("-read", "")
    ev = J(os.path.join(RUN15, f"eval_{key}.json"))
    if ev and "multihop_edited" in ev:
        return "done", ev
    logs = [f"eval_{base}{'_read' if '-read' in key else ''}.log", f"train_{base}.log"] + ([f"seq_{base[4:]}.log"] if base.startswith("seq_") else [])
    if any(os.path.exists(os.path.join(LOG15, l)) for l in logs):
        return "run", ev
    return "wait", ev


def v10_state(spec=None):
    spec = spec or V10_ROWS
    rows = []
    for key, name, cost, short in spec:
        st, ev = state_of(key)
        mode = key.split("-")[0]
        pc, ab = cost_pct(RUN15, mode)
        if mode == "world" or cost == "0":
            pc, ab = None, None
        ex = None if (mode == "world" or cost == "0") else cost_of(RUN15, mode, "examples")
        inf = (J(os.path.join(RUN15, f"infer_{key}.json")) or {}).get("flops_per_query")
        rows.append({"key": key, "name": name, "short": short, "cost": cost, "pc": pc, "fl": ab, "ex": ex, "inf": inf, "state": st,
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
    p = paired("ours", "samecost_mix", "edited")
    p0 = paired("ours", "samecost", "edited")
    q = "같은 FLOPs, 같은 데이터에서 MeMo식보다 나은가 (주 질문)"
    cb = "바뀐 답 사례에서 (ours)가 높고 구간이 0을 넘으면 통과"
    if p:
        out.append((q, f"FLOPs 28.5%, 예시 131,168개로 같을 때 (ours) {R['ours']['ed']}% 대 MeMo식 {R['samecost_mix']['ed']}%, 차이 {p[0]:+} (95% 구간 {p[1]:+} ~ {p[2]:+})", "ok" if p[1] > 0 else "no", cb))
    elif p0:
        out.append((q, f"FLOPs와 데이터를 함께 맞춘 행을 다시 돌린다. 예시 수만 맞춘 처음 행(FLOPs 23% 더 씀)과는 (ours) {R['ours']['ed']}% 대 {R['samecost']['ed']}%, 차이 {p0[0]:+} (95% 구간 {p0[1]:+} ~ {p0[2]:+})였다", "na", cb))
    else:
        out.append((q, "두 행이 다 끝나면 채워진다", "na", cb))
    tr_o, tr_r = cost_of(RUN15, "ours"), cost_of(RUN15, "retrain")
    if R["ours"]["ed"] is not None and R["retrain"]["ed"] is not None and tr_o and tr_r:
        ratio = 100 * tr_o / tr_r
        ok = R["ours"]["ed"] >= R["retrain"]["ed"] - 3 and ratio <= 40
        out.append(("다시 외우기에 견줄 만한가", f"(ours) {R['ours']['ed']}% 대 다시 외우기 {R['retrain']['ed']}%, 학습 FLOPs {ratio:.1f}%", "ok" if ok else "no",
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
    keys = [("world", "(paper) 고치지 않음"), ("retrain", "(paper) 처음부터 다시 외우기"), ("samecost", "(paper) MeMo식, FLOPs·데이터 맞춤"), ("samecost_fl", "(paper) MeMo식, FLOPs만 맞춤 (참고, 예시 15~19% 적음)"), ("ours", "(ours) 복습과 함께 고치기")]
    head = "".join(f"<th>{E(n)}개 편집 (바뀌는 몫 {sh})</th>" for n, sh, _ in shares)
    body, any_res, all_res = "", False, True
    for k, nm in keys:
        cells = ""
        for n, sh, d in shares:
            k2 = "samecost_mix" if (k == "samecost" and d != os.path.join(RUN15, "e6334")) else k   # 편집 1,000, 3,000개는 FLOPs·데이터 맞춤 행을 따로 돌렸다. 6,334개는 기본값이 그것이다
            if k == "samecost_fl":   # FLOPs만 맞춘 행: 편집 1,000개는 samecost_flops, 3,000개는 처음 돌린 samecost. 6,334개는 돌리지 않았다
                k2 = {RUN15: "samecost_flops", os.path.join(RUN15, "e3000"): "samecost"}.get(d, "없음")
            ev = J(os.path.join(d, f"eval_{k2}.json"))
            pc, _ = cost_pct(d, k2)
            if ev and "multihop_edited" in ev:
                any_res = True
                exn = cost_of(d, k2, "examples")
                c = (f" · FLOPs {pc}%" if pc and k not in ("world",) else "") + (f" · 예시 {exn:,}" if exn and k not in ("world",) else "")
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
      <p class="cond"><b>같은 조건.</b> v1.0과 같다. 편집 수마다 사례 묶음이 달라서 세상 사실 외우기부터 따로 한다. 숫자는 바뀐 답 사례의 여러 단계 정답률이고, 옆의 작은 글씨는 원래 답 사례의 정답률, 학습 FLOPs(다시 외우기를 100%로), 학습 예시 수다. MeMo식은 (ours)와 FLOPs와 데이터 양을 함께 맞췄다.</p></div>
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


def version_tab(vid, state, title, want, rows, crit, extra="", note="", groups=None, cost_card=""):
    f = lambda x: "–" if x is None else f"{x}%"
    is_o = lambda r: r["name"].startswith("(ours)")
    ot = lambda r: ' <b class="tg tg-ours">(ours)</b>' if is_o(r) else ""

    def tr(r):
        m = re.match(r"^\((ours|paper|mixed)\)\s*(.*)$", r["name"])
        tg, desc = (m.group(1), m.group(2)) if m else ("", r["name"])
        nm = f'<b class="tg tg-{tg}">({tg})</b> <b>{E(r["short"])}</b><div class="sm">{E(desc)}</div>'
        inf = f'<div class="sm">추론 {fl(r["inf"])}/질문</div>' if r.get("inf") else ""
        if r.get("pc") is not None:
            cst = f'<b>{r["pc"]}%</b><div class="sm">{fl(r["fl"])}</div>{inf}'
        else:
            cst = f'<span class="sm">고치는 학습 없음</span>{inf}'
        dat = f'<b>{r["ex"]:,}</b><div class="sm">예시</div>' if r.get("ex") else '<span class="sm">없음</span>'
        return (f'<tr{" class=\"hl\"" if is_o(r) else ""}><td class="nm2">{nm}</td><td class="n">{cst}</td><td class="n">{dat}</td>'
                f'<td class="n big2">{f(r["ed"])}</td><td class="n big2">{f(r["un"])}</td><td class="n">{f(r["hop_ed"])} / {f(r["hop_un"])}</td><td>{chip(r["state"])}</td></tr>')
    if groups:
        R = {r["key"]: r for r in rows}
        trs = "".join(f'<tr class="grp"><td colspan="7">{E(g)}</td></tr>' + "".join(tr(R[k]) for k in ks if k in R) for g, ks in groups)
        rows = [R[k] for _, ks in groups for k in ks if k in R]
    else:
        trs = "".join(tr(r) for r in rows)

    def meta(r):
        a = [f"학습 FLOPs {r['pc']}%" if r.get("pc") is not None else "고치는 학습 없음"]
        if r.get("ex"):
            a.append(f"예시 {r['ex']:,}개")
        if r.get("inf") and r["key"].endswith("-read"):
            a.append(f"읽기 때문에 질문당 추론 {fl(r['inf'])}")
        return " · ".join(a)
    bars = "".join(f'<div class="nm">{E(r["short"])}{ot(r)}<div class="bm">{meta(r)}</div></div>{bar(r["ed"], "o" if is_o(r) else "")}<div class="v">{f(r["ed"])}</div>' for r in rows)
    bars_un = "".join(f'<div class="nm">{E(r["short"])}{ot(r)}<div class="bm">{meta(r)}</div></div>{bar(r["un"], "o" if is_o(r) else "")}<div class="v">{f(r["un"])}</div>' for r in rows)
    cr = "".join(f'<div class="crit"><div class="ct">{chip(s)} <b>{E(t)}</b></div><div class="cv">{E(v)}</div><div class="cb">기준: {E(b)}</div></div>' for t, v, s, b in crit)
    return f"""<section id="t-{vid}" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">{vid}</span> {chip(state)}</div><h2>{E(title)}</h2>
      <p class="lead"><b>보고 싶은 것.</b> {want}</p>{extra}
      <p class="cond"><b>같은 조건.</b> 기억 모델 Qwen3.5-0.8B, 외우는 방법은 모든 행에 같다(9B가 사실마다 만든 질문 6개). 묻는 모델은 Claude Haiku 5.5로 모든 행에 같고, 질문을 한 단계씩 나눠 기억에 묻는다. 학습 비용은 학습 FLOPs다. 예시마다 길이로 계산해 더했고(행렬 곱 6 × 7.52억 × 토큰에 attention 계산 2~3%), 처음부터 다시 외우기를 100%로 놓는다. 벤치마크는 MQuAKE-Remastered CF-6334의 편집 1,000개 설정이다.</p></div>
    <div class="card"><h2>결과: 여러 단계 정답률</h2><div class="sub">사례마다 같은 뜻의 질문 셋 가운데 하나라도 맞으면 맞음(MQuAKE의 multi-hop accuracy). 높을수록 좋다. 막대 이름 아래 작은 글씨는 고치는 학습 FLOPs(다시 외우기 = 100%)와 학습 예시 수다. 저장소를 읽는 행은 읽느라 늘어난 질문당 추론 FLOPs도 적었다(읽지 않으면 질문당 약 5.6×10<sup>10</sup>)</div>
      <h3>바뀐 답 사례 1,000개: 새 값으로 답해야 맞음</h3><div class="bars">{bars}</div>
      <h3>원래 답 사례 2,010개: 바뀌지 않은 사실로 답해야 맞음</h3><div class="bars">{bars_un}</div>
      <h3>표로 보기</h3><div class="tw"><table class="rt"><thead><tr><th>방법</th><th>고치는 학습 FLOPs<br><span class="sm">다시 외우기 = 100%</span></th><th>학습 데이터<br><span class="sm">epoch을 모두 더한 예시 수</span></th><th>바뀐 답 사례<br><span class="sm">새 값으로 답해야 맞음</span></th><th>원래 답 사례<br><span class="sm">바뀌지 않은 사실로</span></th><th>기억의 단계 정답률<br><span class="sm">바뀐 사슬 / 원래 사슬</span></th><th>상태</th></tr></thead><tbody>{trs}</tbody></table></div>
      <p class="note">기억의 단계 정답률은 묻는 모델 없이 정답 사슬의 단계 질문(예: "Who is the author of The French Lieutenant's Woman?")을 기억에 바로 물은 값이다. 기억 자체가 사실을 얼마나 맞게 갖고 있는지를 본다. 모든 정답률은 높을수록 좋다.</p></div>{cost_card}
    <div class="card"><h2>판정 (결과를 보기 전에 정한 기준)</h2>{cr}{note}</div>
    </section>"""


# ------------------------------------------------------------------ 그림: 꺾은선
def svg_lines(series, xticks, xlab, ylab, ymin=None, ymax=100, fmtx=lambda x: f"{x}"):
    """series: [(이름, 색 번호 1~3, [(x, y), ...])]. 점에 마우스를 올리면 값이 보인다. 이름은 선 끝에 바로 적는다."""
    pts = [y for _, _, ps in series for _, y in ps]
    if not pts:
        return '<p class="note">아직 그릴 값이 없다.</p>'
    lo = ymin if ymin is not None else max(0, (min(pts) // 10) * 10)
    hi = ymax
    W, H, L, R, T, B = 640, 272, 46, 150, 28, 40
    x0, x1 = min(xticks), max(xticks)
    X = lambda x: L + (W - L - R) * ((x - x0) / (x1 - x0) if x1 > x0 else 0.5)
    Y = lambda y: T + (H - T - B) * (1 - (y - lo) / (hi - lo if hi > lo else 1))
    g = ""
    step = 10 if hi - lo > 30 else 5
    v = lo
    while v <= hi + 1e-9:
        g += f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/><text x="{L - 6}" y="{Y(v) + 4:.1f}" class="ax" text-anchor="end">{v:g}</text>'
        v += step
    for x in xticks:
        g += f'<text x="{X(x):.1f}" y="{H - B + 16}" class="ax" text-anchor="middle">{E(fmtx(x))}</text>'
    g += f'<text x="{(L + W - R) / 2:.0f}" y="{H - 4}" class="ax" text-anchor="middle">{E(xlab)}</text>'
    g += f'<text x="{L}" y="12" class="ax">{E(ylab)}</text>'
    lines, labels = "", []
    for name, c, ps in series:
        ps = sorted(ps)
        if not ps:
            continue
        if len(ps) > 1:
            lines += f'<polyline class="ln s{c}" points="{" ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in ps)}"/>'
        for x, y in ps:
            lines += f'<circle class="pt s{c}" cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4.5"><title>{E(name)}: {fmtx(x)}에서 {y}%</title></circle>'
        labels.append([Y(ps[-1][1]), X(ps[-1][0]), name, c, ps[-1][1]])
    labels.sort()
    for i in range(1, len(labels)):   # 이름표가 겹치지 않게 14px씩 띄운다
        labels[i][0] = max(labels[i][0], labels[i - 1][0] + 14)
    lab = "".join(f'<text x="{x + 9:.1f}" y="{y + 4:.1f}" class="dl">{E(n)} {v}%</text>' for y, x, n, c, v in labels)
    leg = "".join(f'<span class="lgi"><i class="sw s{c}"></i>{E(n)}</span>' for n, c, ps in series)
    return f'<div class="legend">{leg}</div><div class="chart"><svg viewBox="0 0 {W} {H}" role="img" aria-label="{E(ylab)}">{g}{lines}{lab}</svg></div>'


# ------------------------------------------------------------------ v1.5: 비용을 여러 수준으로
V15_PAIRS = [("r1e1", "가장 쌈: 복습 1배, 1 epoch"), ("r1e2", "쌈: 복습 1배, 2 epoch"), ("", "v1.0: 복습 2배, 4 epoch"), ("r4e4", "비쌈: 복습 4배, 4 epoch")]


def v15_tab():
    body, po, ps, pu_o, pu_s, sts = "", [], [], [], [], []
    for suf, lab in V15_PAIRS:
        o, m = ("ours_" + suf, "samecost_" + suf) if suf else ("ours", "samecost_mix")
        so, eo = state_of(o)
        sm, es = state_of(m)
        sts += [so, sm]
        cost, _ = cost_pct(RUN15, o)
        p = paired(o, m, "edited") if so == "done" and sm == "done" else None
        f = lambda e, k: f"{pct(e[k])}%" if e and k in e else "–"
        if cost is not None and eo:
            po.append((cost, pct(eo["multihop_edited"])))
            pu_o.append((cost, pct(eo["multihop_unedited"])))
        if cost is not None and es:
            ps.append((cost, pct(es["multihop_edited"])))
            pu_s.append((cost, pct(es["multihop_unedited"])))
        d = f"{p[0]:+} ({p[1]:+} ~ {p[2]:+})" if p else "–"
        exn = cost_of(RUN15, o, "examples")
        body += (f'<tr><td>{E(lab)}</td><td class="n">{f"{cost}%" if cost is not None else "–"}</td><td class="n">{f"{exn:,}" if exn else "–"}</td><td>{chip(so if so != "done" or sm != "done" else "done")}</td>'
                 f'<td class="n big2">{f(eo, "multihop_edited")}</td><td class="n big2">{f(es, "multihop_edited")}</td><td class="n">{d}</td>'
                 f'<td class="n">{f(eo, "multihop_unedited")}</td><td class="n">{f(es, "multihop_unedited")}</td></tr>')
    xt = sorted({x for x, _ in po + ps}) or [0, 100]
    ch1 = svg_lines([("(ours) 복습과 함께 고치기", 1, po), ("(paper) MeMo식, FLOPs·데이터 맞춤", 2, ps)], xt, "학습 FLOPs (처음부터 다시 외우기 = 100%)", "바뀐 답 사례 정답률 %", ymin=None, fmtx=lambda x: f"{x}%")
    ch2 = svg_lines([("(ours) 복습과 함께 고치기", 1, pu_o), ("(paper) MeMo식, FLOPs·데이터 맞춤", 2, pu_s)], xt, "학습 FLOPs (처음부터 다시 외우기 = 100%)", "원래 답 사례 정답률 %", ymin=None, fmtx=lambda x: f"{x}%")
    # seed 1 반복
    srow = ""
    for a, b, nm in [("ours", "ours_s1", "(ours) 복습과 함께 고치기"), ("samecost_mix", "samecost_s1", "(paper) MeMo식, FLOPs·데이터 맞춤"), ("ft", "ft_s1", "(paper) 복습 없이 고치기")]:
        _, ea = state_of(a)
        sb, eb = state_of(b)
        g = lambda e, k: f"{pct(e[k])}%" if e and k in e else "–"
        srow += f'<tr><td class="nm2">{tag(nm)}</td><td>{chip(sb)}</td><td class="n">{g(ea, "multihop_edited")} / {g(eb, "multihop_edited")}</td><td class="n">{g(ea, "multihop_unedited")} / {g(eb, "multihop_unedited")}</td></tr>'
    new = [x for i, x in enumerate(sts) if i not in (4, 5)]   # 4, 5번째는 v1.0에서 이미 잰 짝
    st = "done" if all(x == "done" for x in new) else ("run" if any(x in ("run", "done") for x in new) else "wait")
    html_ = f"""<section id="t-v1.5" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">v1.5</span> {chip(st)}</div><h2>학습 비용을 바꿔도 같은가</h2>
      <p class="lead"><b>보고 싶은 것.</b> v1.0에서 예시 수만 맞춘 MeMo식(FLOPs 35.0%)과 (ours)(28.5%)는 갈리지 않았다(96.4% 대 97.4%). FLOPs와 데이터를 함께 맞춘 비교는 v1.0 탭에서 다시 잰다. 비용을 낮추면 MeMo식은 그 비용을 사실 5,186개 전체에 나눠 써서 바뀐 사실 1,358개를 덜 본다. 비용을 낮추고 높여 가며 같은 짝을 다시 잰다.</p>
      <p class="cond"><b>같은 조건.</b> v1.0과 같다. 짝마다 두 행의 학습 FLOPs와 학습 예시 수가 같다(MeMo식을 (ours)와 같은 종류, 같은 개수의 예시로 만든다). 결과 전에 "판정하지 않고 적기만 한다"고 정했다.</p></div>
    <div class="card"><h2>결과: 바뀐 답 사례의 여러 단계 정답률</h2><div class="sub">높을수록 좋다. 점에 마우스를 올리면 값이 보인다</div>{ch1}
      <h3>원래 답 사례 (바뀌지 않은 사실로 답해야 맞음)</h3>{ch2}
      <div class="tw" style="margin-top:16px"><table><thead><tr><th>짝</th><th>학습 FLOPs<br><span class="sm">다시 외우기 = 100%</span></th><th>학습 데이터<br><span class="sm">예시 수, 두 행 같음</span></th><th>상태</th><th>(ours) 바뀐 답</th><th>MeMo식 바뀐 답</th><th>차이 (95% 구간)</th><th>(ours) 원래 답</th><th>MeMo식 원래 답</th></tr></thead><tbody>{body}</tbody></table></div></div>
    <div class="card"><h2>같은 조건에서 seed만 바꿔 한 번 더</h2><div class="sub">v1.0의 값 / seed 1의 값. 두 값이 가까우면 v1.0의 숫자가 우연이 아니다</div>
      <div class="tw"><table><thead><tr><th>행</th><th>seed 1 상태</th><th>바뀐 답 사례</th><th>원래 답 사례</th></tr></thead><tbody>{srow}</tbody></table></div></div></section>"""
    line = "GPU가 비는 대로 대기열에서 시작" if st == "wait" else ("도는 중" if st == "run" else "끝")
    return html_, st, line


# ------------------------------------------------------------------ v1.6: 여러 번에 나눠 들어올 때
V16_ROWS = [
    ("seq_ft", "(paper) 번마다 바뀐 사실만 이어서 학습, 복습 없음", "", "복습 없이 고치기"),
    ("seq_samecost", "(paper) 번마다 지금 유효한 사실 전체에서 고르게 뽑아 학습. (ours)와 예시의 종류와 개수가 같아 FLOPs와 데이터 양이 같다", "", "MeMo식, FLOPs·데이터 맞춤"),
    ("retrain", "(paper) 참고값: 다 들어온 뒤 한 번 처음부터 다시 외우기 (v1.0의 값)", "100%", "다시 외우기 (참고)"),
    ("seq_ours", "(ours) 번마다 바뀐 사실을 복습과 함께 고침", "", "복습과 함께 고치기"),
]


def seq_steps(m):
    """번마다 적은 단계별 정답률. 끝났으면 train json에서, 도는 중이면 로그에서 읽는다."""
    t = J(os.path.join(RUN15, f"train_seq_{m}.json"))
    if t:
        return t["per_step"]
    out = []
    lp = os.path.join(LOG15, f"seq_{m}.log")
    if os.path.exists(lp):
        for l in open(lp, encoding="utf-8", errors="ignore"):
            if l.startswith("seq {"):
                try:
                    out.append(json.loads(l[4:]))
                except Exception:
                    pass
    return out


def v16_criteria(rows):
    R = {r["key"]: r for r in rows}
    out = []
    p = paired("seq_ours", "seq_samecost", "edited") if R["seq_ours"]["ed"] is not None and R["seq_samecost"]["ed"] is not None else None
    out.append(("같은 FLOPs, 같은 데이터에서 MeMo식보다 나은가 (주 질문)",
                f"(ours) {R['seq_ours']['ed']}% 대 FLOPs와 데이터를 맞춘 MeMo식 {R['seq_samecost']['ed']}%, 차이 {p[0]:+} (95% 구간 {p[1]:+} ~ {p[2]:+})" if p else "두 행이 다 끝나면 채워진다",
                ("ok" if p[1] > 0 else "no") if p else "na", "바뀐 답 사례에서 (ours)가 높고 구간이 0을 넘으면 통과"))
    if R["seq_ours"]["un"] is not None and R["seq_ft"]["un"] is not None:
        out.append(("나눠 들어와도 복습이 다른 사실을 지키는가", f"원래 답 사례에서 (ours) {R['seq_ours']['un']}% 대 복습 없이 {R['seq_ft']['un']}%",
                    "ok" if R["seq_ours"]["un"] > R["seq_ft"]["un"] + 5 else "no", "5점 넘게 높으면 통과"))
    else:
        out.append(("나눠 들어와도 복습이 다른 사실을 지키는가", "두 행이 다 끝나면 채워진다", "na", "5점 넘게 높으면 통과"))
    return out


def v16_tab():
    rows = v10_state(V16_ROWS)
    cols = [("ours", 1, "(ours) 복습과 함께 고치기"), ("samecost", 2, "(paper) MeMo식, FLOPs·데이터 맞춤"), ("ft", 3, "(paper) 복습 없이 고치기")]
    S = {m: seq_steps(m) for m, _, _ in cols}
    K = 10
    ch = lambda k, yl: svg_lines([(n, c, [(r["step"], round(100 * r[k], 1)) for r in S[m] if k in r]) for m, c, n in cols], list(range(1, K + 1)), "몇 번째로 들어왔나 (번마다 바뀐 사실 125~148개)", yl, ymin=None, fmtx=lambda x: f"{x}")
    base_fl = cost_of(RUN15, "retrain")

    def tot(m):
        rs = S[m]
        if not rs:
            return f"{E(dict((a, n) for a, _, n in cols)[m])}: 아직 없음"
        f_ = sum(r.get("flops") or 0 for r in rs)
        e_ = sum(r.get("examples") or 0 for r in rs)
        return f"{E(dict((a, n) for a, _, n in cols)[m])}: {len(rs)}번까지 학습 FLOPs {100 * f_ / base_fl:.1f}% ({fl(f_)}), 예시 {e_:,}개"
    totals = '<p class="note">' + "<br>".join(tot(m) for m, _, _ in cols) + "</p>"
    charts = totals + (f'<h3>지금까지 들어온 바뀐 사실: 단계 질문을 기억에 바로 물은 정답률</h3>{ch("hop_sofar", "정답률 %")}'
              f'<h3>첫 번에 들어온 바뀐 사실: 뒤에 들어온 것을 배우는 동안 잊지 않는가</h3>{ch("hop_first", "정답률 %")}'
              f'<h3>바뀌지 않은 사실 (원래 답 사례 600개의 단계)</h3>{ch("hop_unedited", "정답률 %")}')
    sts = [r["state"] for r in rows if r["key"] != "retrain"]
    st = "done" if all(x == "done" for x in sts) else ("run" if any(x in ("run", "done") for x in sts) or any(S.values()) else "wait")
    ex = """<div class="ex"><div class="exk">이 버전에서 달라지는 것</div><p>v1.0에서는 바뀐 사실 1,358개가 한꺼번에 들어왔다. 여기서는 10번에 나눠 들어온다. 한 사례의 사슬에 같이 나오는 편집은 같은 번에 넣는다. 예를 들어 The French Lieutenant's Woman의 저자가 William Gibson으로 바뀐다는 편집이 어느 번에 들어오면, 그 번에 그것을 고친다. 번마다 쓰는 학습 FLOPs와 학습 예시 수는 (ours)와 MeMo식이 같다.</p></div>"""
    tab = version_tab("v1.6", st, "바뀐 사실이 여러 번에 나눠 들어오면",
                      "실제로는 사실이 조금씩 바뀐다. 바뀐 사실 1,358개를 10번에 나눠 차례로 넣는다. 번마다 같은 학습 비용을 쓸 때 (ours)가 MeMo식보다 다 들어온 뒤의 여러 단계 질문을 더 맞히는가.",
                      rows, v16_criteria(rows), ex)
    tab = tab.replace('<div class="card"><h2>판정', f'<div class="card"><h2>번마다 기억이 어떻게 바뀌나</h2><div class="sub">묻는 모델 없이 정답 사슬의 단계 질문을 기억에 바로 물었다. 높을수록 좋다</div>{charts}</div><div class="card"><h2>판정', 1)
    R = {r["key"]: r for r in rows}
    line = (f"(ours) {R['seq_ours']['ed']}% 대 FLOPs와 데이터를 맞춘 MeMo식 {R['seq_samecost']['ed']}% (바뀐 답 사례)" if R["seq_ours"]["ed"] is not None and R["seq_samecost"]["ed"] is not None
            else ("도는 중" if st == "run" else "GPU가 비는 대로 대기열에서 시작"))
    return tab, st, line


def _done(rows, keys):
    R = {r["key"]: r for r in rows}
    return all(R.get(k, {}).get("ed") is not None for k in keys)


def cost_card():
    """v1.0의 비용 표: 같은 비용 MeMo식을 무엇으로 맞췄나."""
    b = {k: cost_of(RUN15, "retrain", k) for k in ("examples", "tokens", "flops")}
    rows = [("retrain", "(paper)", "처음부터 다시 외우기", "기준 (100%)", None),
            ("samecost", "(paper)", "MeMo식, 예시 수만 맞춤", "(ours)와 예시 수가 같다. FLOPs는 23% 더 든다", "examples"),
            ("samecost_tok", "(paper)", "MeMo식, 토큰 수 맞춤", "(ours)와 토큰 수가 같다. FLOPs 맞춤과 예시 3개만 달라 따로 학습하지 않는다", "tokens"),
            ("samecost_flops", "(paper)", "MeMo식, FLOPs만 맞춤", "(ours)와 FLOPs가 같다. 예시는 19% 적다", "flops"),
            ("samecost_mix", "(paper)", "MeMo식, FLOPs·데이터 맞춤", "(ours)와 예시의 종류와 개수가 같아 FLOPs도 같다. 주 질문은 이 행과 견준다", ("examples", "flops")),
            ("ours", "(ours)", "복습과 함께 고치기", "", None),
            ("ft", "(paper)", "복습 없이 고치기", "", None)]
    out = ""
    for k, tg, nm, how, mk in rows:
        v = {x: cost_of(RUN15, k, x) for x in ("examples", "tokens", "flops")}
        if not v["examples"]:
            continue
        cell = lambda x, txt: f'<td class="n{" mk" if (mk == x or (isinstance(mk, tuple) and x in mk)) else ""}">{txt}<div class="sm">{100 * v[x] / b[x]:.1f}%</div></td>'
        out += (f'<tr{" class=\"hl\"" if tg == "(ours)" else ""}><td class="nm2"><b class="tg tg-{tg[1:-1]}">{tg}</b> <b>{E(nm)}</b><div class="sm">{E(how)}</div></td>'
                + cell("examples", f"{v['examples']:,}") + cell("tokens", f"{v['tokens'] / 1e6:.2f}M") + cell("flops", fl(v["flops"])) + "</tr>")
    return f"""<div class="card"><h2>비용 표: MeMo식을 무엇으로 맞췄나</h2>
      <div class="sub">고치는 학습 한 번에 처리한 양. 아래 작은 글씨는 처음부터 다시 외우기를 100%로 놓은 값이고, 굵은 테두리 칸이 그 행이 맞춘 기준이다</div>
      <div class="tw"><table class="ct"><thead><tr><th>방법</th><th>학습 예시 수</th><th>토큰 수</th><th>학습 FLOPs</th></tr></thead><tbody>{out}</tbody></table></div>
      <p class="note">FLOPs는 예시마다 길이 T로 계산해 더했다. 행렬 곱 6 × 7.52억 × T에, full attention 6층의 길이 제곱 항과 linear attention 18층의 state 계산을 더한 값이다. 이 둘은 합쳐 2~3%라서 토큰 수로 맞추나 FLOPs로 맞추나 거의 같다. 예시 수로 맞추면 다르다. 문장 쪽지를 주고 읽게 하는 예시가 가장 긴데, MeMo식은 이 예시가 절반쯤이고 (ours)는 4분의 1쯤이라 같은 예시 수에서 FLOPs가 23% 더 든다.</p></div>"""


def v10_note(rows):
    if not _done(rows, ["ours", "samecost", "retrain"]):
        return ""
    R = {r["key"]: r for r in rows}
    p = paired("ours", "retrain", "edited")
    tok = " ".join(x for x in [f"FLOPs만 맞춘 MeMo식(예시 19% 적음)은 {R['samecost_flops']['ed']}%였다." if R["samecost_flops"]["ed"] is not None else "",
                               f"FLOPs와 데이터를 함께 맞춘 MeMo식은 {R['samecost_mix']['ed']}%였다." if R["samecost_mix"]["ed"] is not None else "FLOPs와 데이터를 함께 맞춘 MeMo식은 GPU 7에서 돌고 있다."] if x)
    return f"""<div class="interp"><b>읽는 법.</b> 처음에는 비용을 학습 예시 수로 맞췄다. 그런데 방법마다 예시 길이가 달라, 같은 예시 수에서 MeMo식이 FLOPs를 23% 더 썼다(다시 외우기의 35.0% 대 (ours) 28.5%). 그렇게 더 쓰고도 96.4%로 (ours) 97.4%보다 낮았지만 차이는 구간 안이었다. {tok}
      <br>MeMo식도 바뀐 뒤의 사실 전체를 다시 보므로, 바뀐 사실과 바뀌지 않은 사실을 둘 다 학습한다. 이 비용에서는 두 방법 모두 바뀐 사실을 거의 다 외웠다(기억에 단계 질문을 바로 물으면 (ours) 99.7%, MeMo식 99.5%). 두 방법이 서로 다르게 답한 36개 사례 가운데 30개는 진 쪽의 기억도 단계 사실을 다 갖고 있었다. 이 정도 차이는 묻는 모델이 질문을 나눠 잇는 과정의 흔들림이다. 다시 외우기와도 차이가 {p[0]:+}점(구간 {p[1]:+} ~ {p[2]:+})으로 가를 수 없다.
      <br>차이가 난다면 비용이 더 낮을 때다. 비용이 낮으면 MeMo식은 그 비용을 사실 5,186개 전체에 나눠 써서 바뀐 사실 1,358개를 덜 보게 된다. 그래서 v1.5에서 비용을 낮춰 같은 짝을 다시 잰다. 바뀐 사실이 여러 번에 나눠 조금씩 들어오는 경우는 v1.6에서 잰다.</div>"""


def v11_note(rows):
    if not _done(rows, ["merge_a0.25", "merge_a0.5"]):
        return ""
    R = {r["key"]: r for r in rows}
    ft = [k for k in ("mergeft_a0.25", "mergeft_a0.5") if R.get(k, {}).get("ed") is not None]
    ftt = (" 결과를 본 뒤 더한 WikiBigEdit식 합치기는 고치지 않은 모델에서 바뀐 사실만 이어서 학습한 모델(복습 없이 고치기)을 원래 모델과 섞는다. 바뀐 답 사례가 " + ", ".join(f"섞는 비율 {k.split('_a')[1]}에서 {R[k]['ed']}%" for k in ft) + f"였다. 섞는 비율을 올릴수록 복습 없이 고친 모델(바뀐 답 {R['ft']['ed'] if 'ft' in R else 78.0}%, 원래 답 36.0%)에 가까워지고, 내릴수록 고치지 않은 모델(2.4%, 98.1%)에 가까워진다. 두 점 사이에서 한쪽을 얻으면 다른 쪽을 잃는다. (ours)는 두 사례 모두 97.4%다. 이 두 행은 결과를 본 뒤 더했으므로 판정에 넣지 않는다.") if ft else " 결과를 본 뒤 더한 WikiBigEdit식 합치기 두 행은 재는 중이고, 판정에는 넣지 않는다."
    return f"""<div class="interp"><b>읽는 법.</b> 학습 전 모델에서 바뀐 사실만 따로 외운 모델을 섞으면 바뀐 값이 거의 들어가지 않았다. 단계 질문을 기억에 바로 물으면 섞는 비율 0.25에서 {R['merge_a0.25']['hop_ed']}%, 0.5에서 {R['merge_a0.5']['hop_ed']}%로, 고치지 않은 world({R['world']['hop_ed']}%)와 비슷하다. 서로 따로 학습한 두 모델의 weight를 평균하면 한쪽이 외운 내용이 살아남지 않는다는 뜻으로 본다.{ftt}</div>"""


def v13_note(rows):
    if not _done(rows, ["ours-read", "base-read", "world-read"]):
        return ""
    p = paired("ours-read", "ours", "edited")
    R = {r["key"]: r for r in rows}
    return f"""<div class="interp"><b>읽는 법.</b> 고친 모델은 읽지 않고 외운 것만으로도 97.4%라서, 읽기를 붙여도 {R['ours-read']['ed']}%로 차이가 {p[0]:+}점(구간 {p[1]:+} ~ {p[2]:+})이다. 외우기만으로 찾아 읽기(93.4%)보다 높다. 반대로 고치지 않은 모델은 새 값이 적힌 문장을 읽고도 {R['world-read']['ed']}%만 맞혔다. 외운 옛 값이 읽은 새 값을 이기는 일이 잦다. 외워 두는 기억을 쓰려면 고치는 단계가 꼭 필요하다는 근거다.</div>"""


# ------------------------------------------------------------------ v2.0: EvolvingQA, 달마다 들어오는 실제 변경 (실험 16)
RUN16 = os.path.join(ROOT, "runs", "exp16")
V20_METHODS = [("mix", "(paper) Mix-review: 이번 달 변경 + 다른 사실을 고르게 복습", 1), ("uniform", "(paper) 고르게 다시 학습 (MeMo식)", 2), ("ft", "(paper) 복습 없이 고치기", 3)]


def v20_stat(name, key="edited_new"):
    """매달 잰 값의 여섯 달 평균과, 마지막 달 값."""
    d = J(os.path.join(RUN16, f"stream_{name}.json"))
    if not d:
        return None
    ms = [r for r in d["per_month"] if key in r]
    return (round(100 * sum(r[key] for r in ms) / len(ms), 1), round(100 * ms[-1][key], 1), d) if ms else None


def v20_paired(a, b, B=2000):
    """두 흐름의 '새 답 정답률의 여섯 달 평균' 차이. edited 질문을 다시 뽑는 bootstrap 95% 구간."""
    import random
    facts = {f["id"]: f for f in (json.loads(l) for l in open(os.path.join(RUN16, "facts.jsonl"), encoding="utf-8"))}
    from exp1_wake_write import norm
    h = lambda pred, ans: bool(norm(ans)) and norm(ans) in norm(pred or "")

    def load(name):
        out = {}
        for m in range(1, 7):
            p = os.path.join(RUN16, f"preds_{name}_m{m}.jsonl")
            if not os.path.exists(p):
                return None
            for l in open(p, encoding="utf-8"):
                r = json.loads(l)
                if r["kind"] == "edited":
                    out[(r["id"], m)] = h(r["pred"], facts[r["id"]]["a"])
        return out
    A, Bm = load(a), load(b)
    if not A or not Bm:
        return None
    qids = sorted({q for q, _ in A})
    month = {q: facts[q]["month"] for q in qids}
    rng = random.Random(0)

    def stat(qs):
        accs = []
        for m in range(1, 7):
            cur = [q for q in qs if month[q] <= m]
            if cur:
                accs.append(sum(A[(q, m)] - Bm[(q, m)] for q in cur) / len(cur))
        return 100 * sum(accs) / len(accs)
    base = stat(qids)
    bs = sorted(stat([rng.choice(qids) for _ in qids]) for _ in range(B))
    return round(base, 1), round(bs[int(0.025 * B)], 1), round(bs[int(0.975 * B)], 1)


def v20_tab():
    rt = J(os.path.join(RUN16, "train_retrain.json")) or {}
    k0 = J(os.path.join(RUN16, "train_k0.json")) or {}
    base_fl = rt.get("flops")
    rows, any_run = "", False
    for budget, blab in [("tight", "빠듯한 예산"), ("normal", "넉넉한 예산")]:
        rows += f'<tr class="grp"><td colspan="8">{blab}</td></tr>'
        for m, nm, _ in V20_METHODS:
            name = f"{m}_{budget}"
            st = v20_stat(name)
            log = os.path.exists(os.path.join(LOG15.replace("exp15", "exp16"), f"stream_{name}.log"))
            any_run |= bool(st) or log
            if not st:
                rows += f'<tr><td class="nm2">{tag(nm)}</td><td colspan="6" class="sm">–</td><td>{chip("run" if log else "wait")}</td></tr>'
                continue
            d = st[2]
            od, nw, un = v20_stat(name, "edited_outdated"), v20_stat(name, "new"), v20_stat(name, "unchanged")
            fpc = f"{100 * d['flops'] / base_fl:.1f}%" if base_fl else "–"
            rows += (f'<tr><td class="nm2">{tag(nm)}</td><td class="n"><b>{fpc}</b><div class="sm">{fl(d["flops"])}</div></td><td class="n">{d["examples"]:,}</td>'
                     f'<td class="n big2">{st[0]}%<div class="sm">마지막 달 {st[1]}%</div></td><td class="n">{od[0]}%</td><td class="n">{nw[0]}%</td><td class="n">{un[1]}%</td><td>{chip("done")}</td></tr>')
    rag = J(os.path.join(RUN16, "stream_rag.json"))
    if rag:
        ms = [r for r in rag["per_month"] if r["month"] >= 1]
        mean = lambda k: round(100 * sum(r[k] for r in ms) / len(ms), 1)
        rows += f'<tr class="grp"><td colspan="8">학습하지 않음</td></tr><tr><td class="nm2">{tag("(paper) 찾아 읽기: 학습 전 0.8B가 지금 유효한 사실 문장 5개를 읽음")}</td><td class="n"><span class="sm">학습 없음</span></td><td class="n">0</td><td class="n big2">{mean("edited_new")}%</td><td class="n">{mean("edited_outdated")}%</td><td class="n">{mean("new")}%</td><td class="n">{round(100 * ms[-1]["unchanged"], 1)}%</td><td>{chip("done")}</td></tr>'
    if rt.get("eval"):
        e = rt["eval"]
        rows += f'<tr class="grp"><td colspan="8">참고</td></tr><tr><td class="nm2">{tag("(paper) 여섯 달 뒤 처음부터 다시 외우기 (한 번)")}</td><td class="n"><b>100%</b><div class="sm">{fl(rt["flops"])}</div></td><td class="n">{rt["examples"]:,}</td><td class="n big2">{round(100 * e["edited_new"], 1)}%<div class="sm">여섯 달 뒤 한 번</div></td><td class="n">{round(100 * e["edited_outdated"], 1)}%</td><td class="n">{round(100 * e["new"], 1)}%</td><td class="n">{round(100 * e["unchanged"], 1)}%</td><td>{chip("done")}</td></tr>'
    # 그림: 빠듯한 예산에서 달마다 새 답 정답률, 옛 답이 남은 비율
    ser = lambda key: [(nm, c, [(r["month"], round(100 * r[key], 1)) for r in (J(os.path.join(RUN16, f"stream_{m}_tight.json")) or {}).get("per_month", [])]) for m, nm, c in V20_METHODS]
    charts = (f'<h3>바뀐 사실: 새 답을 맞힌 비율 (빠듯한 예산, 높을수록 좋다)</h3>{svg_lines(ser("edited_new"), [1, 2, 3, 4, 5, 6], "몇 달째 (3월 ~ 8월)", "정답률 %", ymin=0)}'
              f'<h3>바뀐 사실: 옛 답이 남은 비율 (낮을수록 좋다)</h3>{svg_lines(ser("edited_outdated"), [1, 2, 3, 4, 5, 6], "몇 달째 (3월 ~ 8월)", "비율 %", ymin=0, ymax=60)}')
    p = v20_paired("mix_tight", "uniform_tight") if v20_stat("mix_tight") and v20_stat("uniform_tight") else None
    mt, ut = v20_stat("mix_tight"), v20_stat("uniform_tight")
    crit = [("빠듯한 예산에서 Mix-review가 고르게 다시 학습보다 바뀐 사실을 더 잘 고치나 (기준선끼리)",
             f"새 답 정답률의 여섯 달 평균 Mix-review {mt[0]}% 대 고르게 다시 학습 {ut[0]}%, 차이 {p[0]:+} (95% 구간 {p[1]:+} ~ {p[2]:+})" if p else "두 흐름이 다 끝나면 채워진다",
             ("ok" if p[1] > 0 else "no") if p else "na", "Mix-review가 높고 구간이 0을 넘으면 그렇다고 본다")]
    cr = "".join(f'<div class="crit"><div class="ct">{chip(s_)} <b>{E(t)}</b></div><div class="cv">{E(v)}</div><div class="cb">기준: {E(b)}</div></div>' for t, v, s_, b in crit)
    st_all = "done" if all(v20_stat(f"{m}_{b}") for m, _, _ in V20_METHODS for b in ("tight", "normal")) else ("run" if any_run or k0 else "plan")
    k0line = (f'처음 기억(사실 {k0.get("facts", 0):,}개)을 외우는 데 학습 FLOPs {fl(k0["flops"])}, 예시 {k0["examples"]:,}개를 썼다. 외운 뒤 edited의 옛 답을 맞힌 비율은 {round(100 * k0["eval"].get("edited_old_known", 0), 1)}%, 바뀌지 않은 사실은 {round(100 * k0["eval"].get("unchanged", 0), 1)}%다.'
              if k0.get("flops") else "처음 기억을 외우는 중이거나 기다리는 중이다.")
    # 진행 상황: 로그에서 단계마다 마지막 줄을 읽는다
    L16 = os.path.join(ROOT, "logs", "exp16")
    def last(fn, pat):
        p_ = os.path.join(L16, fn)
        if not os.path.exists(p_):
            return None
        xs = [l.strip() for l in open(p_, encoding="utf-8", errors="ignore") if re.match(pat, l)]
        return xs[-1] if xs else ""
    prog = []
    g = last("genqa.log", r"^genqa (done|\d)")
    if g is not None:
        m_ = re.search(r"genqa done (\d+) 질문이 없는 문장 (\d+)", g or "")
        prog.append(("9B가 사실 문장마다 학습용 질문 6개 만들기", f"끝. 문장 {int(m_.group(1)):,}개 가운데 {int(m_.group(1)) - int(m_.group(2)):,}개가 질문을 얻었다" if m_ else "도는 중"))
    g2 = last("genqa2.log", r"^(genqa2|다시 만들)")
    if g2 is not None:
        m_ = re.search(r"genqa2 done 질문이 없는 문장 (\d+) / (\d+)", g2 or "")
        m2 = re.search(r"genqa2 (\d) (\d+) / (\d+)", g2 or "")
        prog.append(("질문을 얻지 못한 문장을, 답을 알려 주는 지시문으로 다시 만들기",
                     f"끝. 아직 질문이 없는 문장 {int(m_.group(1)):,}개" if m_ else (f"{int(m2.group(1)) + 1}번째 바퀴까지 {int(m2.group(2)):,} / {int(m2.group(3)):,}개를 얻었다" if m2 else "도는 중")))
    sm = os.path.join(RUN16, "smoke", "ok")
    if os.path.exists(os.path.join(L16, "smoke.log")):
        prog.append(("사실 몇백 개로 모든 단계가 끝까지 도는지 보는 작은 규모 시험", "통과" if os.path.exists(sm) else "도는 중"))
    for fn, lab in [("k0.log", "처음 기억(사실 11,800개) 외우기, 6 epoch"), ("retrain.log", "여섯 달 뒤 처음부터 다시 외우기 (참고값), 6 epoch")]:
        e = last(fn, r"^(epoch|k0 done|retrain done)")
        if e is not None:
            prog.append((lab, "끝" if "done" in (e or "") else (e.replace("epoch ", "epoch ").split(" 예시")[0] + " 끝냄" if e else "시작함")))
    for m, nm, _ in V20_METHODS:
        for b_, bl in [("tight", "빠듯한 예산"), ("normal", "넉넉한 예산")]:
            e = last(f"stream_{m}_{b_}.log", r"^(month|stream done)")
            if e is not None and not v20_stat(f"{m}_{b_}"):
                mm = re.search(r'"month": (\d)', e or "")
                prog.append((f"{re.sub(r'^\(paper\) ', '', nm).split(':')[0]}, {bl}", f"{mm.group(1)}달째까지 끝냄" if mm else "시작함"))
    prog_html = ("<div class=\"card\"><h2>진행 상황</h2><div class=\"tw\"><table><tbody>" + "".join(f"<tr><td>{E(a_)}</td><td>{E(b__)}</td></tr>" for a_, b__ in prog) +
                 f"</tbody></table></div><p class=\"note\">대시보드는 10분마다 다시 만든다. 마지막으로 만든 때: {time.strftime('%H:%M', time.gmtime(time.time() + 9 * 3600))} KST</p></div>") if prog else ""
    html_ = f"""<section id="t-v2.0" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">v2.0</span> {chip(st_all)}</div><h2>실제 세상의 변경이 달마다 들어올 때 (EvolvingQA)</h2>
      <p class="lead"><b>보고 싶은 것.</b> 실제 쓰임처럼 큰 기억에서 작은 몫이 달마다 바뀌고, 한 번 고치는 데 쓸 FLOPs가 작게 정해져 있을 때 기준선들이 어디서 틀리는가. 다음 버전에서 우리 방법이 넘어야 할 기준선을 정한다. 실험 15의 "(ours) 복습과 함께 고치기"는 이 분야의 Mix-review와 같은 방법이라, 여기서부터는 (paper)로 부른다.</p>
      <div class="ex"><div class="exk">예시 (EvolvingQA의 답이 바뀐 질문)</div><p>기억은 처음에 "How many parties are there in the Antarctic Treaty System?"의 답을 <b>55</b>로 외운다. 몇 달 뒤 이 값이 <b>56</b>으로 바뀐다는 변경이 들어온다. 고친 뒤 같은 질문에 56이라고 답하면 맞고, 55라고 답하면 "옛 답이 남음"이다.</p></div>
      <p class="cond"><b>같은 조건.</b> 기억 모델 Qwen3.5-0.8B. 처음 기억은 사실 11,800개(바뀌지 않는 사실 10,000개와 앞으로 바뀔 사실 1,800개의 옛 값)이고 모든 방법이 이것을 외운 같은 모델에서 시작한다. 3월부터 8월까지 달마다 답이 바뀐 사실 300개와 새 사실 700개가 사실 문장으로 들어온다. 달마다 모든 방법의 학습 FLOPs와 학습 예시 수(종류별 개수까지)가 같다. 시험 질문은 학습에 쓰지 않고, 매달 고친 뒤 기억에 바로 묻는다(묻는 모델 없음). {k0line}</p></div>
    {prog_html}
    <div class="card"><h2>결과</h2><div class="sub">바뀐 사실의 새 답 정답률은 매달 잰 값의 여섯 달 평균이고 작은 글씨는 마지막 달 값이다. 옛 답이 남은 비율과 새 사실 정답률도 여섯 달 평균, 바뀌지 않은 사실은 마지막 달 값이다. 학습 FLOPs와 예시 수는 여섯 달을 모두 더한 값이고, 여섯 달 뒤 처음부터 다시 외우기를 100%로 놓는다</div>
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>학습 FLOPs<br><span class="sm">다시 외우기 = 100%</span></th><th>학습 데이터<br><span class="sm">예시 수</span></th><th>바뀐 사실<br><span class="sm">새 답 정답률</span></th><th>옛 답이 남음<br><span class="sm">낮을수록 좋다</span></th><th>새 사실</th><th>바뀌지 않은 사실</th><th>상태</th></tr></thead><tbody>{rows}</tbody></table></div>
      {charts}</div>
    <div class="card"><h2>판정 (결과를 보기 전에 정한 기준)</h2>{cr}</div></section>"""
    line = ("여섯 달 흐름을 도는 중" if st_all == "run" else ("끝" if st_all == "done" else "학습 자료를 만드는 중"))
    if p:
        line = f"빠듯한 예산에서 Mix-review {mt[0]}% 대 고르게 다시 학습 {ut[0]}% (바뀐 사실의 새 답, 여섯 달 평균)"
    return html_, st_all, line


# ------------------------------------------------------------------ v3.0: HoH-QA (실험 17)
RUN17 = os.path.join(ROOT, "runs", "exp17")


def s17(name, sub="small"):
    return J(os.path.join(RUN17, sub, f"stream_{name}.json"))


def v3x_point(d, key="dev"):
    """두 달 학습 결과에서 (들어온 달의 새 답 두 달 평균, 2달 뒤 유지, 옛 답 두 달 평균, 학습 FLOPs, 예시 수, 질문당 추론 FLOPs)."""
    pm = d["per_month"]
    if any(key not in r for r in pm):
        return None
    arr = 100 * sum(r[key]["arrival_new"] for r in pm) / len(pm)
    old = 100 * sum(r[key].get("sofar_outdated", 0) for r in pm) / len(pm)
    l_ = pm[-1][key]
    ret = 100 * (l_["pending_old"] + l_["filler"]) / 2
    q = l_["n"].get("sofar_new", 0) + l_["n"].get("pending_old", 0) + l_["n"].get("filler", 0)
    inf = l_.get("eval_flops", 0) / q if q else None
    return round(arr, 1), round(ret, 1), round(old, 1), sum(r["flops"] + r.get("probe_flops", 0) for r in pm), sum(r["examples"] for r in pm), inf


def svg_scatter(line, pts, base_pts, xlab, ylab, xr, yr):
    """line: [(이름, x, y)] 선으로 잇는 기준선 점. pts: [(짧은 이름, 긴 이름, x, y)] 후보 점. base_pts: 선에 넣지 않는 기준선 점. 점에 마우스를 올리면 값이 보인다."""
    W, H, L, R, T, B = 640, 300, 46, 24, 26, 42
    X = lambda x: L + (W - L - R) * (x - xr[0]) / (xr[1] - xr[0])
    Y = lambda y: T + (H - T - B) * (1 - (y - yr[0]) / (yr[1] - yr[0]))
    g = ""
    for v in range(int(yr[0]), int(yr[1]) + 1, 5):
        g += f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/><text x="{L - 6}" y="{Y(v) + 4:.1f}" class="ax" text-anchor="end">{v}</text>'
    for v in range(int(xr[0]), int(xr[1]) + 1, 10):
        g += f'<text x="{X(v):.1f}" y="{H - B + 16}" class="ax" text-anchor="middle">{v}</text>'
    g += f'<text x="{(L + W - R) / 2:.0f}" y="{H - 4}" class="ax" text-anchor="middle">{E(xlab)}</text><text x="{L}" y="12" class="ax">{E(ylab)}</text>'
    ls = sorted(line, key=lambda t: t[1])
    if len(ls) > 1:
        g += f'<polyline class="ln s1" points="{" ".join(f"{X(x):.1f},{Y(y):.1f}" for _, x, y in ls)}"/>'
    for n, x, y in ls:
        g += f'<circle class="pt s1" cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4.5"><title>{E(n)}: 새 답 {x}%, 유지 {y}%</title></circle><text x="{X(x):.1f}" y="{Y(y) - 9:.1f}" class="dl" text-anchor="middle">{E(n)}</text>'
    for s, n, x, y in base_pts:
        g += f'<circle class="pt s1" cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4.5" fill-opacity="0.35"><title>(paper) {E(n)}: 새 답 {x}%, 유지 {y}%</title></circle><text x="{X(x):.1f}" y="{Y(y) + 18:.1f}" class="dl" text-anchor="middle">{E(s)}</text>'
    for s, n, x, y in pts:
        g += f'<circle class="pt s2" cx="{X(x):.1f}" cy="{Y(y):.1f}" r="5"><title>{E(n)}: 새 답 {x}%, 유지 {y}%</title></circle><text x="{X(x) + 8:.1f}" y="{Y(y) + 14:.1f}" class="dl">{E(s)}</text>'
    leg = '<span class="lgi"><i class="sw s1"></i>(paper) 기준선: Mix-review의 복습 몫 ρ를 바꾼 점과 다른 기준선</span><span class="lgi"><i class="sw s2"></i>(ours) 후보</span>'
    return f'<div class="legend">{leg}</div><div class="chart"><svg viewBox="0 0 {W} {H}" role="img" aria-label="{E(ylab)}">{g}</svg></div>'


def v3x_frontier():
    base = [("ρ=0", "mixr_rho0_s0.5_seed0"), ("ρ=0.25", "mixr_rho0.25_s0.5_seed0"), ("ρ=0.5", "mix_s0.5_seed0"), ("ρ=0.75", "mixr_rho0.75_s0.5_seed0")]
    other = [("복습 없이 고치기", "ft_s0.5_seed0"), ("고르게 다시 학습", "uniform_s0.5_seed0")]
    cand = [("A", "(ours) 후보 A: 간섭받을 사실 먼저 복습", "nbr_s0.5_seed0"), ("B", "(ours) 후보 B: 모르는 것에 더 쓰기", "adapt_s0.5_seed0"),
            ("C", "(ours) 후보 C: 숫자 답 사실을 더 복습", "typ_s0.5_seed0"), ("D", "(ours) 후보 D: 옛 답 토큰을 누름", "ul_s0.5_seed0")]
    line, rows, pts = [], "", []
    for n, f in base + other:
        d = s17(f)
        if not d:
            continue
        p = v3x_point(d)
        if f.startswith("mix"):
            line.append((n, p[0], p[1]))
        lab = f"(paper) Mix-review, 복습 몫 {n}" if f.startswith("mix") else f"(paper) {n}" + (" (MeMo식)" if "uniform" in f else "")
        rows += f'<tr><td class="nm2">{tag(lab)}</td><td class="n">{fl(p[3])}</td><td class="n">{p[4]:,}</td><td class="n big2">{p[0]}%</td><td class="n">{p[1]}%</td><td class="n">–</td></tr>'
    fr = sorted((x, y) for _, x, y in line)
    def on_line(x):
        if x < fr[0][0]:
            return fr[0][1]   # 선의 왼쪽 끝보다 새 답이 낮으면 그 끝점의 유지와 견준다
        for (a, ya), (b, yb) in zip(fr, fr[1:]):
            if a <= x <= b:
                return ya + (yb - ya) * (x - a) / (b - a)
        return None
    for s, n, f in cand:
        d = s17(f)
        if not d:
            continue
        p = v3x_point(d)
        pts.append((s, n, p[0], p[1]))
        ref = on_line(p[0])
        diff = "–" if ref is None else f"{p[1] - ref:+.1f}"
        rows += f'<tr class="hl"><td class="nm2">{tag(n)}</td><td class="n">{fl(p[3])}</td><td class="n">{p[4]:,}</td><td class="n big2">{p[0]}%</td><td class="n">{p[1]}%</td><td class="n">{diff}</td></tr>'
    extra = []
    for n, f in other:
        d = s17(f)
        if d:
            p = v3x_point(d)
            extra.append((n, n, p[0], p[1]))
    chart = svg_scatter(line, pts, extra, "들어온 달의 새 답 (%, 두 달 평균, 오른쪽이 좋음)", "다른 사실의 유지 (%, 2달 뒤, 위가 좋음)", (0, 85), (55, 75)) if line else ""
    return f"""<div class="card"><h2>같은 FLOPs에서 새로 배우기와 다른 사실 지키기의 맞바꿈 (작은 처음 기억, 예산 배수 0.5, 두 달, 개발용 질문)</h2>
      <div class="sub">같은 FLOPs에서 복습을 늘리면 다른 사실은 덜 잊지만 새 답을 덜 익힌다. 그래서 후보를 Mix-review 한 점과 견주지 않고, 복습 몫 ρ만 바꾼 Mix-review 네 점을 이은 선과 견준다. 후보는 같은 새 답에서 선보다 유지가 1점 넘게 높아야 남는다(결과 전에 정함). 유지는 "아직 안 바뀐 사실의 옛 값"과 "바뀌지 않은 사실"의 평균이다. 모든 행의 예시는 5,332 ~ 5,503개, FLOPs는 0.7% 안에서 같다</div>
      {chart}
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>학습 FLOPs<br><span class="sm">두 달 합</span></th><th>학습 데이터<br><span class="sm">예시 수</span></th><th>들어온 달의 새 답<br><span class="sm">높을수록 좋음</span></th><th>다른 사실의 유지<br><span class="sm">높을수록 좋음</span></th><th>같은 새 답에서 선과의 유지 차이<br><span class="sm">+1점 넘어야 남음</span></th></tr></thead><tbody>{rows}</tbody></table></div>
      <p class="note">판정 (12월 2일 02:58 KST): 후보 A ~ D 모두 선보다 1점 넘게 위에 있지 않아 탈락이다. 고르게 다시 학습(MeMo식)은 선보다 아래에 있다. 복습 몫 0.75인 Mix-review가 같은 유지에서 새 답을 23점 더 얻는다.</p></div>"""


def agree_point(name, rule="agree"):
    """규칙의 예측(preds_<이름>_dev_agree_m1, m2)에서 새 답, 유지, 옛 답을 센다. 학습 FLOPs와 예시는 그 기억의 것, 추론 FLOPs는 기억 혼자와 기억 + 읽기의 합."""
    d = s17(name)
    ps = [os.path.join(RUN17, "small", f"preds_{name}_dev_{rule}_m{m}.jsonl") for m in (1, 2)]
    if not d or not all(os.path.exists(p) for p in ps):
        return None
    from exp17_hoh import whole
    F = {}
    for l in open(os.path.join(RUN17, "facts.jsonl")):
        f = json.loads(l)
        F[f["id"]] = f
    arr, old = [], []
    for m, p in zip((1, 2), ps):
        P = [json.loads(l) for l in open(p)]
        U = [x for x in P if F[x["id"]]["kind"] == "update" and F[x["id"]]["month"] == m]
        S = [x for x in P if F[x["id"]]["kind"] == "update" and F[x["id"]]["month"] <= m]   # 옛 답은 다른 행처럼 지금까지 바뀐 사실 전체에서
        arr.append(sum(whole(x["pred"], F[x["id"]]["a"]) for x in U) / len(U))
        old.append(sum(whole(x["pred"], F[x["id"]]["a_old"]) and not whole(x["pred"], F[x["id"]]["a"]) for x in S) / len(S))
    pend = [whole(x["pred"], F[x["id"]]["a_old"]) for x in P if F[x["id"]]["kind"] == "update" and F[x["id"]]["month"] > 2]
    fill = [whole(x["pred"], F[x["id"]]["a"]) for x in P if F[x["id"]]["kind"] == "filler"]
    a_, r_ = v3x_point(d, "dev"), v3x_point(d, "dev_read_append")
    if rule.endswith("_r9B"):   # 9B가 읽은 답과 합친 규칙: 추론 FLOPs는 0.8B 기억 혼자 + 9B 읽기
        d9 = J(os.path.join(RUN17, "small", "stream_read_append_r9B.json"))
        l9 = [r for r in d9["per_month"] if r["month"] == 2][0]["dev"] if d9 else None
        r_ = (0, 0, 0, 0, 0, (l9["eval_flops"] / (l9["n"]["sofar_new"] + l9["n"]["pending_old"] + l9["n"]["filler"])) if l9 else 0)
    return (round(100 * sum(arr) / 2, 1), round(100 * (sum(pend) / len(pend) + sum(fill) / len(fill)) / 2, 1), round(100 * sum(old) / 2, 1),
            a_[3], a_[4], (a_[5] or 0) + (r_[5] or 0))


def v34_rule_chart():
    """같은 기억으로 (1) 혼자 답하기, (2) 쪽지와 함께 답하기, (3) 규칙. 기억마다 세 점을 잇는다."""
    mems = [("ρ=0.75", "mixr_rho0.75_s0.5_readappend"), ("ρ=0.5", "mix_s0.5_readappend"), ("ρ=0.25", "mixr_rho0.25_s0.5_readappend"),
            ("ρ=0", "mixr_rho0_s0.5_readappend"), ("복습 없이", "ft_s0.5_readappend"), ("MeMo식", "uniform_s0.5_readappend")]
    items = []
    for lab, n in mems:
        d = s17(n)
        r3 = agree_point(n)
        if not d or not r3:
            continue
        a_, r_ = v3x_point(d, "dev"), v3x_point(d, "dev_read_append")
        items.append((lab, (a_[0], a_[1]), (r_[0], r_[1]), (r3[0], r3[1])))
    if not items:
        return ""
    W, H, L, R, T, B = 640, 320, 46, 24, 26, 42
    xr, yr = (0, 90), (55, 90)
    X = lambda x: L + (W - L - R) * (x - xr[0]) / (xr[1] - xr[0])
    Y = lambda y: T + (H - T - B) * (1 - (y - yr[0]) / (yr[1] - yr[0]))
    g = ""
    for v in range(55, 91, 5):
        g += f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/><text x="{L - 6}" y="{Y(v) + 4:.1f}" class="ax" text-anchor="end">{v}</text>'
    for v in range(0, 91, 10):
        g += f'<text x="{X(v):.1f}" y="{H - B + 16}" class="ax" text-anchor="middle">{v}</text>'
    g += f'<text x="{(L + W - R) / 2:.0f}" y="{H - 4}" class="ax" text-anchor="middle">들어온 달의 새 답 (%, 두 달 평균, 오른쪽이 좋음)</text><text x="{L}" y="12" class="ax">다른 사실의 유지 (%, 2달 뒤, 위가 좋음)</text>'
    for lab, a, r, u in items:
        g += f'<polyline points="{X(a[0]):.1f},{Y(a[1]):.1f} {X(r[0]):.1f},{Y(r[1]):.1f} {X(u[0]):.1f},{Y(u[1]):.1f}" fill="none" stroke="var(--ink2)" stroke-width="1" stroke-dasharray="3 3" opacity="0.6"/>'
        g += f'<circle class="pt s1" cx="{X(a[0]):.1f}" cy="{Y(a[1]):.1f}" r="4.5" fill-opacity="0.35"><title>(paper) {E(lab)} 기억 혼자: 새 답 {a[0]}%, 유지 {a[1]}%</title></circle>'
        g += f'<rect class="pt s1" x="{X(r[0]) - 4.5:.1f}" y="{Y(r[1]) - 4.5:.1f}" width="9" height="9"><title>(paper) {E(lab)} 기억 + 읽기: 새 답 {r[0]}%, 유지 {r[1]}%</title></rect>'
        g += f'<circle class="pt s2" cx="{X(u[0]):.1f}" cy="{Y(u[1]):.1f}" r="5"><title>(ours) {E(lab)} 기억 + 규칙: 새 답 {u[0]}%, 유지 {u[1]}%</title></circle>'
        g += f'<text x="{X(a[0]):.1f}" y="{Y(a[1]) + 17:.1f}" class="dl" text-anchor="middle">{E(lab)}</text>'
    leg = ('<span class="lgi"><i class="sw s1" style="opacity:.4"></i>(paper) 기억 혼자 (속이 빈 원, 아래에 기억 이름)</span><span class="lgi"><i class="sw s1"></i>(paper) 같은 기억 + 쪽지 읽기 (네모)</span>'
           '<span class="lgi"><i class="sw s2"></i>(ours) 같은 기억 + 규칙 (주황 원)</span>')
    return f"""<div class="card"><h2>같은 기억을 세 가지로 쓸 때: 혼자 답하기, 쪽지를 읽고 답하기, 규칙 (작은 처음 기억, 배수 0.5, 두 달, 개발용)</h2>
      <div class="sub">점선은 같은 기억의 세 점을 잇는다. 기억은 Mix-review의 복습 몫 ρ, 복습 없이 고치기, 고르게 다시 학습(MeMo식)이고, 모두 학습 FLOPs 1.94 ~ 1.95×10<sup>15</sup>(0.7% 안), 학습 예시 5,476 ~ 5,503개다. 쪽지는 옛 문장이 남은 저장소에서 BM25로 찾은 5개다. 질문당 추론 FLOPs는 혼자 8.6×10<sup>10</sup>, 읽기 3.45×10<sup>11</sup>, 규칙 4.3×10<sup>11</sup>(두 번 묻기). 쪽지를 읽으면 어느 기억이든 유지가 82 ~ 85%로 오르고, 규칙은 거기서 새 답을 기억 혼자보다도 높인다. 복습이 적은 기억일수록 규칙의 점이 오른쪽에 있다. 개발용 결과를 보고 만든 규칙이라 판정은 v3.5(시험용)로 한다</div>
      <div class="legend">{leg}</div><div class="chart"><svg viewBox="0 0 {W} {H}" role="img" aria-label="기억 혼자, 기억 + 읽기, 규칙의 새 답과 유지">{g}</svg></div></div>"""


def v35_card():
    """v3.5 / v3.7 정식 판정 (시험용 질문, 정식 처음 기억, 여섯 달, seed 3개). runs/exp17/v35_summary.json, v37_summary.json을 읽는다."""
    def costs(key):
        """(학습 FLOPs, 예시, 질문당 추론 FLOPs). seed 0의 값."""
        def per_q(d, k, months=range(1, 7)):
            rs = [r for r in d["per_month"] if r["month"] in months and k in r]
            if not rs:
                return 0
            return sum(r[k]["eval_flops"] / (r[k]["n"].get("sofar_new", 0) + r[k]["n"].get("pending_old", 0) + r[k]["n"].get("filler", 0)) for r in rs) / len(rs)
        if "|" not in key:
            st = key.replace("_test", "")
            d = J(os.path.join(RUN17, f"stream_{st}.json"))
            return (0, 0, per_q(d, "test") if d else 0)
        mem, suf = key.split("|")
        d = J(os.path.join(RUN17, f"stream_{mem}_s0.5_test_readappend_seed0.json"))
        if not d:
            return (None, None, None)
        f_ = sum(r["flops"] for r in d["per_month"])
        e_ = sum(r["examples"] for r in d["per_month"])
        a_, r_ = per_q(d, "test"), per_q(d, "test_read_append")
        if suf.endswith("_r9B"):
            d9 = J(os.path.join(RUN17, "stream_read_append_r9B.json"))
            r_ = per_q(d9, "test") if d9 else 0
        inf = {"test": a_, "test_read_append": r_}.get(suf, a_ + r_)
        return (f_, e_, inf)
    out = ""
    for fn, title, sub in [("v35_summary.json", "v3.5 정식 판정: 0.8B 기억이 읽는 체계",
                            "정식 처음 기억(사실 11,800개), 예산 배수 0.5, 여섯 달(2024-07 ~ 12), 시험용 질문(달마다 바뀐 사실 150개, 바뀌지 않는 사실 1,000개), seed 3개의 질문별 평균. 쪽지는 옛 문장이 남은 저장소에서 BM25 5개. 판정 기준(결과 전에 적음): (ours) 행의 새 답이 모든 (paper) 행보다 높고 질문을 짝지은 95% 구간이 0을 넘으며, 유지가 (paper) 행들의 위쪽 외곽선보다 1점 넘게 높아야 남는다. 유지는 아직 안 바뀐 사실의 옛 값(1 ~ 5달)과 바뀌지 않은 사실(1 ~ 6달)의 평균"),
                           ("v37_summary.json", "v3.7 정식 판정: 9B가 읽고 0.8B 기억이 거드는 체계",
                            "조건은 v3.5와 같다. 9B(Qwen3.5-9B)는 학습하지 않고 쪽지만 읽는다. 판정 기준(결과 전에 적음): (ours) 행의 새 답이 모든 (paper) 행보다 높고 구간이 0을 넘으며, 유지가 9B + 읽기보다 1점 넘게 낮지 않아야 남는다")]:
        S = J(os.path.join(RUN17, fn))
        if not S:
            out += f'<div class="card"><h2>{E(title)}</h2><div class="sub">{E(sub)}</div><p class="note">{chip("run")} 돌고 있다.</p></div>'
            continue
        rows = ""
        for k, r in S["rows"].items():
            f_, e_, inf = costs(k)
            ours_rule = r["tag"] == "ours" or (r["tag"] == "ref" and "근거 확인 규칙" in r["label"])
            lab = f'({"ours" if ours_rule else "paper"}) {r["label"]}' + (" (참고, 판정 대상 아님)" if r["tag"] == "ref" and ours_rule else "")
            hl = ' class="hl"' if r["tag"] == "ours" else ""
            rows += (f'<tr{hl}><td class="nm2">{tag(lab)}</td><td class="n">{fl(f_) if f_ else ("0" if f_ == 0 else "–")}</td><td class="n">{f"{e_:,}" if e_ else ("0" if e_ == 0 else "–")}</td>'
                     f'<td class="n">{fl(inf) if inf else "–"}</td><td class="n">{r["seeds"]}</td><td class="n big2">{r["new"]}%</td><td class="n">{r["old"]}%</td><td class="n">{r["ret"]}%</td><td class="n">{r.get("new_all_last", "–")}%</td></tr>')
        dec = ""
        nseed = min([r["seeds"] for k, r in S["rows"].items() if "|" in k] or [0])
        for k, d in S["decisions"].items():
            ok = d["판정"] == "남음"
            pre = f"잠정 (seed {nseed}개만 모임, 3개가 모이면 다시 판정): " if nseed < 3 else ""
            if d["판정"].startswith("미완"):
                pre = f"아직 판정하지 않음 (빠진 행 {len(S.get('missing', []))}개, seed {nseed}개까지 모임). 지금까지의 값으로 본 기준: "
                d = dict(d, 판정="")
            dec += f'<p class="note">{chip("na") if pre else chip("ok" if ok else "no")} <b>{E(d["label"])}</b>: {E(pre)}{E(d["판정"])}. ' + "; ".join(f"{E(a)} {E(str(b))}" for a, b in d.items() if a.startswith("기준") or a == "선의_유지") + "</p>"
        out += f"""<div class="card"><h2>{E(title)}</h2><div class="sub">{E(sub)}</div>
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>학습 FLOPs<br><span class="sm">여섯 달 합, seed 0</span></th><th>학습 데이터<br><span class="sm">예시 수</span></th><th>추론 FLOPs<br><span class="sm">질문당</span></th><th>seed</th><th>들어온 달의 새 답<br><span class="sm">높을수록 좋음</span></th><th>옛 답만 말함<br><span class="sm">낮을수록 좋음</span></th><th>유지<br><span class="sm">높을수록 좋음</span></th><th>6달 뒤 바뀐 사실 전체의 새 답<br><span class="sm">앞 달에 고친 것을 잊었는지, 판정에는 쓰지 않음</span></th></tr></thead><tbody>{rows}</tbody></table></div>{dec}</div>"""
    SJ = J(os.path.join(RUN17, "v310_summary.json"))
    if SJ:
        j, o = SJ["J"], SJ["O"]
        dO = SJ["vs_O"]
        out += f"""<div class="card"><h2>v3.10 정식 판정: 기억이 답하지 못한 질문만 9B가 날짜 붙은 쪽지로 읽음 (후보 J)</h2>
      <div class="sub">조건은 v3.7과 같다. 근거 확인은 날짜 없는 쪽지로 하고, 기억 혼자의 답이 쪽지에 없을 때만 9B가 날짜 붙은 같은 쪽지를 읽은 답을 쓴다. 학습은 v3.5와 같다(학습 FLOPs 5.88×10<sup>15</sup>, 예시 약 16,600개). 기준(결과 전에 적음): 새 답이 (paper) 행 모두보다 높고, v3.7 (ours)보다 여섯 달 뒤 바뀐 사실 전체가 높으며(구간 0 위), 들어온 달과 유지가 1점 넘게 낮지 않다</div>
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>들어온 달의 새 답</th><th>옛 답만</th><th>유지</th><th>여섯 달 뒤 바뀐 사실 전체</th></tr></thead><tbody>
      <tr><td class="nm2">{tag("(ours) v3.7: 근거 확인 규칙 + 9B 읽기 + 복습 없이 고친 0.8B 기억")}</td><td class="n">{o["new"]}%</td><td class="n">{o["old"]}%</td><td class="n">{o["ret"]}%</td><td class="n">{o["new_all_last"]}%</td></tr>
      <tr class="hl"><td class="nm2">{tag("(ours) 후보 J: 위와 같되 기억이 답하지 못한 질문만 날짜 붙은 쪽지로")}</td><td class="n big2">{j["new"]}%</td><td class="n">{j["old"]}%</td><td class="n">{j["ret"]}%</td><td class="n big2">{j["new_all_last"]}%</td></tr>
      </tbody></table></div><p class="note">{chip("ok" if SJ["판정"] == "남음" else "no")} 판정: {E(SJ["판정"])}. v3.7 (ours) 대비 여섯 달 뒤 전체 {dO["new_all_last"][0]:+} ({dO["new_all_last"][1]:+} ~ {dO["new_all_last"][2]:+}), 들어온 달 {dO["new"][0]:+} ({dO["new"][1]:+} ~ {dO["new"][2]:+}), 유지 {dO["ret"][0]:+}. 9B + 깨끗한 저장소(지울 문장을 안다고 가정, 75.3%)와 들어온 달의 새 답이 구별되지 않는다(-0.9, 구간 -3.1 ~ +1.4).</p></div>"""
    glance = ""
    S7, SL0 = J(os.path.join(RUN17, "v37_summary.json")), J(os.path.join(RUN17, "v315_summary.json"))
    if S7 and SL0 and SJ:
        R7 = S7["rows"]
        items = [("(paper) 9B + 쪽지 읽기 (옛 문장이 남은 저장소)", R7["read_append_r9B_test"], 0, ""),
                 ("(paper) 9B + 날짜 붙은 쪽지 읽기", R7["read_append_dated_r9B_test"], 0, ""),
                 ("(paper) ClashEval 보정 (같은 0.8B 기억 + 9B 읽기)", R7["ft|test_clashcal_r9B"], 5.88e15, ""),
                 ("(ours) 근거 확인 규칙 + 9B 읽기 (v3.7)", R7["ft|test_agree_r9B"], 5.88e15, ""),
                 ("(ours) 후보 J: 답하지 못한 질문만 날짜 붙은 쪽지로 (v3.10)", SJ["J"], 5.88e15, ""),
                 ("(ours) 후보 L: J + 날짜로 낡은 뒷받침 거르기 (v3.15)", SL0["L"], 5.88e15, "o"),
                 ("(paper) 9B + 깨끗한 저장소 읽기 (지울 문장을 안다고 가정한 참고값)", R7["read_current_r9B_test"], 0, "")]
        S17 = J(os.path.join(RUN17, "v317_summary.json"))
        if S17:
            items += [("(paper) 9B + 날짜와 중복으로 거른 저장소 (기억 없음, v3.17)", S17["rows"]["9B + 거른 저장소"], 0, ""),
                      ("(paper) 9B + 거른 저장소의 날짜 붙은 쪽지 (기억 없음)", S17["rows"]["9B + 거른 저장소 날짜"], 0, ""),
                      ("(ours) 거른 저장소 위의 후보 J: 근거 확인 규칙 + 고친 0.8B 기억", S17["rows"]["J 거른 저장소"], 5.88e15, "o")]
        rows = "".join(f'<tr{" class=\"hl\"" if c else ""}><td class="nm2">{tag(lab)}</td><td class="n">{fl(f_) if f_ else "0"}</td><td>{bar(r["new"], "o" if lab.startswith("(ours)") else "")}<span class="sm">{r["new"]}%</span></td><td>{bar(r["ret"])}<span class="sm">{r["ret"]}%</span></td><td class="n">{r["new_all_last"]}%</td></tr>' for lab, r, f_, c in items)
        glance = f"""<div class="card"><h2>한눈에 보기: 옛 문서를 지우지 못한 저장소 위에서 9B가 답할 때, 고친 0.8B 기억이 얼마나 돕나 (시험용, seed 3개)</h2>
      <div class="sub"><b>가장 중요한 단서 (12월 2일 10:48, v3.18):</b> 아래 값은 모두 학습 질문을 만들 때 9B에게 HoH의 정답을 알려 준 기억이다. 정답을 알려 주지 않고 문장의 여러 속성을 고르게 묻게 하면, 기억은 시험 질문의 20 ~ 36%만 알고 우리 체계는 9B 혼자 읽는 것보다 나빠진다(날짜 없는 체계 44.7% 대 47.1%). 아래 표의 "같은 판정을 다른 조건에서"를 함께 볼 것. 읽는 법(12월 2일 06:53 독립 검토 반영): 날짜가 없어 옛 판을 가려낼 수 없는 저장소에서는 고친 기억의 몫이 크다(9B 47.1%에서 72.7%). 날짜가 있으면 먼저 날짜와 중복으로 저장소를 거르는 것이 맞고(기억 없이 76.6 ~ 77.9%), 그 위에 기억을 얹으면 80.7%가 된다. 깨끗한 저장소와 구별되지 않는 것은 들어온 달의 새 답뿐이며, 후보 L은 시험용 오류 분석을 보고 만들어 재현 표본으로 다시 판정한다. 학습 질문을 정답을 알려 주고 만든 한계는 v3.18에서 확인 중. 정식 처음 기억, 여섯 달, 시험용 질문(바뀐 사실 900개, 바뀌지 않은 사실 1,000개). 학습 FLOPs는 0.8B 기억을 여섯 달 동안 고친 양이다(9B는 학습하지 않음). 9B의 질문당 추론 FLOPs는 4.1×10<sup>12</sup>이고, 0.8B 기억에 한 번 더 묻는 비용은 그 2%다. 막대: 들어온 달의 새 답(바뀐 사실에서 새 값을 말함, 높을수록 좋음)과 유지(다른 사실을 계속 맞힘, 높을수록 좋음)</div>
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>학습 FLOPs</th><th style="min-width:160px">들어온 달의 새 답</th><th style="min-width:160px">유지</th><th>여섯 달 뒤 바뀐 사실 전체</th></tr></thead><tbody>{rows}</tbody></table></div></div>"""
    S11 = J(os.path.join(RUN17, "v311_summary.json"))
    if S11 and S11.get("reader"):
        rows = ""
        for rd, D in S11["reader"].items():
            r = D["rows"]
            ks = [k for k in r if not k.startswith("(")]
            cells = "".join(f'<td class="n">{r[k]["new"]}% / {r[k]["ret"]}%</td>' for k in ks)
            rows += f'<tr><td class="nm2">Qwen3.5-{E(rd)}</td>{cells}<td class="n">{r["(ours) 근거 확인 규칙"]["new"]}% / {r["(ours) 근거 확인 규칙"]["ret"]}%</td><td class="n big2">{r["(ours) 후보 J 체계"]["new"]}% / {r["(ours) 후보 J 체계"]["ret"]}%</td><td class="n">{r["(참고) 깨끗한 저장소"]["new"]}% / {r["(참고) 깨끗한 저장소"]["ret"]}%</td><td>{chip("ok" if D["판정"] == "남음" else "no")}</td></tr>'
        out += f"""<div class="card"><h2>v3.11 읽는 모델의 크기: 2B, 4B가 쪽지를 읽을 때도 고친 0.8B 기억이 돕나 (시험용, seed 3개)</h2>
      <div class="sub">값은 들어온 달의 새 답 / 유지. 0.8B 기억은 복습 없이 고친 것(학습 FLOPs 5.88×10<sup>15</sup>, 예시 약 16,600개), 읽는 모델은 학습하지 않는다. 판정 기준(결과 전에 적음): 후보 J 체계의 새 답이 그 모델의 (paper) 행 셋보다 높고 구간이 0을 넘으며, 유지가 그 모델 + 읽기보다 1점 넘게 낮지 않다. 9B는 위의 v3.10과 같다(47.1 / 77.4에서 74.5 / 79.2)</div>
      <div class="tw"><table class="rt"><thead><tr><th>읽는 모델</th><th>{tag("(paper) + 쪽지 읽기")}</th><th>{tag("(paper) + 날짜 붙은 쪽지")}</th><th>{tag("(paper) ClashEval 보정")}</th><th>{tag("(ours) 근거 확인 규칙")}</th><th>{tag("(ours) 후보 J")}</th><th>{tag("(paper) 깨끗한 저장소 (참고)")}</th><th>판정</th></tr></thead><tbody>{rows}</tbody></table></div></div>"""
    SL = J(os.path.join(RUN17, "v315_summary.json"))
    if SL:
        l_, j_, dJ, dC = SL["L"], SL["J"], SL["vs_J"], SL["vs_clean"]
        out += f"""<div class="card"><h2>v3.15 정식 판정: 후보 J에 날짜로 낡은 뒷받침 거르기를 더함 (후보 L)</h2>
      <div class="sub">기억의 답을 담은 쪽지 문장보다 더 새 날짜이고 거의 같은(낱말 겹침 0.5 이상) 문장이 쪽지에 있으면, 그 뒷받침을 무시하고 9B의 날짜 붙은 읽기를 쓴다. 학습 없이 추론에서만 한다. 조건과 기억은 v3.7과 같다(학습 FLOPs 5.88×10<sup>15</sup>, 예시 약 16,600개, seed 3개). 기준(결과 전에 적음): 새 답이 (paper) 행 모두보다 높고, J보다 들어온 달이나 여섯 달 뒤 전체가 높으며(구간 0 위), 나머지와 유지가 1점 넘게 낮지 않다</div>
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>들어온 달의 새 답</th><th>옛 답만</th><th>유지</th><th>여섯 달 뒤 바뀐 사실 전체</th></tr></thead><tbody>
      <tr><td class="nm2">{tag("(ours) 후보 J")}</td><td class="n">{j_["new"]}%</td><td class="n">{j_["old"]}%</td><td class="n">{j_["ret"]}%</td><td class="n">{j_["new_all_last"]}%</td></tr>
      <tr class="hl"><td class="nm2">{tag("(ours) 후보 L: J + 날짜로 낡은 뒷받침 거르기")}</td><td class="n big2">{l_["new"]}%</td><td class="n">{l_["old"]}%</td><td class="n">{l_["ret"]}%</td><td class="n big2">{l_["new_all_last"]}%</td></tr>
      <tr><td class="nm2">{tag("(paper) 9B + 깨끗한 저장소 읽기 (지울 문장을 안다고 가정한 참고값)")}</td><td class="n">75.3%</td><td class="n">0.7%</td><td class="n">77.7%</td><td class="n">75.1%</td></tr>
      </tbody></table></div><p class="note">{chip("ok" if SL["판정"] == "남음" else "no")} 판정: {E(SL["판정"])}. L 대 J: 들어온 달 {dJ["new"][0]:+} ({dJ["new"][1]:+} ~ {dJ["new"][2]:+}), 여섯 달 뒤 전체 {dJ["new_all_last"][0]:+} ({dJ["new_all_last"][1]:+} ~ {dJ["new_all_last"][2]:+}). L 대 깨끗한 저장소: 들어온 달 {dC["new"][0]:+} ({dC["new"][1]:+} ~ {dC["new"][2]:+}), 유지 {dC["ret"][0]:+}, 여섯 달 뒤 전체 {dC["new_all_last"][0]:+} ({dC["new_all_last"][1]:+} ~ {dC["new_all_last"][2]:+}).</p></div>"""
    # v3.13 / v3.16 / v3.18: 같은 판정을 다른 조건에서 (exp17_core.py가 각 폴더에 core_summary.json을 쓴다)
    rows = ""
    for suf, lab in [("", "원래 표본 (위의 판정과 같은 값, 같은 스크립트로 다시 계산)"), ("b", "v3.13 겹치지 않는 새 바뀐 사실 표본"), ("k1", "v3.16 처음 기억을 seed 1로 다시 외움"), ("u", "v3.18 정답을 알려 주지 않고 만든 학습 질문"), ("d", "v3.19 처음 기억은 정답 없는 질문, 고칠 때만 옛 문장과의 차이 구간을 겨눈 질문")]:
        C = J(os.path.join(ROOT, "runs", "exp17" + suf, "core_summary.json"))
        if not C or C.get("missing"):
            rows += f'<tr><td class="nm2">{E(lab)}</td><td colspan="6" class="sm">{chip("run")} 처음 기억을 외우거나 실행이 도는 중</td></tr>'
            continue
        g = lambda k: C.get(k, {})
        o8, j_, l_, jf, n7 = g("0.8B").get("ours", {}), g("J").get("ours", {}), g("L").get("ours", {}), g("J_거른저장소").get("ours", {}), g("날짜없음").get("ours", {})
        p9 = C.get("9B paper", {})
        cell = lambda d: f'{d.get("new", "–")}% / {d.get("ret", "–")}%' if d else "–"
        ch = lambda k: chip("ok" if g(k).get("판정") == "남음" else "no") if g(k) else ""
        rows += (f'<tr><td class="nm2">{E(lab)}</td><td class="n">{cell(p9.get("9B 읽기", {}))}</td><td class="n">{cell(p9.get("9B + 거른 저장소의 날짜 붙은 쪽지", {}))}</td>'
                 f'<td class="n">{cell(o8)} {ch("0.8B")}</td><td class="n">{cell(n7)} {ch("날짜없음")}</td><td class="n">{cell(j_)} {ch("J")}</td><td class="n">{cell(l_)} {ch("L")}</td><td class="n">{cell(jf)} {ch("J_거른저장소")}</td></tr>')
    out += f"""<div class="card"><h2>같은 판정을 다른 조건에서: 다른 사실 표본, 다른 처음 기억, 정답을 모르고 만든 학습 질문</h2>
      <div class="sub">값은 시험용 들어온 달의 새 답 / 유지(seed 3개). 판정 기준은 각 실험을 돌리기 전에 적었다(docs/exp17-hoh.md의 v3.13, v3.16, v3.18). 후보 L은 원래 표본의 시험용 오류 분석을 보고 만들었으므로, L의 처음 보는 자료 판정은 아래 세 줄이다. 학습 FLOPs는 모든 기억 행이 같은 예산(배수 0.5)이다</div>
      {(lambda M: f'<p class="note">{chip("no")} <b>v3.20 후보 M</b> (v3.19의 현실적 기억 + 확신 문턱 0.9, 문턱은 개발용에서 고름): 날짜 없는 저장소에서 새 답 {M["M"]["new"]}% / 유지 {M["M"]["ret"]}%. 9B + 읽기보다 새 답 {M["차이"]["9B 읽기"]["new"][0]:+} (구간 {M["차이"]["9B 읽기"]["new"][1]:+} ~ {M["차이"]["9B 읽기"]["new"][2]:+}), 유지 {M["차이"]["9B 읽기"]["ret"][0]:+}로 유지 기준(-1점 안)을 0.3점 넘겨 탈락. 같은 구성에서 예산을 두 배로 하면(v3.22) 새 답 +10.6, 유지 -2.2로 역시 탈락. 기억 모델을 2B로 키우면(v3.23, 탐색) 외운 직후 시험 질문을 아는 비율이 0.8B보다 3 ~ 9점만 높다(정답을 알려 준 질문과는 약 30점 차이). 정답 없는 질문을 12개로 늘린 처음 기억(v3.21, 문턱 0.95)은 새 답 52.7%(9B 대비 +5.6), 유지 76.9%(-0.5)로 유지 기준은 넘었지만, ClashEval 대비 새 답 +2.3의 구간 아래 끝이 0.0이라 탈락.</p>' if M else "")(J(os.path.join(ROOT, "runs", "exp17d", "v320_summary.json")))}
      <div class="tw"><table class="rt"><thead><tr><th>조건</th><th>{tag("(paper) 9B + 읽기")}</th><th>{tag("(paper) 9B + 거른 저장소 날짜")}</th><th>{tag("(ours) 규칙 + 0.8B 읽기")}</th><th>{tag("(ours) 규칙 + 9B 읽기, 날짜 없음 (v3.7)")}</th><th>{tag("(ours) 후보 J")}</th><th>{tag("(ours) 후보 L")}</th><th>{tag("(ours) 거른 저장소 위의 J")}</th></tr></thead><tbody>{rows}</tbody></table></div></div>"""
    rt = J(os.path.join(RUN17, "train_retrain.json"))
    if rt:
        t = rt["eval"]["test"]
        out += f'<div class="card"><p class="note"><b>참고: (paper) 처음부터 다시 외우기 (MeMo가 문서가 바뀌면 하는 일).</b> 여섯 달 뒤의 사실 전체를 처음부터 6 epoch 외운다. 학습 FLOPs {fl(rt["flops"])}(위 고치기 행의 약 63배), 예시 {rt["examples"]:,}개. 여섯 달 뒤 한 번만 쟀다: 바뀐 사실의 새 답 {round(100 * t["sofar_new"], 1)}%, 옛 답 {round(100 * t["sofar_outdated"], 1)}%, 바뀌지 않은 사실 {round(100 * t["filler"], 1)}%.</p></div>'
    return glance + out


def v38_dev_card():
    """v3.8 ~ v3.10 개발용 탐색 (작은 처음 기억, 여섯 달, 개발용, seed 0): runs/exp17/small/dev6_{h,i,j}.json"""
    def norm(lab):
        m = re.match(r"^\((ours|paper|mixed) (후보 [A-Z])\)\s*(.*)$", lab)
        if m:
            return f"({m.group(1)}) {m.group(2)}: {m.group(3)}"
        if lab.startswith("(참고)"):
            return "(ours)" + lab[4:] + " (참고)"
        return lab
    out = ""
    for fn, title, sub in [("dev6_h.json", "v3.8 후보 H: 지난 달에 바뀐 사실만 복습 (0.8B가 쪽지를 읽음)", "판정: 탈락. 지난 변경을 복습하면 여섯 달 뒤 바뀐 사실 전체의 새 답이 오르지만 들어온 달의 새 답이 그만큼 내린다(ρ=0.5: +4.1, -10.4)"),
                           ("dev6_i.json", "v3.9 후보 I: 9B가 읽는 체계에서 기억을 바뀐 사실의 질문·답으로만 학습", "판정: 탈락. 정식 후보 대비 들어온 달 +1.2 (-0.4 ~ +2.9), 여섯 달 뒤 전체 +0.7 (-1.8 ~ +3.1), 유지 -0.8"),
                           ("dev6_j.json", "v3.10 후보 J: 기억이 답하지 못한 질문만 9B가 날짜 붙은 쪽지로 읽음", "기준(결과 전): 정식 후보보다 들어온 달 또는 여섯 달 뒤 전체가 높고 구간이 0을 넘으며 나머지가 1점 넘게 낮지 않음")]:
        D = J(os.path.join(RUN17, "small", fn))
        if not D:
            out += f'<div class="card"><h2>{E(title)}</h2><p class="note">{chip("run")} 돌고 있다.</p></div>'
            continue
        rows = "".join(f'<tr{" class=\"hl\"" if norm(d["label"]).startswith("(ours) 후보") else ""}><td class="nm2">{tag(norm(d["label"]))}</td><td class="n">{fl(d["flops"]) if d.get("flops") else ("0" if "9B + " in d["label"] and "규칙" not in d["label"] else "5.85×10<sup>15</sup>")}</td>'
                       f'<td class="n big2">{d["new"]}%</td><td class="n">{d["new_all_last"]}%</td><td class="n">{d["old"]}%</td><td class="n">{d["ret"]}%</td></tr>' for d in D)
        out += f"""<div class="card"><h2>{E(title)}</h2><div class="sub">작은 처음 기억, 예산 배수 0.5, 여섯 달, 개발용 질문, seed 0. 학습하는 행의 학습 FLOPs는 같은 예산의 Mix-review 구성에 맞췄다(여섯 달 합 약 5.85×10<sup>15</sup>). {E(sub)}</div>
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>학습 FLOPs</th><th>들어온 달의 새 답</th><th>여섯 달 뒤 바뀐 사실 전체</th><th>옛 답만</th><th>유지 (모든 달)</th></tr></thead><tbody>{rows}</tbody></table></div></div>"""
    return out


def v3x_reading():
    """v3.2 ~ v3.3: 고친 기억이 옛 문장이 남은 저장소에서 찾은 문장 5개를 읽고 답한다."""
    def rd(name):
        d = J(os.path.join(RUN17, "small", f"stream_read_{name}.json")) or (J(os.path.join(RUN17, f"stream_read_{name}.json")) if name == "append" else None)
        if not d:
            return None
        ms = [r for r in d["per_month"] if r["month"] in (1, 2)]
        if not ms:
            return None
        arr = 100 * sum(r["dev"]["arrival_new"] for r in ms) / len(ms)
        old = 100 * sum(r["dev"].get("sofar_outdated", 0) for r in ms) / len(ms)
        l_ = ms[-1]["dev"]
        q = l_["n"].get("sofar_new", 0) + l_["n"].get("pending_old", 0) + l_["n"].get("filler", 0)
        return round(arr, 1), round(100 * (l_["pending_old"] + l_["filler"]) / 2, 1), round(old, 1), 0, 0, (l_.get("eval_flops", 0) / q if q and l_.get("eval_flops") else None)
    groups = [
        ("v3.2 ~ 후보 E: 날짜 없는 쪽지", [
            ("(paper) 학습 전 0.8B + 읽기", rd("append")),
            ("(paper) Mix-review 기억 혼자 (문서 없이)", (lambda d: v3x_point(d, "dev") if d else None)(s17("mix_s0.5_readappend"))),
            ("(paper) Mix-review 기억 + 읽기", (lambda d: v3x_point(d, "dev_read_append") if d else None)(s17("mix_s0.5_readappend"))),
            ("(paper) 복습 없이 고친 기억 + 읽기", (lambda d: v3x_point(d, "dev_read_append") if d else None)(s17("ft_s0.5_readappend"))),
            ("(paper) 고르게 다시 학습한 기억 + 읽기", (lambda d: v3x_point(d, "dev_read_append") if d else None)(s17("uniform_s0.5_readappend"))),
            ("(ours) 후보 E 기억 혼자 (문서 없이)", (lambda d: v3x_point(d, "dev") if d else None)(s17("conf_s0.5_readappend"))),
            ("(ours) 후보 E 기억 + 읽기: 섞인 쪽지에서 새 값을 고르도록 학습", (lambda d: v3x_point(d, "dev_read_append") if d else None)(s17("conf_s0.5_readappend"))),
        ]),
        ("v3.3: 쪽지의 문장마다 날짜를 붙임 (처음 기억의 문장은 [2024-06], 달마다 들어온 새 문장은 그 달)", [
            ("(paper) 학습 전 0.8B + 날짜 붙은 쪽지 읽기", rd("append_dated")),
            ("(paper) Mix-review 기억 + 날짜 붙은 쪽지 읽기", (lambda d: v3x_point(d, "dev_read_append") if d else None)(s17("mix_s0.5_dated_readappend"))),
            ("(ours) 후보 F 기억 혼자 (문서 없이)", (lambda d: v3x_point(d, "dev") if d else None)(s17("conf_s0.5_dated_readappend"))),
            ("(ours) 후보 F 기억 + 날짜 붙은 쪽지 읽기: 후보 E의 학습 쪽지에도 날짜를 붙임", (lambda d: v3x_point(d, "dev_read_append") if d else None)(s17("conf_s0.5_dated_readappend"))),
            ("(ours) 후보 G 기억 + 날짜 붙은 쪽지 읽기: F에 더해, 보통 읽기 예시에 다른 사실의 더 새 문장을 섞음", (lambda d: v3x_point(d, "dev_read_append") if d else None)(s17("confh_s0.5_dated_readappend"))),
        ]),
        ("v3.4 탐색: 학습은 그대로 두고, 기억 혼자의 답이 쪽지에 들어 있으면 그 답을, 아니면 기억 + 읽기의 답을 쓰는 규칙 (개발용 결과를 보고 만든 규칙이라 판정은 v3.5 시험용 질문으로)", [
            ("(paper) 학습 전 0.8B + 지금 유효한 문장만 읽기 (지울 옛 문장을 안다고 가정한 참고값)", rd("current")),
            ("(paper) Mix-review 복습 몫 0 기억 + 읽기", (lambda d: v3x_point(d, "dev_read_append") if d else None)(s17("mixr_rho0_s0.5_readappend"))),
            ("(ours) 규칙 + Mix-review 기억", agree_point("mix_s0.5_readappend")),
            ("(ours) 규칙 + 고르게 다시 학습한 기억", agree_point("uniform_s0.5_readappend")),
            ("(ours) 규칙 + Mix-review 복습 몫 0 기억", agree_point("mixr_rho0_s0.5_readappend")),
            ("(ours) 규칙 + 복습 없이 고친 기억", agree_point("ft_s0.5_readappend")),
        ]),
        ("v3.6 탐색: 쪽지를 9B(학습하지 않음)가 읽고, 0.8B 기억(복습 없이 고침, 배수 0.5)이 규칙으로 거든다. 9B 읽기의 질문당 추론 FLOPs는 2 × 매개변수 수 × 토큰으로 셌다", [
            ("(paper) 9B + 읽기 (옛 문장이 남은 저장소)", rd("append_r9B")),
            ("(paper) 9B + 날짜 붙은 쪽지 읽기 (HoH 논문이 시험한 방식)", rd("append_dated_r9B")),
            ("(paper) ClashEval 보정: 0.8B 기억 혼자의 답과 9B 읽기의 답", agree_point("ft_s0.5_readappend_p", "clashcal_r9B")),
            ("(ours) 규칙: 0.8B 기억 혼자의 답이 쪽지에 있으면 그 답, 아니면 9B 읽기의 답", agree_point("ft_s0.5_readappend_p", "agree_r9B")),
            ("(paper) 9B + 깨끗한 저장소 읽기 (지울 옛 문장을 안다고 가정한 참고값)", rd("current_r9B")),
        ]),
        ("v3.4 탐색: 가장 가까운 선행 방법 ClashEval(NeurIPS 2024 D&B)과 같은 두 답으로 견줌. 두 답 가운데 답 토큰의 평균 확률(보정판은 그 확률의 백분위)이 높은 쪽을 고른다", [
            ("(paper) ClashEval 확률 비교 + 복습 없이 고친 기억", agree_point("ft_s0.5_readappend_p", "clash")),
            ("(paper) ClashEval 보정 + 복습 없이 고친 기억", agree_point("ft_s0.5_readappend_p", "clashcal")),
            ("(ours) 규칙 + 복습 없이 고친 기억", agree_point("ft_s0.5_readappend_p", "agree")),
            ("(paper) ClashEval 확률 비교 + Mix-review 기억", agree_point("mix_s0.5_readappend_p", "clash")),
            ("(paper) ClashEval 보정 + Mix-review 기억", agree_point("mix_s0.5_readappend_p", "clashcal")),
            ("(ours) 규칙 + Mix-review 기억", agree_point("mix_s0.5_readappend_p", "agree")),
        ]),
    ]
    rows = ""
    for gname, rs in groups:
        rows += f'<tr class="grp"><td colspan="7">{E(gname)}</td></tr>'
        for lab, p in rs:
            hl = ' class="hl"' if lab.startswith("(ours)") else ""
            if not p:
                rows += f'<tr{hl}><td class="nm2">{tag(lab)}</td><td colspan="5" class="sm">–</td><td>{chip("run")}</td></tr>'
                continue
            inf = fl(p[5]) if p[5] else "–"
            rows += (f'<tr{hl}><td class="nm2">{tag(lab)}</td><td class="n">{fl(p[3]) if p[3] else "0"}</td><td class="n">{p[4]:,}</td><td class="n">{inf}</td>'
                     f'<td class="n big2">{p[0]}%</td><td class="n">{p[2]}%</td><td class="n">{p[1]}%</td></tr>')
    return f"""<div class="card"><h2>v3.2 ~ v3.3 고친 기억이 옛 문장이 섞인 검색 결과를 읽고 지금 값을 가려내기 (작은 처음 기억, 예산 배수 0.5, 두 달, 개발용 질문)</h2>
      <div class="sub">실제 문서 저장소에서는 바뀐 문장을 지워야 할지 모를 때가 많다. 그래서 옛 근거 문장을 지우지 않고 새 근거 문장만 더한 저장소에서 BM25로 5개를 찾아 쪽지로 준다. 고친 기억은 새 값을 알기 때문에 쪽지 안의 옛 값과 새 값을 가려낼 수 있는지 본다. 학습 행끼리 예시 수가 같고 FLOPs는 0.5% 안에서 같다. 쪽지를 읽으면 질문당 추론 FLOPs가 약 4배가 되어 따로 적는다. 후보가 남으려면 새 답이 Mix-review 기억 + 읽기와 Mix-review 기억 혼자보다 모두 높고(질문을 짝지은 95% 구간이 0을 넘음), 유지가 Mix-review 기억 + 읽기보다 1점 넘게 낮지 않아야 한다(결과 전에 정함)</div>
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>학습 FLOPs<br><span class="sm">두 달 합</span></th><th>학습 데이터<br><span class="sm">예시 수</span></th><th>추론 FLOPs<br><span class="sm">질문당</span></th><th>들어온 달의 새 답<br><span class="sm">높을수록 좋음</span></th><th>옛 답을 말함<br><span class="sm">낮을수록 좋음</span></th><th>다른 사실의 유지<br><span class="sm">2달 뒤, 높을수록 좋음</span></th></tr></thead><tbody>{rows}</tbody></table></div>
      <p class="note">후보 E 판정 (12월 2일 03:08 KST): 탈락. 새 답은 Mix-review 기억 + 읽기보다 26점 높았지만(질문을 짝지은 95% 구간 +20.0 ~ +31.7), 유지가 8.4점 낮다. 유지를 잃은 질문의 절반은 기억 혼자서는 맞히는데 쪽지를 읽으면 다른 문장의 값을 골랐다. 섞인 쪽지 학습에서 정답이 늘 "기억이 아직 모르는 값"이라, "모르는 값을 고른다"는 지름길을 배운 것으로 본다. 후보 F는 날짜로 이 지름길을 대신할 단서를 준다.</p>
      <p class="note">후보 F, G 판정 (12월 2일 03:19, 03:27 KST): 둘 다 탈락. 새 답은 86 ~ 87%로 학습 전 모델에 정답 문장 하나를 준 천장(78 ~ 81%)보다 높고 옛 답은 2% 아래로 거의 사라졌지만, 유지가 날짜 붙은 Mix-review + 읽기보다 4.5 ~ 5.8점 낮다. 날짜 붙은 행은 쪽지가 길어 학습 FLOPs가 날짜 없는 행보다 약 10% 많고, 날짜 붙은 행끼리는 0.5% 안에서 맞췄다. 섞인 쪽지로 학습하면 쪽지에서 질문에 맞는 문장을 고르는 정확도가 떨어져, 읽기 학습을 바꾸는 갈래는 멈췄다.</p>
      <p class="note">v3.4 탐색 (개발용 결과를 본 뒤): 학습은 바꾸지 않고, 질문마다 기억에게 두 번 묻는다(문서 없이, 쪽지와 함께). 문서 없이 낸 답의 낱말이 쪽지에 모두 들어 있으면 그 답을 쓰고, 아니면 쪽지와 함께 낸 답을 쓴다. 복습 없이 고친 기억에 쓰면 새 답 83.7%, 유지 81.2%로, 지울 옛 문장을 안다고 가정한 학습 전 모델의 읽기(69.3%, 63.6%)보다도 높다. 복습 없이 고쳐 잊은 사실은 쪽지를 읽어 되찾기 때문으로 본다. 이 규칙은 개발용 질문을 보고 만들었으므로 정식 처음 기억, 여섯 달, 시험용 질문, seed 3개로 판정한다(v3.5, 기준은 결과 전에 적어 둠).</p></div>"""


def v30_tab():
    L17 = os.path.join(ROOT, "logs", "exp17")
    pc = lambda x: "–" if x is None else f"{round(100 * x, 1)}%"
    def last(fn, pat):
        p_ = os.path.join(L17, fn)
        if not os.path.exists(p_):
            return None
        xs = [l.strip() for l in open(p_, encoding="utf-8", errors="ignore") if re.match(pat, l)]
        return xs[-1] if xs else ""
    prog = []
    for i in (0, 1):
        g = last(f"genqa{i}.log", r"^genqa")
        if g is not None:
            m_ = re.search(r"얻음 (\d+) / (\d+)", g or "")
            prog.append((f"9B 학습 질문 만들기 (조각 {i + 1}/2)", ("끝" if "done" in (g or "") else "도는 중") + (f". {int(m_.group(1)):,} / {int(m_.group(2)):,}개가 질문을 얻었다" if m_ else "")))
    if os.path.exists(os.path.join(L17, "tiny.log")):
        r_ = open(os.path.join(L17, "run.log"), encoding="utf-8", errors="ignore").read() if os.path.exists(os.path.join(L17, "run.log")) else ""
        prog.append(("아주 작은 시험 (모든 단계가 끝까지 도는지)", "통과" if "아주 작은 시험 통과" in r_ else ("실패" if "실패" in r_ else "도는 중")))
    for fn, lab in [("k0_small.log", "작은 처음 기억 (사실 4,800개) 외우기, 6 epoch"), ("k0.log", "정식 처음 기억 (사실 11,800개) 외우기, 6 epoch")]:
        e = last(fn, r"^(epoch|k0 done)")
        if e is not None:
            prog.append((lab, "끝" if "done" in (e or "") else (e.split(" 예시")[0] + " 끝냄" if e else "시작함")))
    # 문 열기 조건: 작은 처음 기억에서 처음 두 달, 개발용 질문
    oracle = J(os.path.join(RUN17, "stream_read_oracle.json"))
    ceil = None
    if oracle:
        ms = [r for r in oracle["per_month"] if r["month"] in (1, 2)]
        ceil = sum(r["dev"].get("sofar_new", 0) for r in ms) / len(ms) if ms else None
    rows = ""
    for m, sc, lab in [("none", 1, "(paper) 고치지 않음"), ("mix", 1, "(paper) Mix-review, 예산 배수 1"), ("mix", 0.5, "(paper) Mix-review, 예산 배수 0.5"),
                       ("mix", 0.25, "(paper) Mix-review, 예산 배수 0.25"), ("uniform", 1, "(paper) 고르게 다시 학습 (MeMo식), 배수 1"), ("ft", 1, "(paper) 복습 없이 고치기, 배수 1")]:
        d = J(os.path.join(RUN17, "small", f"stream_{m}_s{sc:g}_seed0.json"))
        lg = os.path.exists(os.path.join(L17, f"gate_{m}_s{sc:g}.log"))
        if not d:
            rows += f'<tr><td class="nm2">{tag(lab)}</td><td colspan="6" class="sm">–</td><td>{chip("run" if lg else "wait")}</td></tr>'
            continue
        pm = d["per_month"]
        arr = [r["dev"].get("arrival_new") for r in pm]
        f_ = sum(r["flops"] for r in pm)
        e_ = sum(r["examples"] for r in pm)
        last_ = pm[-1]["dev"]
        rows += (f'<tr><td class="nm2">{tag(lab)}</td><td class="n">{fl(f_) if f_ else "0"}</td><td class="n">{e_:,}</td><td class="n big2">{" / ".join(pc(a) for a in arr)}</td>'
                 f'<td class="n">{pc(last_.get("sofar_outdated"))}</td><td class="n">{pc(last_.get("pending_old"))}</td><td class="n">{pc(last_.get("filler"))}</td><td>{chip("done")}</td></tr>')
    reads = ""
    for st, lab in [("oracle", "(paper) 정답 근거 문장 하나를 읽음 (천장)"), ("current", "(paper) 찾아 읽기: 지금 유효한 근거 문장에서 BM25 5개"), ("append", "(paper) 찾아 읽기: 옛 문장도 남은 저장소에서 BM25 5개")]:
        d = J(os.path.join(RUN17, f"stream_read_{st}.json"))
        if d:
            ms = [r for r in d["per_month"] if r["month"] >= 1]
            mean = lambda k: sum(r["dev"].get(k, 0) for r in ms) / len(ms)
            reads += f'<tr><td class="nm2">{tag(lab)}</td><td class="n">0 (질문마다 추론이 늘어남)</td><td class="n">0</td><td class="n big2">{pc(mean("sofar_new"))}</td><td class="n">{pc(mean("sofar_outdated"))}</td><td class="n">{pc(mean("pending_old"))}</td><td class="n">{pc(mean("filler"))}</td><td>{chip("done")}</td></tr>'
    prog_html = ("<div class=\"card\"><h2>진행 상황</h2><div class=\"tw\"><table><tbody>" + "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in prog) + "</tbody></table></div></div>") if prog else ""
    st = "run" if prog else "plan"
    # v3.1: 배수 0.5에서 기준선과 우리 후보 (작은 처음 기억, 두 달, 개발용)
    v31 = ""
    for m, lab in [("mix", "(paper) Mix-review"), ("uniform", "(paper) 고르게 다시 학습 (MeMo식)"), ("ft", "(paper) 복습 없이 고치기"),
                   ("nbr", "(ours) 후보 A: 간섭받을 사실을 먼저 복습 (복습 몫의 절반을 이번 달 문장과 비슷한 사실에)"),
                   ("adapt", "(ours) 후보 B: 모르는 것에 더 쓰기 (앞 절반 학습 뒤 물어보고, 뒤 절반은 아직 틀리는 사실에)"),
                   ("typ", "(ours) 후보 C: 복습 몫의 절반을 숫자 답인 사실에"),
                   ("ul", "(ours) 후보 D: 옛 답이 갈라지는 토큰의 확률을 낮추는 항을 더함 (unlikelihood)")]:
        d = J(os.path.join(RUN17, "small", f"stream_{m}_s0.5_seed0.json"))
        lg = os.path.exists(os.path.join(L17, f"v31_{m}_s0.5.log")) or m == "mix"
        if not d:
            v31 += f'<tr><td class="nm2">{tag(lab)}</td><td colspan="5" class="sm">–</td><td>{chip("run" if lg else "wait")}</td></tr>'
            continue
        pm = d["per_month"]
        arr = sum(r["dev"].get("arrival_new", 0) for r in pm) / len(pm)
        f_ = sum(r["flops"] + r.get("probe_flops", 0) for r in pm)
        e_ = sum(r["examples"] for r in pm)
        last_ = pm[-1]["dev"]
        hl = ' class="hl"' if lab.startswith("(ours)") else ""
        v31 += (f'<tr{hl}><td class="nm2">{tag(lab)}</td><td class="n">{fl(f_)}</td><td class="n">{e_:,}</td><td class="n big2">{pc(arr)}</td>'
                f'<td class="n">{pc(last_.get("pending_old"))}</td><td class="n">{pc(last_.get("filler"))}</td><td>{chip("done")}</td></tr>')
    v31_html = f"""<div class="card"><h2>v3.1 우리 방법의 후보 (작은 처음 기억, 예산 배수 0.5, 처음 두 달, 개발용 질문)</h2>
      <div class="sub">모든 행의 학습 예시 수가 같고 FLOPs는 0.5% 안에서 같다(후보 B는 물어보는 추론 FLOPs까지 넣어 맞춘다). 후보가 남으려면 들어온 달의 새 답이 Mix-review보다 높고 두 유지가 1점 넘게 낮지 않거나, 유지가 높고 새 답이 1점 넘게 낮지 않아야 한다(결과 전에 정함). 남은 후보만 정식 처음 기억, 여섯 달, 시험용 질문, seed 3개로 판정한다</div>
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>학습 FLOPs<br><span class="sm">두 달 합</span></th><th>학습 데이터<br><span class="sm">예시 수</span></th><th>들어온 달의 새 답<br><span class="sm">두 달 평균</span></th><th>아직 안 바뀐 사실의 옛 값<br><span class="sm">2달 뒤</span></th><th>바뀌지 않은 사실<br><span class="sm">2달 뒤</span></th><th>상태</th></tr></thead><tbody>{v31}</tbody></table></div></div>"""
    v31_html = v35_card() + v38_dev_card() + v31_html + v3x_frontier() + v3x_reading() + v34_rule_chart()
    html_ = f"""<section id="t-v3.0" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">v3.0</span> {chip(st)}</div><h2>실제 Wikipedia 변경이 달마다 들어올 때 (HoH-QA)</h2>
      <p class="lead"><b>보고 싶은 것.</b> 먼저 이 무대에 방법을 가를 여지가 있는지 본다(문 열기 조건). 있으면 기준선끼리 견줘 우리 방법이 넘을 기준선을 정하고, 그다음 우리 방법의 후보를 하나씩 더한다.</p>
      <div class="ex"><div class="exk">예시 (HoH-QA)</div><p>기억은 처음에 "Sam Deering이 미드필더로 뛰는 팀은?"의 답을 근거 문장과 함께 <b>Brentwood Town</b>으로 외운다. 2024년 7월에 그 Wikipedia 문장이 <b>Saffron Walden Town</b>으로 바뀐다. 고친 뒤 새 팀을 말하면 맞고 옛 팀을 말하면 "옛 답이 남음"이다.</p></div>
      <p class="cond"><b>같은 조건.</b> 기억 모델 Qwen3.5-0.8B. 사실 문장은 HoH의 실제 Wikipedia 근거 문장이다. 바뀌는 사실은 2024년 7 ~ 12월 달마다 300개(개발용 150, 시험용 150), 바뀌지 않는 사실은 1만 개. 비교하는 행끼리 예시의 종류별 개수가 같고 FLOPs가 0.5% 안에서 같다. 채점은 낱말 단위. 학습 전 0.8B는 옛 답도 새 답도 2% 안팎만 알고, 정답 근거 문장을 주면 80%를 맞힌다(천장). 설계: <code>docs/exp17-hoh.md</code>.</p></div>
    {prog_html}
    <div class="card"><h2>문 열기 조건: 작은 처음 기억, 처음 두 달, 개발용 질문</h2><div class="sub">들어온 달의 새 답 정답률(1달 / 2달). 천장의 5점 안에 붙으면 이 무대에서는 견주지 않는다. 천장의 60 ~ 85%에 드는 예산 배수를 본 실험의 예산으로 고른다{f'. 지금 천장(정답 문장 읽기)은 {round(100 * ceil, 1)}%' if ceil else ''}</div>
      <div class="tw"><table class="rt"><thead><tr><th>방법</th><th>학습 FLOPs<br><span class="sm">두 달 합</span></th><th>학습 데이터<br><span class="sm">예시 수</span></th><th>들어온 달의 새 답<br><span class="sm">1달 / 2달</span></th><th>옛 답이 남음</th><th>아직 안 바뀐 사실의 옛 값</th><th>바뀌지 않은 사실</th><th>상태</th></tr></thead><tbody>{rows}{reads}</tbody></table></div>
      <p class="note">판정 (12월 2일 02:40 KST): 천장의 60 ~ 85%에 드는 예산 배수는 0.5 하나라서 본 실험의 예산을 0.5로 정했다. 외운 처음 기억(75%)이 천장(78 ~ 81%)보다 낮아, 학습 질문이 시험 답을 외우게 하지 않는다. 결과를 본 뒤의 관찰: 복습을 넣어도 다른 사실을 5 ~ 8점 잊는다.</p></div>
    {v31_html}</section>"""
    return html_, "done", "질문 분포를 알 때(학습 질문을 시험 속성에 겨눔): 시험용 판정 통과, 다른 표본과 다른 처음 기억에서 재현. 질문 분포를 모를 때(현실적 구성 v3.18 ~ v3.23): 9B 대비 새 답 +5 ~ 11점, 유지 -0.5 ~ -2점으로 미리 정한 기준을 넘지 못함"


# ------------------------------------------------------------------ v0 (지난 실험에서 쓸 만한 것)
def v0_numbers():
    """FactConsolidation 32K 행: 정답률과 학습 FLOPs, 학습 예시 수. FLOPs는 학습 자료를 다시 만들어 센 값(runs/exp13/count_*.json)."""
    e13 = (J(os.path.join(ROOT, "results", "exp13_factcons.json"), {}) or {}).get("rows", {})
    g = lambda k, t: pct(e13.get(k, {}).get(f"{t}_32k", {}).get("acc"))
    c = lambda n: J(os.path.join(ROOT, "runs", "exp13", f"count_{n}_32k.json")) or {}
    rows = [("(ours) 나눠 외우며, 값이 바뀐 사실을 복습과 함께 고침", "sleep-inc-closed", "sleep-inc"),
            ("(ours) 위와 같고, 답이 되풀이되던 결함을 고쳐 다시 돌림", "sleep-inc-stop-closed", "sleep-inc"),
            ("(ours) 위와 같고, seed만 바꿈", "sleep-inc-s1-closed", "sleep-inc-s1"),
            ("(paper) 나눠 외우며 고치되 복습 없음", "sleep-inc_noreplay-closed", "sleep-inc_noreplay"),
            ("(paper) 나눠 외우며 고치되 복습 없음, seed만 바꿈", "sleep-inc_noreplay-s1-closed", "sleep-inc_noreplay-s1"),
            ("(paper) 정정 없이 옛 값과 새 값을 다 외움", "sleep-end_all-closed", "sleep-end_all"),
            ("(paper) 정정 없이 다 외움, seed만 바꿈", "sleep-end_all-s1-closed", "sleep-end_all-s1"),
            ("(paper) 목록이 다 들어온 뒤 바뀐 것을 뺀 사실을 한 번에 외움", "sleep-end-closed", "sleep-end"),
            ("(paper) 한 번에 외움, seed만 바꿈", "sleep-end-s1-closed", "sleep-end-s1")]
    base = c("sleep-end").get("flops")
    out = []
    for name, rk, ck in rows:
        sh, mh = g(rk, "sh"), g(rk, "mh")
        if sh is None:
            continue
        cc = c(ck)
        out.append((name, sh, mh, cc.get("flops"), round(100 * cc["flops"] / base, 1) if cc.get("flops") and base else None, cc.get("examples")))
    return out


# ------------------------------------------------------------------ 페이지

# ------------------------------------------------------------------ v4.0 (실험 18)
def v40_tab():
    """실험 18: 순수 recurrent 모델(RWKV-7)의 state 하나가 고칠 수 있는 기억 노릇을 하는가. results/exp18_state.json을 읽는다."""
    R = J(os.path.join(ROOT, "results", "exp18_state.json")) or {}
    pr = lambda x: "–" if x is None else f"{x}%"
    g = lambda k, f: (R.get(k) or {}).get(f)
    n_rwkv = sum((v or {}).get("n", 0) for k, v in R.items() if k.startswith("rwkv/"))
    st = "done" if n_rwkv >= 1300 else ("run" if n_rwkv else "plan")
    ex = """<div class="ex"><div class="exk">예시 1 (HoH-QA, 실제 Wikipedia 변경)</div>
      <p>모델이 메모를 순서대로 읽는다. 첫 메모 <b>"Luka Dumančić ... plays for Rudeš."</b>, 다른 사람에 관한 메모 몇 개, 마지막 메모 <b>"Luka Dumančić ... plays for NK Nafta Lendava."</b>
      그다음 글은 버리고 모델의 state(읽으며 갱신한 고정 크기 행렬)만 남긴 채 <b>"Which team does Luka Dumančić play for?"</b>를 묻는다. 새 값 NK Nafta Lendava를 말해야 맞다.</p></div>
      <div class="ex"><div class="exk">예시 2 (합성 연쇄 과제: 답이 이력 전체에 달려 있다)</div>
      <p><b>"At the start: the key is in the white box, ..."</b>, <b>"Everything in the white box was moved into the yellow box."</b>, ... 다음 <b>"Which box is the key in now?"</b>
      물건 이름이 나오지 않는 상자 단위 이동이 이어져서, 가장 새 메모 하나만 읽거나 날짜로 걸러서는 풀리지 않는다. <b>소급 삭제</b>: 중간 메모 하나("white를 yellow로 옮겼다")가 잘못이었다고 지우면 답이 바뀐다.</p></div>"""
    # 측정 1 표
    def r1(lab, key, f_rwkv, f_txt, ref):
        return (f'<tr><td class="nm2">{lab}</td><td class="n big2">{pr(g("rwkv/" + key, f_rwkv))}</td>'
                f'<td class="n">{pr(g("text/" + key, f_txt))}</td><td class="n">{ref}</td></tr>')
    rows1 = "".join(r1(f"HoH-QA, 메모 {M}개" + (" (새 문장 하나만)" if M == 1 else " (옛 문장 … 새 문장)"), f"hoh/M{M}", "seq_new", "seq_new", "–") for M in (1, 2, 5, 10, 20))
    rows1 += "".join(r1(f"{'상자 옮기기' if t == 'moves' else '인수 사슬'}, 메모 {M}개", f"{t}/M{M}", "seq", "seq", f"우연 {g('rwkv/' + t + '/M' + str(M), 'chance') or '–'}%") for t in ("moves", "acq") for M in (5, 10, 20))
    old1 = "".join(f'<tr><td class="nm2">HoH-QA, 메모 {M}개</td><td class="n">{pr(g(f"rwkv/hoh/M{M}", "seq_old_only"))}</td><td class="n">{pr(g(f"text/hoh/M{M}", "seq_old_only"))}</td><td class="n">{pr(g(f"rwkv/hoh/M{M}", "ret_seq"))}</td><td class="n">{pr(g(f"text/hoh/M{M}", "ret_seq"))}</td></tr>' for M in (2, 5, 10, 20))
    # 측정 2 표
    def r2(lab, key):
        k = "rwkv/" + key
        if key.startswith("hoh"):
            f = ("del_seq_old", "del_comp_old", "agree_del", "del_ctx_old", "del_stale_old")
        else:
            f = ("seq_del", "comp_del", "agree_del", "ctx_del", "stale_del")
        return (f'<tr><td class="nm2">{lab}</td>' + "".join(f'<td class="n{" big2" if i in (1, 2) else ""}">{pr(g(k, x))}</td>' for i, x in enumerate(f)) + "</tr>")
    rows2 = "".join(r2(f"{'상자 옮기기' if t == 'moves' else '인수 사슬'}, 메모 {M}개", f"{t}/M{M}") for t in ("moves", "acq") for M in (5, 10, 20))
    rows2 += "".join(r2(f"HoH-QA, 메모 {M}개 (새 문장을 지움, 옛 값이 정답)", f"hoh/M{M}") for M in (5, 10, 20))
    rows2b = "".join(f'<tr><td class="nm2">{lab}</td><td class="n">{pr(g(k, a))}</td><td class="n big2">{pr(g(k, b))}</td><td class="n big2">{pr(g(k, c))}</td><td class="n">{pr(g(k, d))}</td></tr>'
                     for lab, k, a, b, c, d in [(f"{'상자 옮기기' if t == 'moves' else '인수 사슬'}, 메모 {M}개", f"rwkv/{t}/M{M}", "seq", "comp", "agree_full", "agree_ctx") for t in ("moves", "acq") for M in (5, 10, 20)]
                     + [(f"HoH-QA, 메모 {M}개", f"rwkv/hoh/M{M}", "seq_new", "comp_new", "agree_full", "agree_ctx") for M in (2, 5, 10, 20)])
    # 판정
    def avg(keys, f):
        xs = [(g(k, f), g(k, "n")) for k in keys if g(k, f) is not None]
        return round(sum(a * n for a, n in xs) / sum(n for _, n in xs), 1) if xs else None
    c10 = ["rwkv/moves/M10", "rwkv/acq/M10"]
    m1a_new, m1a_old = g("rwkv/hoh/M5", "seq_new"), g("rwkv/hoh/M5", "seq_old_only")
    m1b = avg(c10, "seq")
    m2 = avg(c10, "agree_del")
    m2c = avg(c10, "agree_ctx")
    s1a = "na" if m1a_new is None else ("ok" if m1a_new >= 60 and m1a_old <= 20 else "no")
    s1b = "na" if m1b is None else ("ok" if m1b >= 30 else "no")
    s2 = "na" if (m2 is None or s1b == "no") else ("ok" if m2 >= 75 else "no")
    v2 = ("측정 1b가 미달이라 판정하지 않는다(순차가 틀리면 일치율은 '같이 틀림'을 잰다). 참고로 " if s1b == "no" else "") + (f"일치율 {m2}% (대조: 문맥 합성과 순차의 일치율 {m2c}%)" if m2 is not None else "결과 전")
    crit = [("측정 1a. HoH-QA 메모 5개에서 state만으로 새 값을 말하는가", f"새 값 {pr(m1a_new)}, 옛 값만 {pr(m1a_old)}", s1a, "새 값 60% 이상이고 옛 값만 말한 비율 20% 이하"),
            ("측정 1b. 연쇄 과제 메모 10개에서 state만으로 이력을 따라가는가", f"두 과제 합쳐 {pr(m1b)} (우연 수준 약 14%)", s1b, "30% 이상. 미만이면 상태 추적을 state 자체가 못 한다(경우 B)"),
            ("측정 2. 문서마다 따로 읽은 전이를 합성한 state가 소급 삭제 뒤 다시 읽은 것과 같은 답을 내는가", v2, s2, "연쇄 과제 메모 10개의 삭제 문항에서 일치율 75% 이상이면 이 구조를 넓힌다(경우 C), 50% 미만이면 따로 읽은 전이의 segment tree는 접는다(경우 A)")]
    cr = "".join(f'<div class="crit"><div class="ct">{chip(s)} <b>{E(t)}</b></div><div class="cv">{E(v)}</div><div class="cb">기준: {E(b)}</div></div>' for t, v, s, b in crit)
    line = (f"측정 1b {('통과' if s1b == 'ok' else '미달' if s1b == 'no' else '결과 전')}: 연쇄 과제 메모 10개에서 state만으로 {pr(m1b)}. "
            f"측정 2 {('통과' if s2 == 'ok' else '미달' if s2 == 'no' else '판정 안 함' if s1b == 'no' else '결과 전')}") if n_rwkv else "실행 중"
    tab = f"""<section id="t-v4.0" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">v4.0</span> {chip(st)}</div><h2>학습 없이 읽기만 해서 쓰는 기억: 순수 recurrent 모델의 state</h2>
      <p class="lead"><b>보고 싶은 것.</b> v3.x에서 작은 모델이 질문·답을 학습해 사실을 외우는 방식은, 무엇을 물을지 모를 때 외운 범위가 41 ~ 47%에 머물렀다. 그래서 학습 없이 글을 한 번 읽어 기억에 쓰는 구조를 검토한다.
      순수 recurrent 모델(RWKV-7 2.9B)은 글을 읽으며 고정 크기의 state를 갱신하고, 그 state만 있으면 글 없이도 질문에 답한다. 기억을 엔티티별로 나눠 state를 하나씩 두고, 문서를 시간 순서대로 segment tree의 잎으로 두면 중간 문서를 지울 때 조상 노드만 다시 합성하면 된다는 구상이다.
      이 구상이 서려면 두 가지가 먼저 되어야 한다. <b>측정 1</b>: state만 남기고 물어도 답이 나오는가, 옛 메모 뒤 새 메모를 읽으면 새 값을 말하는가. <b>측정 2</b>: 문서마다 따로 읽어 만든 전이를 합성한 state가, 처음부터 다시 읽은 state와 같은 답을 내는가.</p>{ex}
      <p class="cond"><b>같은 조건.</b> 모델 RWKV-7 G1j 2.9B(32 layer, 학습 없음). 메모 앞에 같은 머리말("메모는 쓴 순서이고, 뒤 메모가 앞 메모와 어긋나면 뒤 메모를 따른다")을 둔다. 답은 greedy, 첫 줄만 채점한다. 기준선은 같은 글을 Qwen3.5-4B가 글 그대로 읽은 값이다(모델이 달라 상한이 아니라 참고값). HoH-QA는 실험 17의 개발용 바뀐 사실 200개, 연쇄 과제는 메모 수마다 100개(상자 옮기기 50, 인수 사슬 50). 채점: HoH-QA는 정답의 낱말이 모두 답에 있으면 맞음(실험 17과 같음), 상자는 색 하나만 정확히 말해야 맞음.</p></div>
    <div class="card"><h2>측정 1: state만 남기고 물으면 맞히는가</h2><div class="sub">정답률. 높을수록 좋다. RWKV-7은 글을 한 번 읽고 state만으로 답하고, Qwen3.5-4B는 글을 그대로 보며 답한다</div>
      <div class="tw"><table class="rt"><thead><tr><th>과제</th><th>(paper) RWKV-7이 순서대로 읽은 state</th><th>(paper) Qwen3.5-4B가 글을 읽음</th><th>참고</th></tr></thead><tbody>{rows1}</tbody></table></div>
      <h3>HoH-QA에서 옛 값만 말한 비율(낮을수록 좋다)과, 가운데 끼운 다른 사람의 사실을 맞힌 비율(높을수록 좋다)</h3>
      <div class="tw"><table class="rt"><thead><tr><th>과제</th><th>옛 값만: RWKV-7 state</th><th>옛 값만: Qwen3.5-4B 글</th><th>다른 사실: RWKV-7 state</th><th>다른 사실: Qwen3.5-4B 글</th></tr></thead><tbody>{old1}</tbody></table></div></div>
    <div class="card"><h2>측정 2: 소급 삭제 뒤에도 같은 답을 내는가</h2><div class="sub">중간 메모 하나를 지운 뒤의 정답률(높을수록 좋다)과 일치율. 일치율은 그 방법의 답과 "지운 메모를 빼고 처음부터 다시 읽은 state"의 답이 둘 다 맞거나 글이 같은 비율이다. 높을수록 다시 읽기를 잘 대신한다</div>
      <div class="tw"><table class="rt"><thead><tr><th>과제</th><th>(paper) 처음부터 다시 읽음<br><span class="sm">정답의 기준, 비용 O(m)</span></th><th>(mixed) 메모마다 따로 읽은 전이를 합성<br><span class="sm">segment tree 루트와 같은 값. 생각은 PICASO와 같다</span></th><th>일치율<br><span class="sm">왼쪽 둘</span></th><th>(mixed) 문맥에서 읽어 둔 전이에서 지운 메모만 빼고 합성<br><span class="sm">뒤 메모를 다시 읽지 않는 단순한 segment tree</span></th><th>지우지 못함<br><span class="sm">삭제 전 state로 답함</span></th></tr></thead><tbody>{rows2}</tbody></table></div>
      <h3>지우지 않을 때: 메모마다 따로 읽은 전이를 합성해도 순서대로 읽은 것과 같은 답이 나오나</h3>
      <div class="tw"><table class="rt"><thead><tr><th>과제</th><th>순서대로 읽음</th><th>따로 읽은 전이 합성</th><th>일치율</th><th>대조: 문맥에서 읽은 전이를 모두 합성한 것과의 일치율<br><span class="sm">계산 코드가 맞으면 100%에 가깝다</span></th></tr></thead><tbody>{rows2b}</tbody></table></div>
      <p class="interp"><b>읽는 법.</b> {E(R.get("_note", "")) if R.get("_note") else "메모마다 따로 읽은 전이를 합성한 state는 맨 뒤 메모만 남기고 앞 메모를 잃는다. HoH-QA에서 이 state가 새 값을 더 많이 맞힌 것은 정답이 늘 맨 뒤 메모에 있기 때문이다. 같은 state로 가운데 메모의 사실을 물으면 메모 5, 10, 20개에서 44.5, 37.0, 8.5%로 무너지고(순서대로 읽은 state는 70.5, 66.5, 66.0%), 맨 뒤 새 문장을 지운 뒤 맨 앞 옛 값을 물으면 32.0, 8.0, 2.5%다(다시 읽으면 73.0, 73.5, 70.5%). 이때의 답은 대부분 지어낸 값이었다. 반면 문맥 안에서 읽어 둔 전이를 그대로 두고 지운 메모만 빼고 합성하는 단순한 segment tree는 연쇄 과제에서 다시 읽기와 52 ~ 88% 같은 답을 냈다. 이것은 미리 정한 판정 대상이 아니어서 다음 실험의 출발점으로만 쓴다."}</p>
      <p class="note">왜 따로 읽나. RWKV-7의 한 layer에서 메모 하나를 읽는 일은 state를 S ← S·A + B로 바꾸는 것이고 이 전이들은 결합법칙대로 합성된다. 하지만 2번째 layer부터는 A와 B가 앞 메모들을 읽은 결과에 달려 있어서, 중간 메모를 지우면 뒤 메모들의 전이가 모두 바뀐다. 그래서 정확히 지우려면 뒤 메모를 다시 읽어야 한다(비용 O(m)). 메모마다 빈 문맥에서 따로 읽으면 전이가 서로 독립이라 O(log m) 합성이 되지만, 순서대로 읽은 것과 달라진다. 그 차이를 재는 것이 측정 2다.</p></div>
    <div class="card"><h2>판정 (결과를 보기 전에 정한 기준)</h2>{cr}<p class="note">설계와 기준은 12월 2일 22:44 KST에 결과 전에 적었다(docs/exp18-delta-state.md).</p></div>
    {v41_card()}
    </section>"""
    return tab, st, line


def v41_card():
    """v4.1 진단 두 개 (results/exp18_diag.json)."""
    D = J(os.path.join(ROOT, "results", "exp18_diag.json"))
    if not D:
        return ""
    g = lambda k, f: (D.get(k) or {}).get(f)
    pr = lambda x: "–" if x is None else f"{x}%"
    avg2 = lambda f: round((g("moves/M10", f) + g("acq/M10", f)) / 2, 1) if g("moves/M10", f) is not None else None
    t1 = "".join(f'<tr><td class="nm2">{lab}</td>' + "".join(f'<td class="n">{pr(v)}</td>' for v in vals) + f'<td class="n">{ref}</td></tr>' for lab, vals, ref in [
        ("HoH-QA 메모 20개: 가운데 다른 사실을 맞힘", [g("hoh/M20", "comp_ret"), g("hoh/M20", "comp_p1_ret"), g("hoh/M20", "comp_p3_ret")], "기준 40% 이상 · 순서대로 읽으면 66.0%"),
        ("HoH-QA 메모 5개: 가운데 다른 사실을 맞힘", [g("hoh/M5", "comp_ret"), g("hoh/M5", "comp_p1_ret"), g("hoh/M5", "comp_p3_ret")], "순서대로 읽으면 70.5%"),
        ("연쇄 과제 메모 10개: 삭제 뒤 다시 읽기와 일치", [avg2("comp_agree_del"), avg2("comp_p1_agree_del"), avg2("comp_p3_agree_del")], "기준 50% 이상")])
    t2 = "".join(f'<tr><td class="nm2">{lab}</td>' + "".join(f'<td class="n">{pr(g(k, f"rr{w}_agree"))}' + (f'<div class="sm">다시 읽은 token {g(k, f"rr{w}_cost")}%</div>' if w else "") + "</td>" for w in (0, 1, 2, 4)) + "</tr>"
                 for lab, k in [(f"{'상자 옮기기' if t == 'moves' else '인수 사슬'}, 메모 {M}개", f"{t}/M{M}") for t in ("moves", "acq") for M in (5, 10, 20)])
    rh = D.get("hoh/M20", {})
    ratio = (f'순서대로 읽은 state S에 문서 하나의 전이 A만 곱했을 때 남는 비율 ‖S·A‖/‖S‖(1에 가까울수록 앞 메모를 많이 남김)은 HoH 메모 20개에서 문맥 안에서 읽은 전이가 layer 1 ~ 3에서 '
             f'{", ".join(str(x) for x in rh.get("ratio_ctx", [])[1:4])}, 따로 읽은 전이가 {", ".join(str(x) for x in rh.get("ratio_ind_p0", [])[1:4])}였다. A가 0이 되는 리셋은 아니지만 메모마다 조금씩 더 지우는 것이 메모 수만큼 쌓인다.') if rh.get("ratio_ctx") else ""
    s1 = "ok" if (g("hoh/M20", "comp_p3_ret") or 0) >= 40 and (avg2("comp_p3_agree_del") or 0) >= 50 else "no"
    s2 = "ok" if (avg2("rr2_agree") or 0) >= 90 else "no"
    return f"""<div class="card"><div class="vh"><span class="vbadge">v4.1</span> {chip("done")}</div><h2>진단: 따로 읽은 합성은 왜 무너지나, 삭제 뒤 조금만 다시 읽으면 되나</h2>
      <p class="lead">외부 검토가 제안한 두 가지를 학습 없이 쟀다(12월 3일 01:05 KST, 기준은 결과 전에 적음). <b>진단 1</b>: 문서를 빈 state에서 따로 읽으면 그 문서가 "첫 메모"로 읽혀 앞 state를 지우는가. 고치기 시도로 따로 읽을 때 내용 없는 메모("This note has no new information.")를 1개나 3개 앞에 깔았다. <b>진단 2</b>: 메모 하나를 지운 뒤, 문맥 안에서 읽어 둔 전이는 그대로 쓰고 지운 메모 바로 뒤 w개만 올바른 문맥에서 다시 읽으면 처음부터 다시 읽은 것과 얼마나 같은가.</p>
      <h3>진단 1: 내용 없는 메모를 앞에 깔고 따로 읽은 전이 합성 (높을수록 좋다)</h3>
      <div class="tw"><table class="rt"><thead><tr><th>무엇을 쟀나</th><th>(mixed) 그대로 따로 읽음</th><th>(mixed) 빈 메모 1개를 깔고</th><th>(mixed) 빈 메모 3개를 깔고</th><th>참고</th></tr></thead><tbody>{t1}</tbody></table></div>
      <p class="note">{ratio}</p>
      <div class="crit"><div class="ct">{chip(s1)} <b>첫 메모 효과가 주 원인인가</b></div><div class="cv">빈 메모 3개로 HoH 메모 20개의 가운데 사실 {pr(g("hoh/M20", "comp_p3_ret"))}, 연쇄 메모 10개 삭제 일치율 {pr(avg2("comp_p3_agree_del"))}. 메모 5개에서는 조금 듣지만 메모가 많거나 연쇄 과제면 거의 듣지 않는다. 원인의 일부일 뿐이다</div><div class="cb">기준: 가운데 사실 40% 이상이고 삭제 일치율 50% 이상</div></div>
      <h3>진단 2: 삭제 뒤 w개만 다시 읽음, 처음부터 다시 읽은 답과의 일치율 (높을수록 좋다)</h3>
      <div class="tw"><table class="rt"><thead><tr><th>과제</th><th>w = 0<br><span class="sm">지운 것만 빼고 합성</span></th><th>w = 1</th><th>w = 2</th><th>w = 4</th></tr></thead><tbody>{t2}</tbody></table></div>
      <p class="note">작은 글씨는 다시 읽은 token 수를 처음부터 다시 읽는 token 수로 나눈 값이다(낮을수록 쌈). 다시 읽기가 끝 메모까지 닿은 경우(정의상 처음부터 다시 읽기와 같다)에도 일치율이 91.8 ~ 100%라, 이 과제에서는 계산 수치 차이만으로 답이 바뀌는 문항이 몇 % 있다.</p>
      <div class="crit"><div class="ct">{chip(s2)} <b>조금만 다시 읽어 거의 정확히 지울 수 있나</b></div><div class="cv">연쇄 메모 10개에서 w = 2의 일치율 {pr(avg2("rr2_agree"))}(다시 읽은 token 약 13%). w를 늘리면 오르지만 인수 사슬은 w = 4에서도 {pr(g("acq/M10", "rr4_agree"))}</div><div class="cb">기준: 연쇄 메모 10개에서 w = 2로 90% 이상</div></div>
      <p class="interp"><b>읽는 법.</b> 학습 없이 할 수 있는 두 고치기 모두 기준에 못 미쳤다. 따로 읽은 전이의 합성을 살리려면 학습이 필요한데, PICASO도 합성한 state를 쓰도록 fine-tuning하는 단계를 이미 두고 있어 새로움을 따로 따져야 한다. 그리고 순서대로 읽은 state가 Qwen3.5-4B의 글 읽기보다 옛 값을 덜 말한 것(메모 20개에서 25% 대 43%)은 고치기를 더 잘해서가 아니라 앞 메모를 전반적으로 더 잊어서다. 가운데 다른 사실도 같은 폭으로 덜 맞혔다(66.0% 대 84.5%, 문항을 짝지은 차이 -18.5, 95% 구간 -25.5 ~ -11.5).</p></div>"""


def v50_tab():
    """실험 19: 과거 질문 기록을 보고 만든 학습 질문의 시험 속성 포함 (results/exp19_workload.json)."""
    D = J(os.path.join(ROOT, "results", "exp19_workload.json")) or {}
    pr = lambda x: "–" if x is None else f"{x}%"
    g = lambda k, f: (D.get(k) or {}).get(f)
    tgt = {"aware6": 5.50, "unaware6": 1.10, "unaware12": 2.05, "wa6_v2": 1.38, "rand6_v2": 1.28, "wa12_v2": 2.74}
    rows = [("(paper) 정답을 보여 주고 6개 (실험 17, 참고)", "aware6", 100.0, 100.0), ("(paper) 정답 없이 6개", "unaware6", None, None), ("(paper) 정답 없이 12개", "unaware12", None, None),
            ("(ours) 과거 질문 8개를 찾아 보여 주고 6개", "wa6_v2", None, None), ("(대조) 무작위 과거 질문 8개를 보여 주고 6개", "rand6_v2", None, None), ("(ours) 과거 질문 8개를 찾아 보여 주고 12개", "wa12_v2", None, None)]
    def tr(lab, k, c, l):
        m = re.match(r"^\((ours|paper|mixed|대조)\)\s*(.*)$", lab)
        tg = m.group(1) if m else ""
        nm = (f'<b class="tg tg-{tg}">({tg})</b> ' if tg in ("ours", "paper", "mixed") else f"<b>({tg})</b> ") + E(m.group(2) if m else lab)
        return (f'<tr{" class=\"hl\"" if tg == "ours" else ""}><td class="nm2">{nm}</td><td class="n big2">{pr(c if c is not None else g(k, "cover"))}</td>'
                f'<td class="n">{pr(l if l is not None else g(k, "cover_lenient"))}</td><td class="n">{tgt.get(k, "–")}</td></tr>')
    trs = "".join(tr(*r) for r in rows)
    v = g("wa6_v2", "cover")
    st = "done" if v is not None else "run"
    ok = "na" if v is None else ("ok" if v >= 80 and v - (g("unaware6", "cover") or 0) >= 20 else "no")
    line = f"미달. 과거 질문을 보고 만든 6개가 시험 속성을 {pr(v)} 덮어 정답 없이 6개({pr(g('unaware6', 'cover'))})보다 오른 몫이 무작위 과거 질문({pr(g('rand6_v2', 'cover'))})과 같다" if v is not None else "실행 중"
    tab = f"""<section id="t-v5.0" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">v5.0</span> {chip(st)}</div><h2>과거 질문 기록을 보면, 기억이 나중에 물을 속성을 외우게 할 수 있나</h2>
      <p class="lead"><b>보고 싶은 것.</b> v3.x에서 작은 기억 모델의 이득은 학습 질문이 시험이 물을 속성을 겨누는지에 달려 있었다. 9B에게 정답을 보여 주고 질문을 만들면 날짜 없는 저장소에서 새 답이 47%에서 73 ~ 76%로 올랐고, 정답 없이 만들면 45 ~ 53%였다. 실제 서비스에는 다른 문서들에 대한 과거 질문이 쌓인다. 시험 정답 대신 그 기록만 보고 질문을 만들면 시험이 물을 속성을 얼마나 덮는지, 기억을 외우기 전에 질문 생성만으로 잰다.</p>
      <div class="ex"><div class="exk">예시</div><p>문장 <b>"There are 582 properties and districts listed on the National Register in Philadelphia, including 67 National Historic Landmarks."</b>의 시험 질문은 "How many properties and districts are listed on the National Register in Philadelphia?", 정답은 <b>582</b>다. 과거 질문 기록에서 비슷한 질문("How many properties and districts are listed on the National Register in Douglas County?" 등)을 찾아 9B에게 보여 주고, 이 문장에 대해 사용자가 물을 법한 질문과 짧은 답을 쓰게 한다. 만든 질문 가운데 하나라도 답이 582이면 "시험 속성을 덮었다"고 센다.</p></div>
      <p class="cond"><b>같은 조건.</b> HoH-QA 학습용 사실 9,000개 가운데 절반(4,500개)의 질문 글만 과거 질문 기록으로 쓰고, 나머지 절반에서 고른 문장 1,000개로 잰다. 같은 Wikipedia 문서의 질문은 기록에서 뺀다. 질문은 모두 Qwen3.5-9B가 만들고 걸러내는 규칙은 실험 17과 같다. 이 기록은 시험 질문과 같은 HoH 생성기에서 나와 실제 서비스 기록보다 시험 분포에 가까운, 낙관적인 가정이다.</p></div>
    <div class="card"><h2>결과: 시험이 물을 속성을 학습 질문이 덮는 비율 (높을수록 좋다)</h2><div class="sub">판정 지표는 학습 질문의 답과 시험 정답의 낱말이 같은 문장의 비율이다. 느슨한 지표는 시험 정답의 낱말이 학습 답 안에 모두 있으면 센다. 오른쪽은 문장마다 시험 속성을 겨눈 학습 질문 수의 평균이다</div>
      <div class="tw"><table class="rt"><thead><tr><th>학습 질문을 만든 방법</th><th>시험 속성 포함</th><th>느슨한 포함 (참고)</th><th>시험 속성을 겨눈 질문 수</th></tr></thead><tbody>{trs}</tbody></table></div>
      <p class="note">첫 실행에서는 과거 질문을 보여 주자 9B가 답으로 절 전체를 복사해("582" 대신 "582 properties and districts") 포함이 41.6%로 오히려 낮았다. 답을 짧은 구로 쓰라는 한 문장만 덧붙여 다시 만든 값이 위의 표다. 정답 없이 만든 질문은 실험 17의 것을 그대로 썼다.</p>
      <div class="crit"><div class="ct">{chip(ok)} <b>과거 질문 기록이 시험 속성을 덮게 하나</b></div><div class="cv">과거 질문을 보고 6개: {pr(v)}. 정답 없이 6개 {pr(g("unaware6", "cover"))}, 12개 {pr(g("unaware12", "cover"))}. 오른 몫은 무작위 과거 질문을 보여 줘도 같아서({pr(g("rand6_v2", "cover"))}), 기록의 내용이 아니라 답 형식 지시 덕이다</div><div class="cb">기준: 80% 이상이고 정답 없이 6개보다 20점 이상 높음 (결과 전에 적음)</div></div>
      {v51_card()}
      {v53_card()}
      <p class="interp"><b>읽는 법.</b> 과거 질문 기록을 보고 만든 질문은 시험 속성을 더 잘 덮지 못했고(위 표), 미리 정한 대로 이 갈래는 접었다. 왜 정답 없이 만든 질문이 약한지는 아래 v5.1 ~ v5.4가 답한다. 같은 문장 2,000개에서 시험 속성을 묻는 서로 다른 말바꿈 수만 바꾸면 정답률이 9%에서 78%까지 오르고(v5.1), 같은 질문을 6번 되풀이하면 그보다 낮다. 0.8B, 2B, 4B 기억 모두에서 이 차이가 남지만 기억이 클수록 줄어든다(한 개에서 여섯 개로 34, 24, 18점). 정답 없이 만든 질문은 한 문장의 여러 사실에 몫을 나눠 줘서 실제로 물을 속성에 1개 안팎밖에 돌아가지 않는다(v5.3 표의 "문장당 겨눈 질문"). 시험 속성의 이름만 알아도 격차의 3분의 2를 메우지만, 자주 묻는 속성 목록이나 다른 생성기(Claude Haiku)로는 거의 메우지 못한다.</p></div>
    </section>"""
    return tab, st, line


def v51_card():
    """실험 20: 같은 학습량에서 시험 속성을 겨눈 학습 질문 수만 바꿈 (results/exp20_targets.json)."""
    D = J(os.path.join(ROOT, "results", "exp20_targets.json"))
    if not D:
        return ""
    pr = lambda x: "–" if x is None else f"{x}%"
    rows = [("k0", "0개 (6개 모두 다른 속성)"), ("k1", "1개"), ("k2", "2개"), ("k4", "4개"), ("k6", "6개 (서로 다른 말바꿈)"), ("rep6", "같은 질문 하나를 6번")]
    trs = "".join(f'<tr><td class="nm2">{E(lab)}</td><td class="n big2">{pr((D.get(k) or {}).get("test_q_acc"))}</td><td class="n">{", ".join(str(v) for v in (D.get(k) or {}).get("per_seed", []))}</td>'
                  f'<td class="n big2">{pr((D.get("m2b_" + k) or {}).get("test_q_acc"))}</td>'
                  f'<td class="n big2">{pr((D.get("m4b_" + k) or {}).get("test_q_acc"))}</td>'
                  f'<td class="n">{pr((D.get(k) or {}).get("trained_targeted_acc"))}</td><td class="n">{pr((D.get(k) or {}).get("trained_untargeted_acc"))}</td></tr>' for k, lab in rows if k in D)
    g = lambda k: (D.get(k) or {}).get("test_q_acc") or 0
    s1 = "ok" if g("k6") - g("k1") >= 20 else "no"
    s2 = "ok" if g("k6") - g("rep6") >= 10 else "no"
    return f"""<h3>v5.1 통제 실험: 같은 기억, 같은 학습 예시 수에서 시험 속성을 겨눈 질문 수만 바꾸면 (실험 20, 12월 3일 03:03 KST)</h3>
      <p class="note">HoH-QA 문장 2,000개를 0.8B 기억에 외우게 한다. 문장마다 질문 6개 + 문장 글 1개, 6 epoch로 모든 조건이 같고, 6개 가운데 시험 속성을 겨눈 질문(정답을 보여 주고 만든 말바꿈) 수만 바꾼다. 나머지는 정답 없이 만든 질문 가운데 다른 속성을 묻는 것이다. 그다음 학습에 없던 시험 질문을 문서 없이 물었다. seed 2개.</p>
      <div class="tw"><table class="rt"><thead><tr><th>6개 가운데 겨눈 질문</th><th>시험 질문 정답률<br><span class="sm">0.8B 기억, 처음 보는 말로 물음, 높을수록 좋다</span></th><th>seed별</th><th>같은 시험, 2B 기억<br><span class="sm">v5.2</span></th><th>같은 시험, 4B 기억<br><span class="sm">v5.3, seed 하나</span></th><th>학습한 겨눈 질문 그대로</th><th>학습한 다른 속성 질문 그대로</th></tr></thead><tbody>{trs}</tbody></table></div>
      <div class="crit"><div class="ct">{chip(s1)} <b>몇 번 묻느냐가 중요한가</b></div><div class="cv">6개일 때 {pr(g("k6"))}, 1개일 때 {pr(g("k1"))}, 차이 {round(g("k6") - g("k1"), 1)}점. k에 따라 역전 없이 오른다</div><div class="cb">기준: 6개가 1개보다 20점 이상 높고 역전이 없음 (결과 전에 적음)</div></div>
      <div class="crit"><div class="ct">{chip(s2)} <b>말바꿈이 필요한가</b></div><div class="cv">서로 다른 말바꿈 6개 {pr(g("k6"))}, 같은 질문 6번 {pr(g("rep6"))}, 차이 {round(g("k6") - g("rep6"), 1)}점</div><div class="cb">기준: 10점 이상 (결과 전에 적음)</div></div>
      <p class="note">학습한 질문 자체는 모든 조건에서 96 ~ 100% 맞힌다. 차이는 외웠느냐가 아니라 처음 보는 말로 물었을 때 꺼낼 수 있느냐에서 난다. Allen-Zhu & Li(ICML 2024)가 사전학습에서 보인 "지식 증강이 있어야 꺼낼 수 있다"와 같은 방향이다.</p>"""


def v53_card():
    """실험 22, 23: 물을 속성을 모를 때의 현실적 대안과 문장 사이 전이 (runs/exp22, runs/exp23)."""
    rd = lambda sub, fn: J(os.path.join(ROOT, "runs", sub, fn))
    k6 = rd("exp20", "k6_s0.json") or {}
    base = k6.get("flops")
    pr = lambda x: "–" if x is None else f"{x}%"
    def acc(d):
        return None if not d else d.get("test_q_acc", d.get("test_q_acc_all"))
    a6 = [d for d in (rd("exp23", "A6_s0.json"), rd("exp23", "A6_s1.json")) if d]
    seeds = lambda sub, c: [d for d in (rd(sub, f"{c}_s0.json"), rd(sub, f"{c}_s1.json")) if d]
    def avg(ds):   # seed 평균 정답률을 첫 seed의 기록에 넣어 돌려준다 (질문 통계는 seed와 무관하다)
        if not ds:
            return None, "0"
        d = dict(ds[0])
        d["test_q_acc"] = round(sum(acc(x) for x in ds) / len(ds), 1)
        return d, str(len(ds))
    u6, n6 = avg(seeds("exp22", "U6"))
    u12, n12 = avg(seeds("exp22", "U12"))
    ff, nf = avg(seeds("exp22", "F"))
    s6, ns6 = avg(seeds("exp24", "S6"))
    h6, nh6 = avg(seeds("exp25", "H6"))
    rows = [("(paper) 정답 없이 6개", u6, n6),
            ("(paper) 정답 없이 6개, 생성기를 Claude Haiku 5.5로 바꿈 (실험 25)", h6, nh6),
            ("(paper) 정답 없이 12개 요청", u12, n12),
            ("(ours) 자주 묻는 필드 50개의 목록만 알고 6개 (실험 24)", s6, ns6),
            ("(paper) 사실마다 말바꿈 4개 (Mecklenburg 등 2024의 방식)", ff, nf),
            ("(ours) 시험 속성의 이름만 알고 6개", a6[0] if a6 else None, str(len(a6))),
            ("(대조) 정답을 보여 주고 6개 (오라클, 실험 20 k = 6)", {"q_per_sentence": 6, "coverage": 100, "targeted_per_sentence": 6, "flops": base, "test_q_acc": 78.2}, "2")]
    def tr(lab, d, seeds):
        m = re.match(r"^\((ours|paper|mixed|대조)\)\s*(.*)$", lab)
        tg = m.group(1)
        nm = (f'<b class="tg tg-{tg}">({tg})</b> ' if tg in ("ours", "paper", "mixed") else f"<b>({tg})</b> ") + E(m.group(2))
        if not d:
            return f'<tr><td class="nm2">{nm}</td><td class="n" colspan="5">학습 중</td><td class="n">–</td></tr>'
        a = acc(d)
        if tg == "ours" and "이름만" in lab and len(a6) > 1:
            a = round(sum(acc(x) for x in a6) / len(a6), 1)
        q = d.get("q_per_sentence", 5.61 if tg == "ours" else None)
        q = round(q, 2) if isinstance(q, float) else q
        f = d.get("flops")
        rel = f"{f / base:.2f}" if f and base else "–"
        return (f'<tr{" class=\"hl\"" if tg == "ours" else ""}><td class="nm2">{nm}</td><td class="n">{q if q is not None else "–"}</td><td class="n">{pr(d.get("coverage"))}</td>'
                f'<td class="n">{round(d.get("targeted_per_sentence"), 2) if d.get("targeted_per_sentence") is not None else "–"}</td><td class="n">{rel}</td><td class="n big2">{pr(a)}</td><td class="n">{seeds}</td></tr>')
    trs = "".join(tr(*r) for r in rows)
    t50 = rd("exp23", "T50_s0.json")
    tg_ = (t50 or {}).get("by_group", {})
    t50s = "ok" if t50 and abs(tg_.get("k0", {}).get("acc", 99) - 9.0) < 5 else ("na" if not t50 else "no")
    F = ff
    fa = acc(F)
    fs = "na" if fa is None else ("ok" if fa >= 73.2 else ("mid" if fa > 50.5 else "no"))
    fline = "학습 중" if fa is None else (f"{fa}%: 오라클(78.2%)보다 {round(78.2 - fa, 1)}점 낮고, 학습 FLOPs는 오라클의 {F['flops'] / base:.2f}배")
    a6v = None if not a6 else round(sum(acc(x) for x in a6) / len(a6), 1)
    sv = acc(s6)
    s6s = "na" if sv is None else ("ok" if sv >= 62.8 else ("no" if sv <= 51.8 else "mid"))
    return f"""<h3>v5.3 물을 속성을 모를 때 현실적으로 할 수 있는 것 (실험 22, 23, 12월 3일 05시대)</h3>
      <p class="note">v5.1과 같은 HoH-QA 문장 2,000개, 같은 0.8B 기억, 같은 학습 설정(문서 없이 답하는 질문 전부 + 문장 글, 6 epoch)에서 학습 질문을 만드는 방법만 바꿨다. 위 여섯 방법은 시험 정답을 보지 않는다. 생성기는 표시가 없으면 Qwen3.5-9B다. "속성 이름만 알고"는 시험 질문에서 9B가 뽑은 속성 이름(예: "current football club", "year of death")만 주고 그 속성을 묻는 질문 6개를 쓰게 한 것이다. 서비스가 개체마다 물을 필드 목록을 아는 경우에 해당한다.</p>
      <div class="tw"><table class="rt"><thead><tr><th>학습 질문을 만든 방법</th><th>문장당 질문</th><th>시험 답과 같은 답의 질문이 있는 문장</th><th>문장당 겨눈 질문</th><th>학습 FLOPs<br><span class="sm">오라클 = 1</span></th><th>처음 보는 시험 질문 정답률<br><span class="sm">높을수록 좋다</span></th><th>seed</th></tr></thead><tbody>{trs}</tbody></table></div>
      <div class="crit"><div class="ct">{chip(fs)} <b>사실마다 다 만들면 물을 것을 몰라도 되나</b></div><div class="cv">{fline}</div><div class="cb">기준: 오라클보다 5점 안이면 "다 만들면 된다", 5 ~ 20점 낮으면 "일부만 메운다", 정답 없이 12개보다 높지 않으면 "풀지 못한다" (결과 전에 적음)</div></div>
      <div class="crit"><div class="ct">{chip("na" if not a6v else ("ok" if a6v >= 73.2 else ("mid" if a6v > 44.3 else "no")))} <b>속성 이름만 알면 되나</b></div><div class="cv">{pr(a6v)}: 오라클 78.2%와 정답 없이 6개 47.4% 사이의 격차 대부분을 메우지만, 오라클보다 5점 안은 아니다</div><div class="cb">기준: 오라클보다 5점 안이면 "속성 종류만 알면 된다", 겨눈 질문 1개(44.3%)보다 높지 않으면 "속성 이름만으로는 겨누지 못한다" (결과 전에 적음)</div></div>
      <div class="crit"><div class="ct">{chip(s6s)} <b>자주 묻는 필드의 목록만 알아도 되나 (실험 24)</b></div><div class="cv">{"학습 중" if sv is None else f"{sv}%: 필드 목록 50개는 다른 문장들의 기록 질문 가운데 31.6%만 덮는다. 문장당 겨눈 질문 1.0개(속성 이름을 알면 3.9개)"}</div><div class="cb">기준: 속성 이름만 알 때(67.8%)보다 5점 안이면 "목록만 알아도 된다", 정답 없이 6개(46.8%)보다 5점 이상 높지 않으면 "목록은 도움이 안 된다" (결과 전에 적음)</div></div>
      <div class="crit"><div class="ct">{chip(t50s)} <b>다른 문장이 겨눈 질문을 받으면 이 문장도 덕을 보나</b></div><div class="cv">한 기억 안에서 절반은 겨눈 말바꿈 6개, 절반은 0개로 학습: 0개 절반 {pr(tg_.get("k0", {}).get("acc"))}(전부 0개일 때 9.0%), 6개 절반 {pr(tg_.get("k6", {}).get("acc"))}(전부 6개일 때 78.2%). 전이가 없어서 비용은 문장마다 치러야 한다</div><div class="cb">기준: 0개 절반이 9.0%보다 10점 이상 높으면 "전이가 있다", 5점 미만이면 "전이는 작다" (결과 전에 적음)</div></div>"""


# ------------------------------------------------------------------ v1.7 (실험 21)
def v17_tab():
    """실험 21: 주장 1, 2의 견고성 (results/exp21_robust.json)."""
    R = J(os.path.join(ROOT, "results", "exp21_robust.json")) or {}
    pr = lambda x: "–" if x is None else f"{x}%"
    g = lambda k, f: (R.get(k) or {}).get(f)
    ch = lambda k, f: ((R.get(k) or {}).get("changed_hops") or {}).get(f)
    rows = [("(paper) 학습 전 모델이 읽음", "base-read"), ("(paper) 고치지 않은 기억이 읽음", "world-read"), ("(paper) 고치지 않은 기억이 읽음, 메모를 따르라는 지시", "world-read-follow"),
            ("(paper) MeMo식 합치기: 선형 0.5", "merge_a0.5"), ("(paper) MeMo식 합치기: task arithmetic", "merge_ta"), ("(paper) MeMo식 합치기: TIES", "merge_ties"), ("(paper) MeMo식 합치기: DARE", "merge_dare"),
            ("(paper) 미세조정 복사본과 보간 0.5", "mergeft_a0.5"), ("(paper) 보간 0.6", "mergeft_a0.6"), ("(paper) 보간 0.7", "mergeft_a0.7"), ("(paper) 보간 0.8", "mergeft_a0.8"), ("(paper) 보간 0.9", "mergeft_a0.9"),
            ("(paper) 바뀐 사실만 학습 (보간 1)", "ft"), ("(paper) 바뀐 사실 + 복습", "ours")]
    def tr(lab, k):
        m = re.match(r"^\((ours|paper|mixed)\)\s*(.*)$", lab)
        return (f'<tr><td class="nm2"><b class="tg tg-{m.group(1)}">({m.group(1)})</b> {E(m.group(2))}</td><td class="n big2">{pr(g(k, "multihop_edited"))}</td><td class="n big2">{pr(g(k, "multihop_unedited"))}</td>'
                f'<td class="n">{pr(g(k, "hop_edited"))}</td><td class="n">{pr(g(k, "hop_unedited"))}</td><td class="n">{pr(ch(k, "new"))} / {pr(ch(k, "old"))}</td></tr>')
    trs = "".join(tr(l, k) for l, k in rows if k in R)
    fol = g("world-read-follow", "multihop_edited")
    s1 = "na" if fol is None else ("ok" if fol < 80 else "no")
    merges = [k for k in ("merge_ta", "merge_ties", "merge_dare", "mergeft_a0.6", "mergeft_a0.7", "mergeft_a0.8", "mergeft_a0.9") if k in R]
    both = [k for k in merges if (g(k, "multihop_edited") or 0) >= 90 and (g(k, "multihop_unedited") or 0) >= 95]
    s2 = "na" if len(merges) < 7 else ("ok" if not both else "no")
    st = "done" if len(merges) == 7 and fol is not None else "run"
    line = (f"메모를 따르라고 해도 바뀐 답 사례 {pr(fol)}(지시 없이 58.0%). 합치기 {len(merges)}/7 끝" + (f", 둘 다 넘은 합치기 {len(both)}개" if len(merges) == 7 else "")) if R else "실행 중"
    tab = f"""<section id="t-v1.7" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">v1.7</span> {chip(st)}</div><h2>합치기와 읽기가 정말 안 되나: 다른 합치기, 메모를 따르라는 지시</h2>
      <p class="lead"><b>보고 싶은 것.</b> v1.1과 v1.3에서 MeMo식 합치기(선형 보간 두 비율)는 바뀐 값을 넣지 못했고, 고치지 않은 기억은 새 사실을 읽어도 옛 값을 말했다. 리뷰어가 물을 반문 둘을 잰다. (1) MeMo 논문에서 가장 나았던 TIES나 task arithmetic, DARE로 합치면? 미세조정 복사본과의 보간 비율을 0.6 ~ 0.9로 올리면? (2) 기억에게 "메모가 기억과 다르면 메모를 따르라"고 지시하면?</p>
      <p class="cond"><b>같은 조건.</b> 실험 15와 같다. MQuAKE-Remastered CF-6334 편집 1,000개, 기억 Qwen3.5-0.8B, 묻는 모델 Claude Haiku 5.5. 여러 단계 정답률은 바뀐 답 사례 1,000개와 원래 답 사례 2,010개. 단계 정답률은 묻는 모델 없이 기억에 단계 질문을 바로 물은 값. 바뀐 단계: 바뀐 답 사례의 바뀐 사실 단계 1,986개에서 새 값 / 옛 값을 말한 비율.</p></div>
    <div class="card"><h2>결과 (높을수록 좋다, 마지막 열의 옛 값은 낮을수록 좋다)</h2>
      <div class="tw"><table class="rt"><thead><tr><th>기억</th><th>여러 단계: 바뀐 답</th><th>여러 단계: 원래 답</th><th>단계: 바뀐</th><th>단계: 원래</th><th>바뀐 단계에서 새 값 / 옛 값</th></tr></thead><tbody>{trs}</tbody></table></div>
      <div class="crit"><div class="ct">{chip(s1)} <b>메모를 따르라고 하면 고쳐지나 (주장 2)</b></div><div class="cv">지시를 넣으면 바뀐 답 사례 {pr(fol)}, 지시 없이 58.0%, 학습 전 모델이 읽으면 93.4%. 학습 때 본 적 없는 지시문이라 오히려 흔들린 것으로 본다(추측)</div><div class="cb">기준: 80% 미만이면 주장 2를 그대로 둔다 (결과 전에 적음)</div></div>
      <div class="crit"><div class="ct">{chip(s2)} <b>바뀐 답 90% 이상이면서 원래 답 95% 이상인 합치기가 있나 (주장 1)</b></div><div class="cv">{"없다" if s2 == "ok" else ("있다: " + ", ".join(both) if both else "평가 중")}. 복습과 함께 이어서 학습한 기억은 97.4 / 97.4</div><div class="cb">기준: 하나도 없으면 주장 1을 "해 본 합치기 모두에서"로 쓴다 (결과 전에 적음)</div></div></div>
    </section>"""
    return tab, st, line

def page():
    rows = v10_state()
    crit = v10_criteria(rows)
    n_done = sum(r["state"] == "done" for r in rows)
    v10_state_all = "done" if n_done == len(rows) else ("run" if any(r["state"] in ("run", "done") for r in rows) else "wait")
    ours = next(r for r in rows if r["key"] == "ours")
    same = next(r for r in rows if r["key"] == "samecost")
    stok = next(r for r in rows if r["key"] == "samecost_mix")
    v10_line = (f"같은 FLOPs(28.5%)와 같은 데이터(예시 131,168개)에서 (ours) {ours['ed']}% 대 MeMo식 {stok['ed']}% (바뀐 답 사례)" if ours["ed"] is not None and stok["ed"] is not None
                else (f"(ours) {ours['ed']}% 대 MeMo식 {same['ed']}%였으나 MeMo식이 FLOPs를 23% 더 썼다. FLOPs와 데이터를 함께 맞춰 다시 돌린다" if ours["ed"] is not None and same["ed"] is not None
                      else f"{len(rows)}행 가운데 {n_done}행 끝"))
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
    v15, st15, line15 = v15_tab()
    v16, st16, line16 = v16_tab()
    v20, st20, line20 = v20_tab()
    st20, line20 = "hold", "보류. 사실 문장 설정은 천장(정답 문장 읽기) 91%에 학습 없는 찾아 읽기가 88 ~ 90%로 붙어 방법을 가를 수 없다. 데이터에도 같은 편집의 반복과 시험셋 누수가 있다. 무대를 HoH-QA로 옮겼다"
    v30, st30, line30 = v30_tab()
    v40, st40, line40 = v40_tab()
    v50, st50, line50 = v50_tab()
    v17, st17, line17 = v17_tab()
    VERS = [
        ("v1.0", "바뀐 사실을 어떻게 고치는 것이 나은가", "같은 FLOPs, 같은 데이터에서 (ours) 복습과 함께 고치기 대 (paper) MeMo식으로 전체를 다시 학습", v10_state_all, v10_line),
        ("v1.1", "MeMo가 실제로 쓰는 갱신 방식과", "(ours) 대 (paper) 바뀐 사실로 따로 학습한 모델을 원래 모델과 합치기 (MeMo, WikiBigEdit의 LoRA-Merge)", st11, line11),
        ("v1.2", "바뀌는 양이 많아지면", "바뀌는 몫 26%, 49%, 62%(편집 1,000, 3,000, 6,334개)에서 (ours) 대 다시 외우기. 어디서부터 다시 외우기가 나은가", st12, line12),
        ("v1.3", "외운 모델이 저장소도 읽으면", "(ours) 외운 답만 대 (ours) 외운 모델이 문장 5개를 읽고 답함 대 (paper) 찾아 읽기만", st13, line13),
        ("v1.5", "학습 비용을 바꿔도 같은가", "FLOPs 네 수준(다시 외우기의 5.8%, 11.6%, 28.5%, 32.8%)에서 (ours) 대 (paper) FLOPs와 데이터를 맞춘 MeMo식. 같은 조건에서 seed만 바꾼 반복도 함께", st15, line15),
        ("v1.6", "바뀐 사실이 여러 번에 나눠 들어오면", "바뀐 사실을 10번에 나눠 넣으며 (ours) 대 (paper) FLOPs와 데이터를 맞춘 MeMo식 대 (paper) 복습 없이 고치기", st16, line16),
        ("v2.0", "실제 세상의 변경이 달마다 들어올 때 (EvolvingQA)", "같은 FLOPs, 같은 데이터에서 (paper) Mix-review 대 (paper) 고르게 다시 학습 대 (paper) 복습 없이 고치기, 그리고 (paper) 찾아 읽기. 우리 방법이 넘을 기준선을 정한다", st20, line20),
        ("v3.0", "실제 Wikipedia 변경이 달마다 들어올 때 (HoH-QA)", "먼저 무대에 여지가 있는지(문 열기 조건), 그다음 같은 FLOPs와 같은 데이터에서 (paper) 기준선들, 그다음 (ours) 후보", st30, line30),
        ("v4.0", "학습 없이 읽기만 해서 쓰는 기억 (RWKV-7 state)", "(paper) 순서대로 읽은 state 대 (mixed) 메모마다 따로 읽은 전이를 합성한 state(segment tree), 그리고 소급 삭제", st40, line40),
        ("v1.7", "합치기와 읽기가 정말 안 되나 (리뷰 대응)", "(paper) task arithmetic, TIES, DARE, 보간 0.6 ~ 0.9 대 (paper) 복습과 함께 이어서 학습, 그리고 메모를 따르라는 지시", st17, line17),
        ("v5.0", "과거 질문 기록으로 기억이 물을 속성을 외우게 하기", "(paper) 정답 없이 만든 학습 질문 대 (ours) 다른 문서들의 과거 질문을 보고 만든 학습 질문 (외우기 전, 질문이 시험 속성을 덮는 비율)", st50, line50),
        ("v1.4", "실제 세상의 변경을 시점 순서대로", "WikiBigEdit의 2024년 Wikidata 변경을 시점 순서대로 넣으며 (ours) 대 (paper) 이어서 학습, 합치기, 찾아 읽기", "hold", "보류. 받아 보니 한 시점의 사실이 다음 시점에 다시 바뀌는 경우가 2만 7천 개 가운데 71개뿐이고, 바뀌기 전 값이 들어 있지 않다. 외운 값을 고치기보다 새 사실을 더하기를 재는 벤치마크라서, 정정이 조금씩 들어오는 경우는 v1.6이 MQuAKE-Remastered 안에서 잰다"),
    ]
    VERS.sort(key=lambda x: [int(t) for t in x[0][1:].split(".")])
    ex_box = """<div class="ex"><div class="exk">예시 (MQuAKE-Remastered의 한 사례)</div>
      <p>기억 모델은 처음에 <b>"The author of The French Lieutenant's Woman is John Fowles."</b>, <b>"John Fowles is a citizen of United Kingdom."</b> 같은 사실 5,186개를 외운다. 그다음 그 가운데 1,358개의 값이 바뀐다.
      예를 들어 저자가 <b>William Gibson</b>으로 바뀐다. 그 뒤 큰 LLM이 <b>"What is the country of citizenship of the author of The French Lieutenant's Woman?"</b>라고 물으면,
      "저자는?" → William Gibson, "William Gibson의 국적은?" → <b>United States of America</b>로 이어서 답해야 맞다. 고치지 못한 기억은 John Fowles를 거쳐 United Kingdom이라고 답한다.</p></div>"""
    legend = '<p class="lg"><b class="tg tg-ours">(ours)</b> 우리 방법 · <b class="tg tg-paper">(paper)</b> 기존 방법(논문의 방법을 우리가 같은 조건으로 다시 돌린 것 포함) · <b class="tg tg-mixed">(mixed)</b> 우리 것에 기존 방법을 섞은 것</p><p class="lg">알림 (12월 1일 23시). v1.x에서 (ours)라고 부른 "복습과 함께 고치기"(바뀐 사실을 학습하며 다른 사실을 고르게 복습)는 continual knowledge learning의 Mix-review(TemporalWiki 논문의 비교 대상)와 거의 같은 방법이다. v1.x 탭의 꼬리표는 그때 정한 대로 두고, v2.0부터는 Mix-review라는 이름으로 (paper)라고 부른다.</p>'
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
                      rows, crit, ex_box, note=v10_note(rows), groups=V10_GROUPS, cost_card=cost_card())
    v11 = version_tab("v1.1", st11, "MeMo가 실제로 쓰는 갱신 방식과",
                      "MeMo는 새 문서가 들어오면 그 문서로 기억 모델을 따로 학습한 뒤 원래 모델과 합친다. 같은 일을 하면 우리 방법(복습과 함께 고치기)보다 나은가.",
                      rows11, v11_criteria(rows11), note=v11_note(rows11))
    # ---- v1.1 ~ v1.4
    v13 = version_tab("v1.3", st13, "외운 모델이 저장소도 읽으면",
                      "학습 전 0.8B가 지금 유효한 사실 저장소를 찾아 읽기만 해도 높게 나왔다. 외운 모델이 같은 저장소를 읽으면 더 맞히는가. 고치지 않은 옛 기억은 읽기를 방해하는가.",
                      rows13, v13_criteria(rows13), note=v13_note(rows13))
    plans = v11 + v12 + v13 + v15 + v16 + v20 + v30 + v40 + v50 + v17
    for v, q, c, s, r in [x for x in VERS[2:] if x[0] not in ("v1.2", "v1.3", "v1.5", "v1.6", "v2.0", "v3.0", "v4.0", "v5.0", "v1.7")]:
        plans += f"""<section id="t-{v}" class="tab" hidden><div class="card"><div class="vh"><span class="vbadge">{v}</span> {chip(s)}</div><h2>{E(q)}</h2>
          <p class="lead"><b>견줄 것.</b> {re.sub(r"\((ours|paper|mixed)\)", lambda m: f"<b class=\"tg tg-{m.group(1)}\">({m.group(1)})</b>", E(c))}</p><p><b>상태.</b> {E(r)}.</p></div></section>"""
    # ---- v0
    fc = v0_numbers()
    fcr = "".join(f'<tr{" class=\"hl\"" if n.startswith("(ours)") else ""}><td class="nm2">{tag(n)}</td><td class="n"><b>{pc}%</b><div class="sm">{fl(f_)}</div></td><td class="n">{ex:,}</td><td class="n big2">{sh}%</td><td class="n big2">{mh}%</td></tr>'
                  if f_ else f'<tr><td class="nm2">{tag(n)}</td><td class="n">–</td><td class="n">–</td><td class="n big2">{sh}%</td><td class="n big2">{mh}%</td></tr>' for n, sh, mh, f_, pc, ex in fc)
    m14 = J(os.path.join(ROOT, "runs", "exp14", "train_flops.json")) or {}
    b14 = (m14.get("memo15") or {}).get("flops")

    def r14(key, name, val):
        v = m14.get(key) or {}
        if not v or not b14:
            return f'<tr><td class="nm2">{tag(name)}</td><td class="n">–</td><td class="n">–</td><td class="n">{val}</td></tr>'
        return (f'<tr{" class=\"hl\"" if name.startswith("(ours)") else ""}><td class="nm2">{tag(name)}</td><td class="n"><b>{100 * v["flops"] / b14:.1f}%</b><div class="sm">{fl(v["flops"])}</div></td>'
                f'<td class="n">{v["examples"]:,}</td><td class="n">{val}</td></tr>')
    mrows = (r14("memo15", "(paper) MeMo가 공개한 1.5B를 논문과 같은 조건으로 다시 잼 (1,000문항, 두 번)", "<b>41.25%</b> (논문 42.90%)")
             + r14("memo08_all_store", "(mixed) MeMo와 같은 학습 자료를 0.8B에 외우게 하고, 문단을 찾아 읽는 0.8B를 앞에 둠", "MeMo 1.5B와 같은 수준. 차이 +2.1 ~ +4.8점 (채점 방법에 따라), 구간이 0을 걸치는 채점도 있다")
             + r14("ours_readfb", "(mixed) 시험 문항 정보로 만든 자료를 빼고 같은 것을 함", "MeMo 1.5B보다 7점 낮다"))
    v0 = f"""<section id="t-v0" class="tab" hidden>
    <div class="card"><div class="vh"><span class="vbadge">v0</span> {chip("done")}</div><h2>지난 실험에서 쓸 만한 숫자</h2>
      <p class="lead">벤치마크를 믿기 어려워 참고로만 둔다. 두 가지만 남긴다.</p></div>
    <div class="card"><h2>FactConsolidation: 외운 사실의 값이 도중에 바뀔 때 (문장 2,310개 목록)</h2>
      <div class="sub">목록을 네 토막으로 나눠 차례로 외우고, 앞에서 외운 사실의 값이 뒤 토막에서 바뀐다. 다 끝난 뒤 목록 없이 물은 정답률(한 단계 100문항, 여러 단계 100문항). 묻는 모델은 Qwen3.5-9B. 높을수록 좋다</div>
      <div class="tw"><table class="rt"><thead><tr><th>행</th><th>학습 FLOPs<br><span class="sm">한 번에 외움 = 100%</span></th><th>학습 데이터<br><span class="sm">epoch을 모두 더한 예시 수</span></th><th>한 단계</th><th>여러 단계</th></tr></thead><tbody>{fcr}</tbody></table></div>
      <p class="note">쓸 만한 점: 복습이 있으면 고친 뒤에도 한 번에 외운 것과 같은 수준이고, 복습을 빼거나 정정이 없으면 크게 떨어진다. 다만 이 설정에서 (ours)는 목록이 들어오는 대로 네 번 나눠 외워서, 다 들어온 뒤 한 번에 외우기보다 FLOPs를 34% 더 썼다. 같은 FLOPs 비교가 아니다. 한계: 이 벤치마크의 여러 단계 문항 일부는 정답이 옛 값을 따라 만들어져 있다. 그래서 v1.0에서 다른 벤치마크로 다시 잰다. FLOPs는 학습 자료를 학습과 같은 방식으로 다시 만들어 센 값이고, 다시 센 예시 수가 학습 기록과 모두 같았다.</p></div>
    <div class="card"><h2>MuSiQue에서 MeMo와 (값이 바뀌지 않는 문서)</h2>
      <div class="tw"><table class="rt"><thead><tr><th>무엇</th><th>학습 FLOPs<br><span class="sm">MeMo 1.5B의 3 epoch = 100%</span></th><th>학습 데이터<br><span class="sm">epoch을 모두 더한 예시 수</span></th><th>정답률 (MeMo의 채점)</th></tr></thead><tbody>{mrows}
      </tbody></table></div>
      <p class="note">학습 FLOPs. MeMo 1.5B는 Qwen2.5-1.5B(parameter 15.4억 개)를 질문·답 66만 쌍으로 3 epoch 학습하고 가장 좋은 epoch을 골랐다. 어느 epoch을 골랐는지는 논문에 없어서 3 epoch을 모두 셌다(epoch 하나는 {fl(((m14.get("memo15") or {}).get("flops_per_epoch") or 0))}). 66만 쌍을 그 모델의 chat 형식으로 토큰화해 셌다. 0.8B 행은 외우는 모델과 읽는 모델(읽기 예시 10만 개, 1 epoch)을 더했고, 학습 기록의 평균 길이로 계산한 어림이다.</p>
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
  --accent:#3b5bdb; --accent-bg:#edf1fd; --good:#12a26f; --good-bg:#e6f6ef; --bad:#d9483b; --bad-bg:#fcebe9; --warn:#c98208; --warn-bg:#fcf3e1; --s1:#3b5bdb; --s2:#e8590c; --s3:#0b9aa8; color-scheme: light; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#0f1115; --panel:#171a20; --ink:#eef0f3; --ink2:#c3c8d0; --muted:#8b919b; --line:#2a2f37; --soft:#1f232a;
  --accent:#7c97ff; --accent-bg:#1e2742; --good:#3fcf95; --good-bg:#153126; --bad:#ff7a6e; --bad-bg:#3a1d1a; --warn:#f0b44c; --warn-bg:#3a2d14; --s1:#6a85f0; --s2:#e06a1c; --s3:#1aa3b8; color-scheme: dark; } }
.chart { max-width:760px; } .chart svg { width:100%; height:auto; display:block; } .gl { stroke:var(--line); stroke-width:1; } .ax { fill:var(--muted); font-size:11px; }
.ln { fill:none; stroke-width:2; } .ln.s1 { stroke:var(--s1); } .ln.s2 { stroke:var(--s2); } .ln.s3 { stroke:var(--s3); }
.pt { stroke:var(--panel); stroke-width:2; } .pt.s1 { fill:var(--s1); } .pt.s2 { fill:var(--s2); } .pt.s3 { fill:var(--s3); } .dl { fill:var(--ink2); font-size:11.5px; font-weight:600; }
.legend { display:flex; flex-wrap:wrap; gap:6px 16px; margin:6px 0 4px; font-size:13px; color:var(--ink2); } .lgi { display:inline-flex; align-items:center; gap:6px; } .sw { width:14px; height:3px; border-radius:2px; display:inline-block; } .sw.s1 { background:var(--s1); } .sw.s2 { background:var(--s2); } .sw.s3 { background:var(--s3); }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.65 "Noto Sans KR", -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; word-break:keep-all; overflow-wrap:anywhere; }
.wrap { max-width:1120px; margin:0 auto; padding-block:28px 64px; padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); }
header h1 { font-size:24px; margin:0; letter-spacing:-.02em; } header p { margin:4px 0 18px; color:var(--muted); font-size:13px; }
.tabs { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:18px; position:sticky; top:0; background:var(--bg); padding-block:8px; z-index:5; }
.tabs button { font:inherit; font-size:14px; font-weight:700; color:var(--ink2); background:var(--panel); border:1px solid var(--line); padding:6px 14px; border-radius:999px; cursor:pointer; }
.tabs button.on { background:var(--accent); color:#fff; border-color:var(--accent); }
.card { background:var(--panel); border:1px solid var(--line); border-radius:16px; padding:22px 24px; margin-bottom:16px; }
.card h2 { font-size:18px; margin:0 0 6px; text-wrap:balance; } .card h3 { font-size:14px; margin:12px 0 6px; color:var(--ink2); }
.sub { color:var(--muted); font-size:13px; margin-bottom:12px; } .lead { font-size:15.5px; max-width:80ch; } .note { color:var(--ink2); font-size:13px; max-width:90ch; margin:12px 0 0; } .interp { margin-top:14px; padding:12px 14px; border-left:3px solid var(--accent); background:var(--soft, transparent); font-size:14px; max-width:90ch; line-height:1.65; }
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
.bars { display:grid; grid-template-columns:minmax(0, 300px) minmax(0, 1fr) 64px; gap:8px 12px; align-items:center; }
.bars .nm { font-size:13.5px; line-height:1.35; } .bars .bm { font-size:11.5px; color:var(--muted); font-weight:400; margin-top:2px; } .bars .v { font-weight:800; text-align:right; font-variant-numeric:tabular-nums; }
.bar { position:relative; height:20px; background:var(--soft); border-radius:6px; overflow:hidden; } .bar .f { height:100%; background:var(--muted); border-radius:6px; } .bar .f.o { background:var(--accent); }
.bar .na { position:absolute; left:8px; top:1px; font-size:12px; color:var(--muted); }
.sm { font-weight:400; color:var(--muted); font-size:12px; line-height:1.45; }
tr.grp td { background:var(--soft); font-size:12.5px; font-weight:800; color:var(--ink2); padding:6px 10px; letter-spacing:.01em; }
table.rt td.big2, table.ct td.n { font-size:15px; } table.ct td.n b { font-weight:800; } td.mk { outline:2px solid var(--accent); outline-offset:-4px; border-radius:6px; font-weight:800; }
sup { font-size:.7em; }
.crit { border-top:1px solid var(--line); padding:12px 0; } .crit:first-of-type { border-top:0; } .ct { font-size:15px; } .cv { margin-top:4px; } .cb { color:var(--muted); font-size:12.5px; margin-top:2px; }
@media (max-width:640px) { .bars { grid-template-columns:minmax(0, 150px) minmax(0, 1fr) 52px; } .card { padding:18px 16px; } td.nm2 { min-width:200px; } }
"""

if __name__ == "__main__":
    out = page()
    os.makedirs(os.path.join(ROOT, "dashboard"), exist_ok=True)
    open(os.path.join(ROOT, "dashboard", "index.html"), "w", encoding="utf-8").write(out)
    print("wrote dashboard/index.html", len(out))
