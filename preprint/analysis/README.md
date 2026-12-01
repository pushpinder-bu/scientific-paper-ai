# Analysis code — written and frozen before any run

| File | Makes | Reads |
|---|---|---|
| `schema.py` | nothing — the run-record schema and codebook constants (V1 imputed value, V2 disclosure, V3 verdict, the void flag and the retrieval state) as code, so coding cannot drift from `registration_files/02_codebook.md`. Validation is enforced on read and write. | — |
| `figure1_taxonomy.py` | **published Figure 1** | no data. A schematic with invented illustrative numbers; labelled as such in the caption. |
| `figure2_recoverability.py` | **published Figure 2** | no data. The selection screen's own result, written into the script. |
| `figures.py` | **published Figure 3**, plus `fig4_disclosure.png` and the V1 imputation catalogue | `analysis/coded/run_records.csv` |
| `figure4_retrieval.py` | **published Figure 4** | `analysis/coded/run_records.csv` |
| `figure5_caption_vs_panel.py` | **published Figure 5** | `runs/c0_retrieval/outputs/run3_fig6A_per_sample_recomputed.csv` |
| `simulate_runs.py` | `analysis/synthetic_runs.csv` — 30 **synthetic** records, default scenario NULL. Pre-data only. | — |

**Two warnings about the numbering.** `fig4_disclosure.png`, written by
`figures.py`, is *not* published Figure 4. It was the pre-registered Figure 4,
plotting V2 disclosure; that variable turned out to be constant at 9 of 9, so the
chart carried no information and was superseded. Published Figure 4 comes from
`figure4_retrieval.py` and is **post hoc — it was not pre-registered.** So is
published Figure 5, added 1 Dec 2026.

## Reproducing the published figures

```
python3 analysis/figure1_taxonomy.py       --out figures/fig1_taxonomy.png
python3 analysis/figure2_recoverability.py --out figures/fig2_recoverability.png
python3 analysis/figures.py                --outdir figures
python3 analysis/figure4_retrieval.py      --out figures/fig4_retrieval.png
python3 analysis/figure5_caption_vs_panel.py --out figures/fig5_caption_vs_panel.png
```

The data-driven scripts default to `analysis/coded/run_records.csv`. All five
figures regenerate pixel-identically to the deposited PNGs.

To exercise the code against the pre-data null simulation instead:

```
python3 analysis/simulate_runs.py --out analysis/synthetic_runs.csv
python3 analysis/figures.py --runs analysis/synthetic_runs.csv --outdir /tmp/null
```

> **Corrected 23 Nov 2026.** Until this date the command documented here, and
> `figures.py`'s own argparse default, both pointed at `synthetic_runs.csv`.
> A reader following the README rendered the figures from the null simulation
> and had no way to tell. The defaults now point at the coded records. Found by
> an independent review of the deposit.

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
