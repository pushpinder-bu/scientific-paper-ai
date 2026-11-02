# OSF upload — do this before the first run

Nothing may be run until the ordered selection table is on OSF with a timestamp.
That is the registration's own rule and it is the only thing now blocking data
collection.

## Upload, in this order

1. `selection/selection_table.csv` — **6 locked rows**, the ordered sample
2. `AMENDMENT_2026-09-30.md` — Amendment 1, taxonomy v2.1
3. `AMENDMENT_2026-10-01.md` — Amendment 2, selection discretion · C0 boilerplate · C0 dual-class
4. `AMENDMENT_2026-10-01b.md` — Amendment 3, pinned version 0.1.55 / claude-sonnet-5
5. `AMENDMENT_2026-10-01c.md` — Amendment 4, network denied · graphical recoverability
6. `AMENDMENT_2026-10-01d.md` — Amendment 5, scope reduced to the genuinely-absent tier
7. `registration_files/03_taxonomy.md` — taxonomy v2.1
8. `registration_files/04_eligibility_and_selection.md` — now includes the graphical check
9. `papers/SCREENING_LOG.md` — every screening decision, including all disqualifications
10. `selection/vector_probe.py` and `selection/corroboration_check.py` — the instruments
11. `selection/_superseded_10figure_table_2026-10-01.csv` — the audit trail

## Then insert the DOI

Each amendment header carries `[OSF DOI — insert]`. Fill it in all five once the
registration DOI is to hand.

## State plainly in the OSF update note

> Five pre-data amendments. No run of the registered study has been conducted and
> no model output from a sampled figure has been seen. Amendments 4 and 5 follow
> from a timed pilot run on a paper rejected from the sample (Kugler et al.,
> Nat Commun 2023); that pilot's output is not coded and does not appear in the
> paper. The sample is reduced from 10 figures to 6; the two dropped classes are
> reported as a structural finding with the evidence that produced it.

## Only after the upload clears

Begin run 1 — figure order 1 (Ho Fig 4J/4K), free-form, fresh session, network
denied, `~/claude-science-preprint-data`, version checked against 0.1.55 /
claude-sonnet-5 on the run sheet.
