#!/usr/bin/env python
"""요약 그림 둘을 만든다. results/figures/correction.svg(정정)와 sleeps.svg(잠을 고쳐 가며 오른 정답률)."""
import json, os, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE = "#2a78d6", "#eb6834"   # dataviz 기본 palette의 1, 2번. validate_palette.js로 확인함


def main(ascii_labels=False):
    d = json.load(open(os.path.join(ROOT, "results", "exp4.json")))["models"]
    rows = [("M1", "첫 잠 모델", "after first sleep"), ("corr_only", "정정만", "corrections only"),
            ("corr_replay", "정정 + 재생", "corrections + replay"), ("refresh", "다시 읽기", "re-read from scratch")]
    panels = [("fix_held_new", "고친 사실에 새 값으로 답함", "corrected facts: new value", BLUE),
              ("fix_held_old", "고친 사실에 옛 값으로 답함", "corrected facts: old value", ORANGE),
              ("kept_held", "고치지 않은 사실의 정답률", "untouched facts: accuracy", BLUE)]
    W, H, left, pw, gap, top, bh, step = 980, 250, 150, 240, 30, 64, 20, 38
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="Noto Sans KR, Apple SD Gothic Neo, Malgun Gothic, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="{SURFACE}"/>']
    title = "Correcting consolidated facts (150 facts, questions asked without the sentence)" if ascii_labels else \
        "굳은 사실을 고친 뒤, 문장 없이 물었을 때 (고친 사실 150개)"
    o.append(f'<text x="16" y="26" font-size="15" font-weight="600" fill="{INK}">{title}</text>')
    for i, (key, ko, en) in enumerate(rows):
        y = top + i * step + bh / 2 + 5
        o.append(f'<text x="{left - 10}" y="{y}" font-size="13" text-anchor="end" fill="{INK}">{en if ascii_labels else ko}</text>')
    for p, (metric, ko, en, color) in enumerate(panels):
        x0 = left + p * (pw + gap)
        o.append(f'<text x="{x0}" y="{top - 14}" font-size="12.5" fill="{INK2}">{en if ascii_labels else ko}</text>')
        for t in (0, 50, 100):
            xx = x0 + pw * 0.8 * t / 100
            o.append(f'<line x1="{xx}" y1="{top - 4}" x2="{xx}" y2="{top + 4 * step - 14}" stroke="{GRID}" stroke-width="1"/>')
            o.append(f'<text x="{xx}" y="{top + 4 * step + 2}" font-size="11" text-anchor="middle" fill="{INK2}">{t}%</text>')
        for i, (key, *_r) in enumerate(rows):
            v = 100 * d[key][metric][0]
            y = top + i * step
            w = max(pw * 0.8 * v / 100, 1.5)
            o.append(f'<rect x="{x0}" y="{y}" width="{w:.1f}" height="{bh}" rx="3" fill="{color}"/>')
            o.append(f'<text x="{x0 + w + 6:.1f}" y="{y + bh / 2 + 4.5}" font-size="12.5" fill="{INK}">{v:.1f}%</text>')
    o.append("</svg>")
    os.makedirs(os.path.join(ROOT, "results", "figures"), exist_ok=True)
    name = "correction_ascii.svg" if ascii_labels else "correction.svg"
    open(os.path.join(ROOT, "results", "figures", name), "w", encoding="utf-8").write("\n".join(o))
    print("wrote", name)


def sleeps(ascii_labels=False):
    """잠을 고쳐 가며, 문장 없이 MuSiQue 질문을 맞힌 비율이 어떻게 올랐는가 (results/exp3.json)."""
    d = json.load(open(os.path.join(ROOT, "results", "exp3.json")))["rows"]
    rows = [("base", "잠 전", "before sleep"), ("qa", "질문과 답만", "questions only"),
            ("qa_read_text", "+ 읽기 예시와 글", "+ reading examples and text"),
            ("final_readk", "+ 질문 고쳐 쓰기", "+ self-contained questions"),
            ("qa6_readk_text", "+ 사실마다 질문 6개", "+ 6 phrasings per fact"),
            ("qa10_readk_text", "+ 사실마다 질문 10개", "+ 10 phrasings per fact"),
            ("cov_readk_text", "+ 묻는 사실의 범위 넓히기", "+ wider fact coverage")]
    rows = [r for r in rows if r[0] in d]
    read = 100 * d["base"]["mq_note_A"][0]
    W, left, pw, top, bh, step = 760, 210, 420, 62, 20, 34
    H = top + len(rows) * step + 44
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="Noto Sans KR, Apple SD Gothic Neo, Malgun Gothic, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="{SURFACE}"/>']
    title = "Answering independent questions without the sentence, as the sleep was fixed" if ascii_labels else \
        "잠을 고쳐 가며: 굳힌 사실을 따로 만든 질문으로, 문장 없이 물었을 때"
    o.append(f'<text x="16" y="26" font-size="15" font-weight="600" fill="{INK}">{title}</text>')
    xs = lambda v: left + pw * v / 80
    for t in (0, 20, 40, 60, 80):
        o.append(f'<line x1="{xs(t)}" y1="{top - 6}" x2="{xs(t)}" y2="{top + len(rows) * step - 10}" stroke="{GRID}" stroke-width="1"/>')
        o.append(f'<text x="{xs(t)}" y="{top + len(rows) * step + 6}" font-size="11" text-anchor="middle" fill="{INK2}">{t}%</text>')
    o.append(f'<line x1="{xs(read):.1f}" y1="{top - 12}" x2="{xs(read):.1f}" y2="{top + len(rows) * step - 10}" stroke="{INK2}" stroke-width="1.5" stroke-dasharray="4 3"/>')
    lab = f"with the sentence given: {read:.1f}%" if ascii_labels else f"문장을 줬을 때 {read:.1f}%"
    o.append(f'<text x="{xs(read) + 6:.1f}" y="{top - 14}" font-size="11.5" fill="{INK2}">{lab}</text>')
    for i, (key, ko, en) in enumerate(rows):
        v = 100 * d[key]["mq_closed_A"][0]
        y = top + i * step
        o.append(f'<text x="{left - 10}" y="{y + bh / 2 + 4.5}" font-size="13" text-anchor="end" fill="{INK}">{en if ascii_labels else ko}</text>')
        o.append(f'<rect x="{left}" y="{y}" width="{xs(v) - left:.1f}" height="{bh}" rx="3" fill="{BLUE}"/>')
        o.append(f'<text x="{xs(v) + 6:.1f}" y="{y + bh / 2 + 4.5}" font-size="12.5" fill="{INK}">{v:.1f}%</text>')
    o.append("</svg>")
    name = "sleeps_ascii.svg" if ascii_labels else "sleeps.svg"
    open(os.path.join(ROOT, "results", "figures", name), "w", encoding="utf-8").write("\n".join(o))
    print("wrote", name)


if __name__ == "__main__":
    main("--ascii" in sys.argv)
    sleeps("--ascii" in sys.argv)
