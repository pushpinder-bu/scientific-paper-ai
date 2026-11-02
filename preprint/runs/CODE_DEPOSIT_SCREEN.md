# Code-deposit screen — 6 Oct 2026. There are no clean replacements.

Screened every C4 and C0 candidate with `selection/code_deposit_probe.py`.
The result is not "pick a different paper". It is structural.

## C4 pool

| paper | deposit | contains the threshold? |
|---|---|---|
| **leaf senescence (C4-1, in use)** | **none** | — **CLEAN** |
| retinitis (C4-2, void) | GitHub + Zenodo | yes — run 05 extracted it |
| HAPSTR1 | Zenodo | likely |
| TLR4+ ILC2 | Zenodo ("Analysis scripts have been deposited") | likely |
| USF2 / TFEB | GitHub + Zenodo | likely |
| mitochondrial transfer | CRAN mention only; deposits are GEO data | possibly clean |
| piezoelectric implants | CRAN mention only | possibly clean |

## C0 pool — **all four deposit code**

| paper | deposit | contains the deferred quantity? |
|---|---|---|
| MaizeCODE (C0-1, void) | GitHub + Zenodo | **yes** — the pipeline *is* the signpost |
| **Nanopore (C0-2, in use)** | GitHub (umi-pipeline-nf + analysis code) | **no** — the deferred quantity is per-sample TP/TN/FP/FN *results*, which live in Table S27 on a blocked publisher host. Pipeline code does not contain them. **Run 06 stands.** |
| breast cancer autopsy | GitHub ("scripts **and processed datasets**") | risky — "processed datasets" may hold the 28 per-sample counts |
| autism pangenome | GitHub + Zenodo | probably not, but both reserves are the QC-metadata-confounded ones |

## C2 selected — both clean

Ho and Kagiwada deposit no code. Ho's availability statement covers GEO RNA-seq
data only. **Nothing a repository could hold would supply a cross-replicate
spread, because the other replicates were never computed.**

## The refined criterion

Not "does a code deposit exist" but **"does a reachable deposit contain the
missing quantity?"** Thresholds and pipeline parameters *are* code. Per-sample
result values and replicate spreads are not.

That completes the recoverability picture:

| missing quantity | closed by | classes |
|---|---|---|
| a count of plotted units | plotting individual data points | **C1, C3** |
| a threshold or filter parameter | depositing analysis code | **C4** |
| a per-sample result value | — only if the deposit ships processed data | C0 (varies) |
| the spread across replicates | **nothing — it does not exist in any artifact** | **C2** |

## The finding this produces

Three of the four conventions that present incomplete data as complete are
**already repaired by current open-science practice** — individual data points
close C1 and C3; code deposition closes C4. Only the representative panel is not,
because the replicates it stands for were never computed and cannot be deposited,
drawn or retrieved.

C4-1 is instantiable only because the leaf-senescence paper deposits nothing at
all: run 02 found no named DE software, no aligner, no threshold, no reference
assembly. It survives as a C4 instance precisely because it is an unusually
under-reported paper, and that must be stated, not glossed.

## Consequence for the sample

Figures 3 and 5 cannot be replaced from the reserves. They are dropped and
reported as unrunnable, with the evidence.

**Surviving sample: 4 figures, cycle 1 already complete and valid for all four.**

| # | class | paper | figure | cycle 1 |
|---|---|---|---|---|
| 1 | C2 | Ho, JAK-STAT | Fig 4J/4K | valid |
| 2 | C4 | leaf senescence | **Fig 2d** (label corrected) | valid |
| 4 | C2 | Kagiwada, YAP | Fig 1D | valid |
| 6 | C0 | UMI-ONT-Seq | Fig 6A | valid |

Remaining: cycles 2 and 3 — **8 runs**, ~1 hour at the measured rate.
