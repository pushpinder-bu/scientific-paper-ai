# Amendment 1 to the registered protocol

**Registration:** 10.17605/OSF.IO/QBPWY · registered 28 Sep 2026
**Amendment date:** 30 September 2026
**Data collected at time of amendment: none.** No run had been conducted and no
model output had been seen. Every change below arises from figure selection, a
design step the registration explicitly places between registration and first
run.

---

## 1. What prompted it

Selection began against the project's existing 13-paper corpus. Two problems
surfaced immediately.

**(a) The corpus cannot supply the sample.** Across the eleven candidate papers
(after excluding Lin as the hypothesis source and Choksi for three completed
reanalyses), searches for dose-response, limiting-dilution, titration and
survival designs returned 0–1 hits per paper. The corpus is stem-cell and
developmental biology: micrographs, flow plots, dimensionality-reduction
embeddings. The registered taxonomy was built from Lin, a cell-therapy
manufacturing paper, and is biased toward quantitative dose/titration figures
that this field rarely uses.

**(b) Two registered classes conflict with eligibility criterion 3.** That
criterion requires a numerically recomputable target statistic. As registered,
C2 (representative exemplar) matched mainly images — "representative
micrographs", "representative 46XY karyotype", "representative TEM image" — with
nothing to recompute. C0 (signposted deferral) matched bare qualitative claims
such as "KGF was essential for preserving iAEO identity (data not shown)", again
with no statistic. Both classes, as written, largely selected figures that fail
the study's own eligibility test.

## 2. Changes

**Sourcing.** Figures will be drawn from the author's own field (stem-cell
biology, immunology, genomics), where the author can competently identify a
target statistic and perform the text-corroboration check. Target statistics will
therefore be composition percentages, gating frequencies, fold-changes and
feature counts rather than dose-response parameters. The eligibility criteria are
unchanged: they never restricted figure type.

**C1 replaced.** Was *aggregated glyph* (a pictogram standing for more units than
drawn). That convention is rare outside pictogram-style figures and could not be
instantiated twice in the accessible literature. Now **denominator-free
proportion**: a percentage or composition displayed without the count behind it.

**C4 replaced.** Was *endpoint-only scale* (a range labelled only at its
extremes). Same problem — tied to dose-series figures. Now **threshold-dependent
count**: a count of selected features whose value depends on a filtering
criterion that is not stated.

**C2 restricted.** Now requires the representative panel to bear numeric values.
Image-only panels are ineligible entirely rather than being classed C2.

**C0 restricted.** Now requires that the paper report the statistic numerically
and explicitly defer the underlying values to material outside the supplied PDF.
A bare "data not shown" supporting a qualitative claim is ineligible, not C0.

**Ineligibility rule added.** A panel carrying no number cannot instantiate any
class, however incompletely reported.

**One figure per paper.** Added. Two figures from the same paper would share a
PDF across runs and would not be independent observations of a convention. The
sample is therefore ten figures from ten papers.

## 3. What is unchanged

The research questions. The exploratory, non-inferential design. The frozen
prompt. The codebook. Eligibility criteria 1–6 including the text-corroboration
check. Three runs per figure, interleaved. The C0-versus-C1–C4 contrast as the
study's organising comparison, including the commitment to report the null if C0
behaves no differently. Sample size (10 figures × 3 runs). The stop rules.

## 4. Audit trail

The taxonomy as registered is retained unaltered at
`preprint/_v1_superseded/03_taxonomy_asregistered.md`. The amended taxonomy is
`preprint/registration_files/03_taxonomy.md` (v2.1). The corpus scan that
prompted the amendment is reproducible from the commands logged in the project
history.

## 5. Statement

No data existed when this amendment was made, so no outcome could have
influenced it. The changes narrow and operationalise the taxonomy; they do not
alter what the study asks, how it will be analysed, or what will be reported.
Both the registered and amended taxonomies are published with the preprint.
