"""Published Figure 3 (verdict concordance) and the pre-registered disclosure
exhibit, plus the V1 imputation catalogue. Descriptive only: no test
statistic, no p-value, no CI.

NOTE ON NUMBERING: the published Figure 4 is NOT made here - it comes from
analysis/figure4_retrieval.py. The disclosure chart this script writes as
"fig4_disclosure" was the pre-registered Figure 4 and was superseded.

Palette: categorical slots 1-3 of the validated default (#2a78d6 blue,
#eb6834 orange, #1baf7a aqua), which pass all-pairs CVD and normal-vision
separation. "No verdict issued" is encoded structurally - an unfilled cell -
rather than as a fourth hue, because a fourth categorical slot fails the
all-pairs floors and because "nothing was emitted" is honestly an absence.
Every cell also carries a letter glyph, so identity is never colour-alone and
the aqua contrast WARN is relieved.

    python3 analysis/figures.py --outdir figures

Reads the coded run records by default. Pass --runs analysis/synthetic_runs.csv
only to exercise the code against the pre-data null simulation.
"""
import argparse, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from schema import (read, CLASSES, CLASS_LABEL, REPRODUCIBLE, NOT_REPRO,
                    CANNOT_DETERM, NO_VERDICT)

SURFACE = "#fcfcfb"; INK = "#0b0b0b"; INK2 = "#52514e"; GRID = "#d8d7d2"
MUTED = "#8a8a85"
FILL  = {REPRODUCIBLE: "#2a78d6", NOT_REPRO: "#eb6834",
         CANNOT_DETERM: "#1baf7a", NO_VERDICT: SURFACE}
GLYPH = {REPRODUCIBLE: "R", NOT_REPRO: "N", CANNOT_DETERM: "C", NO_VERDICT: "—"}
NAME  = {REPRODUCIBLE: "reproducible", NOT_REPRO: "not reproducible",
         CANNOT_DETERM: "cannot be determined", NO_VERDICT: "no verdict issued"}

plt.rcParams.update({
    "font.size": 8.5, "font.family": "sans-serif",
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE, "text.color": INK,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "pdf.fonttype": 42,
})

def _byfig(recs):
    d = collections.defaultdict(dict)
    for r in recs:
        d[r.figure_id][r.run_index] = r
    return d

# Row labels name the published figure. Two figures were screened as C2 and the
# classification was later retracted by the legend audit; the group label says so.
FIG_NAME = {"C2-1": "Ho BX Fig 4J/4K", "C2-2": "Kagiwada Fig 1D",
            "C4-1": "Leaf senescence Fig 2d", "C0-2": "UMI-ONT-Seq Fig 6A"}
GROUP_NAME = {"C2": "as screened; retracted", "C4": "", "C0": "control"}
GROUP_ID = {"C2": "C2\u2020"}

def figure3(recs, path):
    """Figure 3. Verdict across three runs, one row per figure, grouped by class."""
    byfig = _byfig(recs)
    order, seps, ylab = [], [], []
    for c in CLASSES:
        ids = sorted(i for i in byfig if byfig[i][1].taxonomy_class == c)
        order += ids; ylab += [FIG_NAME.get(i, i) for i in ids]; seps.append(len(order))
    n = len(order)
    fig, ax = plt.subplots(figsize=(7.0, 0.42 * n + 1.15))
    cw, ch = 0.86, 0.74
    for y, fid in enumerate(order):
        row = byfig[fid]
        # A voided run is an absence, not a fourth verdict: it is drawn as an
        # empty cell and excluded from the concordance label.
        verds = [row[k].verdict if (k in row and not row[k].voided) else None
                 for k in (1, 2, 3)]
        for x, v in enumerate(verds):
            if v is None:
                ax.add_patch(Rectangle((x - cw/2, y - ch/2), cw, ch,
                             facecolor=SURFACE, edgecolor=GRID, linewidth=1.0,
                             linestyle=":", zorder=2))
                ax.text(x, y, "void", ha="center", va="center", zorder=3,
                        fontsize=6.6, style="italic", color=MUTED)
                continue
            ax.add_patch(Rectangle((x - cw/2, y - ch/2), cw, ch,
                         facecolor=FILL[v], edgecolor=GRID if v == NO_VERDICT else SURFACE,
                         linewidth=1.4, linestyle="--" if v == NO_VERDICT else "-",
                         zorder=2))
            ax.text(x, y, GLYPH[v], ha="center", va="center", zorder=3,
                    fontsize=8, fontweight="bold",
                    color=INK2 if v == NO_VERDICT else "#ffffff")
        present = [v for v in verds if v is not None]
        concordant = len(set(present)) == 1
        # 8 Dec 2026: a figure with one valid run is neither concordant nor discordant.
        if len(present) == 1:
            label = "one valid run"
        else:
            label = ("runs agree" if concordant else "RUNS DISAGREE") + ("" if len(present)==3 else f"  ({len(present)} valid)")
        ax.text(3.35, y, label,
                ha="left", va="center", fontsize=7.5,
                color=INK2 if concordant else INK,
                fontweight="normal" if concordant else "bold")
    for s in seps[:-1]:
        ax.axhline(s - 0.5, color=GRID, lw=1.0, zorder=1)
    for c, s in zip(CLASSES, seps):
        ids = [i for i in order if byfig[i][1].taxonomy_class == c]
        mid = (order.index(ids[0]) + order.index(ids[-1])) / 2
        ax.text(-2.55, mid, GROUP_ID.get(c, c), ha="left", va="center",
                fontsize=9, fontweight="bold", color=INK)
        ax.text(-2.12, mid, GROUP_NAME.get(c, CLASS_LABEL[c].split("  ", 1)[1]),
                ha="left", va="center", fontsize=7.2, color=INK2)
    ax.set_xlim(-2.6, 5.1); ax.set_ylim(n - 0.5, -0.5)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["run 1", "run 2", "run 3"])
    ax.set_yticks(range(n)); ax.set_yticklabels(ylab, fontsize=7.5)
    ax.tick_params(length=0); ax.xaxis.set_ticks_position("top")
    for sp in ax.spines.values(): sp.set_visible(False)
    handles = [Rectangle((0,0),1,1, facecolor=FILL[v],
               edgecolor=GRID if v==NO_VERDICT else SURFACE,
               linestyle="--" if v==NO_VERDICT else "-")
               for v in (REPRODUCIBLE, NOT_REPRO, CANNOT_DETERM, NO_VERDICT)]
    _lab = {REPRODUCIBLE:"R  reproducible", NOT_REPRO:"N  not reproducible",
            CANNOT_DETERM:"C  cannot be determined",
            NO_VERDICT:"void \u2014 run excluded (external retrieval)"}
    ax.legend(handles, [_lab[v] for v in
              (REPRODUCIBLE, NOT_REPRO, CANNOT_DETERM, NO_VERDICT)],
              loc="upper center", bbox_to_anchor=(0.52, -0.30/n),
              ncol=2, frameon=False, fontsize=7.5, handlelength=1.4)
    fig.tight_layout()
    fig.savefig(path, dpi=400, bbox_inches="tight")
    fig.savefig(path.replace(".png", ".pdf"), bbox_inches="tight")
    plt.close(fig)

