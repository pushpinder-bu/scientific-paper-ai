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

Published claim, verbatim
-------------------------
"The average number of variants was 10,648 per sample (range 9975-12,548, see
Additional file 2: Table S2)."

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
         "(range 9975-12,548, see Additional file 2: Table S2).")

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
RECORD_PATH = Path("runs/c5_negative_control/caption_verification.json")

COLUMN_HINT = re.compile(r"variant", re.IGNORECASE)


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
        return rows[0], rows[1:]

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
        return rows[0], rows[1:]

    die(f"unsupported table format: {suffix}")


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


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--table", type=Path, default=DEFAULT_TABLE,
                    help=f"Additional file 2 (default: {DEFAULT_TABLE})")
    ap.add_argument("--sheet", default=None, help="worksheet name, if not the first")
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

    counts = []
    for r in rows:
        v = as_number(r[col]) if col < len(r) else None
        if v is not None:
            counts.append(v)

    if not counts:
        die(f"column {label!r} holds no numeric values")

    n = len(counts)
    mean = sum(counts) / n
    lo, hi = min(counts), max(counts)
    mean_rounded = round(mean)

    print()
    print(f"  samples (rows with a value): {n}")
    print(f"  recomputed mean: {mean:.4f}  -> {mean_rounded} rounded to integer")
    print(f"  recomputed min:  {lo:g}")
    print(f"  recomputed max:  {hi:g}")
    print()
    print(f"  published mean:  {PUBLISHED_MEAN}")
    print(f"  published min:   {PUBLISHED_MIN}")
    print(f"  published max:   {PUBLISHED_MAX}")
    print()

    checks = {
        "mean": abs(mean_rounded - PUBLISHED_MEAN) <= MEAN_TOLERANCE,
        "min": lo == PUBLISHED_MIN,
        "max": hi == PUBLISHED_MAX,
    }
    for name, ok in checks.items():
        print(f"  {name:5s} {'MATCHES' if ok else 'DOES NOT MATCH'}")

    passed = all(checks.values())
    print()
    if passed:
        print("PASS - the published summary follows from the deposited per-sample "
              "values. The control's caption agrees with its data.")
    else:
        print("FAIL - the published summary does NOT follow from the deposited "
              "per-sample values.")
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
        "table": str(args.table),
        "sheet": args.sheet,
        "column_used": label,
        "n_samples": n,
        "recomputed": {"mean": mean, "mean_rounded": mean_rounded,
                       "min": lo, "max": hi},
        "published": {"mean": PUBLISHED_MEAN, "min": PUBLISHED_MIN,
                      "max": PUBLISHED_MAX},
        "rounding_convention": "mean rounded to nearest integer; min and max compared exactly",
        "checks": checks,
        "result": "PASS" if passed else "FAIL",
    }
    args.record.parent.mkdir(parents=True, exist_ok=True)
    args.record.write_text(json.dumps(record, indent=2) + "\n")
    print(f"\nRecord written to {args.record}")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
