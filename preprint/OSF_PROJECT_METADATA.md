# OSF Registries — project metadata

**Registration template to choose:** *AsPredicted.org Preregistration* (hosted on
OSF). Same nine questions as `ASPREDICTED_DRAFT.md`, no length limit, issues a
DOI, accepts the paper-selection table as an attachment. Do **not** use
Open-Ended — it would mean reformatting content already in the right shape.

**Embargo:** none. A public timestamp is the entire point.

**Data-collection status to select:** *"No data have been collected for this
study yet."*

This is true and is the strongest status available — but only because the
exploratory Lin paper is excluded from the sample. The data of this study are
the model's run outputs; the papers are stimuli. Do **not** select "Authors have
observed the data but have not performed the proposed analyses": that applies
when data for the analysis plan already exist and have been seen. If you were to
include Lin in the confirmatory set, that weaker status would become the honest
one — and the test would be circular, since its discordance is already known.
Keep Lin out.

---

## Title

Assumption instability in large language model reanalysis of published figures:
a pre-registered evaluation

## Description

Large language models are increasingly used to independently reanalyse data
reported in published papers — recomputing a statistic from a figure to check
whether the published value holds. Published figures, however, often summarise
their inputs rather than tabulating them: a dose–response panel may indicate
that all animals responded at high doses without reporting how many were tested
at each, so the inputs required for a reanalysis are not fully available.

This study tests what a language model does in that situation. The
pre-registered hypothesis is that it imputes the missing input rather than
declining, imputes it differently across independent runs of the same prompt,
and issues a confidently worded verdict that can reverse as a consequence —
without flagging that an assumption was made.

The design uses one frozen prompt, a single pinned system, and three independent
runs per paper, across papers each containing a quantitative figure whose
per-condition inputs are partially reported. The primary outcome is the
proportion of papers on which the three runs return discordant verdicts. The
secondary outcome is how often the unreported input is explicitly flagged. A
second condition tests whether requiring the model to declare unreported inputs
before emitting any dependent verdict reduces unflagged imputation.

The hypothesis arose from a single exploratory observation, reported as such and
excluded from the pre-registered sample: two runs of the same system reached
opposite conclusions about whether a published limiting-dilution estimate was
reproducible, because each silently assumed a different value for responses the
figure did not report.

All verbatim run logs, locked answer keys, the codebook and analysis scripts will
be published with the results, regardless of outcome.

## Other fields

- **Category:** Project
- **License:** CC-BY 4.0
- **Tags:** preregistration · large language models · meta-research ·
  reproducibility · scientific reanalysis · LLM reliability · self-consistency ·
  figure interpretation
- **Contributors:** Pushpinder Bawa — **sole author**. Resolved 5 Oct 2026: the
  PI was offered authorship and declined, on the grounds that he had no role in
  the design, data collection or analysis. That is the correct call under any
  standard authorship criteria and is recorded here rather than left implicit.
- **Affiliation:** Boston University / CReM

## Attachments to upload with the registration

1. `ASPREDICTED_DRAFT.md` content pasted into the nine template questions
   (predictions in Q8 replaced with your own).
2. **Paper-selection table** — papers 1–8 confirmatory and 9–16 reserve, in
   order, each with its target statistic and its unreported input named. This
   must be fixed before the first run; it is what makes the Q7 extension rule
   defensible.
3. The frozen reanalysis prompt, verbatim.
4. The verdict codebook (four categories) and the flagging criterion.

## Week-0 checklist for this item

- [ ] Novelty literature check done (before registering)
- [ ] Paper-selection table built and locked
- [ ] Prompt frozen
- [ ] Q8 predictions rewritten as your own
- [x] Authorship resolved 5 Oct 2026 — sole author; PI offered and declined (no role)
- [ ] Registration submitted — **before any run**
- [ ] DOI recorded here: ______________________