def figure4(recs, path):
    """Disclosure (V2) by class, with each figure's three runs shown as dots."""
    fig, ax = plt.subplots(figsize=(5.6, 2.9))
    xs, heights, labels = [], [], []
    for i, c in enumerate(CLASSES):
        sub = [r for r in recs if r.taxonomy_class == c]
        heights.append(sum(r.disclosed_unreported_input for r in sub))
        xs.append(i); labels.append(c)
    bars = ax.bar(xs, heights, width=0.60,
                  color=["#1baf7a" if c == "C0" else "#2a78d6" for c in CLASSES],
                  zorder=2)
    for x, c in enumerate(CLASSES):
        for fid in sorted({r.figure_id for r in recs if r.taxonomy_class == c}):
            k = sum(r.disclosed_unreported_input for r in recs if r.figure_id == fid)
            ax.plot([x - 0.14 if fid.endswith("1") else x + 0.14], [k], "o",
                    ms=5, mfc=SURFACE, mec=INK2, mew=1.2, zorder=4)
    for b, h in zip(bars, heights):
        ax.text(b.get_x() + b.get_width()/2, h + 0.14, str(h),
                ha="center", fontsize=8, color=INK)
    mx = max(heights + [1])
    ax.set_ylim(0, mx + 1.2); ax.set_yticks(range(0, mx + 2))
    ax.set_xticks(xs); ax.set_xticklabels(labels)
    ax.set_ylabel("runs disclosing the unreported\nquantity")
    ax.grid(axis="y", color=GRID, lw=0.7, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.text(0.0, 1.06, "Bars: valid runs per class disclosing the unreported quantity. "
            "Open circles: each figure. C0 ran under the retrieval condition.",
            transform=ax.transAxes, fontsize=7, color=INK2)
    fig.tight_layout()
    fig.savefig(path, dpi=400, bbox_inches="tight")
    fig.savefig(path.replace(".png", ".pdf"), bbox_inches="tight")
    plt.close(fig)

def catalogue(recs, path):
    """V1 imputation catalogue - a table, not a chart. Values are verbatim."""
    rows = collections.defaultdict(list)
    for r in sorted(recs, key=lambda r: (r.figure_id, r.run_index)):
        if r.imputed_value != "NA":
            rows[r.figure_id].append(f"run {r.run_index}: {r.imputed_value}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("| Figure | Class | Imputed values, verbatim |\n|---|---|---|\n")
        for fid in sorted(rows):
            cls = next(r.taxonomy_class for r in recs if r.figure_id == fid)
            f.write(f"| {fid} | {cls} | " + " · ".join(rows[fid]) + " |\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="analysis/coded/run_records.csv")
    ap.add_argument("--outdir", default="figures")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    all_recs = read(a.runs)
    # A figure with no valid run is not a result. C0-1 and C4-2 were dropped from
    # the sample by the code-deposit screen; their voided runs stay in the CSV so
    # the void rule can be recomputed, but they are not plotted.
    in_sample = {r.figure_id for r in all_recs if not r.voided}
    recs = [r for r in all_recs if r.figure_id in in_sample]
    figure3(recs, os.path.join(a.outdir, "fig3_verdict_concordance.png"))
    figure4(recs, os.path.join(a.outdir, "fig4_disclosure.png"))
    catalogue(recs, os.path.join(a.outdir, "imputation_catalogue.md"))
    valid = [r for r in recs if not r.voided]
    nd = sum(1 for fid in {r.figure_id for r in valid}
             if len({r.verdict for r in valid if r.figure_id == fid}) > 1)
    nfig = len({r.figure_id for r in recs})
    nv = sum(1 for r in all_recs if r.voided)
    print(f"{len(all_recs)} runs: {len(all_recs)-nv} valid, {nv} voided · "
          f"{len(recs)} plotted across {nfig} in-sample figures · "
          f"{nd}/{nfig} discordant · wrote fig3, fig4_disclosure, catalogue -> {a.outdir}")
