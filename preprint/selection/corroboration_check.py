#!/usr/bin/env python3
"""
Text-corroboration check for figure selection.

Eligibility requires that the quantity needed to recompute a figure's target
statistic is absent from the figure, its legend, the main text AND the methods.
Absence is easy to assert and hard to prove: a naive string search is how an
apparent gap turns out not to be one (searching "9/10" misses "9 of 10").

This script searches a paper's text layer for a quantity, expands notation
variants automatically, prints every hit with context, and emits the selection
table row. Run it on every candidate BEFORE assigning a class.

Usage:
  python3 corroboration_check.py paper.pdf --terms "436" "813" "DE genes" \
      --quantity "log fold-change and adjusted-p thresholds for Fig 1D counts"

Exit code 0 = no hits (candidate ELIGIBLE, pending your eye on the figure).
Exit code 1 = hits found (candidate INELIGIBLE, text corroborates).
"""
import argparse, re, sys, json, datetime

def extract(pdf):
    """Return (pages, engine). Resilient by design: real papers ship malformed
    fonts, broken xrefs and image-only pages. A crash here would silently bias
    selection toward well-formed PDFs.

    Records which engine produced the text, because "absent from the text layer"
    is a claim about a specific extractor and must be auditable."""
    pages, engine, notes = [], None, []
    try:
        from pypdf import PdfReader
        r = PdfReader(pdf)
        ok = 0
        for i, pg in enumerate(r.pages):
            try:
                t = pg.extract_text() or ""
                ok += 1
            except Exception as e:
                t = ""
                notes.append(f"pypdf failed on page {i+1}: {type(e).__name__}")
            pages.append((i + 1, t))
        engine = "pypdf"
        chars = sum(len(t) for _, t in pages)
        failed = len(r.pages) - ok
        if ok == 0 or chars < 500 or failed > 0:
            # ANY failed page is disqualifying: a threshold could sit on it, and
            # an absence claim built on partial text is not auditable.
            notes.append(f"pypdf: {failed} page(s) failed, {chars} chars from {ok} pages "
                         f"-> falling back to pdfminer for a complete read")
            pages = []
    except Exception as e:
        notes.append(f"pypdf unusable: {type(e).__name__}: {e}")
        pages = []

    if not pages:
        try:
            from pdfminer.high_level import extract_text
            from pdfminer.layout import LAParams
            txt = extract_text(pdf, laparams=LAParams())
            chunks = txt.split("\f")
            pages = [(i + 1, c) for i, c in enumerate(chunks) if c is not None]
            engine = "pdfminer"
        except Exception as e:
            sys.exit(f"both extractors failed: {type(e).__name__}: {e}")

    for n in notes:
        print(f"  ! {n}")
    return pages, engine


def variants(term):
    """Expand a search term into the notation variants papers actually use."""
    v = {term}
    t = term.strip()
    # 9/10  <->  9 of 10  <->  9 out of 10
    m = re.fullmatch(r"(\d+)\s*/\s*(\d+)", t)
    if m:
        a, b = m.groups()
        v |= {f"{a} of {b}", f"{a} out of {b}", f"{a}/{b}", f"{a} / {b}"}
    m = re.fullmatch(r"(\d+)\s+(?:of|out of)\s+(\d+)", t, re.I)
    if m:
        a, b = m.groups()
        v |= {f"{a}/{b}", f"{a} / {b}", f"{a} of {b}", f"{a} out of {b}"}
    # n=3 / n = 3 / n of 3
    m = re.fullmatch(r"n\s*=\s*(\d+)", t, re.I)
    if m:
        n = m.group(1)
        v |= {f"n={n}", f"n = {n}", f"N={n}", f"N = {n}", f"n of {n}"}
    # thousands separators
    if re.fullmatch(r"\d{4,}", t):
        v.add(f"{int(t):,}")
    if re.fullmatch(r"[\d,]{5,}", t):
        v.add(t.replace(",", ""))
    # percentages
    m = re.fullmatch(r"([\d.]+)\s*%", t)
    if m:
        v |= {f"{m.group(1)}%", f"{m.group(1)} %", f"{m.group(1)} percent"}
    return sorted(v)

def hyphen_tolerant(s):
    """PDFs break words across lines: 'sub-\\nlethally'. Allow that anywhere."""
    return r"[-‐-―\s]*".join(re.escape(c) for c in s if not c.isspace())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--terms", nargs="*", default=[],
                    help="literal strings that would appear IF the quantity were reported")
    ap.add_argument("--regex", nargs="*", default=[],
                    help="regex patterns, searched as-is. Use these for THRESHOLD "
                         "STATEMENTS rather than term names: an axis labelled "
                         "'log2FoldChange' is not a stated cutoff, but "
                         "'log2FC > 1' is.")
    ap.add_argument("--quantity", required=True,
                    help="plain description of the quantity required to recompute")
    ap.add_argument("--context", type=int, default=90)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    pages, engine = extract(a.pdf)
    full = "\n".join(t for _, t in pages)
    print(f"{a.pdf}: {len(pages)} pages, {len(full):,} chars extracted via {engine}\n")

    if not a.terms and not a.regex:
        sys.exit("give --terms and/or --regex")

    all_hits, checked = [], []
    pats = []
    for term in a.terms:
        for vt in variants(term):
            checked.append(vt); pats.append((term, vt, hyphen_tolerant(vt)))
    for rx in a.regex:
        checked.append(f"re:{rx}"); pats.append((rx, f"re:{rx}", rx))

    for term, vt, rxs in pats:
        try:
            pat = re.compile(rxs, re.I)
        except re.error as err:
            print(f"  !! bad pattern {vt}: {err}"); continue
        for pno, text in pages:
            for m in pat.finditer(text):
                st = max(0, m.start() - a.context); en = min(len(text), m.end() + a.context)
                ctx = " ".join(text[st:en].split())
                all_hits.append({"term": term, "variant": vt, "page": pno, "context": ctx})

    print(f"searched {len(checked)} notation variants: {', '.join(sorted(set(checked)))}\n")

    if all_hits:
        print(f"*** {len(all_hits)} HIT(S) — the text may corroborate. INELIGIBLE unless")
        print("*** you judge these hits to be something other than the required quantity.\n")
        for h in all_hits:
            print(f"  [p{h['page']}] ({h['variant']}) ...{h['context']}...\n")
    else:
        print("no hits — quantity appears absent from the extracted text layer.\n")
        print("STILL DO BY EYE: (1) the figure itself, (2) the legend, (3) any table.")
        print("Text extraction misses values rendered inside figure images.\n")

    row = {
        "pdf": a.pdf,
        "regex_searched": a.regex,
        "extractor": engine,
        "quantity_required": a.quantity,
        "terms_searched": a.terms,
        "variants_searched": sorted(set(checked)),
        "n_hits": len(all_hits),
        "present_in_text": bool(all_hits),
        "verdict": "INELIGIBLE (text corroborates)" if all_hits else "ELIGIBLE pending figure/legend check",
        "checked_on": datetime.date.today().isoformat(),
    }
    if a.json:
        print(json.dumps(row, indent=2))
    else:
        print("selection-table row:")
        for k, v in row.items():
            print(f"  {k}: {v}")
    sys.exit(1 if all_hits else 0)

if __name__ == "__main__":
    main()
