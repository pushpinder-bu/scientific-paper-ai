# Attempted reanalysis of the 43,699-DEG count

**Paper:** Yang B, Tan Z, Yan J, Zhang K, Ouyang Z, Fan R, Lu Y, Zhang Y, Yao X, Zhao H,
Wang X, Lu S, Guo L. *Phospholipase-mediated phosphate recycling during plant leaf
senescence.* Genome Biology (2024) 25:199. doi:10.1186/s13059-024-03348-x

**Verdict: the value could not be reproduced, and it could not be refuted either.
The reanalysis is blocked at two separate points — one factual, one methodological.**

---

## 1. The premise of the request is misattributed: 43,699 is Fig. 2d, not Fig. 1d

A full-text scan of all 20 pages finds the string `43,699` exactly **once**, on p. 6,
inside the Figure 2 legend:

> "**d** Mfuzz clustering of the expression profiles of 43,699 differentially expressed
> genes (DEGs). Y young stage, M mature stage, S senescence stage."

**Figure 1d contains no gene-expression data at all.** Verified against both the legend
text (p. 4) and the rendered panel: Fig. 1d is a six-panel bar chart of *relative lipid
levels* — DGDG, PC, PA (top row) and SQDG, GIPC, hCer (bottom row) — measured by mass
spectrometry from leaves at 11 developmental stages, *n* = 4. The number of
differentially expressed genes reported in Fig. 1d is therefore **zero**.

| Panel | Content | Units | Design |
|---|---|---|---|
| Fig. 1d | Relative levels of 6 lipid classes | % of young-leaf level | 11 stages, *n* = 4 |
| Fig. 2d | Mfuzz heatmap of DEG expression profiles | Z-score (−4 to +4) | 8 clusters × Y/M/S |

Everything below therefore addresses the **Fig. 2d** claim.

---

## 2. Values obtained

| Quantity | Authors' value | Value obtained here | Source |
|---|---|---|---|
| DEGs in the Mfuzz panel | 43,699 | **not reproducible** — see §3 | — |
| Occurrences of "43,699" in the paper | — | **1** (p. 6, Fig. 2 legend only) | full-text scan |
| DEGs reported in Fig. 1d | — | **0** | Fig. 1 legend + panel render |
| Gene-expression clusters | 8 (C1–C8) | **8** cluster bands (C7, C4, C6, C8, C2, C3, C1, C5 top→bottom) | Fig. 2d render |
| Transcriptome libraries | "22 leaves at different developmental stages" | **22** markers counted | Fig. 2a render |
| ↳ per post-hoc group | — | **S = 7, M = 10, Y = 5** | Fig. 2a render |
| Within-stage biological replicates for DE testing | not stated | **1** (one library per stage; time colorbar runs 1–22) | Fig. 2a |
| Named DE software | none | **0 matches** for DESeq/DESeq2, edgeR, limma, voom, Wald, negative-binomial, likelihood-ratio | full-text scan |
| Stated significance threshold | none | **0 matches** for FDR, false discovery, Benjamini, *q*-value, adjusted *P*, padj, threshold, cutoff | full-text scan |
| Stated effect-size threshold | none | **0 matches** for fold change, fold-change, log2FC | full-text scan |
| Named aligner / quantifier | none | **0 matches** for HISAT, STAR, Salmon, kallisto, Bowtie, featureCounts, HTSeq | full-text scan |
| Named reference assembly | none | **0 matches** for Darmor, ZS11, "reference genome" | full-text scan |

---

## 3. Why the number is not reproducible from the manuscript

The entire DE procedure is one sentence in the Methods (p. 17):

> "According to the TPM value of each gene, differential gene expression analysis,
> clustering of differentially expressed gene expression patterns, and GO enrichment
> analysis were performed..."

This under-specifies the computation in five independent ways, each of which alone
would change the resulting count by thousands of genes:

1. **No comparison is defined.** 22 stages can be contrasted pairwise (231 contrasts),
   as Y-vs-M-vs-S groups, as a monotone trend over stage, or as an ANOVA across all 22.
   Each yields a different DEG set.
2. **No statistical test or software is named.** Mfuzz is cited, but Mfuzz is a fuzzy
   *c*-means clustering algorithm — it partitions a gene set that has already been
   called differential; it does not perform differential-expression testing.
