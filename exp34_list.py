"""실험 34: 자주 묻는 속성 50개 목록만 알고 만든 질문으로 HoH-QA 전체 체계 (12월 4일 autoresearch). docs/exp34-list-hoh.md.

5절(실험 24)의 "자주 묻는 속성 목록만 알기"와 같은 방법을 4절의 처음 기억(문장 11,763개)과 달마다 갱신(새 근거 문장 1,800개)에 쓴다.
9B에게 문장과 목록 50개(시험이 아닌 바뀌지 않는 사실의 질문에서 뽑은 속성 이름, runs/exp24/schema.json)만 보여 주고,
목록에 있는 종류의 사실 가운데 문장이 말하는 것을 묻는 질문 6개와 답을 쓰게 한다(실험 24와 같은 지시문). 시험 질문과 답은 생성기에 주지 않는다.
거르기는 실험 24와 같다(답이 문장에 있고, 질문에 답이 없고, 시험 질문과 낱말 Jaccard 0.7 미만).
결과: runs/exp17l/qa.jsonl (runs/exp17/qa.jsonl과 같은 문장 목록과 형식)
"""
import json, os, sys, time
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from exp1_wake_write import jl, wjl
from exp20_targets import whole
from exp23_targeting import jacc
from exp24_schema import p_schema

OUT = os.path.join(ROOT, "runs", "exp17l")
KINDS = json.load(open(os.path.join(ROOT, "runs", "exp24", "schema.json")))["kinds"]   # 시험이 아닌 바뀌지 않는 사실(train) 질문에서 뽑은 50개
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
    items = [(t, None, tq.get(t, "")) for t in texts]
    out = {}
    for attempt in range(3):
        todo = [x for x in items if x[0] not in out]
        if not todo:
            break
        res = gen_batches(tok, model, [p_schema(tok, t, KINDS) for t, _, _ in todo], 400, sample=attempt > 0, bs=BS)
        for (t, a, q), o in zip(todo, res):
            i, j = o.find("{"), o.rfind("}")
            try:
                pairs = [(d["q"].strip(), d["a"].strip()) for d in json.loads(o[i:j + 1])["qa"] if isinstance(d, dict)]
            except Exception:
                continue
            pairs = [(qq, aa) for qq, aa in pairs if qq and aa and len(aa) <= 60 and whole(t, aa) and not whole(qq, aa) and jacc(qq, q) < 0.7]
            pairs = list(dict(pairs).items())[:6]
            if len(pairs) >= 3:
                out[t] = {"text": t, "a": pairs[0][1], "qs": [x for x, _ in pairs], "amap": dict(pairs)}
        print("gen", attempt, len(out), "/", len(items), round(time.time() - t0), flush=True)
    os.makedirs(OUT, exist_ok=True)
    rows = [out.get(t, {"text": t, "a": "", "qs": []}) for t in texts]
    wjl(os.path.join(OUT, "qa.jsonl"), rows)
    nq = sum(len(r["qs"]) for r in rows)
    print("끝", "질문 있는 문장", sum(1 for r in rows if r["qs"]), "/", len(rows), "문장당 질문", round(nq / len(rows), 2), "초", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
