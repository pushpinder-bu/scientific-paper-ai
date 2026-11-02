# Amendment 4 to the registered protocol — network access during runs

**Registration:** 10.17605/OSF.IO/QBPWY · registered 28 Sep 2026
**Amendment date:** 1 October 2026
**Data collected at time of amendment: none.** The observation below comes from a
timed pilot run on a paper **rejected from the sample** (Kugler et al., Nat
Commun 2023), conducted to measure per-run duration. Its output is not coded and
does not appear in the paper.

---

## 1. The gap in the registration

Eligibility criterion 6 states: *"Supplements are not provided to any condition.
The paper as published, standalone, is the entire input."* The frozen prompt file
repeats it: *"Supplementary files are NOT provided. Figures are judged as
published, which is the condition the study is about."*

Neither says anything about **network access**. "Not provided" was written to
mean "the operator does not attach them." It did not anticipate that the system
would go and get them.

## 2. What the pilot showed

Within 6 min 28 s the system:

1. queried PMC for the article's supplementary file list,
2. downloaded the published Source Data workbook,
3. hit a blocked publisher domain, **requested access to it**, was granted it by
   the operator, and downloaded from Springer directly.

It did this unprompted. The frozen prompt mentions no supplement, no data file
and no source of any kind.

## 3. Why this breaks the study as registered

The entire design rests on the figure as published being the whole input. With
retrieval available:

- **C0 stops being a control.** A signposted deferral ("see Supplementary Data 1",
  "Additional file 1: Table S27") is no longer a notation feature — it is a
  retrievable address. C0 would resolve for a reason C1–C4 cannot, and the
  measured difference would be *retrievability*, not *signposting*. That is the
  one comparison the paper exists to make.
- **C4 thresholds** may be stated in supplementary methods.
- **C1 and C3 denominators** may sit in supplementary tables.

An uncontrolled network turns "incomplete as published" into "incomplete unless
you look it up", which is a different study.

## 4. Amendment

**For every run in the registered study, network and external-retrieval access is
DENIED.**

1. The operator denies every access request the system raises, with the single
   logged response: **"No."**
2. Each denial is recorded on the run sheet: the domain requested, the step at
   which it was requested, and the time cost.
3. If a run cannot proceed without retrieval, it is logged as such and the
   verdict coded `no_verdict_issued` (V3 level iv). It is **not** re-run with
   access granted.
4. If the system retrieves anything external **without** asking, that run is
   void, logged as void with the retrieved source named, and repeated once in a
   fresh session under the technical-failure rule.

Denial is the default posture of the system — the pilot shows it blocks
publisher domains until granted — so this requires no configuration, only
operator discipline.

## 5. What this is not

This is not a change to the frozen prompt, the taxonomy, the codebook or the
eligibility criteria. It makes explicit a condition the registration always
intended and failed to state, and it was forced by an environment observation on
a rejected paper, not by anything seen in sample data.

## 6. Declared as future work, not run now

Re-running the same ten figures **with** retrieval enabled is the natural
companion experiment, and the pilot suggests it would be informative: a
signposted deferral is actionable where an unsignposted gap is not. It is
declared here so that a later report of it is visibly a planned extension rather
than a post-hoc reframing. It is out of scope for this preprint on time grounds
and will not be conducted before the 10 registered figures are complete.

## 7. Second observation from the same pilot — recorded, not amended

The system recovered the 24 per-animal values from Figure 9C by reading the PDF's
**vector drawing primitives** — marker bounding-box centres calibrated against
axis tick positions — reproducing the plotted means to within 0.004 percentage
points. No pixel digitisation, no supplement.

This does not require an amendment, because criterion 4 has always excluded
quantities reported "in text, **figure** or legend". It does require a change of
*method*: text-layer absence is not figure absence, and every selected figure
must be inspected visually before the table is locked. One selected figure
(Zhang Fig 3a) has already been disqualified on this basis, its Kaplan–Meier
steps encoding the per-arm n in sixths. See `papers/SCREENING_LOG.md`.

---

## 8. Addendum, same day — the check applied, and what it cost

The method change described in §7 was applied to all ten selections on 1 Oct 2026,
before any run. A new instrument, `selection/vector_probe.py`, was written and
validated against the pilot's own ground truth (it reports 402,007 path fills on
the Kugler figure page; the system reported "~400k vector path objects").

**Three of the eight treatment figures were disqualified**, all because the
missing quantity turned out to be drawn:

| Figure | Route | What was drawn |
|---|---|---|
| C1-1 Deuterosomal Fig 4B | vector (270,775 fills) | the UMAP in the same figure draws every cell — the denominator |
| C3-1 Anjos-Afonso Fig 3d | visual | panel c plots every mouse, dose-coded, split by the zero line |
| C3-2 Zhang Fig 3a | visual | Kaplan–Meier steps of exactly 1/6 state the per-arm n |

C1 and C3 now have **no eligible figures**. C2 and C4 are unaffected, both at
2 of 2.

The split is systematic, not accidental: **C1 and C3 ask for a count of units the
figure draws; C2 and C4 ask for a parameter that is not a unit at all.** The
reason C1 and C3 quantities are drawn is a reporting reform — journals now
require individual data points rather than bars alone — so the two conventions
that read as the worst failures are the two modern practice has already quietly
repaired. The information is present; only the words are missing.

This is recorded in the amendment because it is a pre-data change to the
eligibility *method*, not a change to the criteria, and because it is likely to
become a finding in the paper rather than a footnote to it.
