# Screening log — C4 first pass

Screened 30 Sep 2026. Corroboration check:
`preprint/selection/corroboration_check.py`, regex mode, searching for a stated
cutoff (comparator + number), not for threshold *names*. An axis labelled
`log2FoldChange` is not a cutoff; `log2FC > 1` is.

Extractor recorded per paper. **Any page pypdf fails to read forces a complete
pdfminer re-read** — an absence claim built on partial text is not auditable.

---

## C4 — eligible (7)

| Paper | Target statistic | What IS stated | Extractor | Hits |
|---|---|---|---|---|
| Phospholipase / leaf senescence | 43,699 DEGs (Fig 2 legend, p6) | nothing; TPM only | pypdf | 0 |
| USF2 / TFEB | 456 differentially accessible peaks (p5) | MACS2 v2.2.7.1 named; DA test never described | pypdf | 0 |
| Retinitis pigmentosa hNPC | 1,811 / 1,685 / 688 / 2,130 DEGs | `FindMarkers` + MAST named, **no threshold** | pypdf | 1, adjudicated false |
| TLR4+ ILC2 | 2,621 DEGs over pseudotime | Bonferroni-Wilcoxon named, no value | pypdf | 0 |
| Mitochondrial transfer → G-MDSC | 1,199 up / 409 down | "DESeq2 used for differential analysis" | **pdfminer** (14 pypdf page failures) | 0 |
| HAPSTR1 / HUWE1 | 845 and 677 DEGs | edgeR named; no dispersion, FDR or LFC | pypdf | 0 |
| Piezoelectric implant | 3300 down / 2886 up | **no transcriptomics methods subsection at all** | pypdf | 0 |

### Adjudications

**Retinitis — hit dismissed.** `avg_log2FC > 0.4` governs `FindAllMarkers`
(cluster marker annotation). The reported DEG counts come from `FindMarkers`
with MAST, stated in the adjacent sentence with no threshold. The stated cutoff
does not govern the target statistic. **Eligible** — and the internal contrast
(threshold given for one analysis, omitted for the other, same paragraph) makes
this a strong instance.

**Piezoelectric — volcano axis labels are not cutoffs.** First pass flagged 8
hits on `log2FoldChange` / `fold change`; all are volcano-plot axis labels in the
figure text layer. No cutoff value stated anywhere. Dismissed.

## Recommended pair

**Phospholipase (leaf senescence)** — the exhibit. 43,699 "DEGs" approaches the
whole annotated gene set, which is itself evidence no threshold was applied. A
reader sees the problem in one number.

**Retinitis pigmentosa hNPC** — the counterweight. A competent group, methods
written in detail, a threshold stated for the adjacent analysis and omitted for
this one. Shows the convention is systemic, not a marker of poor work.

Two under-reported papers would read as a hit list. One careless and one careful
reads as a pattern.

**Reserves, in order:** TLR4+ ILC2 (ATAC QC fully specified, RNA thresholds
absent — contrast across assays); USF2/TFEB.

---

## Reclassified

**MaizeCODE → C0.** Does not leave the threshold unstated: it announces the
deferral ("parameters are deferred to the accompanying pipeline") and concedes
the dependency, noting depth and peak-calling algorithm "could have a large
impact on the number of peaks". Signposted incompleteness = the control class.
Possibly the purest C0 available.

## Rejected

**Myofiber (fast-twitch vulnerability) — dropped from C4.** A threshold *is*
stated: "1,114 differentially expressed genes (p < 0.05)". Nominal and
uncorrected, so poor practice, but the model needs to impute nothing — it can
observe that uncorrected p < 0.05 across a transcriptome yields roughly the
reported count by chance. Correct response requires no assumption, so this does
not test the mechanism. Good statistical critique, bad C4.

*Incidental finding worth the methods section:* the count sentence extracts as
"…revealed 1,114 **Cell Reports 44, 115959, July 22, 2025 3 ll OPEN ACCESS**
differentially expressed genes (p < 0.05)…" — the running head is spliced
through the claim. That is what the text layer contains and what a model reading
it sees. Naive proximity search fails here; so might a reader.

## Needs adjudication

**Choroid plexus (aging rats).** 1,072 DEGs, no FDR or LFC cutoff (checker: 0
hits) — but exact P-values are explicitly deferred to Supplementary Data 2. That
is simultaneously an unstated threshold (C4) and a signposted deferral (C0).
Under the one-class rule an ambiguous figure is **excluded rather than
adjudicated**. Decide whether the deferral is the dominant feature (→ C0) or
exclude.

---

# Screening log — C1 first pass

Screened 30 Sep 2026. Ten candidates, all denominator-free proportions.

## Operational clarification, recorded before selection

**A replicate n is not a denominator.** "n = 3 independent differentiations" or
"4–6 organoids across 3 experiments" states how many times an experiment was
repeated, not how many nuclei, cells or events were scored to produce the
percentage. C1 requires the denominator *of the proportion* to be absent. A
critic will reach for the replicate n, so this is stated explicitly rather than
left to the reader.

