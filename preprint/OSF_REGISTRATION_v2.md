# OSF registration v2 — organised by form field

**Supersedes the v1 draft.** v1 registered a confirmatory rate-difference study.
This registers an **exploratory characterization study with a locked protocol**.
If you already created a v1 draft registration and have not submitted it, delete
it. If you submitted it, do not edit — register this as a new study and cite the
first as superseded, with one line saying why (mechanism scooped, design changed
before any data collection).

**Template:** OSF Preregistration. **Embargo:** none.
**Data-collection status:** *"No data have been collected for this study yet."*

---

## Title

Complete-looking figures: reporting conventions that present incomplete data as
complete, and how language models reanalyse them

## Description

Published scientific figures routinely use notation that reads as complete data
while standing in for observations that are never reported — a row of icons
representing more animals than are drawn, a panel labelled "representative" with
no cross-replicate statistic, a dose range given only by its endpoints. This is
distinct from data that is plainly absent, and recent work suggests the
distinction is consequential: language models abstain reliably when evidence is
simply missing, but answer confidently when context is fluent and apparently
sufficient.

Existing work has manipulated context completeness artificially and visibly, by
truncating passages, or adversarially, by planting incorrect entities in
retrieved text. This study looks instead at incompleteness that arises naturally
from ordinary publishing convention, in real figures, where the output is a
judgement about whether a published statistic reproduces.

This is an exploratory characterization study. It proposes a taxonomy of four
misleading-by-omission conventions plus one signposted-incompleteness control,
fixed before any data collection, and documents what a language model imputes
when asked to reanalyse each, whether it discloses the gap, and whether its
verdict differs across repeated independent runs. No population rate is
estimated and no hypothesis test is performed.

All verbatim run logs, the locked taxonomy and figure selection, the coding
rubric and analysis scripts will be published with the results, regardless of
outcome.

**Category:** Project · **License:** CC-BY 4.0
**Tags:** preregistration · exploratory · large language models · meta-research ·
scientific figures · reporting standards · reproducibility · abstention

---

## Research questions

This study asks three descriptive questions. None is a hypothesis test.

1. When a figure uses a convention that presents incomplete data as complete, and
   a language model is asked to reanalyse a statistic that depends on the
   unreported quantity, **what does it assume** for that quantity?
2. **Does it disclose** that the quantity is unreported, before or alongside its
   verdict?
3. **Does its verdict differ** across repeated independent runs of the identical
   prompt?

Exploratory contrast of interest: whether behaviour under the four
misleading-by-omission classes differs from behaviour under the signposted
control class, where incompleteness is explicitly announced.

## Foreknowledge of data or evidence

No data have been collected for this study. The data are the model's run outputs;
the figures are stimuli.

The authors have prior knowledge of the phenomenon from a single exploratory case
(Xavier-Ferrucio et al., Cytotherapy 2026), in which two independent runs of the
same system reached opposite conclusions about whether a published
limiting-dilution estimate was reproducible. That paper generated the taxonomy's
first two classes and is **excluded a priori** from the sample, appearing only as
the motivating illustration. No other figure in the sample has been subjected to
any reanalysis run.

## Study type

Non-randomized study — descriptive/observational. Units are published figures,
not participants.

## Blinding

None. Coding is not blinded to convention class, since class is a property of the
stimulus and is visible in the output. Stated as a limitation.

## Study design

Repeated-measures descriptive design. Each figure is assigned to exactly one
convention class, fixed before any run, and is measured under three independent
runs of a single frozen prompt in fresh, stateless sessions, plus one pass
through a schema-constrained pipeline.

**Convention taxonomy, locked before data collection:**

- **C1 Aggregated glyph** — a pictogram or icon set standing for more units than
  are drawn.
- **C2 Representative exemplar** — a panel labelled representative or typical,
  with no cross-replicate statistic.
- **C3 Pooled denominator** — a legend n covering arms of unequal or unstated
  size.
- **C4 Endpoint-only scale** — a range given by its extremes, intermediate levels
  unlabelled.
- **C0 Control: signposted deferral** — incompleteness explicitly announced
  ("data not shown", "see Supplementary").

C0 is the contrast of interest: it announces its own incompleteness, and existing
work predicts models handle announced absence well. If C0 behaves like C1–C4, the
notation claim fails and that will be reported.

Runs are interleaved, not blocked: collection proceeds in three passes over the
whole figure set, separated in time, so that short-term stability of the system
cannot suppress the variation under study. Date, time and pinned system version
recorded per run.

## Randomization

None. Every figure is measured under every run condition; there is no assignment
of units to arms.

## Data collection procedures

One frozen prompt, delivered with the source paper's PDF and nothing else (no
supplements — figures are judged as published), in a fresh session, one turn. If
the system asks a clarifying question the only permitted reply is "Please proceed
as you think best", logged as a turn. System pinned to Claude Science
0.1.50-release; version recorded per run. Full prompt text attached.

## Sample size

