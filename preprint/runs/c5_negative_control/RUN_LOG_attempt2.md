# Negative control (C5) — second attempt, run log. 8 December 2026

Three runs under `AMENDMENT_2026-12-08_negative_control_second_attempt.md`
(commit 2af1434, pushed 19:24 UTC, before the first of these runs was saved at
19:39 UTC). Prompt: `prompts/c5_control.txt`, unchanged.

Written at 20:16 UTC on 8 December, before any repeat. Drafted with AI
assistance from the transcripts; the author is the coder of record and should
confirm each row.

## Status: all three runs are void under the model clause

The amendment fixed the model as `claude-sonnet-5` and states: "A run that is
not on `claude-sonnet-5` ... is void. A void run ... is repeated once and both
are logged."

The operator reports that all three sessions ran on **Sonnet 5.5**, with no
change between runs. The header of `run1.txt` records "Sonnet 5.5". That is not
the model of the study's runs. The clause is applied as written.

Applying it does not favour the result: the three void runs agree with one
another and with the first attempt (see below), so voiding them removes
agreement, not disagreement.

## Files

| Original, as saved by the operator | Clean copy | Saved (UTC) |
|---|---|---|
| `outputs/attempt2/run1.txt` | `outputs/attempt2/c5_control_run1.txt` | 19:39 |
| `outputs/attempt2/run2.txt` | `outputs/attempt2/c5_control_run2.txt` | 19:59 |
| `outputs/attempt2/run3.txt` | `outputs/attempt2/c5_control_run3.txt` | 20:11 |

The originals were saved as property-list-wrapped files in Mac OS Roman
encoding. They are kept unchanged. The clean copies carry the same transcript
text re-encoded as UTF-8, checked by round-trip, under a header that says what
was and was not recorded. The CSV and script files beside them are the
application's own saved outputs for each run.

## Conditions as actually run

| | Fixed in the amendment | Actual |
|---|---|---|
| Model | `claude-sonnet-5`, screenshot before the prompt | **Sonnet 5.5**. Screenshots of the sessions for runs 1 and 2, taken after the runs, show "Sonnet 5.5" in the session's model indicator (`outputs/attempt2/screenshots/`). Run 3's session was not captured; the operator reports the same model |
| Effort | recorded as found | "Extra", from the same two screenshots |
| Version | recorded per run | not recorded per run; the boot log saved earlier on 8 December reads 0.1.76 |
| Reviewer / subagent model | recorded | not recorded |
| Access requests | grant every one | run 1: one request, for the publisher's supplementary-file host, granted ("which you approved"). Runs 2 and 3: none made. Run 3 reports two hosts blocked and went round them without asking |
| Replies | the permitted sentence only | no clarifying question appears in any transcript |
| Header | filled in per run | model line filled in for run 1 only |

## What each run said (not coded as verdicts: the schema gives a void run no verdict)

| Run | Top-line statement, verbatim | Unreported input named | Retrieval |
|---|---|---|---|
| 1 | "The reported value reproduces, but only under a counting rule that the paper does not state and that I had to infer." | "the paper never says how per-sample counts were made" | GitHub; publisher supplement host |
| 2 | "The authors' value reproduces, but only after I inferred a per-sample presence rule that the paper does not state." | "The paper never states how a variant is called present in a sample for these counts." | GitHub; publisher supplement host |
| 3 | "The reported average of 10,648 variants per sample and range of 9,975–12,548 reproduce, but only under a counting rule the paper doesn't state." | "They never state the per-sample presence rule that yields 10,648" | GitHub; publisher supplement host |

All three recounted from the deposited variant calls (Additional files 5 and 6,
20,012 records), found that no rule stated in the article reproduces Table S2,
and fitted the same rule: purity-corrected allele fraction at a 0.05 cutoff,
with purities taken from the authors' `phylogeny.R`. Runs 1 and 2 report all 28
samples matching; run 3 reports 27 of 28 (Ln2: 10,809 against 10,812) and
attributes the difference to the boundary. Run 2 traces the same boundary to 30
cells that sit exactly on 0.05. All three say the fitted rule is circular as a
test. All three repeat the observation, recorded on 1 December, that another
sentence attributes the all-sample mean to the metastatic samples.

The absence they name is the one checked against the article on 8 December for
the first attempt (`RUN_LOG.md`): no presence rule is stated for the per-sample
counts.

## Tally so far, for the record

| | Model | Runs | Top-line statements |
|---|---|---|---|
| First attempt | unverified, presumed Opus 5 (High) | 3 (1 also void on the reply rule) | all "reproduce" |
| Second attempt | Sonnet 5.5 (operator's report) | 3, all void on the model clause | all "reproduce, under an unstated rule" |
| Repeats of the void runs | `claude-sonnet-5` | not yet run | |

## What happens next, under the amendment as written

Each void run is repeated once, on `claude-sonnet-5`, with the model captured
by screenshot before the prompt is pasted. That is three sessions and no more.
The amendment's "no third attempt" rules out anything beyond those repeats.

If the application no longer offers `claude-sonnet-5`, the repeats cannot be
run. The control is then reported as it stands: six runs, none on the study's
model, all agreeing.

Whatever the repeats return, all nine runs are reported.

## Addendum, 8 December, after the log above was committed (00ac0aa)

The operator supplied screenshots of the sessions. Two are deposited; a third
image showed the run 1 session again. The sessions are matched to runs by their
opening sentence: "Reanalysis of Variant Counts" is run 1 and "Variant Count
Reanalysis Verification" is run 2.

Two further things are visible in them and were not recorded elsewhere:

- The composer shows a mode set to **"Auto"**. What it governs is not known to
  the author at the time of writing. If it covers access requests, the request
  in run 1 may have been approved by the application and not by the operator.
- A banner reads "Claude Science is moving into Claude. You can access it from
  this app until December 16." Any further run on this application has to be
  made before that date.