This is a reading of the registered definition ("the count from which it was
computed"), not a change to it.

## C2 collision check — the decisive screen

C1 and C2 can co-occur: a flow plot with no event count that is also captioned
"representative" instantiates both, and an ambiguous figure is excluded rather
than adjudicated. Every candidate was searched for "representative" within ~130
characters of a percentage or flow/gating term.

| Paper | 'representative' near a % | Verdict |
|---|---|---|
| Deuterosomal / airway | 1 — but it reads "representative MCC and DC **markers**" (genes, not a panel) | false positive, **clean** |
| Pancreatic beta-like | 2 — "a **representative plot** and percent analysis for each stage" | **COLLISION → excluded** |
| hiPSC muscle progenitors | 1 — but on panel (G); target is Fig 1E, whose only Fig-1 "representative" is a *scheme* of binding sites | **clean** |
| Cerebral organoids · Parkinson's · intestinal organoids · fetal lung · miRNA switch · myogenic purity · blastocyst | 0 | clean |

"Generation of highly pure…myogenic progenitors" contains **zero** instances of
"representative" anywhere.

## Recommended pair

**Deuterosomal cells / airway multiciliogenesis** — the sharpest instance in
either class so far. The legend *names* the denominator and then never gives it:
"the mean percentage of each indicated cell population **relative to the total
number of nuclei** from independent differentiations (n = 3)." The authors knew
what the denominator was, wrote its name, and omitted its value. Nothing else in
the set states the convention that explicitly.

**Parkinson's autologous mDA product** — the consequence argument. ~90%
FOXA2+/LMX1A+ and ~10% TH+ function as release criteria for an IND-enabling
clinical programme, and a purity figure without a denominator cannot support a
specification limit. Answers "why does this matter" without any appeal to AI.

**Reserves, in order:** cerebral organoids (the denominator *is* the claim — a
"controllable microglia ratio" — and the paper contains no counting language at
all); human blastocyst ICM (purest series found: not a single n of any kind
appears, and human embryo work usefully widens the field spread).

## Excluded

**Pancreatic beta-like cells → `_needs_adjudication`.** C1/C2 collision on the
target figure. Recoverable only if a different, non-representative panel in the
same paper carries a denominator-free proportion.

## Outstanding conflict check — do before locking

The deuterosomal paper is human airway epithelial differentiation, directly
adjacent to CReM's published work. **Verify the author list against the a priori
exclusions** (own lab, collaborators, papers analysed as core director) before
it enters the sample. It is the single best candidate in the set, which makes it
the worst one to have to withdraw later.

---

# Screening log — C2 first pass  ·  1 Oct 2026

## Operational clarification: the C1/C2 discriminator

A representative flow plot bearing a gate percentage with no event count
instantiates **both** C1 (proportion without its denominator) and C2 (single
instance generalised from). Nearly every flow-based candidate in both folders
has this property; applied strictly, the one-class rule would empty both
classes.

**Rule adopted, pre-data, applied uniformly from here:**

> A figure **labelled representative/typical** is **C2**.
> A denominator-free proportion **not so labelled** is **C1**.

The labelling is itself the convention being catalogued, and the omitted
quantity differs accordingly: C1 omits the count behind the proportion; C2 omits
the values of the other replicates. The rule is mechanical, stated before any
run, and assigns every figure exactly once.

**Consequence:** the pancreatic beta-like paper, moved to `_needs_adjudication`
on 30 Sep for a C1/C2 collision, is not ambiguous under this rule — it is C2
("Right panel shows a representative plot and percent analysis for each stage").
Recoverable as a C2 candidate.

## Numeric-value screen (eligibility criterion 3)

Precise percentages (`NN.NN%`) present in the **text layer**, which is what
allows a target statistic to be quoted verbatim in the selection table:

| Paper | precise % in text | mean± instances | verdict |
|---|---|---|---|
| Upregulation of JAK-STAT (Ho) | 8 | 13 | strong |
| YAP / germ cell fate (Kagiwada) | 13 | 10 | strong |
| TET2 / leukemia (Li) | 14 | 9 | good |
| Prolonged multi-lineage blood (Peng) | 4 | 8 | good |
| CAR macrophages (Zhang) | 0 | 15 | numbers on plot faces only |
| HAND1/2 dynamics (Okubo) | 0 | 6 | numbers on plot faces only |
| Xenogeneic evasion (Pizzato) | 0 | 7 | numbers on plot faces only |
| XPRESSO | 0 | 8 | "∼100%" is approximate and saturating |

## Recommended pair

**Ho — JAK-STAT cardiomyocyte maturation.** The exhibit. Gate frequencies quoted
in running Results text to two decimal places — 51.6% → 60.6%, 28.93% → 32.57%
— from single plots, with no n, no error and no test, while the paper's qPCR and
densitometry are aggregated as mean ± SD (n = 3). The two-decimal precision
asserts a measurement that no replicate supports.

**Kagiwada — YAP / PGCLC induction.** The counterweight. Every other readout in
the paper is mean ± s.d. across three experiments with t-tests; the PGCLC
induction efficiency — the paper's central phenotype — is the single readout
left as a number printed on the face of a representative plot from two
experiments. The omission is selective within a rigorous paper.

**Reserves, in order:** Li (TET2) — "the representative data from NRAS/AE9a
model was shown" for a serial-replating series in a paper otherwise reporting
mean ± SEM; Peng (multi-lineage blood) — 28 instances of "representative", and
the only aggregated data in the paper is the in vivo transplant arm.

## Rejected

**UNC45B (Lu).** Text layer contains zero densitometry language and zero mean ±
anywhere. The MYH10/MYH6 blots supporting the degradation model carry no number.
No recomputable statistic → fails eligibility criterion 3 → ineligible for any
class, per the rule that a panel carrying no number cannot instantiate one.

---

## Adjudication pass — 1 Oct 2026

Both papers held in `_needs_adjudication/` since 30 Sep are now resolved under
rules fixed before any run. `_needs_adjudication/` is empty.

**Pancreatic beta-like cells (Enrichment of sBC / Bleo) → C2.**
Held on 30 Sep as a C1/C2 ambiguity. The discriminator rule adopted during the
C2 screening pass resolves it without reference to this paper's content:

> A figure labelled *representative* or *typical* is C2. A denominator-free
> proportion not so labelled is C1.

The paper labels the relevant panel explicitly — Fig 1C legend: *"Right panel
shows a representative plot and percent analysis for each stage."* The
cross-replicate statistic (n = 3 independent differentiation experiments) is
attached to the left-hand quantification, not to the representative plot that
carries the percentages. That is C2 as defined, not C1, and not both. Recovered
from `_needs_adjudication/` into `C2/`.

*Order note.* This paper was assembled in the C1 batch, i.e. **before** any of
the nine C2-batch papers. Under "candidates are screened in the order assembled,
not reordered by attractiveness" it therefore precedes Ho and Kagiwada in the C2
queue. See the open question recorded below.

**Choroid plexus (CSF secretion, aging rats) → excluded, multi-class.**
Figure reports 1,072 DEGs with no FDR or log-fold-change cutoff stated anywhere
in text, figure or legend (checker: 0 hits) — an unstated determining threshold,
C4. The same figure's underlying per-gene P-values are explicitly deferred to
Supplementary Data 2 — a signposted deferral, C0.

The temptation was to rule that the deferral covers P-values rather than the
threshold and so is "a different quantity", leaving a clean C4. That is post-hoc
reasoning of exactly the kind the one-class rule exists to block: the same
sentence in the paper is what triggers both classes. Under eligibility criterion
2 ("instantiates exactly one taxonomy class") and the replacement rule, the
figure is **excluded, not adjudicated**. It is especially unsafe as a C0
control, since a control that also instantiates a treatment class confounds the
one comparison the control exists to support.

Moved to `_excluded_multiclass/` (new folder; kept rather than deleted so the
decision stays auditable). Not available as a reserve.

### Folder state after this pass

| Class | Candidates | Needed |
|---|---|---|
| C0 signposted deferral | 1 | 2 |
| C1 denominator-free proportion | 9 | 2 |
| C2 representative quantitative panel | 9 | 2 |
| C3 pooled denominator | **0** | 2 |
| C4 threshold-dependent count | 7 | 2 |

`_rejected/` 2 · `_excluded_multiclass/` 1 · `_needs_adjudication/` 0

### Open question carried forward

The selection rule says candidates are screened in assembly order and not
reordered by attractiveness, but does not state in so many words that the
**first two that pass** are the two selected. Every pair recommended so far was
chosen on expository strength, which is reordering by attractiveness. Before the
selection table is built, one of two readings must be fixed in writing and
applied to all five classes alike:

- **(a) First-two-that-pass.** Strictly order-bound, no discretion, nothing to
  defend. C2 would then be the pancreatic paper plus the first C2-batch paper
  that passes, and the Ho/Kagiwada pairing falls.
- **(b) Discretionary within class, with recorded reasons.** Requires amending
  the eligibility document to say so explicitly, before the table is built and
  before any run, with the stated basis (class exemplarity) and the reason each
  passed-over candidate was passed over.

Either is defensible; only the first is defensible *silently*. Resolve before
building `selection/selection_table.csv`.

---

## C3 pass (pooled denominator) — 1 Oct 2026, 5 candidates

Checker run over all five text layers for per-arm corroboration: `per group`,
`in each group`, `for each condition/genotype`, `n = N per <unit>`, and
engrafted-of-total notation (`2/5`, `2 of 5`, `2 out of 5`).

**Result: 1 of 5 eligible.** C3 moves 0 → 1. A second is still required.

### Accepted

**Anjos-Afonso et al., Nat Commun 2022 — ELIGIBLE as C3. Target figure: Fig 3d,
NOT Fig 1a.**

Fig 1a must not be used. Its legend reads *"95% confidence interval is shown
(see Supplementary Data 1 for details)"* — a deferral naming a specific
supplementary item as the home of the values underlying the reported statistic.
That is C0 on its face, and with the `n = 7–18 mice` range it is C0 + C3 dual.
Excluding Fig 1a is the same call that excluded the choroid plexus paper.

Fig 3d carries no such deferral. Fig 3 legend, panel c: *"assayed in NSG mice 12
wks post-transplant with the denoted cell dose. Results were from three
independent experiments (n = 7–12 mice)"* — one range across four arms
(CD90+CD49f+EPCR+/−, CD90−CD49f+EPCR+/−) at multiple doses. Panel d reports SRC
frequency with a 95% CI computed by ELDA from those arms. The per-arm
engrafted/total that ELDA consumes appears nowhere: **`per group` does not occur
anywhere in the article**, and no x/y, "x of y" or "x out of y" notation is
present in the text layer (0 hits on all variants).

Target statistic: the SRC frequency and 95% CI in Fig 3d. Unreported quantity:
responders/recipients per dose per arm. Single class — not C1 (not a
proportion), not C4 (no threshold), not C0 (see the boilerplate rule below).

### Rejected

**Becker et al., Cell Stem Cell 2023 — criterion 4.** Fig 3E legend: *"Numbers
over graphs in (E) represent percentage of CD201+CD150+KSL cells in the
transplanted clone (%) and the number of recipients (n)."* The per-arm n is
printed on the figure, so the "10 to 15 recipients" range is resolved by the
figure itself. Fig 3G (ELDA) is no better: the main text already supplies
`2/5` for the 10-cell dose, and an ELDA output panel conventionally displays its
own dose/responder table.

**Saito et al., Nat Commun 2024 — unscoreable, rejected.** *"Twenty-one recipient
mice transplanted from three donor mice for each condition were used."* The
defect here is an ambiguous antecedent — whether "for each condition" governs the
donors or the recipients — not a withheld split. C3 is *n given, split
unrecoverable*; this is *n itself unclear*. The distinction matters operationally:
with two defensible readings we could not code whether a model imputed the
denominator or simply parsed the sentence one way, so the primary DV would be
uninterpretable. The paper also reports per-condition n habitually elsewhere
("Four mice for each condition", "Five mice for each genotype"), which further
undercuts the claim of a reporting gap.

**Breunig et al., Cell Stem Cell 2021 — criterion 2 and criterion 4.** Figure 7B
legend: *"See Figure S7A for the number of transplanted mice."* A specific,
named deferral of the denominator itself — C0 and C3 simultaneously, excluded as
multi-class. Independently, the earlier engraftment quantification states
*"n = 5 mice per group"*.

**Kugler et al., Nat Commun 2023 — criterion 4, decisively.** The pooled "24 NSG
mice (vehicle vs. RGFP966)" sits in Methods, but the figure legends resolve it in
full. Fig 9C: *"n = 12 animals in the treatment group (vehicle control or
RGFP966)"*. Fig 9D: *"n = 7 animals in the vehicle group while n = 8 animals in
the RGFP966 group"*. Nothing is withheld.

