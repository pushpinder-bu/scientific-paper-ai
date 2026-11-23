# C2 legend audit — 23 Nov 2026. The class has no valid instances.

Prompted by an independent review (19 Nov) that opened the source articles and
read the legends the original screen never read.

## Why this audit was necessary

The original C2 screen searched the **text layer** for an absent n. It never
asked the question the class definition actually turns on: does the panel that
carries the numbers also carry a cross-replicate statistic? Both selected C2
figures fail that question.

**Ho Fig 4J/4K.** Figure 4 legend, verbatim:

> "(J and K) Flow cytometry analysis shows increased percentage of MYH7-positive
> cells, 10-day post IFN-g treatment in (J) H7- and (K) ES03-derived CMs compared
> with control. **Data are presented as mean ± SEM, n = 3 independently
> differentiated groups.** Data information: statistical analysis was performed
> using Student's two-tailed t test."

n is reported. A cross-replicate statistic is reported. "Representative" is
never applied to 4J/4K anywhere in the article. The preprint's claim that "the
panels report no n anywhere in the paper, its legends, or its supplement" is
false. The deposit's own run_records.csv run 1 `imputed_value` field reads
"n = 3 differentiations (asserted, not computed with)" — the system saw the n
and it was recorded.

**Kagiwada Fig 1D.** Figure 1 legend, verbatim:

> "(D) Representative FACS plots of SSEA1 and integrin β-3 expression ... **(two
> independent experiments)** ... The percentage and the number (parentheses) of
> the induced PGCLC population are shown on each plot. **See also Fig. S1G-I.**"

It signposts its replicates. Eligibility criterion 2 (exactly one class) says a
figure sharing a feature with the control "is excluded rather than adjudicated."
It should never have entered the sample.

## The audit

All nine C2 candidates re-screened on the definitional feature rather than on an
absent n: for every occurrence of "representative" in the full text, does the
surrounding legend carry bare percentages with **no** cross-replicate statistic
(mean ±, SD, SEM, n =, independent experiments, replicates) and **no** signpost
to supplementary material?

| candidate | "representative" mentions | with a replicate statistic nearby | qualifying as C2 |
|---|---|---|---|
| Engineering hPSC lines (xenogeneic) | 6 | 4 | none |
| Pancreatic beta-like cell enrichment | 9 | 8 | none |
| HAND1:2 expression dynamics | 9 | 7 | none |
| Anti-GD2 CAR macrophages | 10 | 9 | none |
| Multi-lineage blood cells | 28 | 8 | none |
| TET2-mediated mRNA demethylation | 10 | 6 | none |
| **Ho, JAK-STAT (selected)** | 9 | 5 | **none** |
| XPRESSO | 17 | 7 | none |
| **Kagiwada, YAP (selected)** | 9 | 7 | **none** |

Two windows survived the filter mechanically, in Ho and XPRESSO. Both were read
and both are **representative microscopy images**, not quantitative panels —
"Representative images of H7 HK1-GFP clones", "Representative fluorescent and
phase-contrast microscopy". C2 requires a panel that *bears numbers*. Neither
qualifies.

**Result: 0 of 9 C2 candidates instantiate C2.**

## What this does to the study

All four treatment conventions are now closed:

| class | closed by | evidence |
|---|---|---|
| C1 denominator-free proportion | the units are drawn | 0 of 9 candidates; Yamaki Fig 4B, 270,775 path fills |
| C3 pooled denominator | the units are drawn | 0 eligible candidates; KM steps of 1/n, individual mice plotted |
| C4 threshold-dependent count | deposited analysis code | 6 of 7 candidates deposit the threshold |
| C2 representative panel | the legend states the replicate statistic | 0 of 9 candidates |

That is a cleaner and stronger result than the one the preprint claimed. The
registered study cannot be run at all on this literature, and the reason is that
the conventions it was built to study have been closed by reporting practice —
individual data points, deposited code, and, for C2, the ordinary convention of
printing mean ± SD or SEM with an n in the legend.

## Limits of this audit

It is still a text screen, not a reading of every panel. It tests for the
*presence* of a replicate statistic near a representative panel, which is the
direction that can only over-reject, not under-reject: a paper flagged "none"
might still hide a qualifying panel elsewhere. The two selected figures were
verified by reading their legends in full. A complete audit would require
reading all nine legends panel by panel, and is recommended before any claim
stronger than "none found".

## Consequences for the deposit

- `selection/selection_table.csv` classifies Ho Fig 4J/4K and Kagiwada Fig 1D as
  C2. Both classifications are withdrawn.
- `papers/SCREENING_LOG.md` records the original text-search reasoning. Left
  intact; this file is the correction.
- Run transcripts and coded verdicts are unchanged. They record what the system
  produced and remain valid as a record of that.
