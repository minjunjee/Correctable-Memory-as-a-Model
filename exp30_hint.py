"""실험 30: 기억의 답을 9B 독자에게 보여 주는 결합기 (리뷰어 P1, 12월 4일).

4.3절의 상한(실험 29)은 독자 답과 기억 답 가운데 하나를 고르는 규칙에만 해당한다. 이 실험은 새 답을 쓰는 결합기를 잰다.
독자(Qwen3.5-9B)는 독자 혼자 조건과 같은 쪽지 5개(옛 문장이 남은 저장소, BM25)를 받고, 그 아래에 그 달 기억 혼자의 답을 한 줄 더 받는다.
나머지(질문, 답 형식, 채점, 달과 seed)는 독자 혼자 조건(read_append_r9B_test)과 같다.

쓰는 법: EXP17_SUFFIX=u CUDA_VISIBLE_DEVICES=... python exp30_hint.py --mem ft_s0.5_test_readappend_seed{s} --seeds 0,1,2
결과: runs/exp17<접미>/preds_<mem>_test_hint_r9B_m<달>.jsonl (exp17_v35.scores로 채점)
"""
import argparse, json, os, time
from types import SimpleNamespace
import exp17_hoh as H
from exp13_factcons import BM25

ap = argparse.ArgumentParser()
ap.add_argument("--mem", required=True)          # 기억 혼자의 예측 접두어 틀, {s} 자리에 seed
ap.add_argument("--seeds", default="0,1,2")
ap.add_argument("--months", type=int, default=6)
ap.add_argument("--k", type=int, default=5)
ap.add_argument("--reader", default="Qwen/Qwen3.5-9B")
ap.add_argument("--bs", type=int, default=64)
args = ap.parse_args()

# 결과 전에 정한 프롬프트 (12월 4일 00:31 KST). 독자 혼자 조건의 프롬프트에 기억의 답 한 줄만 더한다.
HINT = 'Memory: a model trained on this collection and updated every month answers "{a}". It may be outdated or wrong.'


def hint_prompt(tok, q, lines):
    notes, a = lines
    ctx = "Notes:\n" + "\n".join(f"- {l}" for l in notes) + "\n\n" + HINT.format(a=a) + "\n\n"
    u = ctx + f"Question: {q}\nAnswer with a short phrase only."
    return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True)


H.prompt_for = hint_prompt   # Mem.ask가 쓰는 프롬프트 함수를 바꾼다

margs = SimpleNamespace(seed=0, reader=args.reader, full=True, small=False, tiny=False, memory=None)
facts = H.load_facts(margs)
mem = H.Mem(margs)
idq = {f["q"]: f["id"] for f in facts}
tag = H.rtag(margs)   # _r9B
for s in [int(x) for x in args.seeds.split(",")]:
    pfx = args.mem.format(s=s)
    log = []
    for m in range(1, args.months + 1):
        out_p = os.path.join(H.RUN, f"preds_{pfx}_test_hint{tag}_m{m}.jsonl")
        if os.path.exists(out_p):
            print("있음, 건너뜀", out_p, flush=True)
            continue
        t0 = time.time()
        cur = H.world_at(facts, m)
        store = sorted(set(cur) | {f["ev_old"] for f in facts if f["kind"] == "update"})
        bm = BM25(store)
        alone = {d["id"]: d["pred"] for d in map(json.loads, open(os.path.join(H.RUN, f"preds_{pfx}_test_m{m}.jsonl")))}
        notes = lambda qs: [([store[i] for i in ix], alone[idq[q]]) for q, ix in zip(qs, bm.top(qs, args.k).tolist())]
        res, preds = H.evaluate(mem, facts, m, "test", notes)
        H.wjl(out_p, preds)
        log.append({"month": m, "test": res})
        print("hint", pfx, m, json.dumps({k: res.get(k) for k in ("arrival_new", "pending_old", "filler")}), "초", round(time.time() - t0), flush=True)
    if log:
        json.dump({"name": f"{pfx}_test_hint{tag}", "per_month": log}, open(os.path.join(H.RUN, f"stream_{pfx}_test_hint{tag}.json"), "w"), indent=1)
print("hint done", args.mem, flush=True)