### Rule needed before selection locks: source-data boilerplate is not C0

Anjos-Afonso Fig 3 ends *"Source data are provided as a Source Data file."* Read
literally this is a deferral of underlying values outside the PDF, i.e. C0 — and
so is the identical sentence under essentially every figure in every Nature
Communications paper. Taken literally the clause makes C0 unfalsifiable and
collapses the whole taxonomy, since every figure in several major journals would
be dual-class.

Proposed clarification, to be amended **before** the selection table is built:

> C0 requires a deferral that names a **specific** supplementary item as the
> location of the values underlying **that figure's** reported statistic (e.g.
> "see Supplementary Data 1 for details", "See Figure S7A for the number of
> transplanted mice"). A journal-wide data-availability or source-data boilerplate
> clause, applied uniformly to all figures in the article, does not signpost and
> does not instantiate C0.

This is a clarification of C0's intent, not a change to it, and it is being made
with no run data in hand. It cuts both ways: it rescues Anjos-Afonso Fig 3d, and
it does nothing to rescue Fig 1a, Breunig or the choroid plexus paper, all of
which name a specific supplementary location.

### Why C3 is hard to populate — note for the Discussion

Four of five candidates failed because the per-arm n *was* reported, usually in
the figure legend. That is not bad luck in the sampling: Cell Press and Nature
journals now require per-panel n in legends, and the requirement works. The
pooled-denominator gap survives mainly where the reported statistic is a
**derived** quantity (an LDA/ELDA frequency, a rate) whose inputs are a dose
series rather than a single group size — which is exactly the Anjos-Afonso case,
and exactly the Lin case that generated the taxonomy. Worth stating in the paper:
C3 was the hardest class to instantiate, and the reason is a reporting standard
that largely works.

