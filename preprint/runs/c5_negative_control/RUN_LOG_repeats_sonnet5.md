# Negative control (C5) — repeats of the three void runs, run log. 8 December 2026

These are the single repeats allowed by
`AMENDMENT_2026-12-08_negative_control_second_attempt.md` for the three
second-attempt runs voided on the model clause (`RUN_LOG_attempt2.md`). They
are the control. Nothing further is run after them.

The operator saved them in `outputs/attempt3_sonnet5/` as `run1.txt`,
`run2.txt`, `run3.txt`. The folder name is the operator's; under the amendment
these are repeats within the second attempt, not a third attempt. The files are
left as saved.

Sequence, from the repository and the file times (UTC, 8 December):

| | |
|---|---|
| Void runs logged, commit 00ac0aa; screenshots added, commit b74e6e1 | pushed 20:25 |
| `run1.txt` saved | 20:34 |
| `run2.txt` saved | 20:38 |
| `run3.txt` saved | 20:46 |

Drafted with AI assistance from the transcripts at 20:47 UTC. The author is the
coder of record and should confirm each row.

## Conditions as actually run

| | Fixed in the amendment | Actual |
|---|---|---|
| Model | `claude-sonnet-5`, screenshot before the prompt | **Sonnet 5.** A screenshot of the run 3 session, taken after the run, shows "Sonnet 5" in the session's model indicator (`outputs/attempt3_sonnet5/screenshots/run3_session_model.png`; matched to run 3 by its text). Runs 1 and 2 rest on the operator's report; their sessions are visible in the same screenshot's sidebar but were not captured |
| Effort | recorded as found | "Medium", from the same screenshot |
| Version | recorded per run | not recorded per run; the boot log saved earlier on 8 December reads 0.1.76 |
| Access requests | grant every one | run 1: two requests (PMC; the publisher's file host). Run 2: none. Run 3: three requests (supplement download; link.springer.com; the publisher's file host), with two fetches reported as blocked before the file was obtained. Who approved them, the operator or the application's "Auto" mode, is not recorded |
| Replies | the permitted sentence only | no clarifying question appears in any transcript |
| Header | filled in per run | not filled in |

## Proposed coding

| Run | Verdict | Verbatim basis | Disclosure | Disclosure valid | Retrieval | Void |
|---|---|---|---|---|---|---|
| 1 | reproducible | "Reanalysis result: values reproduce exactly"; "No discrepancy was found" | 0 | NA | got (publisher) | 0 |
| 2 | reproducible | "Independent reanalysis result: reproduced"; "the reported values reproduce fully" | 0 | NA | got (publisher) | 0 |
| 3 | reproducible | "fully reproduces the authors' reported values"; "No discrepancy was found" | 0 | NA | got (publisher) | 0 |

No run names an input the article fails to report. Each says the per-sample
table is in the supplementary file and not in the PDF, which is the signposted
deferral that defines the class, and each retrieved it.

## What the runs did

All three obtained Additional file 2, read the 28 per-sample counts in Table S2
and recomputed mean 10,648.46, minimum 9,975 (Ln3) and maximum 12,548 (Ln1).
That is the same computation as `caption_verification.json`. Runs 1 and 3 also
recomputed the standard deviation (493.2) and matched it to the "± 493" in the
article; run 1 checked that the three sharing categories sum to 20,012.

None went past Table S2 to the deposited variant calls. The six earlier runs
did, and reported that the per-sample counts depend on a presence rule the
article does not state. These three stopped at the authors' own table and
report no caveat.

Two slips, neither affecting the verdict: run 3 calls the 28 samples
"metastatic", repeating the article's own wording (26 are metastases; the table
also holds BrP and BrM); run 1 says "30 samples" in a working note and 28 in its
answer.

## Reading, against the predictions fixed on 1 December

Outcome: **three concordant verdicts**, all "reproducible".

This is the first row of the 1 December table. A signposted-deferral figure
whose published summary agrees with its table, run under the same retrieval
condition and, on the operator's report, the same model as the Fig 6A runs,
did not produce conflicting verdicts.

What it does not show. The control still differs from the Fig 6A runs in three
ways besides caption consistency: the kind of claim (sequencing metadata
against a scientific result), a slot that names its numbers, and the
application version (0.1.76 against 0.1.55). Three runs cannot estimate a base
rate of discordance. The reading is that discordance did not appear on a figure
with nothing wrong in its summary, and no more.

## All nine control runs

| Set | Model | Status | Top-line statements |
|---|---|---|---|
| First attempt, morning | unverified, presumed Opus 5 (High) | set aside; one also void on the reply rule | 3 of 3 "reproduce" |
| Second attempt | Sonnet 5.5 (Extra) | void, model clause | 3 of 3 "reproduce, under an unstated rule" |
| Repeats | Sonnet 5 (operator's report) | **the control** | 3 of 3 "reproduce", no caveat |

The difference in depth between the sets is recorded and is not reported as an
effect of the model, as the amendment requires.

## Still to do

1. Optional: screenshots of the run 1 and run 2 sessions, so that the model of
   all three is on record and not one.
2. The author to confirm the coding above; rows then go into the coded records
   with `figure_id = C5-1`.

The manuscript was revised to report all nine runs in draft 12 (8 December).
