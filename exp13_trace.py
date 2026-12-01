#!/usr/bin/env python
"""실험 13의 보조 분석: 여러 단계 문항에서 틀린 것이 어디서 갈렸는지 센다 (GPU 없이).

정답에 이르는 사슬은 주어지지 않는다. exp13_reach.py처럼 살아 있는 문장만 따라 이름으로 걸어서, 문항의 이름에서 정답 값까지 가는
가장 짧은 사슬 하나를 찾는다(관계는 보지 않으므로 맞는 사슬이 아닐 수 있다). 그 사슬의 문장을 앞에서부터 보며,
묻는 모델이 기억에서 받은 답 가운데 그 문장의 값이 들어 있는 것이 있는지 본다. 처음으로 없는 문장에서 갈린 것으로 본다.
갈린 문장에서 기억의 답이
  - 같은 key의 옛 값(덮어쓴 값)이면: 정정이 안 된 것
  - 그 문장의 주어를 담은 물음에 다른 값으로 답했으면: 틀린 값
  - 그 문장의 주어를 담은 물음이 없으면: 묻는 모델이 그 사실을 묻지 않음 (사슬이 다른 길로 갔거나 다른 관계를 물음)
살아 있는 문장으로 정답에 닿지 않는 문항은 따로 센다.
사용: python exp13_trace.py <행 이름> <길이> ...
"""
import collections, json, os, re, sys
from exp1_wake_write import ROOT, jl, norm
from exp13_reach import names, word_in

RUN = os.path.join(ROOT, "runs", "exp13")


def path(q, gold, facts, keys, vals, by_word, steps=4):
    start = [i for i in range(len(facts)) if any(word_in(norm(n), keys[i]) for n in names(q))]
    parent = {i: None for i in start}
    frontier = list(start)
    for _ in range(steps + 1):
        hit = [i for i in frontier if vals[i] in gold]
        if hit:
            out, i = [], hit[0]
            while i is not None:
                out.append(i)
                i = parent[i]
            return out[::-1]
        nxt = []
        for i in frontier:
            v = vals[i]
            if not v:
                continue
            for j in by_word.get(v.split()[0], ()):
                if j not in parent and word_in(v, keys[j]):
                    parent[j] = i
                    nxt.append(j)
        frontier = nxt
        if not frontier:
            return None
    return None


def main():
    args = sys.argv[1:]
    out = {}
    for row, size in zip(args[0::2], args[1::2]):
        allf = [f for f in jl(os.path.join(RUN, f"facts_{size}.jsonl")) if f.get("val") and f.get("key")]
        old_vals = collections.defaultdict(set)
        for f in allf:
            if not f["gt_live"]:
                old_vals[f["key"]].add(norm(f["val"]))
        facts = [f for f in allf if f["gt_live"]]
        keys = [norm(f["key"]) for f in facts]
        vals = [norm(f["val"]) for f in facts]
        by_word = collections.defaultdict(list)
        for j, k in enumerate(keys):
            for w in set(k.split()):
                by_word[w].append(j)
        qs = jl(os.path.join(RUN, f"q_mh_{size}.jsonl"))
        preds = jl(os.path.join(RUN, f"preds_{row}_mh_{size}.jsonl"))
        c = collections.Counter()
        ex = collections.defaultdict(list)
        for q, p in zip(qs, preds):
            if p["hit"]:
                c["맞힘"] += 1
                continue
            gold = {norm(a) for a in q["answers"]}
            pth = path(q["q"], gold, facts, keys, vals, by_word)
            if pth is None:
                c["살아 있는 문장으로 닿지 않는 문항"] += 1
                continue
            hops = p.get("hops") or []
            answers = [norm(str(h["a"])) for h in hops]
            brk = None
            for i in pth:
                if not any(vals[i] in a for a in answers):
                    brk = i
                    break
            if brk is None:
                cat = "사슬의 값은 다 받았는데 최종 답이 틀림"
            else:
                f = facts[brk]
                subj = [n for n in names(f["key"])] or [f["key"]]
                asked = [(h, a) for h, a in zip(hops, answers) if any(word_in(norm(s), norm(h["q"])) for s in subj)]
                if not asked:
                    cat = "묻는 모델이 그 사실을 묻지 않음"
                elif any(any(o and o in a for o in old_vals.get(f["key"], ())) for _, a in asked):
                    cat = "기억이 옛 값으로 답함 (정정 실패)"
                else:
                    cat = "기억이 다른 틀린 값으로 답함"
                ex[cat].append({"q": q["q"], "gold": q["answers"], "fact": f["text"], "hops": [(h["q"], str(h["a"])[:60]) for h in hops]})
            c[cat] += 1
        out[f"{row}_{size}"] = dict(c)
        print(f"{row} {size}: {dict(c)}", flush=True)
        json.dump(ex, open(os.path.join(RUN, f"trace_{row}_{size}.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(out, open(os.path.join(ROOT, "results", "exp13_trace.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
