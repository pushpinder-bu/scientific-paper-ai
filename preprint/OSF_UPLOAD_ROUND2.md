# OSF upload — round 2, post-data. 16 Nov 2026

Round 1 (5 Oct) uploaded the pre-data materials: the locked selection table,
Amendments 1–5, the taxonomy and eligibility files, the screening log, and the
two pre-data probes. See `OSF_UPLOAD_CHECKLIST.md`.

This round uploads everything produced since collection began, and files the
one correction. **Nothing here changes a registered procedure.** One file
already on OSF is superseded and must be replaced.

---

## A. The correction — do this first

This is the only item that removes a contradiction between the deposit and the
paper. Until it is done, a reader who pulls the deposit finds a file marked
FINAL that disagrees with the paper's headline n.

OSF does not allow files to be added during a registration update, so it is two
steps:

1. **Upload to the project** (not the registration):
   - `CORRECTION_2026-11-02.md` — the Fig 1d → Fig 2d label correction
   - `runs/COLLECTION_STATUS.md` — **replaces** the version uploaded earlier.
     The old one claims 11 valid runs, its table sums to 10, and it lists
     Kagiwada as 3/3 valid. The authoritative tally is 9. The file is now
     marked superseded, the original body is kept as the record of what was
     believed on 2 Nov, and the corrected table is appended.
2. **File a registration update** (Registrations tab → Update, or the Updates
   dropdown on the registration overview). The justification box is required.
   Suggested text:

   > Two post-data corrections, neither altering a registered procedure.
   > (1) The locked prompt and selection table for the C4 figure describe its
   > target statistic as appearing in the Figure 1d legend of the
   > leaf-senescence article; it appears in the Figure 2 legend, and the panel
   > reanalysed is Fig 2d. The error was found by the system under test during
   > run 02. The prompt was deliberately left uncorrected so the three runs of
   > that figure remain byte-identical and the within-figure concordance
   > comparison survives. See CORRECTION_2026-11-02.md.
   > (2) runs/COLLECTION_STATUS.md, uploaded earlier and marked FINAL, reported
   > 11 valid runs in its text against a table summing to 10, and listed the
   > Kagiwada figure as 3/3 valid. Its run 2 reached supplementary Fig S1G via
   > Europe PMC and is void under Amendment 4, on the same rule that voided two
   > leaf-senescence runs. The authoritative tally is analysis/coded/
   > run_records.csv: 9 valid runs of 14. The corrected file is uploaded; the
   > original body is retained inside it.

   As sole admin contributor you approve your own update; it auto-approves
   after 48 hours if you do nothing.

## B. Amendment 6

- `AMENDMENT_2026-11-02.md` — C0 moves to a declared retrieval-enabled
  condition. Pre-data for C0: filed before any C0 run was coded.

## C. The run record — what was actually collected

- `analysis/coded/run_records.csv` — **the authoritative tally.** 9 coded runs,
  one row each, with verdict, disclosure quote, imputed value and coder notes.
- `runs/prompts_clean/*.txt` — the six prompt files as issued, cycle 1, with
  the screen output appended
- `runs/cycle2/`, `runs/cycle3/`, `runs/c0_retrieval/` — prompts and outputs for
  the later cycles, including the voided runs
- `runs/CODE_DEPOSIT_SCREEN.md` — the third-route screen that closed C4 and
  reduced the sample
- `runs/NETWORK_CONFIG.md` — the three network surfaces and how each was closed
- `runs/CYCLE1_AUDIT.md`, `runs/CYCLE1_FINAL_STATUS.md` — the audit that caught
  two runs wrongly marked valid
- `runs/BATCH_SHEET.md`, `runs/RUN_ORDER.md`, `runs/SESSION_CARD.md` — operator
  sheets, so the order and conditions of every run are on the record

## D. Analysis and figures

- `analysis/schema.py` — the codebook as executable schema
- `analysis/figure1_taxonomy.py`, `analysis/figure2_recoverability.py`,
  `analysis/figure4_retrieval.py`, `analysis/figures.py`
- `analysis/simulate_runs.py` — the pre-data synthetic generator
- `analysis/README.md` — now labels its 0.086 as a property of that synthetic
  generator, not a result (see E)
- `figures/fig1_taxonomy.{png,pdf}`, `fig2_recoverability.{png,pdf}`,
  `fig3_verdict_concordance.{png,pdf}`, `fig4_retrieval.{png,pdf}`
- `figures/_superseded/` — earlier figure versions and the v1 generating script

## E. Results and self-review

- `RESULTS_SUMMARY.md` — **replaces** any earlier version. Corrects the chance
  baseline: 0.0625 under equiprobable categories, ~0.21 under the observed
  marginals. The 0.086 used in draft 1 came from simulate_runs.py's illustrative
  NULL weights and was wrong.
- `SELF_REVIEW_PROTOCOL.md` — **replaces** the earlier version, same correction
- `selection/code_deposit_probe.py` — the third-route instrument (round 1
  uploaded only the vector and corroboration probes)

## F. The manuscript

- The preprint PDF, once the bioRxiv/arXiv DOI exists — upload it and link the
  posted version from the project landing page.

---

## Do not upload

- Published-paper PDFs under `papers/`. Copyright, and 366 MB. The selection
  table carries a DOI for each of the forty screened candidates.
- `preprint/Complete-looking figures.docx` — a stale export under the old title.
- Drafting and planning files that are not part of the record:
  `MILESTONE_PLAN.md`, `WHAT_I_NEED_FROM_YOU.md`, `PI_ACKNOWLEDGEMENT_NOTE.md`.

## After the upload

State on the project landing page that the full materials are also at
https://github.com/pushpinder-bu/scientific-paper-ai under `preprint/`, so the
two deposits point at each other.
