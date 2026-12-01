#!/usr/bin/env python
"""논문 그림을 만든다. 숫자는 실험 결과 파일(results/exp15_mquake.json)에서 읽는다.

사용: <matplotlib가 있는 python> paper/figures/make_figures.py [결과 json 경로]
  기본 경로는 실험 checkout(../Correctable-Memory-as-a-Model)의 결과 파일이고, 없으면 이 worktree의 것을 쓴다.
  이 서버에서는 Square_Attention/.venv의 python에 matplotlib가 있다.

그림 2 (fig_merge.pdf): 바뀐 답 사례(x)와 원래 답 사례(y)의 여러 단계 정답률.
  합치는 비율을 0, 0.25, 0.5, 1로 바꾼 점선(고치지 않은 모델과 바뀐 것만 학습한 모델 사이), MeMo식 합치기 두 점, 우리, 처음부터 다시.
  점선은 잰 비율끼리만 잇는다. 사이의 비율은 재지 않았다 (비평 2: 실선이면 사이도 잰 것처럼 읽힌다).
색은 dataviz skill의 기본 categorical 순서(파랑, 주황, 청록, 노랑)를 쓰고 validate_palette.js로 확인했다.
청록과 노랑은 흰 바탕 대비가 3:1 아래라서 모든 점에 글자 이름을 붙이고 모양도 다르게 했다.
"""
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
CAND = [sys.argv[1]] if len(sys.argv) > 1 else [
    os.path.join(HERE, "../../../Correctable-Memory-as-a-Model/results/exp15_mquake.json"),
    os.path.join(HERE, "../../results/exp15_mquake.json")]
RES = json.load(open(next(p for p in CAND if os.path.exists(p))))

BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def acc(row):
    r = RES[row]
    return 100 * r["multihop_edited"], 100 * r["multihop_unedited"]


def fig_merge():
    plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.linewidth": 0.6})
    fig, ax = plt.subplots(figsize=(3.15, 2.55))
    ax.set_xlim(-3, 103)
    ax.set_ylim(30, 106)
    ax.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, width=0.6, length=2.5)
    ax.set_xlabel("Edited cases: multi-hop accuracy (%)", color=INK)
    ax.set_ylabel("Unedited cases: multi-hop accuracy (%)", color=INK)

    # 고치지 않은 모델(비율 0)과 바뀐 것만 학습한 모델(비율 1) 사이를 섞은 선
    line = [("world", "0"), ("mergeft_a0.25", "0.25"), ("mergeft_a0.5", "0.5"), ("ft", "1")]
    xs, ys = zip(*[acc(r) for r, _ in line])
    ax.plot(xs, ys, color=BLUE, linewidth=1.2, linestyle=(0, (3, 2)), marker="o", markersize=4.2,
            markeredgecolor="white", markeredgewidth=0.8, zorder=3,
            label="Merging, fine-tuned copy")
    ax.annotate(r"$\alpha=0$: outdated $\theta_0$", acc("world"), xytext=(0, 102.5), textcoords="data",
                ha="left", va="center", color=INK)
    ax.annotate(r"$\alpha=0.5$", acc("mergeft_a0.5"), xytext=(-4, -4), textcoords="offset points",
                ha="right", va="top", color=INK)
    ax.annotate("$\\alpha=1$: fine-tuning\non the changes", acc("ft"), xytext=(80.5, 38), textcoords="data",
                ha="left", va="bottom", color=INK)

    # MeMo식 합치기: 학습 전 모델에서 바뀐 것만 외운 모델과 섞음
    mx, my = zip(*[acc(r) for r in ("merge_a0.25", "merge_a0.5")])
    ax.scatter(mx, my, marker="s", s=16, color=ORANGE, edgecolor="white", linewidth=0.8, zorder=4,
               label="Merging (MeMo)")
    ax.annotate("Merging (MeMo),\n" + r"$\alpha=0.25, 0.5$", acc("merge_a0.5"), xytext=(8, 77), textcoords="data",
                color=INK, arrowprops=dict(arrowstyle="-", color=MUTED, linewidth=0.5))

    ox, oy = acc("ours")
    rx, ry = acc("retrain")
    ax.scatter([ox], [oy], marker="D", s=20, color=AQUA, edgecolor="white", linewidth=0.8, zorder=5,
               label="Correction with replay")
    ax.scatter([rx], [ry], marker="^", s=24, color=YELLOW, edgecolor="white", linewidth=0.8, zorder=5,
               label="Retraining from scratch")
    if "samecost_mix" in RES:   # FLOPs와 데이터를 맞춘 이어서 학습 (12월 1일 22:43 결과)
        cx, cy = acc("samecost_mix")
        ax.scatter([cx], [cy], marker="v", s=24, color=MAGENTA, edgecolor="white", linewidth=0.8, zorder=5,
                   label="Continued training, matched")
    # 오른쪽 위의 세 점은 겹치므로 이름표 하나만 붙이고, 점마다의 구분은 범례(모양과 색)에 맡긴다
    ax.annotate("Replay, continued training\nand retraining", (ox - 1, oy - 1), xytext=(93, 88),
                textcoords="data", ha="right", va="center", color=INK,
                arrowprops=dict(arrowstyle="-", color=MUTED, linewidth=0.5))

    leg = ax.legend(loc="lower left", frameon=False, fontsize=6.3, handlelength=1.6, borderaxespad=0.2)
    for t in leg.get_texts():
        t.set_color(INK)
    fig.tight_layout(pad=0.3)
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(HERE, f"fig_merge.{ext}"), dpi=300 if ext == "png" else None)
    plt.close(fig)


if __name__ == "__main__":
    fig_merge()
    print("wrote", os.path.join(HERE, "fig_merge.pdf"))
