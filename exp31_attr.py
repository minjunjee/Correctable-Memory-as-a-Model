"""실험 31: 속성 이름만 알고 만든 질문으로 HoH-QA 전체 체계를 돌린다 (리뷰어 요청, 12월 4일). docs/exp31-attr-hoh.md.

5절(실험 23-가)의 "속성 이름만 알기"와 같은 방법을 4절의 처음 기억(문장 11,763개)과 달마다 갱신(새 근거 문장 1,800개)에 쓴다.
문장마다, 그 문장의 HoH 시험 질문에서 9B가 속성 이름만 뽑고(개체와 답은 빼고), 그 이름과 문장만 보고 그 속성을 묻는 질문 6개와 답을 쓴다.
시험 답은 생성기에 주지 않는다. 거르기는 실험 23-가와 같다(답이 문장에 있고, 질문에 답이 없고, 시험 질문과 낱말 Jaccard 0.7 미만).
결과: runs/exp17a/qa.jsonl (runs/exp17/qa.jsonl과 같은 문장 목록과 형식)
"""
import json, os, sys, time
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp1_wake_write import jl, wjl
from exp20_targets import whole
from exp23_targeting import p_attr, p_q, jacc

OUT = os.path.join(ROOT, "runs", "exp17a")
BS = int(os.environ.get("GEN_BS", "48"))


def main():
    from exp2_sleep import GEN, load
    from exp16_evolving import gen_batches
    facts = jl(os.path.join(ROOT, "runs", "exp17", "facts.jsonl"))
    texts = [r["text"] for r in jl(os.path.join(ROOT, "runs", "exp17", "qa.jsonl"))]
    tq = {}   # 문장 -> 그 문장을 근거로 하는 HoH 질문 (처음 나온 사실)
    for f in facts:
        for t in (f["ev"], f.get("ev_old")):
            if t and t not in tq:
                tq[t] = f["q"]
    miss = [t for t in texts if t not in tq]
    print("문장", len(texts), "질문 없는 문장", len(miss), flush=True)
    tok, model = load(GEN)
    model.eval()
    tok.padding_side = "left"
    t0 = time.time()
    qs = sorted(set(tq[t] for t in texts if t in tq))
    outs = gen_batches(tok, model, [p_attr(tok, q) for q in qs], 60, bs=BS)
    qattr = {}
    for q, o in zip(qs, outs):
        i, j = o.find("{"), o.rfind("}")
        try:
            qattr[q] = str(json.loads(o[i:j + 1])["attribute"]).strip()
        except Exception:
            pass
    print("속성 이름", len(qattr), "/", len(qs), round(time.time() - t0), flush=True)
    qans = {}
    for f in facts:
        qans.setdefault(f["q"], []).extend(f[k] for k in ("a", "a_old") if f.get(k))
    items = []
    for t in texts:
        q = tq.get(t)
        a = qattr.get(q, "") if q else ""
        # 속성 이름에 그 문장의 시험 답이 들어가면 쓰지 않는다(실험 23-가와 같음). 답은 사실의 a 또는 a_old.
        if a and not any(whole(a, x) for x in qans.get(q, [])):
            items.append((t, a, q))
    print("속성 이름을 쓴 문장", len(items), "/", len(texts), flush=True)
    out = {}
    for attempt in range(3):
        todo = [x for x in items if x[0] not in out]
        if not todo:
            break
        res = gen_batches(tok, model, [p_q(tok, t, a) for t, a, _ in todo], 400, sample=attempt > 0, bs=BS)
        for (t, a, q), o in zip(todo, res):
            i, j = o.find("{"), o.rfind("}")
            try:
                pairs = [(d["q"].strip(), d["a"].strip()) for d in json.loads(o[i:j + 1])["qa"] if isinstance(d, dict)]
            except Exception:
                continue
            pairs = [(qq, aa) for qq, aa in pairs if qq and aa and len(aa) <= 60 and whole(t, aa) and not whole(qq, aa) and jacc(qq, q) < 0.7]
            pairs = list(dict(pairs).items())[:6]
            if len(pairs) >= 3:
                out[t] = {"text": t, "a": pairs[0][1], "qs": [x for x, _ in pairs], "amap": dict(pairs), "attr": a}
        print("gen", attempt, len(out), "/", len(items), round(time.time() - t0), flush=True)
    os.makedirs(OUT, exist_ok=True)
    rows = [out.get(t, {"text": t, "a": "", "qs": [], "attr": ""}) for t in texts]
    wjl(os.path.join(OUT, "qa.jsonl"), rows)
    nq = sum(len(r["qs"]) for r in rows)
    print("끝", "질문 있는 문장", sum(1 for r in rows if r["qs"]), "/", len(rows), "문장당 질문", round(nq / len(rows), 2), "초", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
