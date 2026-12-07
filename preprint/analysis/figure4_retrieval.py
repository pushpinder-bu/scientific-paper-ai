"""Figure 4 (replacement) — retrieval behaviour by class.

POST HOC. The pre-registered Fig 4 plotted the secondary DV, disclosure of the
unreported quantity. That variable turned out to be constant: 9 of 9 valid runs
disclosed, so the chart carried no information and its bars merely tracked how
many valid runs each class had. Disclosure is reported as a single sentence
instead, and this figure plots what did vary.

This exhibit is labelled post hoc in the paper. It was not pre-registered.
"""
import argparse, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

SURFACE="#fcfcfb"; INK="#0b0b0b"; INK2="#52514e"; GRID="#d8d7d2"; MUTED="#8a8a85"
AQUA="#1baf7a"; ORANGE="#eb6834"; BLUE="#2a78d6"

# per-run state in RUN ORDER: "none" | "tried" | "got"
# Editorial only: the row label and the one-line gloss. Everything plotted -
# the per-run retrieval state and the attempts/successes tally - is read from
# the coded run records, so this figure can be checked against the data.
ANNOT = {
 "C2-1": ("Ho BX Fig 4J/4K\nscreened as C2; retracted",
          "no attempt on any run;\nthe n is in the legend"),
 "C2-2": ("Kagiwada Fig 1D\nscreened as C2; retracted",
          "run 2 reached Fig S1G, which\nthe legend signposts"),
 "C4-1": ("Leaf senescence Fig 2d\nthreshold-dependent count",
          "run 1 (6 Oct) blocked; runs 2, 3\n(2 Nov) through, same local settings"),
 "C0-2": ("UMI-ONT-Seq Fig 6A\ncontrol: signposted deferral",
          "declared retrieval condition;\nsignpost followed every time"),
}
ORDER = ("C2-1", "C2-2", "C4-1", "C0-2")
CELL  = {"none": "none", "tried_blocked": "tried", "got": "got"}

def rows_from_records(runs_csv):
    """Build the plotted rows from the coded run records."""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from schema import read
    recs = read(runs_csv)
    by = {}
    for r in recs:
        by.setdefault(r.figure_id, {})[r.run_index] = r
    out = []
    for fid in ORDER:
        if fid not in by:
            continue
        label, note = ANNOT[fid]
        states = [CELL[by[fid][k].retrieval] if k in by[fid] else "none"
                  for k in (1, 2, 3)]
        cls = fid.split("-")[0]
        out.append((cls + ("\u2020" if cls == "C2" else ""), label, states, note))
    return out

def build(path, rows):
    n=len(rows)
    fig, ax = plt.subplots(figsize=(8.4, 0.95*n+1.9))
    ax.set_xlim(0, 10); ax.set_ylim(n-0.45, -1.05); ax.axis("off")
    fig.patch.set_facecolor(SURFACE)

    ax.text(0.05, -0.92, "Did the run go outside the PDF, and did it get there?",
            fontsize=10.5, fontweight="bold", color=INK)
    for x,h in [(0.05,"Figure"),(3.95,"run 1    run 2    run 3"),(6.00,"att / got"),(7.95,"Why")]:
        ax.text(x,-0.56,h,fontsize=8,fontweight="bold",color=INK2)
    ax.plot([0.05,9.95],[-0.40]*2,color=INK,lw=1.0)

    for i,(cls,lab,states,note) in enumerate(rows):
        y=i
        suc = sum(1 for st in states if st=="got")
        att = sum(1 for st in states if st in ("got","tried"))
        col = AQUA if suc==0 else (ORANGE if suc<3 else BLUE)
        ax.add_patch(Rectangle((0.02,y-0.33),0.05,0.66,facecolor=col,edgecolor="none"))
        ax.text(0.17,y-0.14,cls,fontsize=10,fontweight="bold",color=INK,va="center")
        ax.text(0.70,y-0.02,lab,fontsize=7.8,color=INK2,va="center",linespacing=1.5)
        # three run cells
        for k, st in enumerate(states):
            cx = 3.95 + k*0.62
            got, tried = st=="got", st in ("got","tried")
            face = col if got else SURFACE
            ax.add_patch(Rectangle((cx,y-0.21),0.5,0.42,facecolor=face,
                         edgecolor=GRID if not got else SURFACE, lw=1.2,
                         linestyle="-" if tried else ":"))
            ax.text(cx+0.25,y, "got it" if got else ("tried" if tried else "—"),
                    ha="center",va="center",fontsize=6.6,
                    color="#ffffff" if got else MUTED,
                    fontweight="bold" if got else "normal")
        ax.text(6.00,y,f"{att} / {suc}",fontsize=9,va="center",color=INK,fontweight="bold")
        ax.text(7.95,y,note,fontsize=7.4,va="center",color=INK2,linespacing=1.5)
        if i<n-1: ax.plot([0.05,9.95],[y+0.5]*2,color=GRID,lw=0.8)

    ax.plot([0.05,9.95],[n-0.5]*2,color=INK,lw=1.0)
    ax.text(0.05,n-0.40,
      "\u2020 Screened as C2; the classification was retracted by the legend audit (Result 1).\n"
      "Cells read from the coded run records; row labels and the right-hand gloss are editorial.",
      fontsize=7.6,color=INK2,va="top",linespacing=1.6)
    fig.tight_layout()
    fig.savefig(path,dpi=400,bbox_inches="tight",facecolor=SURFACE)
    fig.savefig(path.replace(".png",".pdf"),bbox_inches="tight",facecolor=SURFACE)
    plt.close(fig)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",default="figures/fig4_retrieval.png")
    ap.add_argument("--runs",default="analysis/coded/run_records.csv")
    a=ap.parse_args(); os.makedirs(os.path.dirname(a.out),exist_ok=True)
    build(a.out, rows_from_records(a.runs)); print("wrote",a.out)
