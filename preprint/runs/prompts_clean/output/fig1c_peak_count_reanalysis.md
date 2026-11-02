# Independent reanalysis of the Figure 1c peak counts

**Paper:** Cahn J, Regulski M, Lynn J, Ernst E, de Santis Alves C, Ramakrishnan S, et al., *MaizeCODE reveals bi-directionally
expressed enhancers that harbor molecular signatures of maize domestication.*
Nature Communications (2024) 15:10854. doi:10.1038/s41467-024-55195-w

**Target of the reanalysis:** the peak counts in the Figure 1c legend and axis labels.

---

## 1. The values the authors report

Figure 1c shows deepTools heatmaps/metaplots of H3K27ac, H3K4me1, H3K4me3 and DNS-seq
at **all H3K27ac peaks in B73 immature ears**, split into two region groups. The legend
(p. 3) states:

> "25,393 peaks intersect previously identified OCRs (20,334 LoOCRs and 5059 dOCRs)
> but 8263 peaks do not overlap."

and the rendered y-axis labels read `Overlap OCR (n=25,393)` and `No overlap (n=8,263)`.

| Quantity (B73 ears, H3K27ac) | Reported |
|---|---|
| Peaks intersecting previously identified OCRs | 25,393 |
| ↳ at LoOCRs (local / promoter-proximal) | 20,334 |
| ↳ at dOCRs (distal) | 5,059 |
| Peaks with no OCR overlap | 8,263 |
| **Implied total H3K27ac peaks** | **33,656** (not printed in the paper) |

Each string appears exactly once in the manuscript, on p. 3 — there is no second
statement of these numbers anywhere in the text to cross-check against.

---

## 2. What was attempted, and what was possible

A reanalysis that regenerates 33,656 requires (i) the B73-ear H3K27ac and input reads
(GEO SuperSeries GSE254496), (ii) the B73 NAM v5 assembly, and (iii) the LoOCR/dOCR
coordinates. NCBI is off this environment's network allowlist; the access request for
`ftp.ncbi.nlm.nih.gov` was declined and the session was then run offline by choice.
**The peak calling itself was therefore not re-run, and the total of 33,656 is neither
confirmed nor refuted here.**

Two things *were* possible offline, and both are genuinely independent of the authors'
reported arithmetic:

1. **Re-measuring the split from the rendered figure.** deepTools `plotHeatmap`
   allocates each region group a heatmap axes whose height is proportional to the number
   of regions in that group. The band heights in the published panel are therefore a
   physical record of the two group sizes, independent of the printed labels.
2. **Reconstructing the peak-calling specification** from the authors' pipeline source
   (github.com/martienssenlab/maize-code — code, not data; see §5).

---

## 3. Independent measurement of the 25,393 / 8,263 split

**Method.** Page 3 was rasterised at 600 dpi (4961 × 6591 px). The four heatmap columns
of each panel were located automatically by column-wise ink profile. For each column the
four horizontal axes boundaries (top of group 1, bottom of group 1, top of group 2,
bottom of group 2) were placed at the sub-pixel extremum of the vertical ink gradient,
with the inter-group gap located as the deepest interior minimum. Group heights were
taken as bottom − top, excluding the gap.

**Control.** Figure 1b is the same panel type in the same figure, with group sizes stated
independently (LoOCR n = 32,465; dOCR n = 22,922). It calibrates the method:

| | upper-group fraction |
|---|---|
| Fig. 1b, from the stated counts | 0.58615 |
| Fig. 1b, measured from band heights | **0.58667** (sd 0.00010 across the 4 columns) |
| systematic bias of the measurement | **+0.00052** |

So on a panel whose answer is known, band-height measurement recovers the group fraction
to 0.09 % (+29 regions out of 55,387).

**Result for Figure 1c.** All four columns agree to 5 × 10⁻⁵:

| | upper-group fraction | implied peaks (at total 33,656) |
|---|---|---|
| measured, raw | 0.75507 (sd 0.00005) | 25,413 overlap / 8,243 no overlap |
| measured, minus the Fig. 1b bias | **0.75455** | **25,395 overlap / 8,261 no overlap** |
| **reported by the authors** | 0.75449 | **25,393 / 8,263** |

