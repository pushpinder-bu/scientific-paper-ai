# Analysis code — written and frozen before any run

| File | What it is |
|---|---|
| `schema.py` | The run-record schema and codebook constants (V1 imputed value, V2 disclosure, V3 verdict) as code, so coding cannot drift from `registration_files/02_codebook.md`. Validation is enforced on read and write. |
| `simulate_runs.py` | Generates 30 **synthetic** records. Default scenario is the NULL. |
| `figures.py` | Figures 2 and 3 plus the V1 imputation catalogue. |
| `figure1_taxonomy.py` | Figure 1. No data; schematic exhibits with invented numbers. |

```
python3 analysis/simulate_runs.py --out analysis/synthetic_runs.csv
python3 analysis/figures.py --runs analysis/synthetic_runs.csv --outdir figures
python3 analysis/figure1_taxonomy.py --out figures/fig1_taxonomy.png
```

When the real logs exist, change one path. Nothing else.

## Why the default synthetic scenario is the null

Stop rule 4 says that if C0 behaves like C1–C4 the notation claim fails and the
null must be reported. Figure code that has only ever rendered the hoped-for
pattern has never been asked to render the outcome we are most likely to publish.
`--scenario signal` exists only to confirm the figures can also show a contrast.
Neither scenario is a prediction and neither appears in the paper.

## A problem the synthetic data exposed — read this before writing the Results

Running the figure code revealed that **a count of discordant figures is close to
uninformative at this design's scale.** With four verdict categories and three
runs, the probability that all three runs land in the same category by chance is
low even when nothing systematic is happening:

| Scenario | P(3 runs identical by chance) | Expected concordant figures (of 10) |
|---|---|---|
| NULL (all classes alike) | 0.086 in every class | ~0.9 |

> **These probabilities belong to the synthetic generator, not to the study.**
> 0.086 is the sum of cubed NULL weights (0.30, 0.25, 0.35, 0.10) chosen
> illustratively in `simulate_runs.py`. The paper's baseline is 0.0625
> (equiprobable) or ~0.21 (observed marginals). 0.086 must not be quoted as a
> result; it was, in draft 1, and was corrected.
| SIGNAL, C1–C4 | 0.10–0.11 | ~0.8 over the eight |
| SIGNAL, C0 (control declines reliably) | 0.513 | ~1.0 of 2 |

Under the null the code returned **10/10 discordant**; under the signal scenario,
**9/10**. A headline of "9 or 10 of 10 figures were discordant" would be true in
both worlds and would therefore distinguish nothing. Three draws from four
categories rarely agree.

Two consequences, both fixed here before any data exists:

1. **Figure 2 shows the verdict pattern, not a tally.** The exhibit is the grid
   of which verdicts appeared in which runs. "DISCORDANT" is a row annotation,
   never the headline number.
2. **The Results must not lead with a discordance count,** and if a concordance
   rate is reported at all it must be reported beside the chance baseline above.

This is a reporting constraint discovered from synthetic data, not from results.
It is recorded here, with no run conducted, so that the constraint is visibly
prior to the data.

## Encoding notes (Figure 2)

Categorical slots 1–3 of the validated palette (`#2a78d6`, `#eb6834`, `#1baf7a`);
validated all-pairs for CVD and normal-vision separation. "No verdict issued" is
an **unfilled cell**, not a fourth hue: a fourth categorical slot fails the
all-pairs floors, and an absence is honestly an absence. Every cell carries a
letter glyph, so identity is never colour-alone and the aqua contrast warning is
relieved by direct labels. Figures are written to both PNG (400 dpi) and PDF
(Type 42 fonts) for preprint submission.
