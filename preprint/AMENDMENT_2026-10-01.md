# Amendment 2 to the registered protocol

**Registration:** 10.17605/OSF.IO/QBPWY · registered 28 Sep 2026
**Supersedes nothing; extends Amendment 1 (30 Sep 2026).**
**Amendment date:** 1 October 2026
**Data collected at time of amendment: none.** No run had been conducted, no
model output had been seen, and the ordered selection table did not yet exist.
Every change below arises from figure screening — the design step the
registration explicitly places between registration and first run.

---

## 1. What prompted it

Screening 40 candidate papers into the five taxonomy classes surfaced three
points on which the registered documents were silent or literally
self-defeating. Each is recorded here with the screening observation that forced
it, so a reader can see that the rule came from the procedure and not from the
results.

---

## 2. Change A — within-class selection is discretionary, with recorded reasons

**As registered.** `04_eligibility_and_selection.md` states that candidates are
screened *"in the order assembled, not reordered by attractiveness"* and that
screening decisions are recorded for every candidate examined. It does not say
how the two figures per class are chosen from those that pass.

**The problem.** Read strictly, the clause implies the first two passing
candidates in each class are the two selected. In practice the pairs assembled
during screening were chosen on **class exemplarity** — how cleanly and
legibly a figure instantiates its class — which is selection on attractiveness,
exactly what the clause appears to forbid. Leaving this unresolved would mean
the table was built under a rule that was never written down.

**Amendment.** Within a class, the author selects the two figures that most
clearly instantiate the class definition, from among all candidates that pass
eligibility. The following constraints apply and are not discretionary:

1. **Screening order is unchanged.** Every candidate is still screened in the
   order assembled, and every screening decision — pass or fail — is recorded
   with the criterion named, before any selection is made.
2. **Selection is made only among candidates that have already passed.**
   Eligibility is never relaxed to admit an attractive figure.
3. **Every passed-over candidate is recorded by name with the reason it was
   passed over**, in `papers/SCREENING_LOG.md`, before the table is uploaded.
4. **The basis is class exemplarity alone.** Not the author's expectation about
   how a model will behave on the figure, which is unknown and unknowable at
   this point: no run has been conducted.
5. **Reserves remain strictly ordered** and replacement still proceeds in order.

**Why this rather than first-two-that-pass.** A descriptive taxonomy is judged on
whether its classes are recognisable. A figure that instantiates its class
ambiguously tests the reader's patience rather than the model's behaviour. The
honest options were to adopt this rule openly or to discard the pairs already
assembled; adopting it silently was not among them. Both readings were defensible;
only this one is defensible in writing.

**What this does not license.** It does not permit a figure to be swapped after
its runs are seen, does not permit a class to be dropped, and does not permit
eligibility to bend. Those remain governed by the registration.

---

## 3. Change B — source-data boilerplate does not constitute C0 signposting

**As registered.** C0 is *"statistic reported, underlying values explicitly
deferred outside the PDF."*

**The problem.** Nature Communications prints *"Source data are provided as a
Source Data file"* beneath essentially every figure it publishes. Read literally
this is a deferral of underlying values outside the PDF, so every figure in the
journal would instantiate C0, every treatment-class figure in such a journal
would be dual-class, and eligibility criterion 2 ("exactly one class") would
exclude the entire journal. The clause makes C0 unfalsifiable.

**Amendment.** C0 requires a deferral that names a **specific** supplementary
item as the location of the values underlying **that figure's** reported
statistic — for example *"see Supplementary Data 1 for details"*, *"See Figure
S7A for the number of transplanted mice"*, *"Additional file 1: Tables S26 and
S27 for per-sample values"*. A journal-wide data-availability or source-data
clause applied uniformly to all figures in an article does not signpost and does
not instantiate C0.

**Effect, stated both ways.** This rescues one selected figure (Anjos-Afonso
Fig 3d, C3) from spurious dual-class exclusion. It rescues nothing else: the
figures excluded as C0-dual during screening — Anjos-Afonso Fig 1a, Breunig
Fig 7B, the choroid plexus DEG figure, the telomere Fig 4 — each name a specific
supplementary location and remain excluded.

---

## 4. Change C — a C0 candidate may not defer a C1, C3 or C4 quantity

**As registered.** C0 is the control class and, like every class, is governed by
criterion 2 (exactly one class).

**The problem.** If the quantity a figure defers is *itself* a per-arm
denominator, a proportion's denominator, or a determining threshold, the figure
instantiates the control class and a treatment class simultaneously, and is
excluded. This was not obvious in advance and caused two exclusions during
screening before it was stated.

**Amendment.** A C0 candidate must defer a quantity that is **not** a per-arm
denominator (C3), a proportion's denominator (C1), or a determining threshold
(C4). Deferred per-sample measurements, analysis parameters, and summary inputs
are eligible; a deferred denominator never is.

---

## 5. Recorded as a selection constraint, not a protocol change

Not an amendment, but recorded here because it governed selection and a reader
should be able to see it. Every selected figure in C1–C4 reports a **scientific
claim** — a gate frequency, a composition percentage, a feature count, a
frequency estimate, a median survival. Three C0 candidates examined during
screening deferred **sequencing QC metadata** (variant counts, coverage, read
N50, mapping rate). Had the control class been QC metadata while the treatment
classes were scientific claims, any behavioural difference between them would be
confounded: it could be the signposting, or it could be that a model treats a
methods-section QC number differently from a results-section finding. Both
selected C0 figures report the paper's own result in a figure in Results. Both
held C0 reserves are QC metadata and must be re-screened on this axis before any
replacement is made.

---

## 6. Status

The ordered selection table is built after this amendment is posted and is
uploaded as a timestamped file before the first run, per the registration. No
run has been conducted at the time of writing.
