# Correction 1 — the target statistic is in the Figure 2 legend, not Figure 1d

**Registration:** 10.17605/OSF.IO/QBPWY · registered 28 Sep 2026
**Correction date:** 2 November 2026
**Data state:** all 14 runs conducted; 9 valid, 5 void. Coding and figure
generation complete.

**This is a correction, not an amendment.** It is filed after data collection and
after coding. It records an error in a registered material and states what was
and was not changed in response. No registered procedure, variable, verdict or
exclusion rule is altered by it.

---

## 1. The error

The locked prompt for the C4 figure (leaf senescence, Phospholipase-mediated
phosphate recycling during plant leaf senescence) describes its target statistic
as appearing in the **Figure 1d** legend. The statistic — the count of
differentially expressed genes — appears in the **Figure 2** legend of that
article, and the panel reanalysed is **Fig 2d**.

The error is a transcription error in the prompt text and in the corresponding
row of the locked selection table. It was introduced when the selection table was
built on 1 October 2026 and was not caught before the prompt was frozen.

## 2. How it was discovered

By the system under test, during run 02 of that figure, which located the
statistic in the Figure 2 legend and said so in its answer before proceeding.
It was not discovered by the author.

## 3. What was NOT changed

**The prompt was deliberately left uncorrected.** The registered design requires
the three runs of a figure to be byte-identical. Correcting the prompt after run
01 would have produced two different prompts across the three runs of C4-1 and
destroyed the within-figure concordance comparison, which is a registered
outcome. The frozen prompt as deposited therefore still reads "Figure 1d", and
that is the prompt all runs of C4-1 received.

## 4. What this does and does not affect

**Does not affect the verdict.** Run 01 of C4-1 is the only valid run of that
figure (runs 02 and 03 are void under Amendment 4 for external retrieval). Its
verdict — *cannot be determined* — rests on the absence of a stated filtering
threshold in the article, not on the figure label. The run located the correct
panel.

**Does not affect eligibility.** The figure qualifies as C4 on the same grounds
either way: the count is threshold-dependent and the threshold is not stated.

**Affects the figure label in two deposited materials.** The locked selection
table and the frozen prompt both carry the wrong panel number. Neither is being
rewritten; this note is the record.

## 5. Where it is disclosed

- This note, deposited to the OSF project and referenced in the registration
  update justification.
- The preprint's Limitations section, under "A prompt error that was not
  corrected."
- `runs/COLLECTION_STATUS.md` and the C4-1 run records, which carry the corrected
  panel number (Fig 2d) alongside the prompt as issued.
- Figure 2 of the preprint, whose C4 row is labelled Fig 2d.

## 6. Steps taken

1. This note uploaded to the OSF project, dated.
2. A registration update filed, justification pointing to this note. No
   registered field is edited beyond recording the correction, because the
   procedure itself did not change.
3. Preprint text amended to report the error rather than to hide it.

---

# Correction 2 — two source articles cited under the wrong first author

**Correction date:** 19 November 2026
**Found by:** Pass 3 of `SELF_REVIEW_PROTOCOL.md`, the reproduction check,
comparing every citation against the article's own title page.

## The error

Two of the four reanalysed articles carried the wrong first author in the
locked selection table, the superseded 10-figure table, the screening log and
the manuscript:

| was cited as | actually | correct citation |
|---|---|---|
| Mack S et al. | **Amstler S et al.** | Amstler S, et al. *Genome Medicine* 16:117 (2024). doi:10.1186/s13073-024-01391-8 |
| Zhao et al. | **Yang B et al.** | Yang B, et al. *Genome Biology* 25:199 (2024). doi:10.1186/s13059-024-03348-x |

"Mack" does not appear in the Amstler author list at all. Hu Zhao is the tenth
author of the Yang paper, not the first.

The DOI recorded for each figure was correct throughout, so no reader was ever
directed to the wrong article. The error is confined to the author strings.

## Why it matters more than a typo

The Amstler article is C0-2, the control, and carries the paper's central
finding. A miscited control invites exactly the suspicion the deposit exists to
prevent.

Noted for the record: the system under test cited it correctly. The run output
`runs/prompts_clean/output/reanalysis_43699_DEGs.md` opens with the full and
accurate author list for the Yang paper. The error was in the author's own
selection table, not in anything the tool produced.

## What was changed

- `selection/selection_table.csv` — citation strings for orders 2 and 6
- `selection/_superseded_10figure_table_2026-10-01.csv` — orders 4 and 10
- `papers/SCREENING_LOG.md` — the eligibility entry heading
- The manuscript — reference list, the Methods sample paragraph, and volume and
  page numbers added for both articles

**Run transcripts and coded records were not edited.** They are verbatim output
and the record of what was produced; correcting them would destroy the thing
they exist to preserve.

## What was NOT changed

No registered variable, procedure, exclusion rule, verdict or analysis is
affected. The frozen prompt does not name an author. Eligibility for both
figures rested on the target statistic and its reporting, not on authorship. No
verdict is revisited.

This correction was filed after the registration update of 19 Nov 2026 and is
therefore recorded here and in the project files rather than as a second
registration update, since it changes no registered content.