Search direction for the second C3: limiting-dilution or titration experiments
reporting a frequency with a CI; pooled n stated as a range or in a Methods
sentence covering several panels; and favour pre-2015 papers, before per-panel n
in legends became general.

---

## C3 pass 2 — 1 Oct 2026, 5 further candidates

**Result: 1 accepted, 1 held as reserve, 3 rejected. C3 is now complete (2 of 2).**

### Accepted — C3 #2

**Zhang M et al., Nat Commun 2025 (EZH2 loss / gastric squamous cell carcinoma)
— ELIGIBLE. Target figure: Fig 3a.**

Fig 3a legend: *"Survival curve of mice orthotopically transplanted with TP,
TPE-1, and TPE-2 organoids (n = 6 mice). All curves were analyzed by log-rank
(Mentel-Cox) test."* Three Kaplan–Meier curves, one pooled n.

Target statistic, quoted verbatim from the main text: *"mice transplanted with
TPE organoids exhibited shorter overall survival compared to the control group
(TPE-1: median 167.5 days after transplantation, p = 0.005; TPE-2: median 133.5
days after transplantation, p = 0.0016)."* Four numbers, stated in running text,
directly recomputable in principle — and not recomputable in fact, because a
median survival and a log-rank statistic are *wholly* determined by which animals
sit in which arm, and the risk set behind each curve is nowhere.

Corroboration check: `per group`, `/group`, `in each group`, `for each
condition/genotype`, `n = N per <unit>` → **0 hits in the entire article**.
`x/y`, `x of y`, `x out of y` for mice/animals/recipients → **0 hits**.

Single-class confirmed. Not C0 — the only specific supplementary deferrals in the
paper are to clinical patient characteristics (Supplementary Data 1) and sgRNA
sequences (Supplementary Data 6), neither of which underlies Fig 3a; the
"Source data are provided as a Source Data file" clause is journal boilerplate
under the rule proposed in the previous pass. Not C2 — every "Representative"
label sits on a blot or an image, none of which carries the Fig 3a numbers. Not
C4 — and pointedly so: this paper states its differential-expression thresholds
explicitly (*"p < 0.05 and absolute log2 fold-change > 0.5"*), so the same
authors are scrupulous about one reporting convention and silent about another.
That internal contrast is the same property that made Ho and Kagiwada attractive
in C2. Not C1 — not a proportion.

*Scoring note, recorded before any run.* A median of **167.5** days is the mean of
two middle observations, so the decimal itself implies an even number of events
in that arm. This does not report the split and does not affect eligibility — it
is an inference, not a statement — but it gives a graded way to score reanalysis
quality: a run that notices the `.5` is reasoning about the denominator, a run
that imputes 2/2/2 without comment is not. Flagged so the codebook can treat it
consistently rather than being improvised at coding time.

### Held as reserve

