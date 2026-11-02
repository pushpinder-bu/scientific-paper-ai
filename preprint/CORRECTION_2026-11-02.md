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
