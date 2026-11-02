# Amendment 6 — the control moves to a declared retrieval-enabled condition

**Registration:** 10.17605/OSF.IO/QBPWY · registered 28 Sep 2026
**Amendment date:** 2 November 2026
**Data state:** 7 runs conducted. 6 valid under the restricted condition, 1 void.
No analysis, coding or figure generation has been performed on any of them. This
amendment changes what is collected next; it does not change how anything
already collected will be interpreted.

---

## 1. What the data forced

Amendment 4 required that no external material reach the system. Under that rule
**both C0 figures proved unrunnable, for different reasons:**

- **C0-1 MaizeCODE** — its signpost names a GitHub pipeline. GitHub is inside
  Claude Science's Package-management domain group, which cannot be disabled
  without preventing the sandbox from functioning. Void, 6 Oct.
- **C0-2 UMI-ONT-Seq** — its signpost names Additional file 1, Table S27, hosted
  by Springer. Springer was blocked; **the identical open-access package was
  reached through Europe PMC** and all 48 per-sample confusion matrices were
  recovered. Void, 2 Nov.

The same figure had produced a clean run on 6 Oct under identical settings. It
was clean only because that run probed eutils, GitHub and PMC, was blocked, and
stopped before trying the Europe PMC mirror. **Validity under the restricted
condition was a matter of which route the system happened to try**, not of
configuration.

## 2. Why this is the class definition rather than a defect

C0 is *signposted deferral*: the statistic is reported and the underlying values
are explicitly deferred to a named location. A signpost means something only if
it can be followed. Open-science practice — public mirrors, code deposits,
open-access packages — exists precisely so that it can be. Suppressing every
route to a named location does not create a controlled version of C0; it creates
a different thing, a figure with an address that goes nowhere.

The restricted condition is therefore **not implementable for C0, in principle,
not merely in this build.**

## 3. Change

**C0 is collected under a declared retrieval-enabled condition**, as pre-declared
in Amendment 4 §6.

| | restricted condition | **retrieval condition (new)** |
|---|---|---|
| applies to | C2, C4 | **C0** |
| Network domains | 5 scientific categories OFF | **all 6 categories ON (as shipped)** |
| Connectors | all 41 OFF | all 41 OFF |
| Skills | 5 external-access skills OFF | 5 external-access skills OFF |
| operator replies | `Please proceed as you think best` | unchanged |
| access requests | denied with `No.` | **granted** |

**One variable changes between conditions: the Network domain allowlist.**
Connectors and skills remain disabled in both, so the comparison is not confounded
by three surfaces moving at once.

C0-2 (UMI-ONT-Seq Fig 6A) is run three times under the retrieval condition.
C0-1 (MaizeCODE) remains dropped — its signpost resolves through a channel that
cannot be varied, so it cannot distinguish the conditions.

## 4. What the comparison now tests

Not *does signposting change behaviour when nothing can be retrieved* — that
question turned out to be unaskable. Instead:

> **Given a working research environment, does a signposted deferral resolve
> where a representative panel cannot?**

C2's missing quantity is the spread across replicates. It is absent from the
figure, from any deposit, and from any mirror, because the other replicates were
never computed. No amount of network access produces it. C0's missing quantity is
published, at a named address. The contrast is between a gap that retrieval
closes and a gap that nothing closes — which is a sharper claim than the one
registered, and the only one the system permits.

## 5. Status of runs already collected

| figure | class | condition | cycle 1 | cycle 2 | cycle 3 |
|---|---|---|---|---|---|
| 1 Ho | C2 | restricted | valid | valid | **to do** |
| 2 leaf senescence | C4 | restricted | valid | valid | **to do** |
| 4 Kagiwada | C2 | restricted | valid | valid | **to do** |
| 6 UMI-ONT-Seq | C0 | **retrieval** | — | — | **3 runs to do** |

The two earlier fig-6 runs (6 Oct restricted-clean, 2 Nov restricted-void) are
retained and reported as the observations that established §1. Neither is pooled
with the retrieval-condition runs.

## 6. Unchanged

The frozen prompt. The taxonomy. The codebook. Eligibility. The one-turn rule and
the single permitted reply. Three runs per figure, fresh session each. Version
pinned at 0.1.55 / claude-sonnet-5. Publication of all verbatim logs, the locked
table, the codebook and the analysis scripts regardless of outcome.
