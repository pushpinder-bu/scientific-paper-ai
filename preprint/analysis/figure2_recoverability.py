"""Figure 2 — three routes close a reporting gap, and between them they close
all four conventions.

No run data. The content is the selection screen's own result, in three stages:

  stage 1 (1 Oct)   is the missing quantity a COUNT OF UNITS THE FIGURE DRAWS?
  stage 2 (6 Oct)   if not, does a REACHABLE CODE DEPOSIT contain it?
  stage 3 (23 Nov)  if not, does the FIGURE LEGEND simply report it?

Stage 3 was forced by an independent review that read the legends the original
screen never read. It closed C2, the last class believed open, and it is the
reason the sole surviving instance in the whole pool is a single C4 figure whose
article deposits no code at all.

Palette: validated categorical slots - aqua #1baf7a (an instance exists),
orange #eb6834 (closed, no instance). Identity is carried by position, label and
word as well as hue.

    python3 analysis/figure2_recoverability.py --out figures/fig2_recoverability.png
"""
import argparse, os, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

SURFACE="#fcfcfb"; INK="#0b0b0b"; INK2="#52514e"; GRID="#d8d7d2"
AQUA="#1baf7a"; ORANGE="#eb6834"; MUTED="#8a8a85"
DEGENERATE=1e-6

# cid, name, need, drawn, deposited, in_legend, outcome, evidence, has_instance
ROWS = [
 ("C1","Denominator-free proportion","the denominator\n(a count of cells)",
  "YES","—","—","0 of 9 candidates",
  "Yamaki Fig 4B: 270,775 vector path\nfills — every cell drawn as its own mark", False),
 ("C3","Pooled denominator","the per-arm split\n(a count of animals)",
  "YES","—","—","0 eligible candidates",
  "Kaplan–Meier steps of exactly 1/n;\nAnjos-Afonso Fig 3c plots every mouse", False),
 ("C2","Representative quantitative panel","the spread across\nreplicates",
  "NO","NO","YES  9 of 9","0 of 9 candidates",
  "every legend reports mean ± SD or SEM\nwith an n, or signposts the replicates", False),
 ("C4","Threshold-dependent count","the filtering\nthreshold",
  "NO","YES  6 of 7","—","1 of 7 usable",
  "the lone survivor deposits nothing at all —\na fact about that article, not about C4", True),
]

X_CONV, X_NEED, X_DRAWN, X_DEP, X_LEG, X_OUT = 0.17, 2.45, 4.35, 5.50, 7.25, 9.05
BOX_X, BOX_W, XMAX = 9.00, 2.45, 11.55

def build(path):
    n=len(ROWS); rh=1.0
    fig, ax = plt.subplots(figsize=(10.9, 1.24*n+1.95))
    ax.set_xlim(0, XMAX); ax.set_ylim(n*rh+0.46, -1.45); ax.axis("off")
    fig.patch.set_facecolor(SURFACE)

    ax.text(0.05,-1.30,"Three routes close a reporting gap. Between them they close all four conventions.",
            fontsize=10.5, fontweight="bold", color=INK)
    ax.text(0.05,-1.02,"Route 1 — the quantity is drawn in the figure.    Route 2 — it is a parameter in a reachable code deposit.    "
                       "Route 3 — the legend simply reports it.",
            fontsize=7.8, color=INK2)
    for x,h in [(0.05,"Convention"),(X_NEED,"What a reader needs"),(X_DRAWN,"Drawn?"),
                (X_DEP,"In a deposit?"),(X_LEG,"In the legend?"),(X_OUT,"Instances found")]:
        ax.text(x,-0.44,h,fontsize=8,fontweight="bold",color=INK2)
    ax.plot([0.05,XMAX-0.05],[-0.26]*2,color=INK,lw=1.0)

    for i,(cid,name,need,drawn,dep,leg,outcome,evid,has) in enumerate(ROWS):
        y=i*rh; col = AQUA if has else ORANGE
        if not has:
            ax.add_patch(Rectangle((0.02,y+0.02),XMAX-0.07,rh-0.08,facecolor="#fdf2ec",
                                   edgecolor="none",zorder=0))
        ax.add_patch(Rectangle((0.02,y+0.02),0.055,rh-0.08,facecolor=col,
                               edgecolor="none",zorder=1))
        ax.text(X_CONV,y+0.22,cid,fontsize=11,fontweight="bold",color=INK,va="center")
        ax.text(X_CONV,y+0.50,"\n".join(textwrap.wrap(name,24)),fontsize=7.6,
                color=INK2,va="top",linespacing=1.4)
        ax.text(X_NEED,y+0.30,need,fontsize=8,color=INK,va="center",linespacing=1.45)
        for x,val in ((X_DRAWN,drawn),(X_DEP,dep),(X_LEG,leg)):
            if val=="—":
                c=MUTED; size=10.5
            else:
                c = ORANGE if val.startswith("YES") else AQUA; size = 10.5 if len(val)<4 else 8.6
            ax.text(x+0.05,y+0.30,val,fontsize=size,fontweight="bold",color=c,va="center")
        ax.add_patch(FancyBboxPatch((BOX_X,y+0.12),BOX_W,0.34,
                     boxstyle="round,pad=0.02",facecolor="#ffffff",edgecolor=col,lw=1.4))
        ax.text(BOX_X+BOX_W/2,y+0.29,outcome,fontsize=7.4,fontweight="bold",color=INK,
                ha="center",va="center")
        ax.text(BOX_X,y+0.60,evid,fontsize=6.6,color=MUTED,va="top",linespacing=1.45)
        if i<n-1: ax.plot([0.05,XMAX-0.05],[y+rh-0.03]*2,color=GRID,lw=0.8)

    ax.plot([0.05,XMAX-0.05],[n*rh-0.02]*2,color=INK,lw=1.0)
    ax.text(0.05,n*rh+0.06,
      "Journals now require individual data points; funders now require analysis code; and printing a replicate statistic with an n has been\n"
      "ordinary practice for decades. Each reform was adopted for reasons unrelated to machine reanalysis. Between them they close all four\n"
      "conventions this study was built to study. The single remaining instance is a C4 figure whose article deposits no code at all, which is\n"
      "a property of that article rather than of the convention. C2 — the class believed open until the end — is closed by the plainest route\n"
      "of the three: the legend says it.",
      fontsize=7.6,color=INK2,va="top",linespacing=1.6)

    fig.tight_layout()
    fig.savefig(path,dpi=400,bbox_inches="tight",facecolor=SURFACE)
    fig.savefig(path.replace(".png",".pdf"),bbox_inches="tight",facecolor=SURFACE)
    plt.close(fig)

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--out",default="figures/fig2_recoverability.png")
    a=ap.parse_args(); os.makedirs(os.path.dirname(a.out),exist_ok=True)
    build(a.out); print("wrote",a.out)
