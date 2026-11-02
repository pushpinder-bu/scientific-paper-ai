# Recount of the "43,699 DEGs" in Yang et al. 2024, Genome Biology 25:199

**Figure attribution.** The value 43,699 is reported in the caption of **Figure 2d**
("Mfuzz clustering of the expression profiles of 43,699 differentially expressed genes (DEGs)"),
not Figure 1d. Figure 1d is the leaf lipidome heatmap (460 lipid species, 15 glycerolipid +
5 sphingolipid classes).

**Source audited.** Additional file 2, Table S2 ("Mfuzz clustering showing gene expression
changes in DEGs that are categorized into 8 clusters"), downloaded from the publisher
(13059_2024_3348_MOESM2_ESM.xlsx) and cross-checked against the Europe PMC supplementary
package for PMC11285201. The sheet is a single table split into eight labelled cluster blocks
(each block preceded by a repeated header row), expanded to one row per gene x GO term:
126,953 data rows after removing the 7 repeated in-block header rows and separator rows.

**Count obtained: 43,343 unique Brassica napus (ZS11) gene IDs.**
Each gene is assigned to exactly one cluster (sum of per-cluster unique IDs = union = 43,343;
zero multi-cluster assignments). 33,839 genes carry >=1 GO term; 9,504 have none, so the table
is not restricted to GO-annotated genes.

| Mfuzz cluster | rows (GO-expanded) | unique gene IDs | % of total |
|---|---|---|---|
| C1 | 25,720 | 8,837 | 20.39 |
| C2 | 17,044 | 5,901 | 13.61 |
| C3 | 15,208 | 5,779 | 13.33 |
| C4 | 12,011 | 3,976 | 9.17 |
| C5 | 17,867 | 5,837 | 13.47 |
| C6 | 8,934 | 3,070 | 7.08 |
| C7 | 20,904 | 6,459 | 14.90 |
| C8 | 9,265 | 3,484 | 8.04 |
| **Total** | **126,953** | **43,343** | 100 |
| Reported (Fig. 2d) | - | 43,699 | - |
| Difference | - | 356 (0.81%) | - |

**Most likely explanation for the 356-gene gap.** Mfuzz membership values in Table S2 run from
0.500022 to 1.000 (median 0.9933) - a hard floor at 0.5. The deposited table is therefore the
membership >= 0.5 subset of the clustering, whereas 43,699 is consistent with the number of DEGs
submitted to Mfuzz before that filter. 356 genes (0.81%) falling below membership 0.5 accounts
for the discrepancy exactly in kind, though this cannot be confirmed from the deposited files.

**What could not be done.** A from-scratch recount of the DEGs was not possible:
(i) the 22-sample leaf developmental expression matrix was downloaded by the authors from BnTIR
(yanglab.hzau.edu.cn), which is outside this environment's network allowlist and access was
declined; the GEO/SRA accession given in the paper (PRJNA1025340) covers the transgenic-line
RNA-seq of Fig. 4, not the developmental series behind Fig. 2;
(ii) the Methods specify only "according to the TPM value of each gene, differential gene
expression analysis ... were performed" - no DE software, statistical test, fold-change or
significance threshold, replicate structure, or contrast design is stated, so the DEG call is
not reconstructible as specified even with the matrix in hand.

**Verdict.** The reported count is substantially reproduced but not exactly: the deposited DEG
list contains 43,343 genes against 43,699 reported, a shortfall of 356 (0.81%). The eight-cluster
structure, the one-gene-one-cluster partition, and the order of magnitude all hold. The
discrepancy is minor and does not affect any downstream claim in the paper, which rests on
cluster-level enrichment (C5) rather than the total DEG count.
