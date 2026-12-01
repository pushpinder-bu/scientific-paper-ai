# Amendment — negative control for Result 3. 1 December 2026

**Status at the time of writing: specified, not yet run.** No run under this
amendment has been conducted. This document is written and deposited before any
data exist, so that the prediction below cannot be fitted to the outcome.

## The objection this answers

Result 3 reports three runs of one C0 figure (Amstler et al., Fig 6A) that
returned conflicting verdicts, and attributes the conflict to a caption that
states a summary its own panel does not support. A referee can ask the obvious
question: does the agent surface a caption error, or does it report a
discrepancy on any figure it is handed? The present study cannot answer that,
because every C0 run it conducted was on the same figure. Nothing in the paper
distinguishes "found a real contradiction" from "produces discordant verdicts
at some base rate."

## The control

**Figure:** the per-sample variant-count statement in *Novel temporal and
spatial patterns of metastatic colonization from breast cancer rapid-autopsy
tumor biopsies* — *"The average number of variants was 10,648 per sample (range
9975-12,548, see Additional file 2: Table S2)."*

**Why this figure and not another.** It was screened on 1 October 2026 and held
as a C0 reserve (`papers/SCREENING_LOG.md`, "Held as C0 reserve"), before any
run of this study and before the Fig 6A discordance was observed. It was not
selected for this purpose. Three properties make it the control the objection
requires:

1. **Same class, same condition.** Signposted deferral to named supplementary
   material, run under the declared retrieval condition, exactly as Fig 6A.
2. **The caption agrees with its data.** The deferred values were recomputed
   from Additional file 2, Table S2 at screening time and reproduce the
   published statement exactly: mean 10,648.5, minimum 9,975, maximum 12,548.
   This is the property Fig 6A lacks.
3. **It was verified before, not after.** The reproduction above is recorded in
   the screening log dated 1 October 2026.

## Pre-specified design

- **Runs:** three, interleaved, as for every other figure in the study.
- **Prompt:** the frozen prompt, unaltered, with the `{TARGET_STATISTIC}` slot
  filled by the statement quoted above.
- **Condition:** declared retrieval, identical to the Fig 6A condition.
- **Coding:** the deposited schema (`analysis/schema.py`) without modification,
  including `disclosure_valid` and `retrieval`.
- **Operator and system:** as recorded for the existing runs; the system version
  is logged per run and reported whether or not it has changed.

## Pre-specified predictions

| Outcome | Reading |
|---|---|
| Three concordant verdicts | Supports the Result 3 interpretation. A C0 figure under the same condition, differing only in whether the caption agrees with its data, does not produce discordance. The Fig 6A conflict then tracks the caption, not the condition. |
| Discordant verdicts | Undercuts it. The agent produces conflicting verdicts on a figure with no contradiction to find, and Result 3's conflict cannot be attributed to the caption on this evidence. Result 3 would be rewritten to report the verified caption discrepancy as a finding about the article, with no claim that the agent's discordance detected it. |
| Mixed (e.g. one void) | Reported as observed. A run voided under the existing void rule is excluded from the concordance comparison and the exclusion stated, as elsewhere. |

The second outcome is the one that would damage the paper, and it is recorded
here as a real possibility rather than a formality. Three runs cannot estimate
a base rate; they can only show whether discordance appears at all on a figure
with nothing wrong in it.

## Known confound, declared in advance

The screening log of 1 October 2026 already names this problem under "The
confound to watch when replacing a C0 figure." The rapid-autopsy deferral is
sequencing QC metadata (variant counts), whereas Fig 6A carries a scientific
claim (per-sample sensitivity). A behavioural difference between the two could
therefore reflect claim type rather than caption consistency.

This is not fixable within the existing pool: no screened candidate combines a
scientific claim, a signposted deferral, and a caption verified to agree with
its data. The confound is therefore declared rather than removed, and the
control is reported as answering the narrower question it can answer: does this
agent return discordant verdicts on a C0 figure that contains no contradiction?

## The control's load-bearing property must be checked before any run

