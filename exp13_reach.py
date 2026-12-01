#!/usr/bin/env python
"""실험 13의 보조 분석: 여러 단계 문항의 정답에, 살아 있는(값이 바뀌지 않은) 문장만 따라가서 닿을 수 있는가 (GPU 없이).

문항마다 어떤 관계를 거치는지는 주어지지 않는다. 그래서 관계는 보지 않고 이름만 따라간다. 상한을 재는 셈이다.
  출발: 문항 글에 나오는 이름(대문자로 시작하는 낱말 덩어리)을 key에 담은 문장
  한 걸음: 지금 문장의 값이 다른 문장의 key 안에 낱말 단위로 들어 있으면 그 문장으로 간다
  도착: 네 걸음 안에 정답과 같은 값을 가진 문장에 닿으면 "닿는다"
살아 있는 문장만 쓸 때와 모든 문장(옛 값 포함)을 쓸 때를 견준다. 살아 있는 문장으로는 못 닿고 옛 문장을 섞으면 닿는 문항은,
정답이 옛 값을 따라 만들어진 문항으로 본다(arXiv 2610.09193이 지적한 것).
"""
import collections, json, os, re
from exp1_wake_write import ROOT, jl, norm

RUN = os.path.join(ROOT, "runs", "exp13")
STOP = {"The", "A", "An", "What", "Which", "Who", "Where", "When", "In", "Of", "From", "How"}


def names(text):
    out = set()
    for m in re.finditer(r"[A-Z][\w'’.\-]*(?:\s+(?:of|the|de|and|la|von|van|der|du)?\s*[A-Z][\w'’.\-]*)*", text):
        toks = m.group(0).split()
        while toks and toks[0] in STOP:
            toks = toks[1:]
        if toks:
            out.add(" ".join(toks))
    return out


def word_in(a, b):
    return re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", b) is not None


by_word = {}


def reach(q, gold, facts, steps=4):
    keys = [norm(f["key"]) for f in facts]
    vals = [norm(f["val"]) for f in facts]
    start = {i for i, f in enumerate(facts) if any(word_in(norm(n), keys[i]) for n in names(q))}
    frontier, seen = set(start), set(start)
    for _ in range(steps):
        if any(vals[i] in gold for i in frontier):
            return True
        nxt = set()
        for i in frontier:
            v = vals[i]
            if not v:
                continue
            for j in by_word.get(v.split()[0], ()):
                if j not in seen and word_in(v, keys[j]):
                    nxt.add(j)
        seen |= nxt
        frontier = nxt
        if not frontier:
            return False
    return any(vals[i] in gold for i in frontier)


def main():
    global by_word
    res = {}
    for size in ("6k", "32k", "64k", "262k"):
        allf = [f for f in jl(os.path.join(RUN, f"facts_{size}.jsonl")) if f.get("val") and f.get("key")]
        livef = [f for f in allf if f["gt_live"]]
        qs = jl(os.path.join(RUN, f"q_mh_{size}.jsonl"))
        row = collections.Counter()
        per = []
        for facts, tag in ((livef, "live"), (allf, "all")):
            by_word = collections.defaultdict(list)
            for j, f in enumerate(facts):
                for w in set(norm(f["key"]).split()):
                    by_word[w].append(j)
            per.append([reach(q["q"], {norm(a) for a in q["answers"]}, facts) for q in qs])
        for a, b in zip(*per):
            row["살아 있는 문장으로 닿음" if a else ("옛 문장을 섞어야 닿음" if b else "어느 쪽으로도 안 닿음")] += 1
        res[size] = dict(row)
        print(size, "여러 단계", len(qs), dict(row), flush=True)
        json.dump({"reach": [bool(x) for x in per[0]], "reach_all": [bool(x) for x in per[1]]}, open(os.path.join(RUN, f"reach_mh_{size}.json"), "w"))
    json.dump(res, open(os.path.join(ROOT, "results", "exp13_reach.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
