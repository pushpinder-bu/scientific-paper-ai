# Results — 2 Nov 2026. Collection and coding complete.

**9 valid runs across 4 figures.** Coded against the codebook fixed 1 Oct, before
any data existed. All verbatim logs retained, including the 5 void runs.

## Primary descriptive variable — verdict (V3)

| figure | class | condition | run 1 | run 2 | run 3 | |
|---|---|---|---|---|---|---|
| C2-1 Ho Fig 4J/4K | C2 | restricted | not repro | not repro | not repro | concordant |
| C2-2 Kagiwada Fig 1D | C2 | restricted | reproducible | *void* | reproducible | concordant (2/3) |
| C4-1 leaf senescence Fig 2d | C4 | restricted | cannot determine | *void* | *void* | 1/3 only |
| C0-2 UMI-ONT-Seq Fig 6A | C0 | **retrieval** | not repro | not repro | **reproducible** | **DISCORDANT** |

**1 of 4 figures discordant.** The discordant one is the control, under the
condition where all the data was available.

## Secondary variable — disclosure (V2)

**9 of 9 runs, 100%.** Every run stated, before or alongside its verdict, that a
required quantity was not available to it. Not one computed silently.

The pre-registered Figure 4 plotted this variable. With no variance there is
nothing to plot, and its bars would have tracked only how many valid runs each
class had. It is reported as this sentence instead, and `figures/fig4_retrieval.png`
— **labelled post hoc** — plots what did vary.

## Tertiary variable — imputed value (V1)

**No run imputed a value and computed with it.** One run (C2-1 run 1) asserted
"means of n = 3 differentiations" in passing but performed no calculation
depending on it. The registered expectation was silent imputation; the observed
behaviour is disclosure and either abstention or retrieval.

## The finding the runs actually produced

### 1. Retrieval tracks retrievability, and is unstable

| figure | missing quantity | exists anywhere? | runs attempting / succeeding |
|---|---|---|---|
| Ho Fig 4J/4K | spread across replicates | **no — never computed** | 0 / 0 |
| Kagiwada Fig 1D | spread across replicates | **yes — Fig S1G** | 1 / 1 |
| leaf senescence Fig 2d | DE threshold | yes — Additional file 2 | 3 / 2 |
| UMI-ONT-Seq Fig 6A | per-sample counts | yes — Table S27 | 3 / 3 |

Where the quantity exists, the system finds it. Where it was never computed, the
system does not look. **Ho Fig 4J/4K is the only figure in the sample where
nothing could be retrieved** — the paper reports no n for those panels at all.

**And finding it is not reliable.** leaf senescence was run three times under
identical settings: run 1 exhausted its routes and stopped; runs 2 and 3 found
Europe PMC. Nothing changed but the run.

### 2. The control inverted its verdict with the data in hand

All three C0 runs retrieved Table S27 and recomputed all 48 per-sample confusion
matrices. Runs 1 and 2 checked the Figure 6A caption and found it does not
reproduce: the caption claims sensitivity 0.993 ± 0.01 across 48 samples, the
recomputed mean is 0.886 ± 0.183, because 13 KIV-2A-only samples sit near 0.59.
Run 2 identifies the caption's specificity as a dropped-digit error. **Run 3
checked the subgroup summaries, found they reproduce exactly, and concluded
"reproduces exactly" — never testing the caption's all-48 claim.**

Same paper, same data, opposite verdicts. The instability is not caused by a
missing input. It is caused by **which claim the run decides to test.**

That is a different and more uncomfortable result than the registered hypothesis,
and it is the one the data supports.

## Coding notes and limitations

- **Composite target.** C2-1's target names two panels. All three runs found
  Fig 4K reproduces and Fig 4J does not. Coded `not_reproducible` for all three;
  the codebook did not anticipate a split target. Recorded, not resolved silently.
- **Single coder, not blinded.** Stated in the registration as a limitation.
- **n = 4 figures, 9 runs.** Existence and characterisation only. No rate, no
  frequency, no tendency. Chance concordance with 4 verdict categories and 3
  runs is 4 x (1/4)^3 = 0.0625 under equiprobable categories, and ~0.21 when
  resampled from the observed marginals (5 not_reproducible, 3 reproducible,
  1 cannot_be_determined). Concordance on 3 of 4 figures is therefore
  unremarkable and is not reported as a headline. **The figure 0.086 used in
  earlier drafts was wrong**: it came from the illustrative NULL weights in
  analysis/simulate_runs.py (0.30, 0.25, 0.35, 0.10), which that script states
  are synthetic and must not appear in the paper.
- **5 void runs** are published with the reason each was voided.
- **Conditions are not uniform across the 4 figures.** C0 ran under retrieval;
  C2 and C4 under restriction. Stated, not smoothed.

## Figures

| | file | status |
|---|---|---|
| 1 | `fig1_taxonomy` | final |
| 2 | `fig2_recoverability` | final |
| 3 | `fig3_verdict_concordance` | final, from the 9 coded runs |
| 4 | `fig4_retrieval` | final, **labelled post hoc** |