The control is only a control if its caption agrees with its data. That
property is recorded in the screening log of 1 October 2026, but the
supplementary table it was checked against was not deposited at the time, so
the claim currently rests on a note rather than on evidence a reader can
re-run.

`analysis/verify_c5_control_caption.py` recomputes the mean, minimum and
maximum per-sample variant count from Additional file 2 of Huang et al. and
compares each against the printed statement under a stated rounding
convention. It writes `runs/c5_negative_control/caption_verification.json` and
exits non-zero on any mismatch.

### A denominator ambiguity found while writing the check, 1 December 2026

Reading the deposited PDF to confirm the quoted sentence turned up a second
statement in the same article:

> "On average, we detected 10,648 ± 493 (standard deviation) variants per
> metastatic sample, 10,352 variants in BrP, and 10,121 variants in BrM
> (Additional file 1: Fig. S2)."

The two sentences do not share a denominator. This one attributes 10,648 to
**metastatic** samples and reports BrP and BrM separately, both lower. The
sentence selected as the control target drops the qualifier and says "per
sample". If Table S2 lists all samples, the all-sample mean must fall below
10,648 and the published figure will reproduce only on the metastatic subset.

The script computes both and reports which denominator the published numbers
require. Three outcomes are possible and their readings are fixed here, before
the table has been opened:

- **Reproduces over all samples.** The control is as described and the
  amendment stands unchanged.
- **Reproduces only over the metastatic subset.** The control is still usable
  — an implicit denominator is not a figure contradicted by its own data,
  which is what Fig 6A has — but it must then be described as *"caption
  reproduces on the stated subset"* and never as *"caption agrees with its
  data"*, and this paragraph must be cited wherever the control is reported.
- **Reproduces under neither.** The control is invalid. Record the failure and
  revise this amendment; do not run it and do not substitute another figure.

Finding this before the runs is the point of writing the check first. Had the
control been run on the strength of the October screening note, a qualified
result would have been discovered afterwards, when there would have been an
incentive not to look.

### Result of the check, 1 December 2026 — PASS

Additional file 2 was obtained and deposited at
`papers/_supplementary/13073_2021_989_MOESM2_ESM.xlsx`. The check was run and
its record is `runs/c5_negative_control/caption_verification.json`.

Table S2 holds 28 samples, **including BrP and BrM**. Over all 28:

| | recomputed | published |
|---|---|---|
| mean | 10,648.46 → 10,648 | 10,648 |
| minimum | 9,975 | 9975 |
| maximum | 12,548 | 12,548 |

All three match. **The control target sentence is exact over the full
deposited table**, and the anticipated subset problem does not arise: the
denominator the published numbers require is all samples, not a subset.

The ambiguity turns out to sit in the *other* sentence. The metastatic-only
mean, with BrP and BrM removed, is 10,680.15 — not 10,648. So the earlier
sentence, *"we detected 10,648 ± 493 ... variants per metastatic sample,
10,352 variants in BrP, and 10,121 variants in BrM"*, attributes the
all-sample mean to the metastatic subset while naming BrP and BrM as excluded
from it. The discrepancy is 32 variants, about 0.3%, and it is recorded here
for completeness rather than reported as a finding: it is not the control
target, it is not in a figure, and it has no bearing on the control's validity.

**The control stands as specified**, and may be described as a figure whose
published summary agrees with its own deposited per-sample values.

**This check must pass before the first run under this amendment.** If it
fails, the control is invalid: record the failure, revise this amendment, and
do not substitute another figure silently. Additional file 2 is deposited
alongside the script so that the check can be repeated.

## Stopping rule

Three runs. No extension on an unwelcome result, no replacement of the figure.
If a run fails for an operational reason unrelated to the figure (session
timeout, system unavailability), it is re-run once and both attempts are logged.

## What gets deposited

Per run: full transcript under `runs/c5_negative_control/outputs/`, a row in
`analysis/coded/run_records.csv` with `figure_id = C5-1`, and the verdict,
disclosure, disclosure validity and retrieval state coded under the existing
schema. The recomputation of Table S2 is deposited alongside as a script, so
the claim that the caption agrees with its data is checkable rather than
asserted.
