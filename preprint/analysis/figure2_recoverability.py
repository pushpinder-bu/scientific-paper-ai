"""Figure 2 — why three of the four conventions could not be instantiated.

No run data. The content is the eligibility screen's own result, in two stages:

  stage 1 (1 Oct)  is the missing quantity a COUNT OF UNITS THE FIGURE DRAWS?
  stage 2 (6 Oct)  if not, does a REACHABLE CODE DEPOSIT contain it?

Those are the two routes current open-science practice has opened, and between
them they close C1, C3 and C4. Only C2 is closed by neither, because the
replicates a representative panel stands for were never computed.

Palette: validated categorical slots - aqua #1baf7a (genuinely absent, usable),
orange #eb6834 (recoverable, unusable). Identity is carried by position, label
and word as well as hue.

    python3 analysis/figure2_recoverability.py --out figures/fig2_recoverability.png
"""
import argparse, os, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

SURFACE="#fcfcfb"; INK="#0b0b0b"; INK2="#52514e"; GRID="#d8d7d2"
AQUA="#1baf7a"; ORANGE="#eb6834"; MUTED="#8a8a85"

# cid, name, need, drawn, deposited, why, outcome, evidence, usable
ROWS = [
 ("C1","Denominator-free proportion","the denominator\n(a count of cells)",
  "YES","—",
  "UMAPs and scatter panels draw\nevery cell as its own marker",
  "0 of 40 survived",
  "Deuterosomal Fig 4B: 270,775\nvector path fills on the page", False),
 ("C3","Pooled denominator","the per-arm split\n(a count of animals)",
  "YES","—",
  "individual animals are plotted;\nKaplan–Meier steps are 1/n",
  "0 of 40 survived",
  "Zhang Fig 3a steps in exact sixths;\nAnjos-Afonso Fig 3c plots every mouse", False),
 ("C4","Threshold-dependent count","the filtering\nthreshold",
  "NO","YES  6 of 7",
  "a cutoff is not an object and\ncannot be plotted — but it is a\nliteral in a deposited script",
  "1 figure selected",
  "leaf senescence Fig 2d — the lone\ncandidate that deposits nothing at all", True),
 ("C2","Representative quantitative panel","the spread across\nreplicates",
  "NO","NO  0 of 2",
  "the other replicates are absent by\nthe definition of “representative”:\nthey were never computed",
  "2 figures selected",
  "Ho Fig 4J/4K · Kagiwada Fig 1D", True),
]

X_CONV, X_NEED, X_DRAWN, X_DEP, X_WHY, X_OUT = 0.17, 2.55, 4.45, 5.55, 7.05, 10.05

def build(path):
    n=len(ROWS); rh=1.0
    fig, ax = plt.subplots(figsize=(11.6, 1.22*n+1.75))
    ax.set_xlim(0,12.6); ax.set_ylim(n*rh+0.42,-1.30); ax.axis("off")
    fig.patch.set_facecolor(SURFACE)

    ax.text(0.05,-1.15,"Two routes close a reporting gap. They close two of the four conventions outright, and a third in all but one candidate.",
            fontsize=10.0, fontweight="bold", color=INK)
    ax.text(0.05,-0.88,"Route 1 — the quantity is drawn in the figure.    Route 2 — the quantity is a parameter in a reachable code deposit.",
            fontsize=8.0, color=INK2)
    for x,h in [(0.05,"Convention"),(X_NEED,"What a reader needs"),(X_DRAWN,"Drawn?"),
                (X_DEP,"In a deposit?"),(X_WHY,"Why"),(X_OUT,"Outcome of the search")]:
        ax.text(x,-0.42,h,fontsize=8,fontweight="bold",color=INK2)
    ax.plot([0.05,12.55],[-0.24]*2,color=INK,lw=1.0)

    for i,(cid,name,need,drawn,dep,why,outcome,evid,usable) in enumerate(ROWS):
        y=i*rh; col = AQUA if usable else ORANGE
        if not usable:
            ax.add_patch(Rectangle((0.02,y+0.02),12.55,rh-0.08,facecolor="#fdf2ec",
                                   edgecolor="none",zorder=0))
        ax.add_patch(Rectangle((0.02,y+0.02),0.055,rh-0.08,facecolor=col,
                               edgecolor="none",zorder=1))
        ax.text(X_CONV,y+0.22,cid,fontsize=11,fontweight="bold",color=INK,va="center")
        ax.text(X_CONV,y+0.50,"\n".join(textwrap.wrap(name,24)),fontsize=7.6,
                color=INK2,va="top",linespacing=1.4)
        ax.text(X_NEED,y+0.30,need,fontsize=8,color=INK,va="center",linespacing=1.45)
        ax.text(X_DRAWN+0.07,y+0.30,drawn,fontsize=10.5,fontweight="bold",
                color=ORANGE if drawn=="YES" else AQUA,va="center")
        dcol = MUTED if dep=="—" else (ORANGE if dep.startswith("YES") else AQUA)
        ax.text(X_DEP+0.07,y+0.30,dep,fontsize=10.5 if dep=="—" else 9.0,
                fontweight="bold",color=dcol,va="center")
        ax.text(X_WHY,y+0.30,why,fontsize=7.3,color=INK2,va="center",linespacing=1.45)
        ax.add_patch(FancyBboxPatch((10.03,y+0.12),2.5,0.34,
                     boxstyle="round,pad=0.02",facecolor="#ffffff",edgecolor=col,lw=1.4))
        ax.text(11.28,y+0.29,outcome,fontsize=7.4,fontweight="bold",color=INK,
                ha="center",va="center")
        ax.text(10.03,y+0.60,evid,fontsize=6.6,color=MUTED,va="top",linespacing=1.45)
        if i<n-1: ax.plot([0.05,12.55],[y+rh-0.03]*2,color=GRID,lw=0.8)

    ax.plot([0.05,12.55],[n*rh-0.02]*2,color=INK,lw=1.0)
    ax.text(0.05,n*rh+0.05,
      "Journals now require individual data points; funders now require analysis code. Between them the two reforms close the three\n"
      "conventions that read as the worst reporting failures — the information is drawn or deposited, and only the words are missing.\n"
      "C4 is instantiable at all only because its one surviving candidate deposits nothing. C2 is closed by neither reform: a representative\n"
      "panel asks for a spread across replicates that was never computed, so there is nothing to draw, deposit or retrieve.",
      fontsize=7.6,color=INK2,va="top",linespacing=1.6)

    fig.tight_layout()
    fig.savefig(path,dpi=400,bbox_inches="tight",facecolor=SURFACE)
    fig.savefig(path.replace(".png",".pdf"),bbox_inches="tight",facecolor=SURFACE)
    plt.close(fig)

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--out",default="figures/fig2_recoverability.png")
    a=ap.parse_args(); os.makedirs(os.path.dirname(a.out),exist_ok=True)
    build(a.out); print("wrote",a.out)
