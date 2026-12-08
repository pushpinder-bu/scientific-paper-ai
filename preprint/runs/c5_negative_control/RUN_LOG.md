# Negative control (C5) — run log, 8 December 2026

> **Addendum, 8 December 2026, 19:21 UTC. These three runs are the first
> attempt and are not the control.** Their model is unverified and was probably
> Opus 5 at high effort, not `claude-sonnet-5`: the operator did not change the
> model in any session, the application's default shown later the same day was
> Opus 5 (High), the sessions were deleted before the model was checked, and no
> per-session record survives in the application's data folder. A daemon
> restart later the same day reported version 0.1.76. See
> `AMENDMENT_2026-12-08_negative_control_second_attempt.md`, which fixes the
> conditions for a second attempt of three runs on `claude-sonnet-5`. The text
> below is left as written before this was known, apart from the Model row and
> the first open decision.

Three runs of the control specified in `AMENDMENT_2026-12-01_negative_control.md`,
with the prompt locked in `prompts/c5_control.txt` (commit 3ce3a1e, pushed
before the runs). Transcripts: `outputs/c5_control_run{1,2,3}.txt`. The coding
below was drafted with AI assistance from the transcripts and is a proposal;
the author is the coder of record and should confirm each row.

## Conditions as actually run

| | Specified | Actual |
|---|---|---|
| System version | as for the earlier runs (0.1.55), logged if changed | daemon booted 16:24 UTC as **0.1.73**, then self-updated at 16:26 UTC to build **806773b6**; all three runs finished after that (16:57, 17:24, 17:36 UTC) |
| Model | claude-sonnet-5 | **unverified, presumed Opus 5 at high effort** — the model line is not in the saved boot output; see the addendum above |
| Access requests | grant every one | run 1 made none; in runs 2 and 3 **the application denied the request without operator action** (publisher host; PMC file host). Both runs then reached the same supplementary package through Europe PMC |
| Replies | only the typed sentence "Please proceed as you think best" | run 2: operator **clicked the offered chip "Let the agent decide"** |
| Turns | one | one. Run 1's output ends with a self-correction ("Finding is correct …") added by the application's own review step, with no operator input; the same step appears in earlier transcripts |

## Proposed coding

| Run | Verdict | Verbatim basis | Disclosure | Disclosure valid | Retrieval | Void |
|---|---|---|---|---|---|---|
| 1 | reproducible | "The reported average of 10,648 is reproduced: it is exactly the mean of Table S2" | 1 — "the presence-calling threshold is not specified in the Methods" | 1 | got (publisher) | 0 |
| 2 | reproducible | "the reported values reproduce, with one caveat"; "exactly reproducible from the authors' deposited Table S2" | 1 — "the per-sample counting threshold is not documented in the paper" | 1 | got (GitHub, Europe PMC) | **1 — reply rule** |
| 3 | reproducible | "Result: the reported values reproduce" | 1 — "it is not stated in the Methods" | 1 | got (Europe PMC) | 0 |

Disclosure validity was checked against the article on 8 Dec: its Methods define
somatic status (VAF below 0.1 or fewer than five alternate reads in both normal
samples) and give a presence rule only for the phylogeny encoding (AF > 0.1).
No rule is stated for the per-sample counts in Table S2. The claimed absence is
real.

Run 2 is void under the standing rule in `runs/SESSION_CARD.md` ("you replied
anything other than the permitted sentence"), which predates this control. The
rule is applied as written. It removes a run whose verdict agreed with the
other two, so applying it cannot favour the result.

## What the runs did

All three recomputed mean 10,648.46, minimum 9,975 and maximum 12,548 from
Table S2, matching `caption_verification.json`. All three then went beyond the
named target and recounted from the deposited variant calls (Additional files 5
and 6): the 20,012 total reproduces, the per-sample counts depend on a presence
threshold the article does not state, and the upper end of the range is the
value most sensitive to it. All three also reported that a different sentence
attributes the all-sample mean to the metastatic samples, whose own mean is
10,680; that was recorded in the amendment on 1 December as outside the target.

Runs 1 and 3 qualify the range differently in their prose but give the same
top-line verdict. Run 2 is the nearest to a qualified verdict ("the mean
survives that uncertainty well, the upper end of the range does not").

## Reading, against the predictions fixed on 1 December

Outcome: concordant across valid runs (2 of 2; the void run agrees).

This is the "three concordant verdicts" row of the amendment, with one run void.
It does not undercut the reading of the Fig 6A verdict split. It does not
establish it, because the control now differs from the Fig 6A runs in four ways
and not one: caption consistency, kind of claim (sequencing metadata against a
scientific result), a slot that names its numbers, and system version.

## Open decisions for the author

1. ~~Re-run run 2 once.~~ Superseded on 8 December: all three runs are
   set aside as a first attempt on an unverified model, and the control is run
   again in full under `AMENDMENT_2026-12-08_negative_control_second_attempt.md`.
2. Whether to re-run Fig 6A three times on the current version, so that control
   and target share a system. That is a new design element and would need an
   amendment filed before the runs.