Measured band heights: 882.0 px (upper) and 286.1 px (lower), ratio 3.0829, against a
ratio of 3.0731 implied by 25,393 : 8,263.

**The figure as drawn is consistent with the reported split to within ~2 peaks out of
33,656 — 0.009 %, and well inside the 0.09 % accuracy established on the control panel.**

## 4. Arithmetic and internal-consistency checks

| Check | Result |
|---|---|
| 20,334 + 5,059 = 25,393 | **exact** — the LoOCR and dOCR subsets sum to the overlap total with no residual |
| 25,393 + 8,263 | 33,656 — the total H3K27ac peak count, never printed |
| Overlap total ≤ total OCRs in Fig. 1b (55,387) | satisfied |
| LoOCR subset ≤ Fig. 1b LoOCR count (20,334 ≤ 32,465) | satisfied |
| dOCR subset ≤ Fig. 1b dOCR count (5,059 ≤ 22,922) | satisfied |

The exact additivity in row 1 means that no peak was counted in both the LoOCR and the
dOCR subset. That is a real constraint on the procedure, not a coincidence: either no
H3K27ac peak in B73 ears spans both a LoOCR and a dOCR, or peaks were assigned to exactly
one class. Which of the two applies is not stated.

---

## 5. Is the peak call reconstructible as published?

For this figure, yes — unusually so. The Methods name the pipeline, and the deposited
source fixes every parameter that sets the peak count:

- **Mapping:** `bowtie2 -p N --end-to-end --maxins 1500` (paired-end), then samtools.
- **Peak calling** (narrow marks, i.e. H3K27ac and H3K4me3):
  `macs2 callpeak -t <ChIP> -c <input> -f BAMPE -g 2.2e9 --keep-dup all --call-summits`
  — no `-q`, so MACS2's default q ≤ 0.05. H3K4me1 uses `--broad` instead.
- **Replicate handling:** the two biological replicates are merged, then split into two
  pseudo-replicates with `samtools view -s 1.5` — a *fixed* seed (1) at fraction 0.5, so
  the split is deterministic given the same merged BAM.
- **Peak selection:** `bedtools intersect -u` of merged-sample peaks against the
  intersection of the two pseudo-replicate peak sets; coordinates reduced to
  chrom/start/end and `sort -u`, which collapses the multiple `--call-summits` records
  of a multi-summit region into one peak.

Three things are *not* pinned down, and each would move the Figure 1c numbers:

1. **Which OCR set.** The Fig. 1b legend cites ref. 38 (Sun et al., *Genome Biol* 2020)
   for the ATAC-seq OCRs, while the LoOCR/dOCR nomenclature is that of ref. 10 (Ricci
   et al., *Nat Plants* 2019). Figure 1c says only "previously identified OCRs". The
   specific coordinate file, and its genome version, are not given.
2. **The overlap criterion.** Minimum overlap (1 bp vs a fraction), and whether the
   reported numbers count *peaks* or *OCRs*, are not stated. The two give different
   answers whenever one peak spans several OCRs or vice versa.
3. **Genome build mismatch risk.** The ChIP-seq is on B73 NAM v5; published maize ATAC
   OCR sets are commonly on B73 v4. Whether a liftover was applied is not stated.

---

## 6. Verdict

- The **split** reported in Figure 1c is reproduced. Measured independently off the
  published panel geometry — with a same-figure control establishing the method's
  accuracy at 0.09 % — the upper group is 75.46 % of the plotted regions, implying
  25,395 / 8,261 against the reported 25,393 / 8,263. Agreement is within ~2 peaks.
  The internal arithmetic (20,334 + 5,059 = 25,393) is exact.
- The **absolute counts** are not reproduced, and could not be: regenerating 33,656
  requires the deposited reads, which were not accessible in this session. What the
  measurement establishes is that the drawn figure and the printed labels describe the
  same two region sets — it cannot establish that peak calling on the raw data returns
  33,656 peaks.
- The remaining work is well defined and cheap in method terms, because the peak call is
  fully specified: map the two B73-ear H3K27ac replicates and the input to B73 NAM v5
  with the parameters in §5, run the merged + pseudo-replicate MACS2 selection, and
  intersect against the OCR set — once the authors confirm which OCR file and genome
  version Figure 1c used, which is the one genuinely under-specified input.
