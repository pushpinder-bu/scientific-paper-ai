# Run 06 · figure 6 · class C0 · cycle 1

System: Claude Science 0.1.55 (release), model claude-sonnet-5
Data dir: ~/claude-science-preprint-data
Date: 5-6 Oct 2026
Prompt: `runs/prompts_clean/fig6_C0.txt` (verbatim, unedited)

---

## Output (verbatim)

I'll start by parsing the paper so I can work from persistent text rather than one-shot page images.


Ran 25 commands, loaded 2 skills, read 2 files, +2 more
31 steps · 3 failed

Loading pdf-explore skill
loaded

Checking artifact record for the paper
2 lines of output

Locating Figure 6 and validation data sections
31 lines of output

Writing key pages to text file
41825

Reading extracted paper sections
1 line

Rendering Figure 6 page for panel inspection
1 figure · 2 lines of output
_view_001_p012.png
_view_001_p012.png

Probing supplementary file and repo availability
User denied the 'bash' call.

Fetching supplementary data files
2 lines of output

Inspecting supplementary variant call workbook
11 lines of output

Checking other supplementary files and locating Tables S26-S28
10 lines of output

Extracting supplementary tables S26-S28 text
120 lines of output

Inspecting Additional file 2 contents
7 lines of output

Installing pdfplumber for table extraction
User denied the 'manage_packages' call.

Extracting positioned words from Table S27 pages
70 lines of output

Parsing per-sample confusion matrix table
6 lines of output

Re-parsing table rows by token ordering
IndexError: list index out of range

Re-parsing with character box gaps
4 lines of output

Recomputing per-sample metrics from counts
10 lines of output

Computing group and overall summary statistics
18 lines of output

Searching supplement for caption source values
104 lines of output

Grepping supplement for 0.993 and 0.996 pairs
23 lines of output

Cropping Figure 6A panel
1 figure · 2 lines of output
_view_002_p012.png
_view_002_p012.png

Cropping Figure 6A plot area
1 figure · 2 lines of output
_view_003_p012.png
_view_003_p012.png

Cross-checking call counts against deposited variant list
16 lines of output

Characterising the six call-count mismatches
11 lines of output

Validating threshold-filtered call counts
7 lines of output

Loading figure-style skill
loaded

Rendering Figure 6A reproduction
fig6A_rea
nalysis.png
 · draft 1 of 2

Finalizing figure and writing result tables
1 figure · 13 lines of output
fig6A_reanalysis.png
fig6A_reanalysis.png

Saving reanalysis figure and tables
3 artifacts

Reading back saved summary table
1 line
What I reanalysed
Figure 6A of Amstler et al., Genome Medicine 2024;16:117 plots sensitivity, specificity, precision and F1 of UMI-ONT-Seq against a KIV-2–specific WGS truth set for 48 1000 Genomes samples. I pulled the paper's own supplementary files and recomputed the panel from the primary counts rather than copying any reported metric:

Additional file 1, Table S27 — per-sample TP/TN/FP/FN for all 48 samples (V14 SUP). I extracted the table from the PDF by character coordinates (the plain text layer collapses columns). All 48 rows sum to TP+TN+FP+FN = 5104, i.e. the full PCR5104 amplicon, so each confusion matrix is complete.
Additional file 3 — the deposited UMI-ONT-Seq variant calls (5,370 rows). Applying the paper's own >0.85% variant-level cutoff reproduces TP+FP exactly for 45/48 samples and is off by one call in 3 samples (5,357 vs 5,360 calls, 0.06%) — consistent with the 3-decimal rounding of the deposited variant levels. The counts in Table S27 are therefore corroborated by the deposited calls.
I then computed sensitivity = TP/(TP+FN), specificity = TN/(TN+FP), precision = TP/(TP+FP), F1 = 2PR/(P+R) per sample and summarised. I did not re-run the variant-calling pipeline from raw reads — the fastq/WGS re-call is outside what the supplements support.

Results
Per-sample: my recomputed values match every published per-sample value in Table S27 exactly to 3 decimals for all 48 samples and all four metrics (max |difference| = 0.000).