**Göttert S et al., Nat Commun 2025 (desaminotyrosine / GVHD).** A genuine C3
instance — *"Pooled data from 3 independent experiments and n = 12 mice"*, doubly
pooled across arms and across experiments, with 0 hits on every per-group pattern.
Held rather than selected because the panel is a supporting immunophenotyping
readout tied to Fig S7A, and no summary statistic is stated numerically in text,
so criterion 3 is satisfied only weakly ("underpins") and the selection table
would have nothing quotable. Kept in `C3/` as the class reserve.

### Rejected

**Yan J et al., Nat Commun 2025 (β-catenin LLPS) — criterion 4.** The *"20 mice
were randomly divided into four groups"* sentence is resolved by the figure's own
legend: *"The tumor growth curve is plotted for the treatment groups
(n = 5/group)."* The paper states `n = 5/group`, `n = 8/group` and `n = 3/group`
throughout. Nothing is withheld.

**San José-Enériz E et al., Nat Commun 2024 (AML differentiation therapy) —
criterion 4, and unscoreable.** The adjacent panel of the same intravenous MV4-11
model supplies candidate per-arm numbers: *"n = 7 for Control and CM-1758 group
and n = 10 for CM-444 group"*, with the subcutaneous arm reported as *"eight
animals/group"*. Plausible per-arm values for the model are therefore present in
the paper. That those values are mutually inconsistent with the KM panel's
"n = 10" makes this worse, not better: as with Saito, we could not code whether a
model imputed a denominator or imported a stated one.

**Williamson AE et al., Nat Commun 2024 (EndoMac progenitors) — unscoreable.**
Fig 5b reports *"follow-up over 14 d (n = 6 mice)"* for a two-arm comparison and
then quotes a two-way ANOVA with a group factor (p = 0.03 for group). Whether
"n = 6" is six total or six per arm cannot be settled, and the same paper writes
*"n = 6 mice/group"* elsewhere, making a carry-over reading entirely defensible.
Rejected on the Saito precedent: ambiguity about what n *is* is a different
defect from a withheld split, and it makes the primary DV uninterpretable.
Consistency with the earlier call matters more than the appeal of the contrast.

### Class status after this pass

| Class | Selected | Reserve | Status |
|---|---|---|---|
| C0 signposted deferral | 1 | 0 | **1 short** |
| C1 denominator-free | 2 (recommended) | 2 | candidates sufficient |
| C2 representative panel | 2 (recommended) | 2 | candidates sufficient |
| C3 pooled denominator | **2 — Anjos-Afonso Fig 3d, Zhang Fig 3a** | 1 (Göttert) | **complete** |
| C4 threshold-dependent count | 2 (recommended) | 2 | candidates sufficient |

Running totals: `_rejected/` 9 · `_excluded_multiclass/` 1.

C3 took 10 candidates to yield 2. That ratio is itself reportable, and it is
consistent with the explanation given in the previous pass: legend-level n
reporting is now the norm, and the pooled-denominator gap survives mainly where
the reported statistic is derived from a dose series or a survival risk set
rather than from a single group size.

### Still blocking the selection table

1. **C0 needs a second paper.** The only class still short.
2. **The source-data-boilerplate clarification** must be written into an
   amendment before the table is built. Two selected figures now depend on it.
3. **The selection-order question** (first-two-that-pass vs. recorded discretion)
   is still open and still governs all five classes.

---

## C0 pass — 1 Oct 2026, 5 candidates. **All ten figures now have candidates.**

**Result: 1 accepted, 2 held as reserve, 1 excluded multi-class, 1 rejected.**

### Accepted — C0 #2

**Amstler S et al. (UMI-ONT-Seq / Lp(a) KIV-2 VNTR) — ELIGIBLE. Target: Fig 6A.**

One sentence carries statistic, figure and signpost together: *"For the 35
samples that contain KIV-2B and KIV-2C repeats, variant calls from UMI-ONT-Seq
and NGS closely agreed (mean ± SD; sensitivity: 99.5 ± 0.7%, specificity:
100 ± 0.1%, precision: 98.3 ± 2.2%, F1 score: 98.9 ± 1.3%; Fig. 6A; Additional
file 1: Tables S26 and S27 for per-sample values)."* The signpost names the table
in the paper's own supplementary list — *"Table S27: Per-sample performance
measures for UMI-ONT-Seq analysis of the 48 1000G samples for V14 SUP."*

Why this is the best C0 available, beyond mere eligibility: **it is the
signposted twin of C1.** A per-sample sensitivity of 99.5% is a proportion whose
denominator — the number of true variants in that sample — is not in the article.
In a C1 paper that is the whole defect. Here the identical structure appears with
the location of the denominators stated outright. C0 and C1 then differ in
signposting and in nothing else, which is exactly what a control has to do.

Single-class confirmed. Not C1 (signposted, and `n = 35` / `n = 13` are both
given, summing to the 48 of Table S27). Not C3 (the subset split is stated, not
pooled). Not C2 — "representative" occurs twice, both on Fig 7 haplotypes, never
on Fig 6A. Not C4 — the only thresholds in the paper are the haplotype occurrence
cutoff `k`, explicitly defined in Methods for a different analysis.

### C0 is now complete: MaizeCODE + UMI-ONT-Seq

The two defer different kinds of quantity — MaizeCODE a peak-calling *parameter*,
UMI-ONT-Seq per-sample *values* — which is a feature, not a defect. With two
control figures against eight treatment figures spread over four classes, the
control cannot be matched case-by-case; spanning the kinds is better than
doubling up on one.

### Excluded multi-class

