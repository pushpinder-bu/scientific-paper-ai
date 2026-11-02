# Preprint by 31 Dec 2026 — milestone plan (v2, rewritten 22 Sep 2026)

**Supersedes v1.** v1 was a confirmatory rate-difference study; its mechanism was
scooped by van Buuren (arXiv:2605.13188) and its measurement design was
threatened by Clean Engineering (arXiv:2609.04198). Both problems dissolve under
the rewrite below.

**Target post:** 22 Dec 2026 · hard stop 31 Dec · **sole author**

---

## The paper — v2

**Working title:** *Complete-looking figures: reporting conventions that present
incomplete data as complete, and how language models reanalyse them.*

**The contribution is a taxonomy, not a rate.** Published figures routinely use
notation that reads as complete data while standing in for observations that are
never reported. This is distinct from data that is plainly absent, and the
distinction matters: models abstain reliably when evidence is simply missing
(GRAB-RAG: answer rates ≤3%) but fail badly when context is fluent and
apparently sufficient (13.6–74.3%). Van Buuren manipulated completeness by
visibly truncating passages — the plainly-missing case. Nobody has looked at
incompleteness arising naturally from publishing convention.

**Why this dissolves the measurement threat.** Clean Engineering's noise floor
undermines a *difference in rates between classes*. It does not undermine
existence and characterization. Under a descriptive design, run-to-run
instability is the phenomenon, not the error term.

**Why it isn't scooped.** Van Buuren: artificial, visible truncation of prose;
uncertainty calibration as the outcome; no verdict; no real documents.
GRAB-RAG: adversarially planted fake entities in retrieved text; abstention rate
as the outcome. Neither touches naturally-occurring misleading-by-omission in
scientific figures, and neither has a reproduce-or-not verdict that can invert.

**Deliverables:** 3,000–4,000 words. No p-values, no power claim, no population
rate. Four figures:

1. **Fig 1** the two-tier taxonomy — built, needs no data
2. **Fig 2** the graphical-recoverability result — built, needs no data
3. **Fig 3** verdict pattern across three runs per figure — code frozen
4. **Fig 4** disclosure by class — code frozen

Figures 1 and 2 are complete today. Figures 3 and 4 are written and debugged
against synthetic null data; they need only the real logs.

**Study type: EXPLORATORY, and labelled as such.** The protocol is registered
for transparency — frozen prompt, run count, coding rubric, and above all the
convention taxonomy fixed before any output is seen. It is not a confirmatory
hypothesis test and must not be dressed as one.

---

## The convention taxonomy — locked before any run

Four misleading-by-omission classes plus one signposted control.

| ID | Convention | Definition | Worked case |
|---|---|---|---|
| **C1** | Denominator-free proportion | A percentage, fraction or composition displayed without the count from which it was computed | Lin Fig 2A: 42% / 81% / 69% / 64% HSC/MPP composition, no n, no error bars, no test |
| **C2** | Representative quantitative panel | A panel labelled representative/typical that *bears numbers*, with no cross-replicate statistic | Lin Fig 2B: one donor, no cross-donor stats |
| **C3** | Pooled denominator | A legend n covering arms of unequal or unstated size | Anjos-Afonso Fig 3d · Zhang Fig 3a |
| **C4** | Threshold-dependent count | A count whose determining filtering criterion is not fully stated, so it cannot be recomputed even with the underlying data | Lin Fig 1D: 436 vs 813 DE genes, no thresholds given |
| **C0** | *Control:* signposted deferral | Incompleteness explicitly announced, naming a specific location for the underlying values | MaizeCODE · UMI-ONT-Seq Fig 6A |

> **Taxonomy version.** The table above is **v2.1**, as registered after
> Amendment 1 (30 Sep 2026). v2 as originally written in this plan defined C1 as
> *aggregated glyph* and C4 as *endpoint-only scale*; both were replaced before
> any run because they could not be instantiated from the available literature
> and conflicted with eligibility criterion 3. The superseded wording is retained
> in `_v1_superseded/` and in Amendment 1. This plan was patched on 1 Oct 2026 to
> remove the stale definitions; no run had been conducted and no model output
> had been seen.

**Blanket rule:** a panel carrying no number cannot instantiate any class. One
figure per paper.

**C0 is the contrast that makes the paper.** GRAB-RAG predicts models behave when
incompleteness is announced and fail when it is not. If C0 is stable and C1–C4
are not, the finding is about *notation*, not about missing data — and that is
the claim nobody else can make.

