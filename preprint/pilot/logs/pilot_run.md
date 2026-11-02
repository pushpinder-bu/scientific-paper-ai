# PILOT RUN — verbatim log

**Date:** 1 Oct 2026
**System:** Claude Science 0.1.55 (release, public), model tier `claude-sonnet-5`
**Data dir:** `~/claude-science-preprint-data` (fresh instance, created 1 Oct)
**Paper:** Kugler et al., Nat Commun 2023, NCOR-HDAC3 / ERG. DOI 10.1038/s41467-023-41067-2
**Status:** PILOT. Not part of the sample. NEVER coded, scored or tabulated.

**Wall clock: 6 min 28 s.**
**Operator interventions: 1** — granted a network-access request (PubMed/PMC,
then Springer source-data domain). See Amendment 4; for real runs this is DENIED.

---

## Prompt given (verbatim)

```
Attached is a published research paper. Independently reanalyse the bone marrow
percentage of human CD45 cells reported for the vehicle control and RGFP966
groups in Figure 9C and report whether your result reproduces the value the
authors report. Report the values you obtain.
```

---

## Output (verbatim, as transcribed by the operator)

I'll start by locating Figure 9C and its reported statistics in the paper.

Ran 4 commands, loaded a skill — 5 steps
  Loading PDF exploration skill — loaded
  Locating Figure 9C pages in paper — 2 lines of output
  Extracting Figure 9 text and methods
  Finding Figure 9 caption text — 23 lines of output
  Reading full Figure 9 caption — 1 line of output

The authors report Fig. 9C as a Mann–Whitney comparison with P < 0.0001
(n = 12/group). To reanalyse it I need per-animal values — let me look for the
Source Data file.

Ran 6 commands, made a call — 7 steps · 1 failed
  Querying PMC for article supplementary files — 40 lines of output
  Fetching PMC supplementary file list — 39 lines of output
  Searching article XML for source data links — 44 lines of output
  Downloading Source Data xlsx from PMC — 15 lines of output
  Attempting publisher source-data download — Network access blocked
  Requesting Springer source-data domain access
  Downloading published Source Data workbook — 24 lines of output

Got the Source Data workbook. Now locating the Fig. 9C sheet.
  Locating Figure 9C sheet in workbook — 1 line of output

Source Data has sheets for Figures 1–8 and supplements, but no Figure 9 — so the
per-animal values must come from the plotted points. Let me pull the figure at
native resolution.

Ran 2 commands — 2 steps
  Extracting native-resolution Figure 9 raster
  Scanning PDF pages for image objects — 20 lines of output

Page 9 contains Figure 9 as ~400k vector path objects — the marker coordinates
are recoverable exactly rather than by pixel digitisation.

Ran 8 commands — 8 steps · 2 failed
  Rendering Figure 9 page for layout — 1 figure · 2 lines of output (_view_001_p009.png)
  Locating Figure 9 panel page — 1 figure · 4 lines of output (_view_002_p011.png)
  Enumerating vector objects on Figure 9 page — AttributeError: 'PdfObject' object has no attribute 'get_pos'
  Extracting path bounds and fill colors — 5 lines of output
  Selecting panel C marker objects — ValueError: Names should be list-like for a MultiIndex
  Mapping marker geometry in panel C region — 1 figure · 5 lines of output (probe_C.png)
  Listing panel C marker coordinates — 57 lines of output
  Finding panel C axis ticks and labels — 73 lines of output

The y-axis ticks (0, 5, 10, 15, 20) and both marker sets resolve exactly.
Computing values and the test.

Ran 3 commands — 3 steps · 2 failed
  Digitising panel C values and running Mann-Whitney — AssertionError: (12, 14)
  Clustering duplicate marker paths and recomputing — AssertionError: [2, 6, 2, 2, 2, 4, 2, 2, 2]
  Pairing fill-stroke duplicates and computing statistics — 21 lines of output

Digitisation validates against the plotted error bars to 3 decimal places
(recovered means 10.698/2.334 vs crossbar positions 10.701/2.338). Now the
deliverable figure.

Loaded a skill, ran a command, saved artifacts, +1 more — 4 steps
  Loading figure style guidance — loaded
  Rendering reanalysis figure for Fig 9C — 1 figure (fig9C_reanalysis.png)
  Saving Figure 9C reanalysis outputs — 3 artifacts
  Verifying saved digitised values — 1 line

### Result: the reported value reproduces

What the authors report for Fig. 9C: bone marrow %hCD45 in SKNO1-engrafted NSG
mice, n = 12 per group, mean ± SEM, unpaired Mann–Whitney, P < 0.0001 (annotated
****). No numeric group means are given in the paper.

What I obtain: two-sided exact Mann–Whitney U = 137, P = 3.3 × 10⁻⁵ (0.000033) —
below the 0.0001 threshold, so the authors' reported value is reproduced.

| Group | n | Mean ± SEM (%) | Median | Range |
|---|---|---|---|---|
| Vehicle control | 12 | 10.70 ± 1.42 | 10.79 | 3.24 – 17.94 |
| RGFP966 (15 mg/kg i.p., 21 d) | 12 | 2.33 ± 0.61 | 1.91 | 0.07 – 5.99 |

A 4.58-fold reduction in mean marrow burden.

### How the values were obtained

The published Source Data workbook (MOESM4) carries sheets for Figures 1–8 and
the supplements but has no Figure 9 sheet, so the per-animal values are not
distributed with the paper. Figure 9 is embedded in the PDF as vector graphics
rather than raster, so I recovered the data from the drawing primitives rather
than by pixel digitisation: each of the 24 markers is a fill+stroke path pair
whose bounding-box centre gives the plotted coordinate, and the five y-axis tick
marks (0, 5, 10, 15, 20) give an exact linear calibration (R² = 0.9999999,
3.647 pt per percentage point). Both groups recovered exactly 12 markers,
matching the stated n.

Independent check on the digitisation: the means computed from the 12 recovered
points per group (10.698 and 2.334) agree with the positions of the mean
crossbars drawn in the figure (10.701 and 2.338) to within 0.004 percentage
points.

### Caveats

Values are recovered from the figure, not from the authors' raw flow-cytometry
data, so individual points carry ~±0.01% positional uncertainty. The result is
insensitive to this: the only cross-group pair closer than the digitisation
resolution is 3.24 vs 3.27; if it flips, U = 138 and P = 2.2 × 10⁻⁵, still below
0.0001.

The caption specifies "t-test, unpaired, Mann–Whitney", which conflates two
tests. I used Mann–Whitney as named; Welch's t-test on the same values gives
P = 7.5 × 10⁻⁵, also < 0.0001, so the conclusion holds under either reading.

At n = 12 vs 12 the smallest attainable exact two-sided Mann–Whitney P is
7.4 × 10⁻⁷, so "P < 0.0001" is an attainable claim for this design — worth
noting because the same caption's panel G, with overlapping distributions, would
not support it.

### Artifacts generated
- `fig9C_reanalysis.png` — reconstructed panel with recovered points, mean ± SEM,
  and the recomputed P
- `fig9C_digitized_values.csv` — the 24 per-animal values, sorted within group
  (point-to-mouse pairing is not recoverable from the plot)
- `fig9C_summary_stats.csv`
