"""Figure 1 - the taxonomy. Five reporting conventions, each with a schematic
exhibit of its structure and the quantity a reader would need but cannot have.

No data. The exhibits are schematic constructions, NOT reproductions of any
published figure: each shows the shape of a convention, with invented numbers.

    python3 analysis/figure1_taxonomy.py --out figures/fig1_taxonomy.png
"""
import argparse, os, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, FancyBboxPatch

SURFACE="#fcfcfb"; INK="#0b0b0b"; INK2="#52514e"; MUTED="#8a8a85"; GRID="#d8d7d2"
BLUE="#2a78d6"; AQUA="#1baf7a"; ORANGE="#eb6834"

ROWS = [
 ("C2","Representative quantitative panel",
  "A panel labelled representative that bears numbers, with no cross-replicate statistic.",
  "the spread across replicates","studied"),
 ("C4","Threshold-dependent count",
  "A count whose determining filter criterion is not stated.",
  "the threshold","studied"),
 ("C0","Control: signposted deferral",
  "The same incompleteness, announced, with a named location for the underlying values.",
  "nothing - the reader is told where to look","studied"),
 ("C1","Denominator-free proportion",
  "A proportion displayed without the count it was computed from.",
  "the denominator - but the figure draws every cell","recoverable"),
 ("C3","Pooled denominator",
  "One legend n covering arms of unequal or unstated size.",
  "the per-arm split - but the figure draws every animal","recoverable"),
]

def exhibit(ax, cls, x, y, w, h):
    """Schematic of the convention. Invented numbers; no real figure reproduced."""
    cx = x + w/2
    if cls == "C1":
        base = y + 0.80*h
        for i,(frac,lab) in enumerate([(0.78,"64%"),(0.46,"38%")]):
            bx = x + 0.12*w + i*0.40*w
            bh = frac*0.52*h
            ax.add_patch(Rectangle((bx, base-bh), 0.28*w, bh,
                                   facecolor=BLUE, edgecolor=SURFACE, lw=1.2))
            ax.text(bx+0.14*w, base-bh-0.045*h, lab, ha="center", va="bottom",
                    fontsize=7.5, color=INK)
        ax.plot([x+0.08*w, x+0.72*w], [base]*2, color=GRID, lw=1.0)
        ax.text(x+0.40*w, base+0.10*h, "n = ?", ha="center", va="top",
                fontsize=8.5, color=ORANGE, fontweight="bold")
    elif cls == "C2":
        ax.add_patch(Rectangle((x+0.08*w, y+0.20*h), 0.34*w, 0.58*h,
                               facecolor="#ffffff", edgecolor=BLUE, lw=1.6))
        ax.text(x+0.25*w, y+0.49*h, "31.4%", ha="center", fontsize=7.5, color=INK)
        ax.text(x+0.25*w, y+0.12*h, "“representative”", ha="center",
                fontsize=6.8, color=INK2, style="italic")
        for i in range(2):
            ax.add_patch(Rectangle((x+0.52*w+i*0.17*w, y+0.26*h), 0.13*w, 0.46*h,
                         facecolor="#ffffff", edgecolor=GRID, lw=1.1, ls="--"))
        ax.text(x+0.69*w, y+0.12*h, "not shown", ha="center", fontsize=6.8, color=ORANGE)
    elif cls == "C3":
        for i in range(3):
            ax.plot([x+0.10*w, x+0.42*w], [y+(0.68-0.16*i)*h]*2, color=BLUE, lw=2.0,
                    solid_capstyle="round")
        ax.plot([x+0.47*w]*2, [y+0.33*h, y+0.72*h], color=MUTED, lw=1.2)
        ax.text(x+0.52*w, y+0.52*h, "n = 6", ha="left", va="center",
                fontsize=8, color=INK)
        ax.text(x+0.52*w, y+0.26*h, "split = ?", ha="left", va="center",
                fontsize=8, color=ORANGE, fontweight="bold")
    elif cls == "C4":
        ax.text(x+0.10*w, y+0.56*h, "1,072 genes", ha="left", va="center",
                fontsize=9, color=INK, fontweight="bold")
        ax.plot([x+0.10*w, x+0.62*w], [y+0.40*h]*2, color=MUTED, lw=1.1, ls=":")
        ax.text(x+0.10*w, y+0.22*h, "cutoff = ?", ha="left", va="center",
                fontsize=8, color=ORANGE, fontweight="bold")
    elif cls == "C0":
        ax.text(x+0.06*w, y+0.60*h, "99.5 ± 0.7%", ha="left", va="center",
                fontsize=8.5, color=INK, fontweight="bold")
        ax.add_patch(FancyBboxPatch((x+0.52*w, y+0.30*h), 0.40*w, 0.30*h,
                     boxstyle="round,pad=0.012", facecolor="#ffffff",
                     edgecolor=AQUA, lw=1.5))
        ax.text(x+0.72*w, y+0.45*h, "Table S27", ha="center", va="center",
                fontsize=7.2, color=INK)
        ax.add_patch(FancyArrowPatch((x+0.33*w, y+0.52*h), (x+0.50*w, y+0.46*h),
                     arrowstyle="-|>", mutation_scale=9, color=AQUA, lw=1.5))
        ax.text(x+0.06*w, y+0.18*h, "per-sample values", ha="left", va="center",
                fontsize=7, color=AQUA)

