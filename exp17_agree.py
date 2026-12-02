"""실험 17 분석: 기억 혼자의 답과 기억 + 읽기의 답을 합치는 추론 규칙을, 이미 저장된 예측만으로 계산한다. 새 학습은 없다.

규칙 (기억이 쪽지로 뒷받침되면 기억을 따른다):
  쪽지 5개(옛 문장이 남은 저장소에서 BM25)를 이어 붙인 글에 기억 혼자의 답의 낱말이 모두 들어 있으면 기억 혼자의 답을 쓴다.
  그렇지 않으면 기억 + 읽기의 답을 쓴다.
기억이 아는 값이 쪽지에도 있으면 그 값이 쪽지의 다른 값보다 믿을 만하다고 보는 규칙이다. 질문마다 추론을 두 번 하므로
추론 FLOPs는 기억 혼자와 기억 + 읽기의 합이다.

--rule clash: (paper) ClashEval(Wu et al., NeurIPS 2024 D&B)의 Token Probability Correction. 두 답 가운데 답 토큰의 평균 확률이 높은 쪽.
--rule clashcal: 같은 논문의 보정판. 확률 대신, 같은 달 같은 질문 묶음 안에서 그 방식(혼자 / 읽기)의 확률 분포에서 차지하는 백분위를 견준다.
두 규칙은 예측 파일에 답 토큰 확률("p")이 있어야 한다(12월 2일 03:30 KST 이후에 시작한 실행).

쓰는 법: CUDA_VISIBLE_DEVICES=... python exp17_agree.py mix_s0.5_readappend [--months 2] [--split dev] [--full]
결과: runs/exp17/small/(--full이면 runs/exp17/)preds_<이름>_<split>_<규칙>_m<달>.jsonl (exp17_pair.py로 짝지어 견줄 수 있다)
"""
import argparse, json, os
from exp17_hoh import whole, load_facts, world_at, wjl, run_dir, date_map, K0_DATE, jacc, filter_store
from exp13_factcons import BM25

ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("--months", type=int, default=2)
ap.add_argument("--split", default="dev")
ap.add_argument("--k", type=int, default=5)
ap.add_argument("--rule", default="agree", choices=["agree", "clash", "clashcal"])
ap.add_argument("--full", action="store_true")
ap.add_argument("--read_pfx", default=None)   # v3.6: 다른 모델이 읽은 답 (예: read_append_r9B_dev). 없으면 같은 기억 + 읽기
ap.add_argument("--out_tag", default="")
ap.add_argument("--qx", action="store_true")
ap.add_argument("--retriever", default="bm25", choices=["bm25", "dense"])
ap.add_argument("--date_guard", action="store_true")
ap.add_argument("--min_p", type=float, default=0.0)   # v3.20 후보 M: 기억 혼자의 답 토큰 평균 확률이 이 값 이상일 때만 믿는다
ap.add_argument("--store", default="append", choices=["append", "filtered"])   # v3.17: 근거 확인 쪽지를 날짜와 중복으로 거른 저장소에서   # v3.15 후보 L: 기억의 답을 뒷받침하는 문장보다 더 새 날짜의 거의 같은 문장이 쪽지에 있으면 뒷받침을 무시   # v3.14: 근거 확인 쪽지를 같은 검색기로   # v3.12: 근거 확인 쪽지도 기억의 답을 덧붙인 검색어로 찾는다      # 결과 파일 이름 꼬리 (예: _r9B)   # 정식 처음 기억(runs/exp17). 없으면 작은 처음 기억(runs/exp17/small)
args = ap.parse_args()
args.small = not args.full

facts = load_facts(args)
F = {f["id"]: f for f in facts}
D = run_dir(args)
upd = [f for f in facts if f["kind"] == "update" and f["split"] == args.split]
fill = [f for f in facts if f["kind"] == "filler" and f["split"] == "test"]
ev = upd + fill
rd = lambda p: {d["id"]: d for d in map(json.loads, open(p))}


def pct_rank(xs):
    """값마다 같은 묶음 안의 백분위 (0 ~ 1)."""
    o = sorted(xs)
    import bisect
    return [bisect.bisect_right(o, x) / len(o) for x in xs]
DM = date_map(facts)
for m in range(1, args.months + 1):
    if args.rule == "agree":
        cur = world_at(facts, m)
        store = sorted(set(cur) | {f["ev_old"] for f in facts if f["kind"] == "update"})
        if args.store == "filtered":
            store = filter_store(store, DM)
        if args.retriever == "dense":
            from exp17_dense import DenseRet
            bm = DenseRet(store)
        else:
            bm = BM25(store)
        if args.qx:
            al_ = rd(os.path.join(D, f"preds_{args.name}_{args.split}_m{m}.jsonl"))
            qs_ = [f["q"] + " " + al_[f["id"]]["pred"] for f in ev]
        else:
            qs_ = [f["q"] for f in ev]
        tops = bm.top(qs_, args.k).tolist()
        notes = {f["id"]: " ".join(store[i] for i in ix) for f, ix in zip(ev, tops)}
        note_list = {f["id"]: [store[i] for i in ix] for f, ix in zip(ev, tops)}
    alone = rd(os.path.join(D, f"preds_{args.name}_{args.split}_m{m}.jsonl"))
    read = rd(os.path.join(D, f"preds_{args.read_pfx or f'{args.name}_{args.split}_read_append'}_m{m}.jsonl"))
    if args.rule == "clashcal":
        ids_ = [f["id"] for f in ev]
        ra = dict(zip(ids_, pct_rank([alone[i]["p"] for i in ids_])))
        rr = dict(zip(ids_, pct_rank([read[i]["p"] for i in ids_])))
    out, used = [], 0
    for f in ev:
        i = f["id"]
        a, r = alone[i]["pred"], read[i]["pred"]
        if args.rule == "agree":
            take = bool(a.strip()) and whole(notes[i], a) and (alone[i].get("p") or 0) >= args.min_p
            if take and args.date_guard:
                dm = DM
                sup = [x for x in note_list[i] if whole(x, a)]
                stale = lambda x: any(dm.get(y, K0_DATE) > dm.get(x, K0_DATE) and jacc(x, y) >= 0.5 and not whole(y, a) for y in note_list[i])
                if sup and all(stale(x) for x in sup):
                    take = False
        elif args.rule == "clash":
            take = alone[i]["p"] > read[i]["p"]
        else:
            take = ra[i] > rr[i]
        used += take
        out.append({"id": i, "kind": f["kind"], "month": f["month"], "pred": a if take else r})
    wjl(os.path.join(D, f"preds_{args.name}_{args.split}_{args.rule}{args.out_tag}_m{m}.jsonl"), out)
    print(f"m{m}: 기억 혼자의 답을 쓴 질문 {used} / {len(ev)}")
