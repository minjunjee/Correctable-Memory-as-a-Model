#!/usr/bin/env python
"""docs/poc-summary.template.md의 실험 11 자리를 results/exp11_*.json의 숫자로 채워 docs/poc-summary.md를 만든다."""
import json, os

ROOT = os.path.dirname(os.path.abspath(__file__))
R = lambda tag: json.load(open(os.path.join(ROOT, "results", f"exp11_{tag}.json")))["rounds"]
pct = lambda r, k: f"{100 * r[k][0]:.1f}%" if k in r else ""


def main():
    rp, nr = R("replay"), R("noreplay")
    rf = R("refresh") if os.path.exists(os.path.join(ROOT, "results", "exp11_refresh.json")) else None
    by = lambda rows: {r["round"]: r for r in rows}
    a, b = by(rp), by(nr)
    last = max(a)
    n_done = lambda k: 200 * (k + 1)
    head = ("| 잠 | 고친 사실 | 재생 있음: 고친 사실에 새 값 | 첫 묶음에 새 값 | 끝까지 고치지 않는 사실 | 문장을 줬을 때 | "
            "재생 없음: 고친 사실에 새 값 | 끝까지 고치지 않는 사실 |\n|---|---|---|---|---|---|---|---|")
    lines = [head, f"| 첫 잠 모델 | 0 | | | {pct(a[-1], 'never_corrected')} | {pct(a[-1], 'read_B')} | | {pct(b[-1], 'never_corrected')} |"]
    for k in range(last + 1):
        x, y = a[k], b.get(k, {})
        lines.append(f"| {k + 1}번째 잠 뒤 | {n_done(k):,} | {pct(x, 'done_new')} | {pct(x, 'first_round_new')} | {pct(x, 'never_corrected')} | "
                     f"{pct(x, 'read_B')} | {pct(y, 'done_new')} | {pct(y, 'never_corrected')} |")
    if rf:
        f = rf[-1]
        lines.append(f"| 처음부터 다시 학습 | 1,000 | {pct(f, 'done_new')} | {pct(f, 'first_round_new')} | {pct(f, 'never_corrected')} | {pct(f, 'read_B')} | | |")
    table = "\n".join(lines)
    x = a[last]
    new, first, never0, never = 100 * x["done_new"][0], 100 * x["first_round_new"][0], 100 * a[-1]["never_corrected"][0], 100 * x["never_corrected"][0]
    old = 100 * x["done_old"][0]
    ok = new >= 90 and first >= 85 and never0 - never <= 5
    done = n_done(last)
    partial = "" if last == 4 else f" 이 파일을 만든 시점에는 {last + 1}번째 잠까지만 끝나 있었다."
    read = (f"재생이 있는 경우의 {last + 1}번째 잠 뒤, 곧 {done:,}개를 고친 뒤에 지금까지 고친 사실의 {new:.1f}%에 새 값으로 답하고 옛 값은 {old:.1f}%다. "
            f"첫 묶음에서 고친 사실은 {first:.1f}%, 끝까지 고치지 않는 사실은 {never0:.1f}%에서 {never:.1f}%다. "
            f"미리 정한 기준은 새 값 90% 이상, 첫 묶음 85% 이상, 고치지 않는 사실 5점 안이었고, " + ("셋 다 맞아서 버틴다고 판정한다." if ok else "셋을 다 맞히지는 못했다.") + partial)
    y = b[max(b)]
    read += (f" 재생이 없으면 {max(b) + 1}번째 잠 뒤에 끝까지 고치지 않는 사실이 {100 * y['never_corrected'][0]:.1f}%, "
             f"첫 묶음에서 고친 사실이 {100 * y['first_round_new'][0]:.1f}%까지 내려간다.")
    mu0, mu = a[-1].get("musique_untouched_sentence"), x.get("musique_untouched_sentence")
    if mu0 and mu:
        read += (f" 어떤 사실도 고쳐지지 않은 문장에 딸린 MuSiQue 질문을 문장 없이 맞힌 비율은 {100 * mu0[0]:.1f}%({mu0[1]}개)에서 "
                 f"{100 * mu[0]:.1f}%({mu[1]}개)가 됐다. 뒤로 갈수록 그런 문장이 줄어 문항 수가 다르다.")
    ex = sum(r.get("examples_seen", 0) for r in rp)
    sec = sum(r.get("train_seconds", 0) for r in rp)
    if rf:
        f = rf[-1]
        read += (f" 정정 1,000개를 모두 반영해 처음부터 다시 학습한 모델은 새 값 {pct(f, 'done_new')}, 끝까지 고치지 않는 사실 {pct(f, 'never_corrected')}, "
                 f"문장을 줬을 때 {pct(f, 'read_B')}였다.")
        cost = (f"사실의 절반인 1,000개를 다섯 번에 나눠 고치는 데 학습 예시 {ex:,}개와 {sec / 60:.0f}분이 들었다. "
                f"처음부터 다시 학습하는 데는 {f['examples_seen']:,}개와 {f['train_seconds'] / 60:.0f}분이 든다. 비로는 {100 * ex / f['examples_seen']:.0f}%다. "
                "고칠 것이 전체의 10%이던 실험 4에서는 14%였다.")
    else:
        cost = (f"사실의 절반인 1,000개를 다섯 번에 나눠 고치는 데 학습 예시 {ex:,}개와 {sec / 60:.0f}분이 들었다. "
                "첫 잠 한 번에 쓴 예시가 69,352개이므로, 이 규모에서는 처음부터 다시 학습하는 것과 비용이 비슷하거나 더 든다. "
                "고칠 것이 전체의 10%이던 실험 4에서는 14%였다.")
    sent = (f"지금까지 고친 사실의 {new:.0f}%에 새 값으로 답하고, 고치지 않은 사실은 {never0:.0f}%에서 {never:.0f}%로 남는다" if ok
            else f"지금까지 고친 사실의 {new:.0f}%에 새 값으로 답하고 고치지 않은 사실은 {never0:.0f}%에서 {never:.0f}%가 된다")
    now = (f"201개: 새 값 93%에서 96%, 다른 사실 2점 하락. {done:,}개: 새 값 {new:.0f}%, 다른 사실 {never0 - never:.1f}점 하락. "
           "둘 다 9B가 바꿔 쓴 질문으로 잰 값")
    t = open(os.path.join(ROOT, "docs", "poc-summary.template.md"), encoding="utf-8").read()
    for k, v in (("{E11_TABLE}", table), ("{E11_READ}", read), ("{E11_COST}", cost)):
        assert k in t, k
        t = t.replace(k, v)
    open(os.path.join(ROOT, "docs", "poc-summary.md"), "w", encoding="utf-8").write(t)
    print(table)
    print(read)
    print(cost)


if __name__ == "__main__":
    main()
