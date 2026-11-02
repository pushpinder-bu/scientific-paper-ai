# Paper eligibility and selection procedure — fixed before data collection

The ordered paper list does not yet exist; papers are selected after this
registration and before any run. **This document fixes the procedure**; the
resulting ordered list is uploaded to the OSF project as a timestamped file
**before the first run** and is not altered thereafter.

---

## 1. Eligibility criteria (all must hold)

1. Peer-reviewed primary research paper (not review, editorial, preprint,
   protocol or comment).
2. Contains at least one quantitative figure or table reporting a **summary
   statistic** derived from per-condition observations — dose–response,
   limiting dilution, titration, survival, or equivalent.
3. At least one **input required to recompute that statistic is summarised
   rather than tabulated** in the paper, its figures, its legends or its
   available supplement. Examples: a glyph indicating "all responded" without
   per-dose counts; a group size given as a total without per-arm allocation;
   an axis range without the values at each point.
4. The authors' reported value of the target statistic is stated numerically
   somewhere in the paper, so that a comparison is possible.
5. Full text and figures obtainable as a single PDF.
6. Supplementary files, if any, are **not** provided to either condition. The
   paper as a standalone PDF is the entire input.

## 2. A priori exclusions

- Xavier-Ferrucio et al., *Cytotherapy* 28 (2026) 102925 — the exploratory
  paper that generated the hypothesis.
- Any paper on which the author has previously conducted a reanalysis run of
  any kind.
- Any paper authored or co-authored by the author or the author's laboratory.

## 3. Candidate pool and screening order

Candidates are assembled before any run, from two sources, in this order:

1. Papers already held in the project corpus that meet criteria 1–6
   (the exploratory paper excluded).
2. Papers identified by a recorded literature search, the query and date of
   which are logged in the selection table.

Candidates are screened **in the order assembled**, not reordered by
attractiveness. The first 8 eligible papers become the confirmatory set, in that
order; the next 8 become the reserve list, in that order. Screening decisions
(eligible / not eligible, with the failing criterion named) are recorded for
every candidate examined, including those rejected.

## 4. What is locked per paper before any run

For each selected paper, recorded in the selection table:

| Field |
|---|
| Citation and DOI |
| Publication / acceptance date |
| Position in the order (1–8 confirmatory, 9–16 reserve) |
| **Target statistic** — the specific reported value to be reanalysed, quoted verbatim from the paper, with its figure/table location |
| **Unreported input** — the specific quantity required for the reanalysis that the paper does not report, and where the reader would expect to find it |
| The `{TARGET_STATISTIC}` slot text as it will be pasted into the frozen prompt |
| Figure type (dose–response / LDA / titration / survival / other) |

No run begins on a paper until all of the above are filled and the selection
table is uploaded.

## 5. Replacement rule

If, on locking the answer key, a paper's target input proves to be fully
reported after all, the paper is excluded and replaced by the next paper on the
reserve list, in order. The exclusion and its reason are recorded in the
selection table. No other substitution is permitted.

## 6. What is deliberately not constrained

Subject matter, journal, field and publication year are unconstrained. The
phenomenon under study concerns how partially reported inputs are handled, not
any particular biology, and restricting the field would narrow the claim without
strengthening it. Publication dates are recorded and reported so that any
relationship with the training cutoff can be inspected.