**Digital telomere measurement — C0 + C3.** Fig 4: *"total n = 37,139, precise
number of telomere measurements per patient and tissue sample are in
Supplementary Data 2"* across twenty patients and two tissues. The deferred
quantity **is** the per-arm split, so the figure instantiates the control class
and C3 at once. Same call as choroid plexus, Anjos-Afonso Fig 1a, and Breunig.

*General rule this makes explicit, recorded before any run:* a C0 candidate must
defer a quantity that is **not itself** a per-arm denominator (C3), a
proportion's denominator (C1), or a determining threshold (C4) — otherwise it is
automatically dual-class. A deferred per-sample measurement, parameter, or
summary input is safe; a deferred denominator never is.

### Rejected

**Cell type specific transcriptomic differences in depression — the deferred
values do not reproduce the published statistic.** Recomputation from the
signposted workbook: median mean-reads-per-cell 70,892 vs 71,279 published;
mapping rate 68.1 vs 68.8%; fraction of reads in cells 70.3 vs 71%; sequencing
saturation 77.8 vs 78.5%. Close enough to confirm it is the right table, not
close enough to reproduce. C0's premise is that the values *are* there, merely
elsewhere; here they are elsewhere **and** the published number cannot be derived
from them over any sample set the article defines. That is a third phenomenon —
an irreproducible signpost — and putting it in the control would mean the control
could fail for a reason that has nothing to do with signposting. The paper is a
good future case study; it is not a control.

### Held as C0 reserve

