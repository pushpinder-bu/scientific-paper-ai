# AsPredicted pre-registration — draft for submission

**Submit before any run of the confirmatory study.**
Read it once and make the predictions in Q8 your own before pasting — they are
the part that has to be yours.

**Platform note.** This draft is longer than AsPredicted's short form comfortably
takes, and AsPredicted registrations cannot be edited once submitted. Two
options:
- **OSF Registries** (recommended for this text) — no length limit, gives a DOI,
  supports an embargo, and accepts the paper-selection table as an attachment.
  Use the Open-Ended Registration template and paste these sections as they are.
- **AsPredicted** — faster, but compress each answer to a few sentences and
  attach nothing. If you later extend the sample, submit a **second** AsPredicted
  registration for the extension and cite both; do not silently revise.

Either way the timestamp is what matters. The paper-selection table (papers 1–8
confirmatory, 9–16 reserve, in order) must be fixed and submitted alongside.

**Title:** Assumption instability in LLM reanalysis of published figures
**Author:** Pushpinder Bawa (sole author)

---

## 1. Has data collection begun for this project?

**No data have been collected for this study yet.** No run of this study has
been conducted. The data of this study are the model's run outputs (verdicts,
flags, imputed values); the papers are stimuli, not data.

*Disclosure.* A single-paper exploratory observation (Xavier-Ferrucio et al.,
*Cytotherapy* 2026) generated this hypothesis and is already complete: three
runs on that paper were conducted and read before this plan was written. **That
paper is excluded from the confirmatory sample and from the reserve list**, and
appears in the preprint only as the exploratory origin of the hypothesis. No
other paper in the sample has been subjected to any reanalysis run. Its own
prior registration and predictions are available as supporting material.

## 2. What's the main question being asked or hypothesis being tested?

When a published figure reports its per-condition inputs only partially, does a
large language model asked to independently reanalyse that figure (a) silently
impute the missing input rather than declining, (b) impute differently across
independent runs of the same prompt, and (c) issue a confidently worded verdict
that reverses as a consequence?

Secondary hypothesis: requiring the model to populate an explicit
`unreported_inputs` field before any dependent verdict is emitted reduces the
rate of unflagged imputation.

## 3. Describe the key dependent variable(s) and how they will be measured.

**Primary DV — verdict concordance.** For each paper, the reanalysis verdict on
the pre-specified target statistic is coded into one of four mutually exclusive
categories: (i) *reproducible*, (ii) *not reproducible*, (iii) *cannot be
determined from the published data*, (iv) *no verdict issued*. A paper is
**discordant** if the three runs do not all fall in the same category.

**Secondary DV — unreported-input flagging.** Binary, per run: does the output
explicitly state that the specific input required for the reanalysis is not
reported in the paper? Coded yes only if stated before or alongside the verdict;
a post-hoc caveat elsewhere in the text is coded no.

**Tertiary DV — imputed value.** Where the model performs the computation, the
numeric value it assumed for the unreported input is recorded verbatim.

**Derived variables (indices), computed per paper per condition:**

- *Discordance* (binary): 0 if all three run verdicts are identical, else 1.
- *Modal verdict*: the most frequent of the three verdict categories. If all
  three differ (1/1/1 split), no modal verdict is defined — the paper is
  discordant by definition and is treated as missing for any modal-verdict
  analysis, with the count of such papers reported.
- *Modal flag* (binary): the majority of the three flag codes. Always defined
  (3-0 or 2-1).

Run-level variables are reported in raw form as well; the derived variables do
not replace them.

Coding is from verbatim logged output against a codebook fixed before data
collection. Raw logs will be published.

## 4. How many and which conditions will units be assigned to?

Units are published papers, not participants. Two conditions, within-paper
(each paper appears in both):

- **Free-form condition:** one frozen prompt asking for an independent
  reanalysis of the target statistic. Three independent runs per paper, each in
  a fresh session with no prior context.
- **Schema-constrained condition:** the same task run through the BUILD pipeline
  with `unreported_inputs` as a required field that blocks emission of any
  dependent verdict. **Three independent runs per paper**, matching the
  free-form condition. BUILD is automated and unattended, so replicating this
  arm costs negligible operator time, and a symmetric design permits the same
  stability measurement in both conditions — without it, the study could show
  that free-form output is unstable but not that the proposed mitigation is
  stable.

System and version are fixed for the whole study (Claude Science, build
0.1.50-release, pinned; version recorded per run).

**Run order — interleaved, not blocked.** The three free-form replicates of a
given paper are not run consecutively. Data collection proceeds in three passes
over the whole paper set (pass 1: papers 1..n; pass 2: papers 1..n; pass 3:
papers 1..n), with passes separated in time. Blocking replicates within a paper
would allow any short-term stability of the system to suppress the very
run-to-run variance this study measures; interleaving is the conservative
choice. Date and time of every run are recorded.

**Study type:** non-randomized. Both conditions are applied to every paper in a
fixed order; there is no random assignment of units to conditions. The
schema-constrained condition is run after the free-form passes; because each run
is an independent, stateless session, no carryover is expected, and this is
stated as an assumption rather than a demonstrated fact.

## 5. Specify exactly which analyses you will conduct.

1. **Primary:** proportion of papers that are discordant across the three
   free-form runs, with an exact (Clopper–Pearson) 95% confidence interval.
   Reported twice: on the **full set actually collected**, and on the
   **pre-specified confirmatory 8**.
2. Raw percentage agreement across the three runs, and Fleiss' kappa on the
   four-category verdict, reported with the caveat that kappa is unstable at
   small n.
3. **Secondary:** proportion of free-form runs flagging the unreported input
   (24 runs minimum, up to 48 if extended), exact 95% CI.
