"""그림: 겨눈 말바꿈 수(k)에 따른 처음 보는 시험 질문 정답률 (실험 20). 결과 파일을 실험 checkout에서 읽는다.
실행: /home/minjun_dev/Introduction_LLM/Square_Attention/.venv/bin/python paper/figures/fig_targets.py
색은 dataviz 기본 팔레트의 categorical 1 ~ 3(검증 통과, aqua는 대비 경고라 직접 라벨을 붙인다)."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_JSON = "/home/minjun_dev/Introduction_LLM/Correctable-Memory-as-a-Model/results/exp20_targets.json"
FALLBACK_JSON = os.path.normpath(os.path.join(HERE, "..", "..", "results", "exp20_targets.json"))
JSON_PATH = os.environ.get("EXP20_JSON") or (DEFAULT_JSON if os.path.exists(DEFAULT_JSON) else FALLBACK_JSON)
R = json.load(open(JSON_PATH))
OUT = os.path.join(HERE, "fig_targets.pdf")
BLUE, ORANGE, AQUA, YELLOW, INK, INK2, GRID = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.family": "serif", "font.serif": ["TeX Gyre Termes", "Times New Roman", "DejaVu Serif"], "font.size": 8.5,
                     "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2})
fig, ax = plt.subplots(figsize=(3.15, 2.15))
ks = [0, 1, 2, 4, 6]
def seeds(pfx):
    n = R.get(f"{pfx}k6", {}).get("seeds", 1)
    return f"{n} seed" + ("s" if n > 1 else "")
SER = [("", BLUE, "o", "0.8B memory"), ("m2b_", AQUA, "s", "2B memory"), ("m4b_", YELLOW, "v", "4B memory")]
REP_DX = {"": 0.0, "m2b_": -0.07, "m4b_": 0.07}
for pfx, col, mk, lab in SER:
    lab = f"{lab} ({seeds(pfx)})"
    pts = [(k, R[f"{pfx}k{k}"]["test_q_acc"]) for k in ks if f"{pfx}k{k}" in R and R[f"{pfx}k{k}"].get("test_q_acc") is not None]
    if not pts:
        continue
    for (k1, v1), (k2, v2) in (zip(pts, pts[1:]) if len(pts) >= 3 else []):
        gap = ks.index(k2) - ks.index(k1) > 1
        ax.plot([k1, k2], [v1, v2], color=col, lw=1.2 if gap else 2, ls=(0, (2, 2)) if gap else "-", zorder=3)
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=col, lw=2, marker=mk, ms=4.5 if len(pts) >= 3 else 6.5, mec="white", mew=0.8, ls="none", zorder=5 if len(pts) < 3 else 3)
    ax.plot([], [], color=col, lw=2 if len(pts) >= 3 else 0, marker=mk, ms=4.5 if len(pts) >= 3 else 6.5, mec=col, mew=0.8, label=lab)
    rep = R.get(f"{pfx}rep6", {}).get("test_q_acc")
    if rep is not None:
        ax.plot([6 + REP_DX[pfx]], [rep], marker=mk, ms=4.5, color=col, mfc="white", mec=col, mew=1.3, ls="none", zorder=4)
ax.plot([], [], marker="o", ms=4.5, mfc="white", mec=INK2, mew=1.3, ls="none", label="one question repeated 6x")
ax.set_xticks(ks)
ax.set_xlabel("questions asking for the tested attribute (of 6)", fontsize=8)
ax.set_ylabel("held-out accuracy (%)")
ax.set_ylim(0, 100)
ax.set_xlim(-0.3, 6.9)
ax.grid(axis="y", color=GRID, lw=0.6)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
ax.legend(frameon=False, fontsize=7, loc="lower right", handlelength=2.6, borderaxespad=0.2)
fig.tight_layout(pad=0.3)
fig.savefig(OUT)
fig.savefig(OUT.replace(".pdf", ".png"), dpi=200)
print("wrote", OUT)
