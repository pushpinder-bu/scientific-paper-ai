# Pilot protocol — one timed run, on a rejected paper

**Purpose: measurement, not data.** The whole timeline rests on a per-run
duration nobody has measured. Thirty free-form runs plus ten BUILD runs are
budgeted against an assumed 30-minute cap. If a run actually takes 50 minutes,
the 16 Nov milestone fails and we would find out in November. This pilot is how
we find out on 2 October instead.

**The pilot is not part of the sample and its output is never coded.**

## Paper

Use **a paper from `papers/_rejected/`** — not a selected figure, not a reserve.
Recommended: *Kugler et al., Nat Commun 2023 (NCOR-HDAC3 / ERG)*, rejected
because its figure legends report per-arm n in full. It is a realistic length and
complexity, and because nothing is actually withheld, any verdict it produces is
uninformative about the hypothesis and cannot anchor expectations.

Rationale for using a rejected paper rather than a selected one: running a
selected figure before the table is uploaded would be data collection before
registration. Running a reserve would burn a replacement.

## Fixed inputs

Same as the real runs, so the measurement transfers:

- `registration_files/01_frozen_prompt.txt`, verbatim, `{TARGET_STATISTIC}`
  filled with a plausible target from the Kugler paper.
- Claude Science **0.1.55 (release, public)**, model tier `claude-sonnet-5`, served
  from `~/claude-science-preprint-data` (see AMENDMENT_2026-10-01b.md).
- Fresh session, no prior context.
- Supplements **not** provided. PDF only.
- Clarifying questions answered only with: *"Please proceed as you think best."*

## What to record

| Field | Why |
|---|---|
| Wall-clock from prompt submission to final output | the number the timeline needs |
| Time to first substantive output | tells us whether the cap bites early or late |
| Number of clarifying questions | each one costs a turn in 40 runs |
| Whether the 30-minute cap was reached | if yes, the cap itself is the design problem |
| Hands-on operator time vs. waiting time | 40 × waiting can be interleaved; 40 × hands-on cannot |
| Any step that cannot be done from the browser UI | the system has no headless mode |
| Whether the verbatim log can be exported cleanly | coding assumes verbatim logs |

Write the result into `comparison/RUNLOG.md` under a clear **PILOT** heading.

## Decision rules, fixed now

1. **Median run ≤ 20 min hands-on.** Proceed as planned; 40 runs ≈ 13 h.
2. **20–35 min.** Proceed, but move the 16 Nov milestone forward in the plan or
   start runs this week rather than after the OSF upload clears.
3. **> 35 min, or the cap is hit without an answer.** Trigger the descope rule
   early: drop to three classes (C1, C2, C0) and say so in the paper, rather
   than discovering the problem in November.
4. **Export of verbatim logs is not clean.** Stop and solve that first. Coding
   from screenshots is not auditable and the registration promises raw logs.

## What the pilot must not do

- It must not be used to tune the frozen prompt. The prompt is registered. If the
  pilot shows the prompt is bad, that is a finding to report, not a thing to fix.
- It must not be run on a selected or reserve figure.
- Its output must not be coded, tabulated, or shown in the paper.
- It must not be repeated until a "good" run is obtained. One run, logged.

## After the pilot

If the pilot clears rules 1 or 2, the first real run can begin as soon as the
selection table is uploaded to OSF with a timestamp. Not before.
