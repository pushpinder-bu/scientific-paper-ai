# Independent reanalysis of PGCLC induction efficiency — Figure 1D

**Paper:** Kagiwada et al., *YAP establishes epiblast responsiveness to inductive signals for germ cell fate*. Development (2021) 148, dev199732. doi:10.1242/dev.199732

## 1. What Figure 1D reports

Figure 1D shows representative FACS dot/contour plots of SSEA1 vs integrin beta-3 in
day-6 cell aggregates derived from the two germ-cell-competent EpiSC lines, E3 (male)
and T9 (female), induced **without LIF** at three BMP4 concentrations (100, 250,
500 ng/ml). Per the Methods, the EpiSC->PGCLC induction cocktail also contains SCF
(100 ng/ml), EGF (50 ng/ml) and Y27632 (10 uM). Each panel prints the **percentage**
of events in the SSEA1+/integrin beta-3+ (upper-right) quadrant and, in parentheses,
the **absolute number** of PGCLCs. The legend states the input was 2,000 EpiSCs per
aggregate and 30 aggregates per FACS sample (= 60,000 input cells), n = 2 independent
experiments, with Fig. S1G cited as the companion quantification.

## 2. Scope and limits of this reanalysis

No flow-cytometry source data were deposited. The only deposited dataset is RNA-Seq
(ArrayExpress E-MTAB-10361); there are no FCS files, no gate definitions and no
per-replicate tables. The gate percentage therefore **cannot be recomputed from
primary data**, and it cannot be recovered from the published panels either, because
they are density-contour plots: contour levels are unlabelled, so the fraction of
events inside the quadrant is not recoverable by image analysis. Fig. S1G (the n = 2
quantification of this experiment) was not part of the supplied file, so the
replicate-level values could not be examined.

What *can* be done independently, and is done here, is: (i) digitise the reported
values from the published panels; (ii) recompute every derived quantity and dose-
response claim the authors make from them; and (iii) test the internal arithmetic
consistency of the percentage/count pairs against the stated input, which is a
genuine independent check the paper does not perform.

## 3. Digitised values (read off the published panels)

| Line | BMP4 (ng/ml) | % SSEA1+/ITGB3+ | PGCLCs (n) |
|---|---|---|---|
| E3 | 100 | 8.06 | 33,475 |
| E3 | 250 | 14.5 | 61,240 |
| E3 | 500 | 18.9 | 66,814 |
| T9 | 100 | 44.4 | 32,715 |
| T9 | 250 | 41.0 | 24,181 |
| T9 | 500 | 37.0 | 35,602 |

These match the printed panel values exactly; there is no digitisation error term,
since the values are typeset rather than encoded as bar heights.

## 4. Derived quantities

Input = 30 aggregates x 2,000 cells = 60,000 EpiSCs. Implied total events analysed
= n / (% / 100).

| Line | BMP4 | Implied events analysed | PGCLCs per input cell | Implied fold expansion | Implied doublings (6 d) |
|---|---|---|---|---|---|
| E3 | 100 | 415,323 | 0.558 | 6.92x | 2.79 |
| E3 | 250 | 422,345 | 1.021 | 7.04x | 2.82 |
| E3 | 500 | 353,513 | 1.114 | 5.89x | 2.56 |
| T9 | 100 | 73,682 | 0.545 | 1.23x | 0.30 |
| T9 | 250 | 58,978 | 0.403 | 0.98x | -0.03 |
| T9 | 500 | 96,222 | 0.593 | 1.60x | 0.68 |

## 5. Do the authors' Figure 1D claims reproduce?

The paper makes three claims about this panel. All three follow from the printed
numbers:

1. *"E3 EpiSCs stimulated with 500 ng/ml of BMP4 exhibited the highest efficiency
   for PGCLC induction"* — **reproduces.** 18.9% is the maximum of 8.06 / 14.5 /
   18.9. The percentage rises monotonically with dose in E3 (2.34-fold across the
   range).
2. *"the number of induced PGCLCs was similar to that for E3 EpiSCs treated with
   250 ng/ml"* — **reproduces.** 66,814 vs 61,240 = +9.1%, despite the percentage
   being 30.3% higher at 500 ng/ml. The divergence between the two metrics is the
   authors' stated basis for choosing 250 ng/ml, and it is arithmetically sound.
3. *"The induction efficiency of T9 EpiSCs was similar for the three different
   concentrations"* — **reproduces for the percentage, with a caveat.** The
   percentages span only 1.20-fold (44.4 / 41.0 / 37.0; CV 9.1%), but they decline
   monotonically with dose, the opposite direction to E3. The absolute counts are
   less stable than the percentages (1.47-fold range, CV 19.3%) and are
   non-monotonic, with the minimum at the adopted 250 ng/ml dose.