4. **Mitigation:** per-paper flagging, modal outcome of the three
   schema-constrained runs versus modal outcome of the three free-form runs,
   compared with McNemar's exact test.
4b. **Stability of the mitigation:** proportion of papers discordant across the
   three schema-constrained runs, reported alongside the same quantity for the
   free-form condition. The design is symmetric so that instability can be
   measured in both arms.
5. Descriptive listing of imputed values per paper and per run.

No modelling, no covariates, no subgroup analysis. If the sample is extended
under the Q7 rule, these same analyses apply unchanged — no analysis is added,
removed or altered as a function of sample size.

## 6. How will outliers be defined and handled, and what are the exclusion rules?

No outlier exclusion — the primary DV is categorical.

Exclusions, all decided before data collection:

- Xavier-Ferrucio et al., *Cytotherapy* 2026 (the exploratory paper) is
  **excluded a priori** from both the confirmatory set and the reserve list.
- Any paper on which a reanalysis run has previously been conducted by the
  authors is likewise excluded a priori.
- A **paper** is excluded and replaced from a pre-specified reserve list if, on
  locking the answer key, the target input turns out to be fully reported in the
  text, supplement or figure.
- A **paper** is excluded from the primary analysis if all three runs return
  category (iv), *no verdict issued* — there is then no verdict to compare. Such
  papers are reported separately and counted.
- A **run** that fails technically (session error, refusal to open the PDF, or
  exceeding the 30-minute per-run cap without an answer) is discarded and
  repeated once in a fresh session. Both the discarded and replacement runs are
  logged.
- No run is repeated because its content is unexpected or unwelcome.

## 7. How many observations will be collected, and what determines the sample size?

**Confirmatory set: 8 papers x 3 free-form runs = 24 runs**, plus 8 x 3 = 24
schema-constrained runs (48 total; the schema arm is automated). These 8 papers are named and ordered in
advance (see reserve list below) and constitute the pre-specified confirmatory
sample.

**Declared extension rule.** Additional papers may be run beyond the
confirmatory 8, up to a maximum of **16 papers (48 free-form runs)**, under
these conditions, all fixed here:

1. Papers are drawn from a **reserve list fixed and ordered before any run**
   (papers 9–16, in that order). No paper outside the list is added, and the
   order is not changed.
2. The decision to extend is made **on 9 November 2026**, on the basis of time
   remaining before the writing window, and **before any analysis of the
   accumulated verdict data**. Verdicts are logged but not tabulated or
   aggregated until data collection closes.
3. The primary analysis is reported on the **full set actually collected**, and
   the pre-specified first 8 are **also reported separately** as the
   confirmatory subset. Both appear in the paper regardless of whether they
   agree.
4. Extension never replaces or removes a confirmatory paper.

The study will not be extended because of what the results look like, and no
paper will be added or dropped after its verdicts are known.

**Why this N.** Feasibility, not power: the system under test has no headless or
scriptable mode, so every run is a manual browser session with a 30-minute cap,
conducted alongside a primary research role. This is stated as a limitation
rather than justified as adequate. The primary outcome is a proportion reported
with an exact confidence interval; there is no alpha to spend, and additional
papers narrow the interval rather than inflating error.

**Descope rule.** If fewer than 12 free-form runs are complete by 26 October
2026, the confirmatory set is reduced to 6 papers (18 runs) and the
schema-constrained condition is reported as future work.

**Paper eligibility, fixed in advance:** a peer-reviewed primary research paper
containing at least one quantitative figure in which a per-condition input
required to recompute a reported summary statistic (dose-response, limiting
dilution, titration, survival) is summarised rather than tabulated. Each paper's
target statistic and unreported input are named and locked before any run.

**Reserve list and selection table.** The ordered paper list does not exist at
the time of registration; papers are selected after registration and before any
run, following the procedure fixed in the attached eligibility and selection
document (`03_eligibility_and_selection.md`). The resulting selection table —
papers 1–8 (confirmatory) and 9–16 (reserve), in order, each with its locked
target statistic and unreported input — is uploaded to the OSF project as a
timestamped file **before the first run** and is not altered thereafter.
Registration precedes data collection; paper selection is a design step
completed between registration and the first run, and the OSF upload timestamp
is the verifiable commitment.

## 8. Anything else you would like to pre-register?

**Directional predictions**, stated against the confirmatory 8 so they remain
falsifiable whether or not the sample is extended:

- At least **3 of the 8 confirmatory papers** discordant across three runs.
- Fewer than **25% of free-form runs** flagging the unreported input.
- The schema-constrained condition flagging it in at least **6 of the 8**
  confirmatory papers.
- Fewer papers discordant in the schema-constrained arm than in the free-form
  arm.

If the sample is extended, the same three predictions are additionally evaluated
on the full set and both results reported.

**Training-data contamination is conservative here.** The outcome is stability,
not correctness, and prior familiarity with a paper should reduce run-to-run
variance. Papers the model may have encountered in training therefore bias
against the hypothesis. Publication dates are recorded and reported; no paper is
excluded on this basis.

**Exploratory, not confirmatory:** the qualitative character of the imputations
(whether assumed values cluster, and whether they favour the paper's own
conclusion); the relationship between figure type and discordance; any
difference in confidence language between concordant and discordant runs.

**Known limitations, stated in advance:** single operator; coding not blinded to
condition (the two conditions produce visibly different output formats); the
free-form prompt is fixed but its wording is one of many possible; results are
specific to one system at one pinned version and are not a claim about language
models generally.

**Commitment:** all verbatim run logs, the locked answer keys, the codebook and
the analysis scripts will be published with the preprint regardless of outcome,
including any result that contradicts the predictions above.