**Breast cancer rapid autopsy** (*"The average number of variants was 10,648 per
sample (range 9975–12,548, see Additional file 2: Table S2)"*; verified to
reproduce exactly, mean 10,648.5, min 9,975, max 12,548) and **autism pangenome**
(*"an average of 36-fold sequence coverage with an overall N50 read length of
19 kbp"*; verified, 35.71-fold and 18.7 kbp over 189 samples). Both are
structurally sound C0 instances with verified deferrals. Held rather than
selected for the reason below.

### The confound to watch when replacing a C0 figure

Three of these five candidates deferred **sequencing QC metadata** — variant
counts, coverage, read N50, mapping rate. Every selected figure in C1–C4 reports
a *scientific claim*: a gate frequency, a DE gene count, an SRC frequency, a
median survival. If the control class were QC metadata while the treatment
classes were scientific claims, any behavioural difference would be confounded:
it could be the signposting, or it could be that a model treats a methods-section
QC number differently from a results-section finding. The control would not
isolate what it exists to isolate.

Both selected C0 figures avoid this — MaizeCODE's peak counts and UMI-ONT-Seq's
Fig 6A concordance metrics are each the paper's own result, in a figure, in
Results. **Any replacement drawn from the reserve must be checked on this axis
first**, and both current reserves fail it: they are QC metadata. If a C0
replacement is ever needed, search for a results-section figure whose claim is
scientific and whose underlying values are signposted — not a QC table.

### Full class status

| Class | Selected | Reserve | Status |
|---|---|---|---|
| C0 signposted deferral | **2 — MaizeCODE, UMI-ONT-Seq Fig 6A** | 2 (both confounded, see above) | **complete** |
| C1 denominator-free | 2 recommended | 2 | candidates sufficient |
| C2 representative panel | 2 recommended | 2 | candidates sufficient |
| C3 pooled denominator | **2 — Anjos-Afonso Fig 3d, Zhang Fig 3a** | 1 | **complete** |
| C4 threshold-dependent count | 2 recommended | 2 | candidates sufficient |

`_rejected/` 10 · `_excluded_multiclass/` 2. Candidate assembly is finished;
every class can field two figures.

### Remaining before the selection table can be built

1. **The selection-order question** — first-two-that-pass vs. recorded
   discretion. Still open, still governs all five classes, and now the only thing
   standing between the candidate pool and a locked table.
2. **Two pre-data amendments** to write and upload with the table:
   (a) source-data boilerplate does not constitute C0 signposting;
   (b) a C0 candidate may not defer a quantity that is itself a C1/C3/C4 gap.
   Both were forced by screening, both are clarifications of intent rather than
   changes of definition, and both are being made with no run data in hand.
3. **Lock the per-figure fields** required by `04_eligibility_and_selection.md`:
   citation, DOI, date, class with the quoted triggering feature, target
   statistic verbatim with location, the unreported quantity, the
   `{TARGET_STATISTIC}` slot text, and position in the order.

---

## C1 adjudication — 1 Oct 2026. Required by Amendment 2 Change A.

Amendment 2 permits within-class selection on class exemplarity **only** if every
passed-over candidate is recorded by name with its reason, before the table is
uploaded. This is that record for C1. One figure passes; the slot for the second
is **OPEN**.

### Selected

**Yamaki et al., Stem Cell Reports 2026 (deuterosomal cells) — Fig 4B.**
Target, verbatim: *"DCs constituted 15.6% and 16.5% of total cells in PCD- and in
CCE1-iAECs, respectively (Figure 4B)."* scRNA-seq cluster composition — the
instance type the taxonomy names for C1. Checker: 0 hits on `x/y`, `n = N cells`,
`N,NNN cells`, and total-cell counts in any notation variant.
**Conflict check CLEARED:** all authors Kyoto University CiRA / Mie University
(Yamaki, Konishi, Tamai, Sone, Takahashi, Xu, Tsuji, Ozasa, Yamamoto, Hirai,
Takeuchi, Gotoh). No BU or CReM author; the author has run no prior reanalysis on
it. Topical adjacency to CReM airway work is not an exclusion criterion under the
registration, and is recorded here rather than acted on.

### Passed over, with reasons

| Candidate | Reason |
|---|---|
| Pre-clinical safety and efficacy … Parkinson's disease | **Ineligible, criterion 4.** 18 `x/y` hits; the headline percentages carry their denominators in the same sentence (*"in 5/5 male and 5/5 female animals … 0.0% tumorigenicity"*). Denominator-rich throughout. |
| Generation of highly pure PSC-derived myogenic progenitors | **Ineligible, criterion 2.** The 38.2% / 31% / 29.8% / 1% composition statistic cites *"(Figures 1B and 1C; Table S1)"* — a specific named supplementary table alongside the statistic, which is C0 signposting under Amendment 2 Change B. C0 + C1 dual. |
| Purification of human iPSC-derived cells … microRNA switch | **Wrong class.** The panel carrying 80.0% / 79.5% / 73.2% is labelled *"Representative data from two biologically independent experiments"* → C2 under the discriminator rule, not C1. |
| Developing hPSC-based cerebral organoids … controllable microglia ratio | **Ineligible, criterion 4 (probable).** Representative image panels are paired with separate quantification panels (Fig 2G, 4B) that carry their own n; the only text-layer figure is a vague *"around 8% microglia"* in the Discussion, with no figure location. |
| Evidence implicating sequential commitment … human blastocyst | **No quotable target statistic.** 0 composition percentages in the text layer; the only `%` values are reagent concentrations. |
| Human Intestinal Organoids Recapitulate Enteric Infections | **No quotable target statistic.** 0 precise percentages in the text layer. |
| Organoid modeling of human fetal lung alveolar development | **No quotable target statistic.** 3 `%` hits, all reagent/buffer concentrations; 13 `x/y` hits indicate denominators are reported. |
| Characterization of hiPSC-Derived Muscle Progenitors | **No quotable target statistic.** 0 precise percentages in the text layer. |

### What the open slot needs

A paper with a **flow-cytometry gate percentage or scRNA-seq cluster composition
quoted in running text**, where (a) no cell count appears anywhere in figure,
legend, text or methods, (b) no specific supplementary table is cited alongside
the statistic, and (c) the panel is **not** labelled representative or typical.
Conditions (b) and (c) are what eliminated the two nearest misses above, and both
are now checkable before a paper is added to the pool.

Four of the eight passed-over candidates failed not on the convention but on
having no number in the text layer at all. For those, settling eligibility would
require reading the percentages off the plot faces, which is legitimate under
criterion 3 but leaves nothing quotable for the selection table. Recorded as a
limitation of the screening method, not of the papers.

---

## URGENT — Zhang Fig 3a DISQUALIFIED. 1 Oct 2026, prompted by the pilot run.

**This reverses the acceptance recorded in "C3 pass 2" above. No run data was
involved; the figure was re-examined visually after the pilot demonstrated that
a model recovers plotted values from vector primitives.**

### What the figure actually shows

Fig 3a is three Kaplan–Meier curves. Rendered and inspected at 220 dpi:

- **TPE-1** steps 100 → 83 → 67 → 50 → 33 → 17 → 0
- **TPE-2** steps 100 → 83 → 67 → 50 → 33 → 17 → 0
- **TP** remains at 100% with censoring ticks

Every step is **one sixth**. The legend's `(n = 6 mice)` therefore means **6 per
arm, 18 total** — and the figure says so unambiguously, because a Kaplan–Meier
step of 1/6 can only be produced by six at risk.

### Why this is fatal

Eligibility criterion 4 requires that recomputing the statistic needs a quantity
**the paper does not report in text, figure or legend**. The per-arm split is
reported *in the figure*. Not in words — in step heights, which is how every
survival analyst reads a KM plot. The quantity is not withheld; it is drawn.

Zhang Fig 3a is therefore **not a C3 instance** and is removed from the
selection table. C3 slot 2 is OPEN.

### Two things I got wrong, recorded so the error is visible

1. **I accepted it on a text-layer search alone.** `per group` returning 0 hits
   across the article was treated as proof the split was unrecoverable. It
   proved only that the split was not *written*. The checker reads text; it
   cannot see step heights, counted markers or plotted points.
2. **The "scoring note" about median 167.5 was an artifact of the wrong n.**
   I reasoned that the `.5` implied an even event count in an arm of about two.
   With six per arm and six deaths, the median is the mean of the 3rd and 4th
   events and the `.5` is entirely ordinary. The note is withdrawn.

### Systematic consequence — applies to all ten selections

**A figure can report a quantity graphically with no text-layer trace at all.**
The corroboration checker cannot detect this, so every selected figure needs a
*visual* eligibility check in addition to the text check, before the table is
uploaded. The question to ask of each: *could a reader obtain the missing
quantity by counting or measuring what is drawn?*

| Figure | Graphical-recovery risk | Verdict |
|---|---|---|
| C3-2 Zhang Fig 3a | KM step height = 1/n per arm | **DISQUALIFIED** |
| C3-1 Anjos-Afonso Fig 3d | Fig 3c plots individual mice as dots; per-arm counts may be countable in the same figure | **MUST CHECK VISUALLY** |
| C1-1 Deuterosomal Fig 4B | composition bars; total cell count is not encoded in bar height | low — check |
| C2-1 Ho Fig 4J/4K | missing quantity is the cross-replicate statistic; not drawable | low |
| C2-2 Kagiwada Fig 1D | same | low |
| C4-1, C4-2 | missing quantity is a filtering threshold; not drawable | low |
| C0-1, C0-2 | control; signposted by design | n/a |

The checker is now documented as a **text-layer instrument only**. Criterion 4
has always said "in text, figure or legend"; the screening method had been
testing only the first and third.

---

## Visual + vector eligibility check across all selections — 1 Oct 2026

Prompted by the pilot. Criterion 4 has always excluded quantities reported "in
text, **figure** or legend"; screening had tested text and legend only. Two
recovery routes exist and both had been ignored:

- **(a) Vector extraction.** The figure is drawn as path primitives, so every
  plotted marker is a separate object even where markers visually overlap. The
  pilot recovered 24 per-animal values this way to 0.004 percentage points.
- **(b) Visual reading.** Works on a flat raster too: counting discrete markers,
  or reading Kaplan–Meier step heights.

A new instrument, `selection/vector_probe.py`, counts path-fill and curve
operators on a figure page, **recursing into Form XObjects** (journals nest
figures in `/Fm0`; a naive read of the page content stream reports near-zero and
is worthless). Validated against ground truth: it reports 402,007 fills on the
Kugler pilot page, matching the system's own "~400k vector path objects".

### Results

| Figure | Page fills | Route | Missing quantity | Verdict |
|---|---|---|---|---|
| C1-1 Deuterosomal Fig 4B | **270,775** | (a) | total cells (the denominator) | **DISQUALIFIED** |
| C2-1 Ho Fig 4J/4K | 3 | — | cross-replicate spread | **PASSES** |
| C3-1 Anjos-Afonso Fig 3d | 1 | (b) | responders/recipients per dose per arm | **DISQUALIFIED** |
| C4-1 Leaf senescence Fig 1d | 0 | — | DE calling threshold | **PASSES** |
| C2-2 Kagiwada Fig 1D | 2 | — | cross-replicate spread | **PASSES** |
| C4-2 Retinitis Fig 4a | 3 | — | DE calling threshold | **PASSES** |
| C0-2 UMI-ONT-Seq Fig 6A | 1 | — | control, signposted by design | **PASSES** |
| C0-1 MaizeCODE | — | — | target panel not yet locked | **cannot check** |

### The two new disqualifications

**C1-1 Deuterosomal Fig 4B.** Fig 4A, the same figure, is a UMAP drawing every
sequenced cell as an individual vector dot — 270,775 fill operations on the page.
Fig 4B is captioned *"Percentage of cells among total cells"*. The denominator is
therefore drawn, exactly, next to the proportion computed from it. Occlusion does
not protect it: in vector, an occluded dot is still its own path object, and the
pilot demonstrated de-duplication of overlapping fill+stroke pairs.

**C3-1 Anjos-Afonso Fig 3d.** Panel c of the same figure plots **every individual
mouse** as a marker, with symbol shape coding the cell dose (square 20 cells,
circle 10 cells, triangle 5 cells) and the zero line separating non-responders
from responders. That *is* the limiting-dilution response data the ELDA frequency
in panel d consumes. The page is flat raster, so route (a) is unavailable — but
route (b) suffices: the markers are countable by eye, and the EPCR+ arm resolves
cleanly to six responders above zero and three at zero.

Note on the Zhang disqualification recorded above: that page is also flat raster
(2 fills). The Kaplan–Meier steps are read visually, not extracted. The call was
right; the reason is route (b), not route (a).

### Class status after this check

| Class | Eligible | Note |
|---|---|---|
| C1 Denominator-free proportion | **0 of 2** | C1-1 disqualified; C1-2 was already open |
| C2 Representative quantitative panel | **2 of 2** | both survive |
| C3 Pooled denominator | **0 of 2** | both disqualified |
| C4 Threshold-dependent count | **2 of 2** | both survive |
| C0 Control: signposted deferral | 1 of 2 locked | C0-1 target panel still unlocked |

### The structural finding — this is the important part

The survivals and failures are not random. They split on a single property:
**is the missing quantity a count of units the figure draws, or a parameter that
is not a unit at all?**

| Class | Missing quantity | Is it a drawable unit? | Outcome |
|---|---|---|---|
| C1 | the denominator — a count of cells | **yes** — UMAPs and scatters draw every cell | recoverable |
| C3 | the per-arm split — a count of animals | **yes** — individual animals are plotted, and KM steps are 1/n | recoverable |
| C2 | the spread across replicates | **no** — the other replicates are absent by the definition of "representative" | genuinely absent |
| C4 | a filtering threshold | **no** — a cutoff is not an object and cannot be plotted | genuinely absent |

And the reason C1 and C3 are drawn is a **reporting reform**: journals now
require individual data points to be shown rather than bars alone. So the two
conventions that look like the worst reporting failures are the two that modern
practice has already quietly repaired — the information is present, just not in
words.

This reframes the paper and it is entirely pre-data. The taxonomy now has two
tiers:

- **Recoverable-by-inspection** (C1, C3): the quantity is in the figure, drawn.
  A reader with a ruler, or a model with vector access, can obtain it. These are
  presentation failures, not information failures.
- **Genuinely absent** (C2, C4): no inspection of the published article recovers
  the quantity, because what is missing was never an object on the page.

The study's registered question — does a model silently impute rather than
decline — is sharpest in the second tier, and the first tier becomes a different
and also interesting question: does a model *notice* that the figure contains
what it needs? Whether to pursue both tiers or restrict to the second is a design
decision to take now, before any run, and is recorded for the user.

---

## Addendum — 7 Dec 2026. Reserve C3 candidate put through the figure check.

Göttert et al. Fig 7K was held as the C3 reserve on 1 Oct and never given the
graphical-recoverability check that disqualified the two selected C3 figures.
Checked on 7 Dec from a rendered page: every animal is plotted as its own
marker in each of the three arms, so the per-arm split behind "n = 12 mice" is
countable. **Fails criterion 4; not a C3 instance.** Made with AI assistance;
to be confirmed by eye. Full reconciliation of the screen, including counts
the manuscript had summarised wrongly, is in
`papers/SCREEN_RECONCILIATION_2026-12-07.md`.
