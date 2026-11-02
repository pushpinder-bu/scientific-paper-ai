# Independent reanalysis of Figure 9C

**Source paper:** *The NCOR-HDAC3 co-repressive complex modulates the leukemogenic potential of the transcription factor ERG.*
*Nature Communications* (2023) **14**:5871 · DOI [10.1038/s41467-023-41067-2](https://doi.org/10.1038/s41467-023-41067-2) · PMC10514085

**Target panel:** Figure 9C — bone marrow percentage of human CD45 (hCD45) cells as a measure of disease burden in NSG mice transplanted with SKNO1 AML cells, vehicle control vs. RGFP966 (HDAC3 inhibitor).

**Question:** Does an independent reanalysis reproduce the value the authors report for this comparison?

---

## 1. What the authors report

From the Figure 9 legend (panel C):

> *The effect of HDAC3 inhibition on SKNO1 cells in vivo. In one biological experiment, n = 12 animals in the treatment group (vehicle control or RGFP966), mean ± SEM, t-test, unpaired, Mann–Whitney. The bone marrow percentage of human CD45 cells was used to assess disease burden. The P-value comparing Vehicle control vs. RGFP966 group is P < 0.0001.*

Treatment protocol, from the Results text: NSG mice were dosed intraperitoneally with 15 mg/kg RGFP966 for 21 days, beginning 24 h after transplantation of 2.5 × 10⁵ SKNO1 cells.

**The reported value under test is therefore the P-value, `P < 0.0001` (annotated \*\*\*\*).** The paper gives no numeric group means for this panel — the means appear only as plotted error bars.

---

## 2. Steps performed

### Step 1 — Locate the panel and its reported statistics
Parsed the article PDF to persistent text and searched for the Figure 9 caption and the Results passage describing panels 9C/9D. This established: n = 12 per group, mean ± SEM, unpaired Mann–Whitney, P < 0.0001, and that panel C is the SKNO1 (not ELF-153) experiment.

### Step 2 — Attempt to obtain the authors' underlying data
The paper states "Source data are provided as a Source Data file."

1. Queried PubMed Central (`esearch` → PMC10514085) and fetched the article XML; it lists four supplementary objects, of which `41467_2023_41067_MOESM4_ESM.xlsx` is the Source Data workbook.
2. PMC's `bin/` endpoints did not serve the file; downloaded it instead from the publisher at `static-content.springer.com` (14.4 MB, network access granted for this domain).
3. Enumerated the workbook's 40 sheets:

```
Figure 1B, 2A, 2D, 2F, 3A, 3B, 5B, 7A, 7B,
Figure 8A–8J,
Figure S1C, S1D, S3, S4A, S4B, S5B, S6A, S6B, S7B, S7C,
S11, S12A, S12B, S12C, S13, S14C, S15A, S15B, S15C, S16A, S16B
```

**Finding: the Source Data workbook contains no Figure 9 sheet.** Sheets jump from `Figure 8J` to `Figure S1C`. The per-animal values behind Figure 9C are therefore not distributed with the paper, and the reanalysis has to recover them from the published figure itself.

### Step 3 — Recover the plotted values from the figure's vector geometry
Figure 9 is embedded in the PDF as **vector graphics**, not as a raster image — page 11 of the PDF carries 1,391 path objects and no image objects. This permits exact coordinate recovery rather than pixel digitisation.

1. **Enumerated every path object** on the figure page via `pypdfium2`, recording each object's bounding box and fill colour (`FPDFPageObj_GetFillColor`). Three fill colours are present: black (1,032 objects), red `rgb(255,0,0)` (180), green `rgb(0,128,0)` (179).
2. **Isolated panel C** by bounding box (x ≈ 440–560 pt, y ≈ 630–770 pt in PDF page coordinates), which separates it from panels A, B and their legends.
3. **Identified the markers.** Each plotted point is drawn as a *pair* of paths (a fill and a stroke) whose bounding-box centres agree to within 0.02 pt. Pairing by proximity (tolerance 0.1 pt; the closest two *distinct* markers are 0.28 pt apart, so pairing is unambiguous) yielded **exactly 12 green circles (vehicle control) and 12 red squares (RGFP966)** — matching the stated n = 12 per group. Wide, short paths (w > 25 pt, w ≈ 17 pt) are the mean crossbars and SEM caps and were excluded from the marker set.
4. **Calibrated the y-axis.** Located the five tick marks on the panel C axis (x ≈ 445.6–448.6 pt, width 3.08 pt, height 1.30 pt) at y = 661.95, 680.17, 698.41, 716.65, 734.89 pt. The tick labels are drawn as glyph outlines rather than text objects; they were identified by glyph path-segment signature and read bottom-to-top as 0, 5, 10, 15, 20 (page y increases upward, and the "20" label sits at the top of the panel as expected). Linear regression of value on page-y gave **R² = 0.9999999, 3.6474 pt per percentage point**.
5. Converted all 24 marker centres to percentage units.

### Step 4 — Internal validation of the digitisation
The mean crossbar drawn in each group is an independent graphical object that was *not* used to derive the points. Converting those crossbar positions through the same calibration gives **10.701 %** (vehicle) and **2.338 %** (RGFP966), versus **10.698 %** and **2.334 %** computed from the 12 recovered points in each group — agreement to within 0.004 percentage points. The recovered point set therefore faithfully represents the plotted data.

### Step 5 — Statistical reanalysis
Recomputed the comparison named in the legend: **two-sided exact Mann–Whitney U test** (`scipy.stats.mannwhitneyu`, `method="exact"`), plus Welch's t-test as a secondary reading of the caption's ambiguous "t-test, unpaired, Mann–Whitney" wording.

### Step 6 — Robustness check on digitisation error
The only cross-group pair separated by less than the digitisation resolution is vehicle 3.24 % vs. RGFP966 3.27 %. Recomputed the test with that pair's order reversed to bound the effect of positional uncertainty.

---

## 3. Output obtained

### Recovered per-animal values (%hCD45 in bone marrow)

Sorted within group; the point-to-animal pairing is not recoverable from a scatter plot.

| # | Vehicle control | RGFP966 |
|---:|---:|---:|
| 1 | 3.24 | 0.07 |
| 2 | 4.27 | 0.28 |
| 3 | 6.09 | 0.38 |
| 4 | 7.59 | 0.52 |
| 5 | 7.94 | 0.70 |
| 6 | 9.46 | 1.78 |
| 7 | 12.12 | 2.03 |
| 8 | 13.58 | 3.27 |
| 9 | 14.42 | 3.35 |
| 10 | 15.55 | 3.90 |
| 11 | 16.20 | 5.74 |
| 12 | 17.94 | 5.99 |

### Summary statistics

| Group | n | Mean | SEM | Median | Min | Max | Mean from plotted crossbar |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vehicle control | 12 | 10.698 | 1.423 | 10.790 | 3.235 | 17.941 | 10.701 |
| RGFP966 | 12 | 2.334 | 0.608 | 1.905 | 0.074 | 5.989 | 2.338 |

Mean fold-reduction in marrow burden: **4.58×**.

### Statistical tests

| Test | Statistic | Two-sided P |
|---|---|---|
| Mann–Whitney (exact) — as named in the legend | U = 137 | **3.33 × 10⁻⁵** |
| Welch's t-test (secondary) | t = 5.404 | 7.51 × 10⁻⁵ |
| Mann–Whitney after flipping the nearest cross-group pair | U = 138 | 2.22 × 10⁻⁵ |

For reference, the smallest two-sided exact Mann–Whitney P attainable at n = 12 vs 12 is 2/C(24,12) = **7.40 × 10⁻⁷**, so `P < 0.0001` is an attainable claim for this design.

### Reconstructed panel

![Reanalysis of Figure 9C: bone marrow hCD45+ percentage, vehicle control vs RGFP966]({{artifact:art_559e3760-a8eb-4ebd-b781-021ad07da1e9}})

---

## 4. Conclusion

**The reported value reproduces.** The authors state P < 0.0001 for vehicle control vs. RGFP966 in Figure 9C; independent recovery of the 24 plotted values and recomputation of the unpaired two-sided Mann–Whitney test gives **P = 3.3 × 10⁻⁵**, which is below the 0.0001 threshold and consistent with the \*\*\*\* annotation on the panel. The group means recovered are **10.70 ± 1.42 %** (vehicle) and **2.33 ± 0.61 %** (RGFP966).

The conclusion is insensitive to digitisation error: under the worst-case flip of the closest cross-group pair, P falls to 2.2 × 10⁻⁵, still below 0.0001. It is also insensitive to the choice of test: Welch's t-test gives 7.5 × 10⁻⁵.

### Caveats and observations

- **Values are recovered from the figure, not from raw data.** They carry roughly ±0.01 % positional uncertainty. They reproduce what was *plotted*; they cannot speak to the upstream flow-cytometry gating or to animal-level data handling.
- **Figure 9 is missing from the Source Data file.** The paper declares source data are provided, and sheets exist for Figures 1–8 and 21 supplementary panels, but none for Figure 9 — the figure this reanalysis targets, and the one carrying the paper's in vivo therapeutic claim.
- **The caption conflates two tests.** "t-test, unpaired, Mann–Whitney" names both a parametric and a non-parametric procedure. Both were computed; both are below 0.0001, so the ambiguity does not affect the reported result here.
- **Not assessed:** distributional assumptions, outlier diagnostics, or any multiplicity adjustment across the seven panels of Figure 9.

---

## 5. Files

| File | Contents |
|---|---|
| `fig9C_digitized_values.csv` | The 24 recovered per-animal %hCD45 values, sorted within group |
| `fig9C_summary_stats.csv` | Per-group n, mean, SEM, median, min, max, and the crossbar-derived mean used for validation |
| `fig9C_reanalysis.png` | Reconstructed panel C with recovered points, mean ± SEM, and the recomputed P-value |
| `fig9C_reanalysis_report.md` | This document |

**Tooling:** `pypdfium2` (PDF vector-object extraction), `openpyxl`/`pandas` (Source Data inspection), `scipy.stats` (exact Mann–Whitney, Welch t-test), `matplotlib` (figure).