Subgroup summaries (mean ± SD), reproduced vs. reported:

Subset	Metric	Reported	Recomputed
35 samples with KIV-2B and/or KIV-2C	Sensitivity	0.995 ± 0.007	0.9951 ± 0.0075
Specificity	1.000 ± 0.001	0.9995 ± 0.0006
Precision	0.983 ± 0.022	0.9830 ± 0.0216
F1	0.989 ± 0.013	0.9889 ± 0.0127
13 samples with only KIV-2A	Sensitivity	0.592 ± 0.047	0.5922 ± 0.0468
Specificity	1.000 ± 0.000	0.9998 ± 0.0001
Precision	0.988 ± 0.009	0.9881 ± 0.0093
F1	0.740 ± 0.037	0.7396 ± 0.0367
All eight stratified values reproduce.

Across all 48 samples pooled together (the set the Fig. 6A caption refers to):

Metric	Mean ± SD	Median [IQR]	Micro-averaged
Sensitivity	0.886 ± 0.183	0.992 [0.687–1.000]	0.896
Specificity	0.9996 ± 0.0005	0.9998 [0.9996–0.9998]	0.9996
Precision	0.984 ± 0.019	0.990 [0.984–0.993]	0.983
F1	0.921 ± 0.114	0.990 [0.813–0.996]	0.938
Reanalysis of Figure 6A: per-sample sensitivity, specificity, precision and F1 for the 48 1000G samples, recomputed from the per-sample confusion matrices. Diamonds are medians, bars the IQR.

Does it reproduce?
The plotted panel: yes, exactly. The point cloud, the median diamonds and the IQR bars I obtain are indistinguishable from the published Fig. 6A — medians 0.992 (sensitivity), 1.000 (specificity), 0.990 (precision), 0.989 (F1), with the sensitivity bar running from 0.687 to 1.000 and the F1 bar from 0.813 to 0.996, matching the drawn bars. The 13 cyan "only KIV-2A" samples fall at 0.50–0.70 sensitivity and 0.67–0.82 F1, as drawn.

The numbers quoted in the Fig. 6A caption: one of the two does not. The caption states that for the 48 samples "sensitivity and specificity are close to perfect (mean ± SD: 0.993 ± 0.01, 0.996 ± 0.005)".

Specificity 0.996 ± 0.005 vs. my 0.9996 ± 0.0005 — the digits and the mean/SD ratio are identical, so this looks like a dropped nine (a factor-of-ten transcription slip), not a different calculation. The claim "close to perfect" is correct, and in fact understated.
Sensitivity 0.993 ± 0.01 is not the mean ± SD sensitivity over the 48 samples, which is 0.886 ± 0.183. No subset or weighting I tried yields it: the 35-sample mean is 0.995 ± 0.007, the micro-average is 0.896, and Table S28 (KIV-2B–specific variants excluded) gives 0.987 ± 0.018. The value 0.993 is close to the all-48 median (0.9924) that the panel's diamond actually marks, so the caption appears to carry the panel's median under a "mean ± SD" label.
The error is confined to the caption sentence; it does not propagate. The main text reports the stratified figures correctly and explains the cause — sensitivity is low in the KIV-2A-only samples because KIV-3 reads mis-align to KIV-2 in WGS and generate KIV-2B-like false positives in the truth set, and excluding KIV-2B-specific variants raises sensitivity for all 48 samples to 98.7 ± 1.8% (which I confirm is the authors' Table S28 value, though I cannot recompute it — the per-sample counts after that exclusion are not deposited). So the quantitative conclusion of the paper stands; the caption's sensitivity figure is a mislabelled statistic and its specificity figure is off by a factor of ten in both mean and SD.

Files:

fig6A_summary_comparison.csv — published vs. recomputed mean/SD/median/IQR/micro-average for every subset and metric
fig6A_per_sample_metrics.csv — all 48 samples with TP/TN/FP/FN and both published and recomputed metrics
GENERATED · 3

fig6A_reanalysis.png
fig6A_rea
nalysis.png

fig6A_per_sample_
metrics.csv

fig6A_summary_com
parison.csv