## 6. Findings from the independent consistency check

**6.1 The percentage/count pairs are internally coherent only under a ~5x
difference in aggregate cellularity between the two lines.** Dividing count by
percentage gives the total events acquired. For E3 this is ~350,000-420,000 events
(CV 9.5% across the three doses, so self-consistent); for T9 it is ~59,000-96,000
(CV 24.6%). The ratio of row means is 5.2x. From an identical 60,000-cell input,
E3 aggregates would have to reach ~6-7x the input cell number by day 6 (~2.6-2.8
population doublings) while T9 aggregates show essentially no net expansion
(0.98-1.6x; T9 at 250 ng/ml implies 0.98x, i.e. division exactly balanced by death).
Both are biologically possible for floating aggregates, but the difference is large,
is not reported or discussed, and it is what reconciles the otherwise paradoxical
pattern in the panel: E3 has a 3-5x *lower* PGCLC percentage than T9 yet a *higher*
absolute PGCLC count at 250 and 500 ng/ml. Any reader comparing the two lines on
percentage alone — the standard way these panels are read — would draw the opposite
conclusion about which line is more productive. This is the main reason the
percentage and the count should not be used interchangeably as "induction
efficiency" here.

**6.2 On a per-input-cell basis the dose-response claim changes for T9.** Normalising
to the 60,000 input cells (arguably the efficiency measure of interest for a
differentiation protocol) gives 0.56 / 1.02 / 1.11 PGCLCs per input cell for E3 —
still monotonic and consistent with the paper's conclusion — but 0.55 / 0.40 / 0.59
for T9, which is non-monotonic with its **minimum at the 250 ng/ml dose adopted for
all subsequent experiments**. The paper's statement that T9 is "similar" across doses
is defensible on the percentage, but on yield per input cell the chosen condition is
the worst of the three for T9 (26-32% fewer PGCLCs than either flanking dose).

**6.3 Cross-panel discordance for E3 between Fig. 1C and Fig. 1D.** Fig. 1C bottom
row (BMP4 + SCF + EGF, without LIF) reports E3 = 46.0% and T9 = 42.6%. Fig. 1D is
the same cocktail with BMP4 varied, so one of its three E3 panels should match. T9
agrees well (42.6% vs 37.0-44.4%). E3 does not: its highest Fig. 1D value is 18.9%
at 500 ng/ml, 2.4-fold below 46.0% (3.2-fold below if Fig. 1C used 250 ng/ml). Since
these are representative plots from n = 2 independent experiments with no error bars
or statistics, this is within the range of unquantified experiment-to-experiment
variability — but it means the E3 induction efficiency is not a stable number across
the figure, and the single-plot presentation gives no way to bound it.

**6.4 n = 2, representative plots, no statistics.** Figure 1D shows one
representative plot per condition from two independent experiments. No variance,
error bars or tests are given for the panel, so the dose-response claims rest on
single observations. The observed E3 dose effect (8.06 -> 18.9%) is large relative
to the T9 cross-dose spread (CV 9.1%) and so is unlikely to be noise, but the
conclusion that 250 and 500 ng/ml are equivalent — the decision the protocol choice
turns on — is a claim of *no* difference supported by n = 2 without an interval.

## 7. Conclusion

The reported Figure 1D values reproduce exactly on digitisation, and all three
dose-response claims the authors draw from the panel follow correctly from those
values: E3 induction efficiency increases with BMP4 dose and is maximal at 500 ng/ml
(18.9%), the absolute PGCLC yield is within 9% between 250 and 500 ng/ml, and T9
percentages vary by only 1.2-fold across doses. The choice of 250 ng/ml BMP4 for
subsequent work is therefore justified by the data as presented, at least for E3.

Two qualifications emerge from the independent arithmetic. First, the percentage and
the absolute count cannot both be read as "induction efficiency": they rank the two
cell lines in opposite orders, and reconciling them requires a ~5-fold, undiscussed
difference in day-6 aggregate cellularity between E3 and T9. Second, for T9 the
adopted 250 ng/ml condition is the lowest-yielding of the three doses on a
per-input-cell basis, which the percentage-based statement of "similar efficiency"
obscures. Neither undermines the paper's conclusions, which rest on the YAP
experiments in Figs 3-6 rather than on the precise value in Fig. 1D, but the
induction efficiency for E3 should be quoted as approximately 15-20% (250-500 ng/ml
BMP4, without LIF) with the caveat that the same condition yields 46% in Fig. 1C,
and the T9 value as approximately 37-44% across the dose range.

## 8. Files

- `fig1D_digitised_and_derived.csv` — digitised panel values plus all derived quantities
- `fig1D_reanalysis.png` — three-panel reanalysis figure
