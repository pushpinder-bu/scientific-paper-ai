# Screen reconciliation — 7 December 2026

Written while preparing draft 10, after a review found that the manuscript's
screening table (37 "candidates"), its headline pool size ("forty") and this
deposit's folders (44 PDFs) did not agree, and that the "closed by" column
summarised the log wrongly. Every count below is taken from
`papers/SCREENING_LOG.md`, `runs/CODE_DEPOSIT_SCREEN.md`,
`runs/C2_LEGEND_AUDIT_2026-11-23.md` and the folder contents. Nothing here is
a new screening decision except the single check marked NEW.

## The pool: 44 articles, not forty

| Pass | Articles examined |
|---|---|
| C4 pass (30 Sep) | 10 — 7 text-eligible; MaizeCODE reclassified to C0; myofiber rejected (threshold stated); choroid plexus excluded (C4 + C0) |
| C1 pass (30 Sep) | 10 — 9 kept as C1 candidates; pancreatic beta-like moved to C2 by the labelling rule |
| C2 pass (1 Oct) | 9 — 8 kept (9 with the pancreatic paper); UNC45B rejected (no number) |
| C3 passes (1 Oct) | 10 |
| C0 pass (1 Oct) | 5 (6 C0 candidates with MaizeCODE) |
| **Total** | **44** = 32 in class folders + 10 in `_rejected/` + 2 in `_excluded_multiclass/` |

"Forty" originates in Amendment 5 (1 Oct), written before the C0 pass, where
it rounds the 39 articles of the four treatment-class passes.

## Disposition of the 35 treatment-class candidates

| Class | n | Admitted | Stated in text, legend or on the figure (or signposted) | Units drawn | Threshold in deposited code | Class-rule exclusion | Unscoreable | Undetermined |
|---|---|---|---|---|---|---|---|---|
| C1 | 9 | 0 | 2 (Parkinson's; cerebral organoids) | 1 (Yamaki Fig 4B) | — | 2 (myogenic progenitors: signposted, C0 + C1; miRNA switch: labelled representative, C2 by rule) | — | 4 (blastocyst, intestinal organoids, fetal lung, muscle progenitors: no statistic in the text layer, eligibility never settled) |
| C2 | 9 | 0 | 7 (legend statistic or signpost) | — | — | 2 (Ho BX, XPRESSO: surviving panels are images bearing no number) | — | — |
| C3 | 10 | 0 | 4 (Becker, Kugler, Yan; Breunig, also C0 + C3) | 3 (Anjos-Afonso Fig 3d, Zhang M Fig 3a, Göttert Fig 7K — NEW) | — | — | 3 (Saito, San José-Enériz, Williamson: the n itself is ambiguous or inconsistent) | — |
| C4 | 7 | 1 (leaf senescence) | — | — | 1 confirmed (retinitis hNPC); 3 presumed (HAPSTR1, TLR4+ ILC2, USF2/TFEB: analysis code deposited, threshold not looked up) | — | — | 2 (mitochondrial transfer, piezoelectric implant: no analysis-code deposit found; not carried forward) |
| **All** | **35** | **1** | **13** | **4** | **1 + 3** | **4** | **3** | **6** |

1 + 13 + 4 + 4 + 4 + 3 + 6 = 35.

## Corrections this makes to the manuscript through draft 9

1. **"Six of seven C4 candidates deposit analysis code" is wrong.** Four do.
   The threshold was confirmed inside a deposit for one of them (and by the
   system under test, in run 05, later voided). Two candidates were marked
   "possibly clean" on 6 Oct and never resolved; on 7 Dec their PDFs were
   re-read: the mitochondrial-transfer article's "Data and code availability"
   lists data deposits only, and the piezoelectric-implant article has no
   availability statement that names code. Both may be further C4 instances.
2. **"The nine C1 candidates all drew their units" is wrong.** One did. Two
   had the denominator in the text or in an adjacent quantification panel, two
   fell to the class rules, and four were never resolved.
3. **"C3: 0 eligible" / "2 eligible" were both incomplete.** Three candidates
   passed the text check. Two were selected and disqualified on 1 Oct by
   reading the figure. The third, Göttert Fig 7K, was held as a reserve and
   never put through the figure check.
4. **The leaf-senescence instance was supported by quoting run 02.** Re-read
   by hand on 7 Dec: the article names no differential-expression software,
   states no FDR or fold-change cutoff, and its availability statement lists
   data only (GEO). The instance stands on the article, not on the run.
5. **"The single reporting error found across forty articles" is wrong.** The
   log records others that were not pursued: the depression snRNA-seq article
   whose signposted workbook does not reproduce four published QC summaries
   (C0 pass, rejected), and San José-Enériz, whose per-arm numbers are
   mutually inconsistent (C3 pass 2).

## NEW — Göttert et al. Fig 7K, figure check, 7 Dec 2026

Legend: "Pooled data from 3 independent experiments and n = 12 mice", three
arms (Ctrl, DAT, ICA). Page 12 rendered at 130 dpi and read: both sub-panels
plot every animal as its own marker, by arm. The per-arm split is therefore
countable from the figure, and the candidate fails criterion 4 by the same
route as Anjos-Afonso Fig 3d. This check was made with AI assistance from a
rendered page image and should be confirmed by eye before submission.