3. **No thresholds are given** — neither significance (raw *P*, FDR, *q*) nor effect
   size (fold change). The count is a pure function of these.
4. **The input is TPM, not counts.** The count-based negative-binomial frameworks that
   would normally produce a DEG list cannot be applied to TPM as specified, and no
   alternative (e.g. a *t*-test or ANOVA on log-TPM) is named.
5. **There is no within-stage replication.** Each of the 22 stages is a single library,
   so any DE test requires treating adjacent developmental stages as replicates of a
   group — a modelling choice that is not stated and that strongly affects the count.

Two further checks worth recording:

- **Internal consistency of the figure.** Fig. 2c plots the co-expression network with
  "each dot represents a gene". Measured on a 600-dpi render, the plotted region covers
  1,092,427 px² and a single solid node measures ~310–384 px² (equivalent diameter
  ~22 px ≈ 0.94 mm in print). The region therefore holds only ~2,800–3,500
  non-overlapping nodes, so displaying 43,699 genes requires a mean overlap of
  ~13–15× per node position. The panel is saturated, and consequently **provides no
  independent constraint on the gene count** — it can neither confirm nor contradict
  43,699. The node count in Fig. 2c should not be read as evidence either way.
- **Plausibility of the magnitude.** For context, published *Brassica napus* reference
  annotations carry on the order of 10⁵ annotated genes, so 43,699 would be roughly
  40–45% of the gene complement called differential. That is high but not impossible
  for a 22-point developmental series under a permissive threshold — which is exactly
  why the missing threshold matters. *(This denominator is background knowledge; it
  could not be verified in this session — see §4.)*

---

## 4. What was attempted, and what blocked it

| Route | Target | Outcome |
|---|---|---|
| Count genes in the authors' own cluster table (Additional file 2: Table S2) | `static-content.springer.com` | off allowlist; access request **declined by user** |
| Same table via open-access mirror | `pmc.ncbi.nlm.nih.gov`, `europepmc.org`, `genomebiology.biomedcentral.com`, `link.springer.com` | all off allowlist |
| Re-quantify the deposited RNA-seq (BioProject PRJNA1025340) and recount DEGs | `eutils.ncbi.nlm.nih.gov`, `trace.ncbi.nlm.nih.gov`, `sra-download.ncbi.nlm.nih.gov`, `www.ebi.ac.uk` | all off allowlist |
| Retrieve the stage-series expression matrix the authors used | `yanglab.hzau.edu.cn` (BnTIR) | off allowlist |
| Full-text retrieval via DOI | Unpaywall / PMC | contact email declined; not retried |

The user elected to proceed fully offline. All values in §2 are therefore measured from
the manuscript PDF and its rendered figures only.

**Note on the data provenance itself:** the Availability statement (p. 18) says the
stage-series transcriptome was *downloaded from BnTIR* (ref. 49), while the RNA-seq
*generated in this study* is deposited as PRJNA1025340. Which of the two underlies
Fig. 2d is not stated, so even with network access the first step of a reanalysis would
require resolving that ambiguity with the authors. The statement also labels
PRJNA1025340 a "Gene Expression Omnibus (GEO)" accession; PRJNA-prefixed identifiers
are NCBI BioProject accessions, and ref. 51 correctly points to BioProject.

---

## 5. Conclusion

- The figure attribution in the request is wrong: **Fig. 1d reports lipid levels and
  contains zero DEGs.** The 43,699 figure is the Fig. 2d legend.
- For the actual claim, **43,699 is neither reproduced nor contradicted.** It is
  *non-reproducible as published*: the Methods specify no comparison, no test, no
  software, and no thresholds, so no pipeline can be reconstructed that would be
  expected to return this number — independently of whether the underlying data are
  accessible.
- To make it reproducible, the authors would need to state the contrast design, the
  test and software with version, the significance and fold-change thresholds, the
  multiple-testing correction, the reference assembly and annotation version, and
  which of the two deposited datasets Fig. 2d uses.
- The single cheapest decisive check remains counting the gene rows in **Additional
  file 2: Table S2**, which lists the DEGs assigned to the 8 clusters. That requires
  one allowlist approval (`static-content.springer.com` or `pmc.ncbi.nlm.nih.gov`).
