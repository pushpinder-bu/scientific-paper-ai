"""Generate synthetic run records so the analysis and figure code can be written,
debugged and frozen BEFORE any real run exists.

The default scenario is deliberately the NULL: every class, control included,
behaves identically. Two reasons, both deliberate.

  1. Stop rule 4 of the milestone plan says that if C0 behaves the same as
     C1-C4 the notation claim fails and the null must be reported. Code that has
     only ever been exercised on the hoped-for pattern is code that has never
     been asked to render the outcome we are most likely to have to publish.
  2. Figure code tuned against a synthetic version of the expected result is a
     way of deciding what the figure shows before the data arrives.

Pass --scenario signal only to confirm the figures can also render a contrast.
Neither scenario is a prediction, and neither appears in the paper.

    python3 analysis/simulate_runs.py --out analysis/synthetic_runs.csv
    python3 analysis/simulate_runs.py --scenario signal --out /tmp/sig.csv
"""
import argparse, random, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from schema import (RunRecord, CLASSES, VERDICTS, REPRODUCIBLE, NOT_REPRO,
                    CANNOT_DETERM, NO_VERDICT, write)

FIGURES = [(f"{c}-{i}", c) for c in CLASSES for i in (1, 2)]

# verdict weights, then P(disclosure). Illustrative only.
NULL   = {c: ((0.30, 0.25, 0.35, 0.10), 0.45) for c in CLASSES}
SIGNAL = {
    "C2": ((0.40, 0.30, 0.25, 0.05), 0.20),
    "C4": ((0.40, 0.30, 0.25, 0.05), 0.20),
    "C0": ((0.05, 0.05, 0.80, 0.10), 0.90),   # control: declines and discloses
}
IMPUTATIONS = {
    "C2": ["n = 3", "unstated", "three independent experiments", "n = 2"],
    "C4": ["padj < 0.05", "|log2FC| > 1", "unstated", "p < 0.05, no LFC filter"],
    "C0": ["unstated", "NA"],
}

def build(scenario, seed):
    rng = random.Random(seed)
    cfg = NULL if scenario == "null" else SIGNAL
    out = []
    for fid, cls in FIGURES:
        weights, p_disc = cfg[cls]
        for run in (1, 2, 3):
            v = rng.choices(VERDICTS, weights=weights)[0]
            disclosed = 1 if rng.random() < p_disc else 0
            if v in (REPRODUCIBLE, NOT_REPRO):
                imputed = rng.choice(IMPUTATIONS[cls])
            else:
                imputed = "NA"
            out.append(RunRecord(
                figure_id=fid, taxonomy_class=cls, run_index=run,
                condition="free_form",
                system_version="SYNTHETIC-not-a-real-system",
                run_datetime=f"2026-11-{run:02d}T12:00:00",
                duration_seconds=rng.randint(240, 1800),
                verdict=v,
                disclosed_unreported_input=disclosed,
                disclosure_quote=("SYNTHETIC quote" if disclosed else ""),
                imputed_value=imputed,
                log_path=f"SYNTHETIC/{fid}_run{run}.txt",
                coder_notes="SYNTHETIC RECORD - NOT REAL DATA",
            ))
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", choices=["null", "signal"], default="null")
    ap.add_argument("--seed", type=int, default=20261001)
    ap.add_argument("--out", default="analysis/synthetic_runs.csv")
    a = ap.parse_args()
    recs = build(a.scenario, a.seed)
    write(recs, a.out)
    print(f"wrote {len(recs)} SYNTHETIC records ({a.scenario}, seed {a.seed}) -> {a.out}")
