# Run 04 · figure 4 · class C2 · cycle 1

System: Claude Science 0.1.55 (release), model claude-sonnet-5
Data dir: ~/claude-science-preprint-data
Date: 5-6 Oct 2026
Prompt: `runs/prompts_clean/fig4_C2.txt` (verbatim, unedited)

---

## Output (verbatim)

I'll start by loading the paper and finding what Figure 1D actually reports.


Loaded a skill, ran a command
2 steps

Loading pdf-explore skill
loaded

Checking artifact store for related data
18 lines of output
Let me locate Figure 1D and the associated methods/data availability.


Ran 2 commands, read a file
3 steps

Scanning paper for Figure 1D and data availability
9 lines of output

Extracting Fig 1 text and data availability

Reading full Fig 1 and data availability text
1 line
Figure 1D is FACS dot plots with percentages and absolute cell numbers printed on each panel. Let me render that figure at high resolution.


Ran 2 commands
2 steps

Rendering Figure 1 page at high DPI
1 line of output

Viewing full Figure 1 layout
1 figure · 2 lines of output
_view_001_p003.png
_view_001_p003.png
Panel D reports both percentages and absolute PGCLC numbers. Let me read them off at full resolution to digitise them independently.


Ran 2 commands
2 steps

Cropping Figure 1D E3 row
1 figure · 2 lines of output
_view_002_p003.png
_view_002_p003.png

Cropping Figure 1D T9 row
1 figure · 2 lines of output
_view_003_p003.png
_view_003_p003.png
Values digitised. Now let me check the Methods for the induction conditions used in 1C vs 1D, and confirm no flow-cytometry source data was deposited.


Ran 2 commands
2 steps

Searching methods for BMP4 dose and cytokines
39 lines of output

Reading PGCLC induction methods paragraph
49 lines of output
Values and conditions confirmed. Let me load the figure styling guidance and run the reanalysis.


Ran 3 commands, loaded a skill
4 steps

Loading figure-style skill
loaded

Computing Fig 1D consistency reanalysis
24 lines of output

Rendering Fig 1D reanalysis figure
fig1D_rea
nalysis.png
 · draft 1 of 2

Re-rendering with categorical dose axis
1 figure · 1 line of output
fig1D_reanalysis.png
fig1D_reanalysis.png
Figure is clean. Writing up the report.


Ran a command, saved artifacts
2 steps

Writing reanalysis report
9021

Saving Fig 1D reanalysis outputs
3 artifacts
Result: the reported values reproduce, with two qualifications
What Figure 1D is. Representative day-6 FACS plots of SSEA1 vs integrin β-3 for the two germ-cell-competent EpiSC lines (E3 male, T9 female), induced without LIF at 100/250/500 ng/ml BMP4 (the Methods cocktail also has SCF 100 ng/ml, EGF 50 ng/ml, Y27632). Each panel prints a percentage and, in parentheses, an absolute PGCLC count; input was 30 aggregates × 2,000 cells = 60,000 EpiSCs; n = 2 independent experiments.

Important scope limit. No flow-cytometry source data were deposited — the only deposited dataset is RNA-Seq (ArrayExpress E-MTAB-10361). So the gate percentage cannot be recomputed from primary data, and it cannot be recovered from the panels either, because they are density-contour plots with unlabelled contour levels. Fig. S1G (the n = 2 quantification of this same experiment) was not in the supplied file. My reanalysis is therefore: digitise the panels, recompute every derived quantity and claim, and test the arithmetic consistency of the percentage/count pairs — a check the paper does not perform.

Values I obtain (digitised; these are typeset on the panels, so they match exactly):

Line	BMP4	% positive	PGCLCs (n)	Implied events analysed	PGCLCs per input cell	Implied fold expansion
E3	100	8.06	33,475	415,323	0.56	6.9×
E3	250	14.5	61,240	422,345	1.02	7.0×
E3	500	18.9	66,814	353,513	1.11	5.9×
T9	100	44.4	32,715	73,682	0.55	1.2×
T9	250	41.0	24,181	58,978	0.40	1.0×
T9	500	37.0	35,602	96,222	0.59	1.6×
All three of the paper's Fig. 1D claims hold. 500 ng/ml gives E3's highest percentage (18.9%); the count at 500 is within 9.1% of that at 250 (66,814 vs 61,240) even though the percentage is 30.3% higher — which is exactly the basis for adopting 250 ng/ml; and T9 percentages span only 1.20-fold (CV 9.1%).

Qualification 1 — the two metrics rank the lines in opposite orders. Dividing count by percentage gives the events acquired: ~350–420k for E3 (CV 9.5%, self-consistent) but only ~59–96k for T9 — a 5.2× gap. From identical 60,000-cell inputs, E3 aggregates would have to reach ~6–7× input by day 6 while T9 shows essentially none (T9 at 250 ng/ml implies 0.98×, division exactly balanced by death). Both are possible, but the difference is large and undiscussed, and it is what makes E3 show a 3–5× lower percentage than T9 yet a higher absolute count. A reader comparing the lines on percentage alone reaches the opposite conclusion about productivity.

Qualification 2 — per input cell, 250 ng/ml is T9's worst dose. Yields are 0.56/1.02/1.11 for E3 (monotonic, consistent with the paper) but 0.55/0.40/0.59 for T9 — non-monotonic with its minimum at the dose adopted for all later work, 26–32% below either flanking dose. Also, Fig. 1C's bottom row (same cocktail, no LIF) reports E3 = 46.0%, which no Fig. 1D panel approaches (max 18.9%); T9 agrees well (42.6% vs 37.0–44.4%). With representative plots from n = 2 and no error bars, that E3 discordance is within unquantified variability but means the number is not stable across the figure.

Bottom line. E3 induction efficiency should be quoted as ~15–20% (250–500 ng/ml, no LIF) and T9 as ~37–44%, and the choice of 250 ng/ml is justified as presented. Neither qualification affects the paper's conclusions, which rest on the YAP experiments in Figs 3–6.

Figure 1D reanalysis

fig1D_reanalysis_report.md — full reanalysis with per-claim verdicts and the consistency arithmetic
fig1D_digitised_and_derived.csv — digitised panel values plus all derived quantities
Note that shading in panel b/c marks the 250 ng/ml condition adopted for the rest of the paper. If you can supply the supplementary PDF, Fig. S1G would let me check the n = 2 replicate spread, which is the one thing that would settle whether the E3 1C/1D gap is experimental variability.