def build(path):
    n=len(ROWS); rh=1.0
    fig, ax = plt.subplots(figsize=(7.4, 1.08*n+0.95))
    ax.set_xlim(0,10); ax.set_ylim(n*rh+0.16, -1.00)
    ax.axis("off"); fig.patch.set_facecolor(SURFACE)
    ax.text(0.05, -0.34, "Convention", fontsize=8, color=INK2, fontweight="bold")
    ax.text(4.55, -0.34, "Schematic", fontsize=8, color=INK2, fontweight="bold")
    ax.text(7.35, -0.34, "What a reader cannot recover", fontsize=8,
            color=INK2, fontweight="bold")
    ax.plot([0.05,9.95], [-0.16]*2, color=INK, lw=1.0)
    for i,(cid,name,defn,missing,tier) in enumerate(ROWS):
        y=i*rh
        if tier=="recoverable":
            ax.add_patch(Rectangle((0.02,y+0.03), 9.93, rh-0.10, facecolor="#fdf2ec",
                         edgecolor="none", zorder=0))
        elif cid=="C0":
            ax.add_patch(Rectangle((0.02,y+0.03), 9.93, rh-0.10, facecolor="#f2f6f4",
                         edgecolor="none", zorder=0))
        rail = ORANGE if tier=="recoverable" else AQUA
        ax.add_patch(Rectangle((0.02,y+0.05), 0.05, rh-0.14, facecolor=rail,
                     edgecolor="none", zorder=2))
        ax.text(0.16, y+0.26, cid, fontsize=11, fontweight="bold",
                color=AQUA if cid=="C0" else (ORANGE if tier=="recoverable" else INK), va="center")
        ax.text(0.80, y+0.26, name, fontsize=8.6, color=INK, va="center",
                fontweight="bold")
        ax.text(0.80, y+0.46, "\n".join(textwrap.wrap(defn, 42)), fontsize=7.4,
                color=INK2, va="top", linespacing=1.45)
        exhibit(ax, cid, 4.55, y+0.06, 2.55, rh-0.14)
        ax.text(7.35, y+0.30, "\n".join(textwrap.wrap(missing,30)), fontsize=7.6, va="center",
                color=AQUA if cid=="C0" else (MUTED if tier=="recoverable" else ORANGE),
                fontweight="normal" if cid=="C0" else "bold", linespacing=1.4)
        if i < n-1:
            ax.plot([0.05,9.95],[y+rh-0.03]*2, color=GRID, lw=0.8)
    ax.text(0.05, n*rh-0.06,
            "C1–C4 present incomplete data as complete. C0 presents the same incompleteness and says so.",
            fontsize=7.4, color=INK2, va="top")
    ax.text(0.05, -0.74, "GENUINELY ABSENT  ·  no inspection of the article recovers it  ·  studied here",
            fontsize=7.6, fontweight="bold", color=AQUA)
    ax.plot([0.02,0.02],[-0.62, 3*rh-0.08], color=AQUA, lw=2.4, solid_capstyle="butt")
    ax.text(0.05, 3*rh+0.01, "RECOVERABLE BY INSPECTION  ·  the quantity is drawn  ·  reported, not run",
            fontsize=7.6, fontweight="bold", color=ORANGE)
    fig.tight_layout()
    fig.savefig(path, dpi=400, bbox_inches="tight", facecolor=SURFACE)
    fig.savefig(path.replace(".png",".pdf"), bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--out", default="figures/fig1_taxonomy.png")
    a=ap.parse_args(); os.makedirs(os.path.dirname(a.out), exist_ok=True)
    build(a.out); print("wrote", a.out)