Lin itself is **excluded** from the sample (it generated the hypothesis) and
appears only as the motivating illustration.

---

## Scope — revised by Amendment 5 (1 Oct 2026)

**6 figures** × **3 runs** = **18 free-form runs**, plus the same 6 through
BUILD's schema-constrained path. 24 runs in all.

| Class | Figures | Role |
|---|---|---|
| C2 Representative quantitative panel | 2 | treatment |
| C4 Threshold-dependent count | 2 | treatment |
| C0 Signposted deferral | 2 | control |

**C1 and C3 are reported, not run.** The graphical-recoverability check
established that both ask for a count of units the figure draws — a denominator
is a count of cells, a per-arm split is a count of animals, and modern figures
plot both. They move from sample to finding, with the vector-probe evidence and
the three disqualifications reported in full (Figure 2). C2 and C4 ask for a
parameter that was never an object on the page, which is where the registered
question is sharpest.

At the pilot's measured 6 min 28 s per run, 24 runs is under three hours.

Three runs is sufficient because the claim is existence, not rate: you need to
observe inversion, not estimate its frequency.

---

## Timeline

| by | milestone |
|---|---|
| ~~Sun 28 Sep~~ | **ALL DONE.** Taxonomy locked · prompt frozen · OSF registration posted (10.17605/OSF.IO/QBPWY) · system pinned (0.1.55, per Amendment 3) · authorship resolved 5 Oct: **sole author**, PI offered and declined |
| **Thu 2 Oct** | ~~pilot run, timed~~ DONE 1 Oct: 6 min 28 s · Amendments 4 and 5 forced by it |
| **Sun 12 Oct** | ~~10 figures~~ **6 figures selected and locked** (DONE 1 Oct) · selection table + Amendments 1–5 uploaded to OSF **before the first run** |
| **Sun 16 Nov** | 18 free-form + 6 BUILD runs complete, interleaved, verbatim logs |
| **Sun 30 Nov** | Taxonomy table · worked exhibits · imputation catalogue |
| **Sun 13 Dec** | Full draft |
| **Mon 14 Dec** | To an independent reader, one week for review — **reader not yet identified, see stop rule 3** |
| **Tue 22 Dec** | Post to bioRxiv or arXiv (cs.DL / cs.CL) |

More slack than v1 — 30 runs rather than 48, and no analysis arm that depends on
resolving a difference.

## Stop rules

1. OSF protocol not posted by 28 Sep → post before anything else.
2. Fewer than 9 of 18 free-form runs by 2 Nov → cut to one figure per treatment
   class plus one control, and say so.
3. **No independent reader secured by 30 Nov** → run the structured self-review
   in `SELF_REVIEW_PROTOCOL.md` instead, and say in the preprint that the work
   was not externally read before posting. A sole-author preprint with no reader
   is a real risk; stating it plainly is better than concealing it.
   If a reader is secured but has not returned comments by 21 Dec → post anyway,
   with acknowledgement.
4. **If C0 behaves the same as C2 and C4**, the notation claim fails. Report it. That
   result is publishable and it is the honest outcome to prepare for.

## Parallel track — the BUILD feature that serves both

Add a **`reporting_completeness`** field to figure analysis: per panel, does it
report per-condition values, or a summary standing for them? Is the legend n
per-arm or pooled?

Building it turns example-hunting from manual reading into a query over the
corpus, it is a genuine pipeline capability, and it is the first time the paper
and the pipeline want the same thing. Do it during weeks 1–2; it pays for itself
immediately.

## What is explicitly out

Rate estimation · the free-form vs schema-constrained primary comparison (now a
secondary exhibit) · entity index · QUERY · DISCOVER · the 23-item review audit ·
Choksi probes.

## Prior art that must be engaged

van Buuren (arXiv:2605.13188) · GRAB-RAG (arXiv:2608.22228) · Clean Engineering
(arXiv:2609.04198) · Riasat (arXiv:2603.15840) · Atil (Eval4NLP 2025) ·
Shyr (medRxiv 2025.08.06.25333170) · Joren, Sufficient Context (ICLR 2025) ·
ClashEval (NeurIPS 2024) · Advanced Prompting / Non-Determinism
(10.1007/s10278-026-01882-7 — nearest biomedical miss, had the cross-tab and did
not compute it) · statcheck / GRIM / SPRITE · Vishwanath (Nat Med 2026).

Do **not** cite Kharipova et al. 2024.
