"""Figure 2 — why two of the five conventions cannot be sampled.

No run data. The content is the eligibility screen's own result: for each
convention, whether the quantity a reader needs is a COUNT OF UNITS THE FIGURE
DRAWS or a PARAMETER THAT IS NOT A UNIT, and what that meant for the search.

Palette: validated categorical slots - aqua #1baf7a (genuinely absent, usable),
orange #eb6834 (recoverable by inspection, unusable). Identity is carried by
position, label and icon as well as hue.

    python3 analysis/figure2_recoverability.py --out figures/fig2_recoverability.png
"""
import argparse, os, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

SURFACE="#fcfcfb"; INK="#0b0b0b"; INK2="#52514e"; GRID="#d8d7d2"
AQUA="#1baf7a"; ORANGE="#eb6834"; MUTED="#8a8a85"

ROWS = [
 ("C1","Denominator-free proportion","the denominator\n(a count of cells)",
  True,"UMAPs and scatter panels draw\nevery cell as its own marker",
  "0 of 40 survived","Deuterosomal Fig 4B: 270,775\nvector path fills on the page"),
 ("C3","Pooled denominator","the per-arm split\n(a count of animals)",
  True,"individual animals are plotted;\nKaplan–Meier steps are 1/n",
  "0 of 40 survived","Zhang Fig 3a steps in exact sixths;\nAnjos-Afonso Fig 3c plots every mouse"),
 ("C2","Representative quantitative panel","the spread across\nreplicates",
  False,"the other replicates are absent by\nthe definition of “representative”",
  "2 figures selected","Ho Fig 4J/4K · Kagiwada Fig 1D"),
 ("C4","Threshold-dependent count","the filtering\nthreshold",
  False,"a cutoff is not an object\nand cannot be plotted",
  "2 figures selected","leaf senescence Fig 1d · retinitis Fig 4a"),
]

def build(path):
    n=len(ROWS); rh=1.0
    fig, ax = plt.subplots(figsize=(9.2, 1.22*n+1.45))
    ax.set_xlim(0,10); ax.set_ylim(n*rh+0.18,-0.95); ax.axis("off")
    fig.patch.set_facecolor(SURFACE)

    ax.text(0.05,-0.80,"Is the missing quantity a count of units the figure draws?",
            fontsize=10.5, fontweight="bold", color=INK)
    for x,h in [(0.05,"Convention"),(2.45,"What a reader needs"),(4.35,"Drawn?"),
                (5.20,"Why it is or is not drawn"),(8.00,"Outcome of the search")]:
        ax.text(x,-0.40,h,fontsize=8,fontweight="bold",color=INK2)
    ax.plot([0.05,9.95],[-0.22]*2,color=INK,lw=1.0)

    for i,(cid,name,need,drawn,why,outcome,evid) in enumerate(ROWS):
        y=i*rh; col = ORANGE if drawn else AQUA
        if drawn:
            ax.add_patch(Rectangle((0.02,y+0.02),9.93,rh-0.08,facecolor="#fdf2ec",
                                   edgecolor="none",zorder=0))
        ax.add_patch(Rectangle((0.02,y+0.02),0.055,rh-0.08,facecolor=col,
                               edgecolor="none",zorder=1))
        ax.text(0.17,y+0.22,cid,fontsize=11,fontweight="bold",color=INK,va="center")
        ax.text(0.17,y+0.50,"\n".join(textwrap.wrap(name,24)),fontsize=7.6,
                color=INK2,va="top",linespacing=1.4)
        ax.text(2.45,y+0.30,need,fontsize=8,color=INK,va="center",linespacing=1.45)
        ax.text(4.42,y+0.30,"YES" if drawn else "NO",fontsize=11,fontweight="bold",
                color=col,va="center")
        ax.text(5.20,y+0.30,why,fontsize=7.3,color=INK2,va="center",linespacing=1.45)
        ax.add_patch(FancyBboxPatch((7.98,y+0.12),1.95,0.34,
                     boxstyle="round,pad=0.02",facecolor="#ffffff",edgecolor=col,lw=1.4))
        ax.text(8.95,y+0.29,outcome,fontsize=7.4,fontweight="bold",color=INK,
                ha="center",va="center")
        ax.text(7.98,y+0.60,evid,fontsize=6.6,color=MUTED,va="top",linespacing=1.45)
        if i<n-1: ax.plot([0.05,9.95],[y+rh-0.03]*2,color=GRID,lw=0.8)

    ax.plot([0.05,9.95],[n*rh-0.02]*2,color=INK,lw=1.0)
    ax.text(0.05,n*rh+0.05,
      "Journals now require individual data points to be shown. The two conventions that read as the worst\n"
      "reporting failures are therefore the two that cannot be studied: the information is drawn, only the words\n"
      "are missing. C2 and C4 ask for something that was never an object on the page.",
      fontsize=7.6,color=INK2,va="top",linespacing=1.6)

    fig.tight_layout()
    fig.savefig(path,dpi=400,bbox_inches="tight",facecolor=SURFACE)
    fig.savefig(path.replace(".png",".pdf"),bbox_inches="tight",facecolor=SURFACE)
    plt.close(fig)

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--out",default="figures/fig2_recoverability.png")
    a=ap.parse_args(); os.makedirs(os.path.dirname(a.out),exist_ok=True)
    build(a.out); print("wrote",a.out)
