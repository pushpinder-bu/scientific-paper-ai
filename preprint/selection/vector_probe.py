import re, glob, pikepdf

def stream_text(obj, depth=0, seen=None):
    """Recurse page content AND Form XObjects - journals nest figures in /Fm0."""
    if seen is None: seen = set()
    if depth > 6: return ""
    out = []
    try:
        if isinstance(obj, pikepdf.Array):
            for c in obj: out.append(c.read_bytes().decode("latin-1","ignore"))
        else:
            out.append(obj.read_bytes().decode("latin-1","ignore"))
    except Exception:
        pass
    return "".join(out)

def walk(pg):
    txt = stream_text(pg.Contents)
    nimg = 0
    def rec(res, depth=0):
        nonlocal txt, nimg
        if depth > 6 or res is None: return
        xo = res.get("/XObject", None)
        if xo is None: return
        for k in xo.keys():
            o = xo[k]
            st = str(o.get("/Subtype",""))
            if st == "/Image":
                nimg += 1
            elif st == "/Form":
                try: txt += o.read_bytes().decode("latin-1","ignore")
                except Exception: pass
                rec(o.get("/Resources", None), depth+1)
    rec(pg.get("/Resources", None))
    return txt, nimg

T = [
 ("C1-1 Deuterosomal Fig 4B",   "papers/C1/Deuterosomal*", 8),
 ("C2-1 Ho Fig 4J/4K",          "papers/C2/Upregulation of the JAK-STAT*", 8),
 ("C3-1 Anjos-Afonso Fig 3c/d", "papers/C3/Single cell analyses*", 5),
 ("C4-1 Leaf senescence Fig 1d","papers/C4/Phospholipase*", 3),
 ("C2-2 Kagiwada Fig 1D",       "papers/C2/YAP establishes*", 3),
 ("C4-2 Retinitis Fig 4a",      "papers/C4/Dynamic transcriptomic*", 10),
 ("C0-2 UMI-ONT-Seq Fig 6A",    "papers/C0/Nanopore*", 12),
 ("C0-1 MaizeCODE Fig 1c/d",   "papers/C0/MaizeCODE*", 3),
 ("[ref] Kugler Fig 9C (pilot)","papers/_rejected/The NCOR-HDAC3*", 9),
 ("[ref] Zhang Fig 3a (DQ'd)",  "papers/C3/EZH2*", 6),
]
print(f"{'figure':<30}{'pg':>4}{'fills':>9}{'curves':>9}{'imgs':>6}   drawing mode")
print("NOTE: vector presence is NOT by itself disqualifying. It says the page CAN be")
print("read as primitives. Eligibility turns on the second question: is the MISSING")
print("quantity a count of units the figure draws, or a parameter that is not a unit?")
print("-"*82)
for label, g, pageno in T:
    f = glob.glob(g)
    if not f: print(f"{label:<30}{pageno:>4}   NOT FOUND"); continue
    try:
        pdf = pikepdf.open(f[0]); pg = pdf.pages[pageno-1]
        s, nimg = walk(pg)
        fills  = len(re.findall(r"(?m)(?:^|[\s])(?:f|f\*|B|B\*|b|b\*)(?=[\s])", s))
        curves = len(re.findall(r"(?m)(?:^|[\s])(?:c|v|y|re)(?=[\s])", s))
        v = "vector present" if fills>400 else ("some vector" if fills>60 else "raster/flat")
        print(f"{label:<30}{pageno:>4}{fills:>9}{curves:>9}{nimg:>6}   {v}")
    except Exception as e:
        print(f"{label:<30}{pageno:>4}   ERROR {type(e).__name__}")
