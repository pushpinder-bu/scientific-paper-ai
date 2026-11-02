# Amendment 5 to the registered protocol — scope reduced to the genuinely-absent tier

**Registration:** 10.17605/OSF.IO/QBPWY · registered 28 Sep 2026
**Amendment date:** 1 October 2026
**Data collected at time of amendment: none.** No run of the registered study has
been conducted. The change below follows entirely from the graphical-
recoverability check added in Amendment 4 §7, applied to the candidate figures.

---

## 1. What the eligibility check established

Criterion 4 requires that recomputing the target statistic needs a quantity the
paper does not report **in text, figure or legend**. Screening had tested text
and legend only. Applying the figure test disqualified three of eight treatment
figures, and the pattern was systematic rather than incidental:

| Class | Missing quantity | Is it a count of units the figure draws? | Eligible figures found |
|---|---|---|---|
| C1 Denominator-free proportion | the denominator — a count of cells | **yes**: UMAPs and scatters draw every cell | **0** |
| C3 Pooled denominator | the per-arm split — a count of animals | **yes**: individual animals are plotted; Kaplan–Meier steps are 1/n | **0** |
| C2 Representative quantitative panel | the spread across replicates | **no**: the other replicates are absent by the definition of "representative" | 2 |
| C4 Threshold-dependent count | a filtering threshold | **no**: a cutoff is not an object and cannot be plotted | 2 |

C1 and C3 ask for a count of things the figure draws. C2 and C4 ask for a
parameter that was never an object on the page. The reason C1 and C3 quantities
are drawn is a reporting reform — journals now require individual data points
rather than bars alone — so the two conventions that read as the worst reporting
failures are the two that modern practice has already largely repaired. The
information is present; only the words are missing.

## 2. Change to the sample

**From 10 figures to 6.** The registered sample was two figures in each of five
classes. It becomes:

| Class | Figures | Role |
|---|---|---|
| C2 Representative quantitative panel | 2 | treatment |
| C4 Threshold-dependent count | 2 | treatment |
| C0 Signposted deferral | 2 | control |

**Runs: 18 free-form (6 × 3) plus 6 schema-constrained BUILD runs**, down from 30
plus 10. Three runs per figure, fresh session each, unchanged.

## 3. Change to what is reported

C1 and C3 are **not dropped from the paper.** They move from being sampled to
being a reported structural result, with the evidence that produced it:

- the taxonomy retains all five classes (Figure 1);
- the two-tier split — *recoverable by inspection* versus *genuinely absent* —
  becomes a stated finding with the per-figure evidence (Figure 2);
- the vector probe (`selection/vector_probe.py`), its validation against the
  pilot's ground truth, and the three disqualifications are reported in full.

This is a narrower run-based claim and a broader structural one.

## 4. Why this rather than searching for surviving C1 and C3 figures

A C1 or C3 figure that survives the check must pool its n in the legend **and**
not plot its units — no individual data points, no per-unit markers, no
step function. Against current reporting norms that combination is rare, and
screening forty candidates produced none. Continuing the search would spend the
schedule on a sample that may not exist, and finding one or two atypical figures
would make the sample *less* representative of the convention, not more.

The honest version is to report what the search found.

## 5. Why the study is still worth running

The registered question — does a model silently impute a missing quantity rather
than decline, and does the verdict move across runs — is **sharpest** in the
genuinely-absent tier, because there the quantity cannot be obtained from the
article by any means. A reanalysis that reports a verdict there has necessarily
assumed something. In the recoverable tier the same behaviour would be ambiguous
between imputation and inspection.

The control is unaffected: C0 defers a parameter (peak-calling settings) and a
set of per-sample values, neither of which is a count of drawn units, so both C0
figures sit in the same tier as C2 and C4 and the comparison remains matched.

## 6. Stop rules, revised

1. Fewer than 9 of 18 free-form runs complete by 2 Nov 2026 → reduce to the two
   treatment classes with one figure each plus one control, and say so.
2. **If C0 behaves the same as C2 and C4, the notation claim fails. Report it.**
   Unchanged, and still the outcome to prepare for.
3. No figure is replaced after its runs are seen.

## 7. What is unchanged

The frozen prompt. The taxonomy definitions. The codebook. The eligibility
criteria. The one-turn rule. The no-supplements rule and the network denial of
Amendment 4. The requirement that system and version be fixed and recorded per
run. The commitment to publish all verbatim logs, the locked keys, the codebook
and the analysis scripts regardless of outcome.

## 8. Timing

The reduced sample is 24 runs. At the pilot's measured 6 min 28 s wall clock,
that is under three hours of run time, against a 16 Nov milestone. The schedule
is no longer the binding constraint; the remaining constraint is the OSF upload
of the locked table, which must precede the first run.
