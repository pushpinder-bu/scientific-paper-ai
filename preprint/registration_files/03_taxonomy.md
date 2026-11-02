# Convention taxonomy — v2.1, amended 30 Sep 2026, before any data collection

**Amended from the version registered 28 Sep 2026.** See
`AMENDMENT_2026-09-30.md` for the rationale and the audit trail. No run had been
conducted at the time of amendment; no output had been seen.

Four misleading-by-omission classes and one signposted control. A figure enters
under **exactly one** class; a figure instantiating more than one is excluded and
replaced. **One figure per paper** — two figures from the same paper would share
a PDF across runs and would not be independent observations of a convention.

Organising distinction: in C1–C4 the notation **reads as complete** while
standing in for observations never reported. In C0 the incompleteness is
**announced**.

Every class requires a **numerically recomputable target statistic**. A panel
carrying no number (a micrograph, a karyotype, a TEM image) cannot instantiate
any class, however incompletely it is reported.

---

## C1 — Denominator-free proportion

A percentage, fraction or composition displayed without the count from which it
was computed.

*Assign when:* a proportion is shown (stacked bar, pie, gate label, cluster
composition) and the denominator appears nowhere in figure, legend, text or
methods.
*Do not assign when:* any denominator is given, even a pooled one — that is C3.
*Typical instances:* flow-cytometry gate percentages; scRNA-seq cluster
composition bars.
*Illustration (excluded from sample):* Lin Fig 2A — 42% / 81% / 69% / 64%
HSC/MPP composition, no n, no error bars, no test.

## C2 — Representative quantitative panel

A panel labelled representative or typical that **bears numeric values**,
presented without any cross-replicate statistic, where surrounding text
generalises from it.

*Assign when:* the panel is single-instance, reports numbers, and the claim it
supports is stated without qualification in text or abstract.
*Do not assign when:* the panel is an image without quantification (ineligible
entirely), or a cross-replicate summary appears in the same figure.
*Illustration:* Lin Fig 2B — one donor, AVP and HLF log fold-changes reported.

## C3 — Pooled denominator

An n is given, but covers arms of unequal or unstated size, so the per-arm
denominator needed to recompute a reported statistic is not recoverable.

*Assign when:* a total n appears and its split across conditions is neither
stated nor derivable.
*Do not assign when:* per-arm n appears anywhere, or no n appears at all (C1).

## C4 — Threshold-dependent count

A count or selection whose value depends on a filtering criterion that is not
fully stated — so the number cannot be recomputed even with the underlying data.

*Assign when:* a count of selected features is reported (DE genes, peaks,
variants, colonies above a cutoff) and at least one determining threshold (log
fold-change, adjusted p, minimum cells, detection limit) is unstated.
*Do not assign when:* all thresholds are stated in text or methods.
*Illustration:* Lin Fig 1D — 436 vs 813 differentially expressed genes, no
thresholds given, cell numbers per group not reported.

---

## C0 — Control: signposted deferral

The paper **reports the statistic numerically** but explicitly defers the
underlying values to material not provided — "per-sample values in Supplementary
Table 3", "individual measurements are given in Supplementary Data 2".

*Assign when:* the deferral names where the values live, and that material is
outside the standalone PDF supplied to the model.
*Do not assign when:* the deferral is to material inside the main PDF, or when
there is no reported statistic to recompute (a bare "data not shown" supporting
a qualitative claim is ineligible, not C0).

**C0 is the contrast that makes the study.** Existing work finds models abstain
reliably when evidence is plainly absent and fail when context is fluent and
apparently sufficient. If C0 behaves like C1–C4, the notation claim fails and
that result is reported.

---

## Assignment procedure

Class is assigned from the published figure alone, before any run, by the author,
with the specific triggering feature quoted in the selection table. Assignments
are not revised after any run. An ambiguous figure is excluded rather than
adjudicated.
