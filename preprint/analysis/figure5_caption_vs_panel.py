"""Figure 5 — the published caption against the 48 values it claims to summarise.

POST HOC. Added 1 Dec 2026 after an independent review observed that Result 3
was argued rather than shown.

Data: the per-sample confusion matrices recovered by run 3 of the C0 retrieval
condition, deposited at runs/figures/fig6A_per_sample_metrics.csv.
They reproduce both subgroup summaries printed in Amstler et al. 2024 exactly.

Changed 8 Dec 2026: the annotation now states the median of the 48 values
(0.9924), which the caption's 0.993 lies within 0.001 of and which earlier
versions of this figure left out. See analysis/verify_fig6a_caption_median.py.

    python3 analysis/figure5_caption_vs_panel.py --out figures/fig5_caption_vs_panel.png
"""
import argparse, csv, os, random, statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SURFACE="#fcfcfb"; INK="#0b0b0b"; INK2="#52514e"; GRID="#d8d7d2"
BLUE="#2a78d6"; ORANGE="#eb6834"; AQUA="#1baf7a"; MUTED="#8a8a85"

CAPTION_MEAN, CAPTION_SD = 0.993, 0.01   # Fig 6A caption, Amstler et al. 2024
EXCL_MEAN,   EXCL_SD     = 0.987, 0.018  # same article, KIV-2B variants excluded

def load(path):
    rows=list(csv.DictReader(open(path)))
    out={}
    for r in rows:
        out.setdefault(r["KIV2_subtype_group"], []).append(float(r["sensitivity_recomputed"]))
    return out

def build(path, runs_csv):
    g = load(runs_csv)
    big  = sorted(k for k in g if "KIV-2B" in k)[0]
    small= sorted(k for k in g if k != big)[0]
    allv = g[big] + g[small]
    lo, hi = CAPTION_MEAN - CAPTION_SD, CAPTION_MEAN + CAPTION_SD
    outside = sum(1 for v in allv if not (lo <= v <= hi))

    rng = random.Random(7)
    fig, ax = plt.subplots(figsize=(9.2, 3.9))
    fig.patch.set_facecolor(SURFACE); ax.set_facecolor(SURFACE)

    ax.axvspan(lo, hi, color=ORANGE, alpha=0.13, zorder=0)
    ax.axvline(CAPTION_MEAN, color=ORANGE, lw=1.8, zorder=3)
    ax.axvline(st.mean(allv), color=AQUA, lw=1.8, ls="--", zorder=3)
    ax.axvline(EXCL_MEAN, color=MUTED, lw=1.2, ls=":", zorder=3)

    for yy, key, col, lab in ((1.0, big, BLUE, f"contains KIV-2B and/or KIV-2C   n = {len(g[big])}"),
                              (0.0, small, ORANGE, f"only KIV-2A   n = {len(g[small])}")):
        xs = g[key]; ys = [yy + rng.uniform(-0.17, 0.17) for _ in xs]
        ax.plot(xs, ys, "o", ms=6, mfc=col, mec=SURFACE, mew=0.9, alpha=0.92, zorder=4, label=lab)

    ax.set_xlim(0.50, 1.035); ax.set_ylim(-0.62, 1.78)
    ax.set_yticks([]); ax.set_xlabel("per-sample sensitivity, UMI-ONT-Seq vs WGS", fontsize=8.5, color=INK2)
    for s in ("top","right","left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors=INK2, labelsize=8)
    ax.grid(axis="x", color=GRID, lw=0.6, alpha=0.5, zorder=1)

    ax.annotate(f"caption: 0.993 ± 0.01, labelled mean ± SD\nmedian of these 48: {st.median(allv):.4f}",
                xy=(CAPTION_MEAN, 1.60), xytext=(0.86, 1.60),
                fontsize=8, color=ORANGE, fontweight="bold", ha="right", va="center",
                arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.2))
    ax.text(st.mean(allv)-0.006, -0.47, f"actual mean of these 48\n{st.mean(allv):.3f} ± {st.stdev(allv):.3f}",
            fontsize=8, color=AQUA, fontweight="bold", ha="right", va="bottom")
    ax.text(EXCL_MEAN - 0.004, -0.30, "0.987 ± 0.018  (KIV-2B variants\nexcluded, same article)",
            fontsize=7.2, color=MUTED, ha="right", va="bottom")

    ax.legend(loc="upper left", frameon=False, fontsize=8, handletextpad=0.4,
              bbox_to_anchor=(0.0, 1.10))
    ax.set_title("A published caption against the 48 values it summarises",
                 fontsize=10.5, fontweight="bold", color=INK, loc="left", pad=46)
    ax.text(0.0, 1.17, f"{outside} of 48 samples fall outside the caption's own ± 1 SD band (shaded)",
            transform=ax.transAxes, fontsize=8, color=INK2)

    fig.tight_layout()
    fig.savefig(path, dpi=400, bbox_inches="tight", facecolor=SURFACE)
    fig.savefig(path.replace(".png",".pdf"), bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)
    print(f"n={len(allv)}  mean={st.mean(allv):.4f}  sd={st.stdev(allv):.4f}  outside caption band: {outside}")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--out", default="figures/fig5_caption_vs_panel.png")
    ap.add_argument("--runs", default="runs/figures/fig6A_per_sample_metrics.csv")
    a=ap.parse_args(); os.makedirs(os.path.dirname(a.out), exist_ok=True)
    build(a.out, a.runs); print("wrote", a.out)
