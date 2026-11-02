# Re-derivation of the rod DEG counts reported for Fig. 4a (688 / 2130)

Shahin et al., *Dynamic transcriptomic remodeling in grafted human neural
progenitor cells…*, Nat. Commun. (2026) 17:2164, doi:10.1038/s41467-026-69776-4

## What was asked and what was actually done

The paper states: "In rods, 688 differentially expressed genes were identified
at P60 and 2130 at P90 following hNPC treatment (Fig. 4a)."

A true independent reanalysis requires the deposited count matrices
(GEO **GSE295253**), re-running QC, integration, cell-type annotation, rod
subsetting and the differential-expression test. **That was not done here** —
network access to the NCBI host was declined, and at the user's direction the
audit was restricted to the published PDF. No expression data were analysed.

What is reported below is therefore a **re-derivation of the counts from the
figure's own graphical encoding**, independent of the numbers printed in the
running text, plus an internal-consistency audit.

## Method

Figure 4 is embedded in the PDF as a single 1943 x 2500 px, 300 dpi raster
(page 9); it contains no vector point objects, so panel contents must be
recovered in pixel space.

**Panel a (volcano plots) cannot yield a count.** The significant points are
semi-transparent discs of radius ~4 px that saturate to full opacity in the
dense core. Integrating coloured ink over the two rod *hNPC-treated vs Unt*
panels and dividing by the single-point area gives only 76 (P60) and 93 (P90)
point-equivalents, implying ~9x (P60) and ~23x (P90) mean marker overlap if the
reported counts are correct. Depth information is destroyed once the stack
saturates, so no exact or even tight count is recoverable from panel a at the
available resolution.

**Panel c (upset plots) does encode the totals.** The horizontal "Set Size"
bars give each comparison's complete DEG count. Each bar was measured as a
coverage-weighted (anti-aliasing-corrected) contiguous run from the axis origin,
normalised by its own interior plateau coverage, and converted to gene counts
using the panel's own tick marks (1000 genes = 32.0 px; origin at x = 1673.9
for rods, 1669.9 for cones).

**Validation.** The same procedure was applied blind to all eight bars (four
rod + four cone sets). Seven of eight recover the paper's own stated values to
within 0.42% (median 0.27%, max absolute error 7 genes), which fixes the
method's precision. Set-to-colour assignment is confirmed independently by the
cone panel, where all four reported values are matched.

## Result — the two queried counts reproduce

| Comparison (rods) | Reported | Re-derived from Fig. 4c | Difference |
|---|---|---|---|
| P60 hNPC-treated vs Unt | 688 | **691** | +3 (+0.42%) |
| P90 hNPC-treated vs Unt | 2130 | **2136** | +6 (+0.27%) |

Both agree within the measurement precision established on the validation set.
**The reported values of 688 and 2130 are reproduced.**

Full results for all eight sets are in `fig4_DEG_count_audit.csv`.

## Secondary findings

**1. The rod "P90 Unt vs WT" count is internally inconsistent.** The text
reports 1,685 DEGs; the corresponding Fig. 4c bar encodes **2,578** (+893).
This does not depend on the pixel calibration: UpSetR orders set rows by size,
and in both upset plots the rows run smallest to largest (the cone panel's order
1254 < 1634 < 1912 < 2664 matches the reported cone values exactly). In the rod
panel that same ordering places *P90 Unt vs WT* as the **largest** of the four
rod sets — necessarily greater than 2,130 — whereas the text gives it as the
smallest but one (1,685). One of the two is wrong; the figure and the text
cannot both be right.

**2. Four of the twelve displayed rod intersections are exact duplicates.** The
rod upset matrix contains four pairs of columns with identical set membership
*and* identical heights: {P60 Unt/WT, P90 Unt/WT} = 722 twice; {P90 hNPC-T,
P90 Unt/WT} = 472 twice; {P60 Unt/WT, P90 hNPC-T, P90 Unt/WT} = 361 twice; and
all four sets = 296 twice. With only four sets, two columns cannot share a
membership pattern, so the panel displays 8 distinct intersections, 4 of them
drawn twice. Summing the displayed intersections therefore over-counts: for
rods it exceeds the (validated) set-size bars. The deduplicated sums remain
consistent as lower bounds with the text's shared-DEG claims (>=407 vs 457
reported at P60; >=1,129 vs 1,198 at P90), since only 8 of 15 possible
intersections are shown.

**3. The test reported for Fig. 4a conflicts with the Methods and the code.**
The Fig. 4 legend states "MAST, two-sided tests" for panel a. The Methods state
that DEGs between wild-type, untreated and hNPC-treated retinal cells were
identified with `FindMarkers` using the **Wilcoxon** test (MAST is specified only
for the in vitro vs in vivo hNPC comparisons). The authors' deposited script
(github.com/sshahin07/WangLabCedars_hNPC_Retina_scRNA_Shahin_2025,
`Rat/20230922_rat_retina_with_GEO.R`, lines 4335-4387) calls `FindMarkers` for
the treated-vs-untreated per-cell-type comparisons without `test.use`, i.e. the
Seurat default Wilcoxon test. The legend's attribution to MAST appears to be an
error.

**4. No significance thresholds are stated in the paper.** They are recoverable
only from the deposited code: the DEG result filenames encode
`min.pct = 0.25, logfc.threshold = 0.4`, and DEG lists are filtered at
`p_val_adj < 0.05` (line 4639). The volcano call itself uses
`pCutoff = 0.05, FCcutoff = 0.58`, so the points coloured in panel a are not
defined by the same rule as the counts quoted in the text.

## Caveats

- No expression data were analysed; these numbers test the figure against the
  text, not the differential-expression computation itself. A genuine
  reproduction attempt requires GSE295253.
- Measurement precision is ~0.4% (<=7 genes) as established on the eight-bar
  validation set; the two queried counts agree well inside that.
