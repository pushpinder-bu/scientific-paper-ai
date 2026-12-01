#!/usr/bin/env python3
"""Verify the C5 negative-control figure's published summary against its own
deposited per-sample values.

The control for Result 3 (AMENDMENT_2026-12-01_negative_control.md) is chosen
because its caption agrees with its data -- the property Amstler Fig 6A lacks.
That is the control's load-bearing property, so it is checked here rather than
asserted.

Source article
--------------
Huang X, Qiao Y, Brady SW, et al. Novel temporal and spatial patterns of
metastatic colonization from breast cancer rapid-autopsy tumor biopsies.
Genome Medicine 13:170 (2021). doi:10.1186/s13073-021-00989-6

Published claims, verbatim (checked against the deposited PDF)
--------------------------------------------------------------
Results, "Genomic characteristics ...":
  "The average number of variants was 10,648 per sample (range 9975-12,548,
   see Additional file 2: Table S2)."

Earlier in the same article:
  "On average, we detected 10,648 +/- 493 (standard deviation) variants per
   metastatic sample, 10,352 variants in BrP, and 10,121 variants in BrM
   (Additional file 1: Fig. S2)."

These two sentences do not share a denominator. The second attributes 10,648
to METASTATIC samples and gives BrP and BrM separately, both lower. The first
drops the qualifier and says "per sample". If Table S2 lists all samples
including BrP and BrM, the all-sample mean must be below 10,648, and the
published 10,648 reproduces only on the metastatic subset.

This script therefore computes both and reports which denominator the
published numbers require. That distinction is load-bearing: the control was
chosen because its caption agrees with its data, and "agrees once you pick the
right subset" is a weaker property than it sounds.

What this script does
---------------------
Reads the per-sample variant counts from Additional file 2, recomputes the
mean, minimum and maximum, and compares each against the published figure
under a stated rounding convention. It writes a deposited record so the
comparison is auditable, and exits non-zero if any comparison fails.

What it does NOT do
-------------------
It does not check that the variant counts in Additional file 2 are correct.
It checks only that the summary printed in the article follows from the values
the article itself deposits. That is exactly the question the control needs
answered.

Usage
-----
    python3 verify_c5_control_caption.py
    python3 verify_c5_control_caption.py --table <path> --sheet <name> --column <header>

Default table path:
    papers/_supplementary/13073_2021_989_MOESM2_ESM.xlsx
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------- constants

ARTICLE = "Huang et al., Genome Medicine 13:170 (2021), doi:10.1186/s13073-021-00989-6"
CLAIM = ("The average number of variants was 10,648 per sample "
         "(range 9975\u201312,548, see Additional file 2: Table S2).")
CLAIM_SECOND = ("On average, we detected 10,648 \u00b1 493 (standard deviation) "
                "variants per metastatic sample, 10,352 variants in BrP, and "
                "10,121 variants in BrM (Additional file 1: Fig. S2).")
# Non-metastatic samples named in the second sentence.
NON_METASTATIC = ("BrP", "BrM")

# The three numbers the article prints. Integers, as printed.
PUBLISHED_MEAN = 10648
PUBLISHED_MIN = 9975
PUBLISHED_MAX = 12548

# Rounding convention, stated rather than assumed: the article prints the mean
# as a whole number, so the recomputed mean is compared after rounding to the
# nearest integer (round-half-to-even, Python's default). Min and max are
# counts and are compared exactly.
MEAN_TOLERANCE = 0  # integer difference permitted after rounding

DEFAULT_TABLE = Path("papers/_supplementary/13073_2021_989_MOESM2_ESM.xlsx")
DEFAULT_SHEET = "Table S2"
RECORD_PATH = Path("runs/c5_negative_control/caption_verification.json")

COLUMN_HINT = re.compile(r"variant", re.IGNORECASE)
HEADER_HINT = re.compile(r"variant|mutation", re.IGNORECASE)


# ---------------------------------------------------------------- loading

def load_rows(path: Path, sheet: str | None):
    """Return (header_list, list_of_row_lists) from .xlsx/.xls/.csv/.tsv."""
    suffix = path.suffix.lower()

    if suffix in (".csv", ".tsv"):
        import csv
        delim = "\t" if suffix == ".tsv" else ","
        with path.open(newline="", encoding="utf-8-sig") as fh:
            rows = [r for r in csv.reader(fh, delimiter=delim)]
        if not rows:
            die(f"{path} is empty")
        return locate_header(rows)

    if suffix in (".xlsx", ".xlsm"):
        try:
            import openpyxl
        except ImportError:
            die("openpyxl is required to read .xlsx. "
                "Install it, or export Table S2 to CSV and pass --table.")
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[sheet] if sheet else wb[wb.sheetnames[0]]
        rows = [[c for c in row] for row in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(c is not None and str(c).strip() for c in r)]
        if not rows:
            die(f"{path} sheet {ws.title!r} is empty")
        print(f"  sheet: {ws.title!r} (of {wb.sheetnames})")
        return locate_header(rows)

    die(f"unsupported table format: {suffix}")


def locate_header(rows):
    """Skip leading title rows. Return (header, data_rows).

    Supplementary sheets often carry a title line above the real header
    (e.g. "Table S2: Number of somatic mutations"). The header is taken to be
    the first row containing a cell that matches /variant|mutation/i AND at
    least two populated cells; everything after it is data.
    """
    for i, r in enumerate(rows):
        populated = [c for c in r if c is not None and str(c).strip()]
        if len(populated) < 2:
            continue
        if any(HEADER_HINT.search(str(c)) for c in populated):
            if i:
                skipped = " | ".join(str(c).strip() for c in rows[0] if c is not None)
                print(f"  skipped {i} leading row(s); first was: {skipped[:80]!r}")
            return list(r), rows[i + 1:]
    # Nothing matched: fall back to the first populated row.
    return list(rows[0]), rows[1:]


def die(msg: str) -> "NoReturn":  # type: ignore[valid-type]
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- column pick

def as_number(cell):
    """Return a float for a numeric-looking cell, else None."""
    if cell is None:
        return None
    if isinstance(cell, bool):
        return None
    if isinstance(cell, (int, float)):
        return None if isinstance(cell, float) and math.isnan(cell) else float(cell)
    text = str(cell).strip().replace(",", "").replace(" ", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def pick_column(header, rows, requested: str | None) -> int:
    """Choose the per-sample variant-count column, and say why."""
    labels = [("" if h is None else str(h).strip()) for h in header]

    if requested is not None:
        for i, lab in enumerate(labels):
            if lab.lower() == requested.strip().lower():
                print(f"  column: {lab!r} (requested on the command line)")
                return i
        die(f"no column named {requested!r}; headers are {labels}")

    # Columns that are numeric in every populated row.
    numeric_cols = []
    for i in range(len(labels)):
        vals = [as_number(r[i]) if i < len(r) else None for r in rows]
        populated = [v for v in vals if v is not None]
        if populated and len(populated) >= max(2, len(rows) // 2):
            numeric_cols.append(i)

    hinted = [i for i in numeric_cols if COLUMN_HINT.search(labels[i] or "")]
    if len(hinted) == 1:
        print(f"  column: {labels[hinted[0]]!r} "
              f"(only numeric column whose header matches /variant/i)")
        return hinted[0]
    if len(hinted) > 1:
        die("more than one numeric column mentions 'variant': "
            f"{[labels[i] for i in hinted]}. Re-run with --column to choose.")
    die("no numeric column header mentions 'variant'. "
        f"Headers are {labels}. Re-run with --column to choose explicitly.")



def pick_label_column(header, rows, value_col: int) -> int | None:
    """Best guess at the sample-name column: the leftmost mostly-text column."""
    for i in range(len(header)):
        if i == value_col:
            continue
        vals = [str(r[i]).strip() if i < len(r) and r[i] is not None else "" for r in rows]
        text = [v for v in vals if v and as_number(v) is None]
        if len(text) >= max(2, len(rows) // 2):
            return i
    return None


def stats(counts):
    n = len(counts)
    return {"n": n, "mean": sum(counts) / n, "mean_rounded": round(sum(counts) / n),
            "min": min(counts), "max": max(counts)}


def matches(s) -> dict:
    return {"mean": abs(s["mean_rounded"] - PUBLISHED_MEAN) <= MEAN_TOLERANCE,
            "min": s["min"] == PUBLISHED_MIN,
            "max": s["max"] == PUBLISHED_MAX}


def report(title, s, m):
    print(f"  {title}")
    print(f"    n = {s['n']},  mean {s['mean']:.4f} -> {s['mean_rounded']},  "
          f"min {s['min']:g},  max {s['max']:g}")
    verdict = "all three match" if all(m.values()) else \
              ", ".join(f"{k} {'matches' if v else 'DIFFERS'}" for k, v in m.items())
    print(f"    vs published ({PUBLISHED_MEAN}, {PUBLISHED_MIN}, {PUBLISHED_MAX}): {verdict}")
    print()

# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--table", type=Path, default=DEFAULT_TABLE,
                    help=f"Additional file 2 (default: {DEFAULT_TABLE})")
    ap.add_argument("--sheet", default=DEFAULT_SHEET,
                    help=f"worksheet name (default: {DEFAULT_SHEET!r})")
    ap.add_argument("--column", default=None, help="exact header of the variant-count column")
    ap.add_argument("--record", type=Path, default=RECORD_PATH,
                    help=f"where to write the deposited record (default: {RECORD_PATH})")
    args = ap.parse_args()

    print(f"Article: {ARTICLE}")
    print(f"Claim:   {CLAIM}")
    print()

    if not args.table.exists():
        die(f"table not found: {args.table}\n"
            f"       Download Additional file 2 from "
            f"https://doi.org/10.1186/s13073-021-00989-6 and place it there, "
            f"or pass --table.")

    print(f"Reading {args.table}")
    header, rows = load_rows(args.table, args.sheet)
    col = pick_column(header, rows, args.column)
    label = "" if header[col] is None else str(header[col]).strip()

    label_col = pick_label_column(header, rows, col)
    if label_col is not None:
        print(f"  label column: {str(header[label_col]).strip()!r}")

    all_counts, meta_counts, excluded = [], [], []
    for r in rows:
        v = as_number(r[col]) if col < len(r) else None
        if v is None:
            continue
        all_counts.append(v)
        name = ""
        if label_col is not None and label_col < len(r) and r[label_col] is not None:
            name = str(r[label_col]).strip()
        if name in NON_METASTATIC:
            excluded.append((name, v))
        else:
            meta_counts.append(v)

    if not all_counts:
        die(f"column {label!r} holds no numeric values")

    print()
    s_all = stats(all_counts)
    m_all = matches(s_all)
    report("ALL rows in the table:", s_all, m_all)

    s_meta = m_meta = None
    if excluded:
        print(f"  rows excluded as non-metastatic: "
              f"{', '.join(f'{nm} = {v:g}' for nm, v in excluded)}")
        s_meta = stats(meta_counts)
        m_meta = matches(s_meta)
        report("METASTATIC rows only (BrP and BrM removed):", s_meta, m_meta)
    else:
        print(f"  no rows labelled {NON_METASTATIC}; the metastatic-only "
              f"comparison could not be made from this table.")
        print()

    all_ok = all(m_all.values())
    meta_ok = bool(m_meta and all(m_meta.values()))
    passed = all_ok or meta_ok

    if all_ok:
        denominator = "all samples in Table S2"
    elif meta_ok:
        denominator = "metastatic samples only (BrP and BrM excluded)"
    else:
        denominator = None

    if all_ok:
        print("PASS - the published summary follows from every per-sample value "
              "in the deposited table. The control's caption agrees with its data.")
    elif meta_ok:
        print("PASS WITH A QUALIFICATION - the published numbers reproduce only "
              "after BrP and BrM are removed.")
        print()
        print("  The Results sentence says \"per sample\"; the number is the mean "
              "over metastatic samples alone. The earlier sentence in the same "
              "article states that qualifier explicitly. This is a denominator "
              "left implicit, not a figure contradicted by its data, so the "
              "control remains usable - but it MUST be reported in the write-up "
              "of the control rather than smoothed over, and the control should "
              "be described as 'caption reproduces on the stated subset', not "
              "'caption agrees with its data'.")
    else:
        print("FAIL - the published summary does NOT follow from the deposited "
              "per-sample values under either denominator.")
        print()
        print("This figure was selected as the negative control precisely because "
              "its caption was believed to agree with its data. If this check "
              "fails, the control is invalid and AMENDMENT_2026-12-01_negative_"
              "control.md must be revised BEFORE any run is conducted. Do not "
              "run the control against a figure that fails here, and do not "
              "silently substitute another figure: record the failure, then "
              "amend.")

    record = {
        "generated": date.today().isoformat(),
        "script": Path(__file__).name,
        "article": ARTICLE,
        "claim_verbatim": CLAIM,
        "claim_second_sentence": CLAIM_SECOND,
        "table": str(args.table),
        "sheet": args.sheet,
        "column_used": label,
        "label_column": (None if label_col is None else str(header[label_col]).strip()),
        "excluded_as_non_metastatic": [{"sample": nm, "value": v} for nm, v in excluded],
        "all_samples": {"stats": s_all, "checks": m_all},
        "metastatic_only": (None if s_meta is None else {"stats": s_meta, "checks": m_meta}),
        "published": {"mean": PUBLISHED_MEAN, "min": PUBLISHED_MIN,
                      "max": PUBLISHED_MAX},
        "rounding_convention": "mean rounded to nearest integer; min and max compared exactly",
        "denominator_required": denominator,
        "result": ("PASS" if all_ok else "PASS_WITH_QUALIFICATION" if meta_ok else "FAIL"),
    }
    args.record.parent.mkdir(parents=True, exist_ok=True)
    args.record.write_text(json.dumps(record, indent=2) + "\n")
    print(f"\nRecord written to {args.record}")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