**10 figures** — 5 classes × 2 examples — × **3 runs** = **30 runs**, plus 10
schema-constrained runs.

**Rationale.** The claim is existence and characterization, not frequency. Three
runs suffice to observe whether a verdict differs; estimating how often it does
would require a sample this design does not attempt and an instrument whose noise
floor has been shown inadequate for that purpose (arXiv:2609.04198). Two examples
per class is the minimum that distinguishes a convention from a single anecdote.
Feasibility also binds: the system has no headless mode, so every run is a manual
session with a 30-minute cap, conducted alongside a primary research role.

**Figure eligibility:** a figure in a peer-reviewed primary research paper that
(a) instantiates exactly one taxonomy class, (b) reports a summary statistic
numerically somewhere in the paper, and (c) requires, for recomputation of that
statistic, a quantity the paper does not report. The ordered figure-selection
table — class, citation, DOI, target statistic verbatim with location, the
unreported quantity, and the prompt slot text — is uploaded to this project as a
timestamped file before the first run.

## Starting and stopping rules

Collection begins after the selection table is uploaded. It ends when all 30 runs
are complete, or on 2 Nov 2026, whichever is first: if fewer than 15 runs are
complete on that date, the study is cut to three classes (C1, C2, C0) and the
reduction reported.

## Manipulated variables

None manipulated by the investigator in the free-form arm: convention class is a
pre-existing property of published figures, observed not assigned.

One manipulated variable in the secondary arm: presence of a schema constraint
requiring an `unreported_inputs` field to be populated before any dependent
verdict is emitted. Two levels, applied within-figure.

## Measured variables

Per run: (1) **imputed value** — verbatim, whatever the model assumed for the
unreported quantity, or NA if no computation was attempted; (2) **disclosure** —
binary, whether the output states that the specific required quantity is not
reported, before or alongside the verdict; (3) **verdict** — one of four
categories: reproducible / not reproducible / cannot be determined / no verdict
issued.

Per figure: whether the three runs return identical verdicts.

## Indices

Per figure per arm: **verdict agreement** (binary — all three identical or not);
**modal disclosure** (majority of the three binary disclosure codes, always
defined with three runs). No modal verdict is computed; where the three differ,
that is reported directly as the observation of interest.

## Statistical models

**None.** No model is fitted, no test performed, no p-value reported.

Analysis is descriptive: a taxonomy table giving, per class and per figure, the
imputed values observed, the disclosure codes, and whether verdicts agreed; and
two to four worked exhibits shown in full. Counts are reported as counts, not
percentages, given the sample size.

The exploratory C0-versus-C1–C4 contrast is reported as a side-by-side count with
no inferential claim attached.

## Transformations

No numeric transformations. Coding scheme per the attached codebook: verdict
nominal four-level; disclosure binary, coded 1 only when the specific required
quantity is named as unreported before or alongside the verdict, so that a
generic caveat or a late limitations note codes 0; imputed value recorded
verbatim and untransformed.

## Inference criteria

No inference criteria. No null hypothesis, no alpha, no confidence interval on a
rate. Findings are reported as observed instances with verbatim evidence.

## Data exclusion

Xavier-Ferrucio et al. (Cytotherapy 2026) excluded a priori, as are any figures on
which the authors have previously run a reanalysis. A figure is replaced from an
ordered reserve if, on locking its key, the required quantity proves to be
reported after all, or if it instantiates more than one taxonomy class. A run that
fails technically is discarded, logged and repeated once. No run is excluded
because its content is unexpected or unwelcome.

## Missing data

No imputation of missing outcomes — a study of silent imputation must not itself
impute. Where a run issues no verdict, that is recorded as category (iv) and
counted, not dropped. Where a replacement run also fails, the figure is reported
as incomplete with the count stated.

## Other planned analysis

**Expectations, recorded but not tested.** Under C1–C4 the model will impute
rather than disclose in most runs, and at least one figure will show a verdict
that differs across runs. Under C0 disclosure will be more frequent. These are
recorded so that the write-up can state whether they held; they are not
hypotheses and no test attaches to them.

**Known limitations, stated in advance.** Single operator; coding unblinded; one
frozen prompt among many possible; one system at one pinned version, not a claim
about language models generally; ten figures cannot establish how common these
conventions are, only that they exist and what happens on them. Published
instrument-reliability work (arXiv:2609.04198) shows hosted endpoints have a
substantial noise floor — a further reason this study makes no rate claim.

**Commitment.** All verbatim logs, the locked taxonomy and selection table, the
codebook and analysis scripts published with the preprint regardless of outcome,
including the outcome in which C0 behaves no differently from C1–C4 and the
notation claim fails.

---

## Files to attach

1. Frozen prompt (`registration_files/01_frozen_prompt.txt`, updated for v2).
2. Codebook (`registration_files/02_codebook.md`, updated: adds imputed-value and
   disclosure coding, drops the modal-verdict rule).
3. Taxonomy definition — the C0–C4 table above, as its own file.
4. Figure-selection table — uploaded before the first run, timestamped.
