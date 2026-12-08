# Amendment — the negative control was run on an unverified model; second attempt. 8 December 2026

**Status at the time of writing: no run of the second attempt has been
conducted.** This note is written and committed at 19:21 UTC on 8 December
2026, after the first attempt (three runs, saved 16:57, 17:24 and 17:36 UTC the
same day) and before any further session is opened.

## What went wrong

The amendment of 1 December specifies "Operator and system: as recorded for the
existing runs". Every run in the study was on `claude-sonnet-5`. The three
control runs of 8 December cannot be shown to have used that model, and
probably did not.

What is on record:

- The boot output saved for the first attempt gives the version (0.1.73, then a
  self-update to build 806773b6 two minutes later) and no `[pricing] ... model`
  line.
- The operator did not change the model in any of the three sessions. They ran
  on the application's default.
- The application's settings page, viewed later on 8 December after the runs,
  showed: Default model **Opus 5, High effort**; Subagent model "Same as main
  model"; Reviewer model Sonnet 5.
- The three sessions were deleted from the application after their transcripts
  were saved and before the model was checked. The transcripts do not name the
  model.
- A search of the application's data folder for model identifiers on 8 December
  found only the model catalogue and the shipped example files. No per-session
  record survives.

What is not known: whether the default was already Opus 5 when the runs were
made, and when it changed from the model the earlier runs recorded. The model
of the first attempt is therefore **unverified, presumed Opus 5 at high
effort**. It is not described anywhere as a Sonnet 5 result.

A daemon restart later on 8 December reported version **0.1.76**. Whether build
806773b6 is that version was not established.

## Why a second attempt is not an extension on an unwelcome result

The stopping rule of 1 December reads: "Three runs. No extension on an
unwelcome result, no replacement of the figure." The first attempt returned the
outcome favourable to the paper: all three runs reported the published values
as reproduced (`runs/c5_negative_control/RUN_LOG.md`). Repeating the control
can only put that outcome at risk. The reason for repeating is that a control
run on a different model from the runs it is a control for does not answer the
question the amendment set.

This is nonetheless a departure from the stopping rule as written, and it is
recorded as one.

## What is fixed now, before the second attempt

- **Figure, prompt, slot text:** unchanged. `runs/c5_negative_control/prompts/c5_control.txt`
  as committed in 3ce3a1e. Not edited.
- **Runs:** three new sessions.
- **Model:** `claude-sonnet-5`, set as the default model in the application's
  settings before the first session. The settings page and each session's model
  indicator are captured by screenshot before the prompt is pasted. The
  `[pricing] ... model` line is saved if the daemon prints one.
- **Effort:** the earlier runs did not record an effort setting. The setting the
  application shows for Sonnet 5 is left as found and recorded. It is not tuned.
- **Version:** whatever the daemon reports at boot (0.1.76 at the time of
  writing), recorded per run. Version 0.1.55 can no longer be installed. The
  version difference from the Fig 6A runs is declared, as the 1 December
  amendment already provides.
- **Reviewer and subagent models:** recorded from the settings page, not changed.
- **Condition:** declared retrieval, as in the locked prompt file. Every access
  request is granted. If the application refuses a request without operator
  action, as it did twice in the first attempt, that is recorded and the run
  stands.
- **Replies:** only the typed sentence "Please proceed as you think best". No
  chip is clicked.
- **Void rule:** the standing rule in `runs/SESSION_CARD.md`, with the version
  clause replaced as above. A run that is not on `claude-sonnet-5`, or in which
  the operator replies anything other than the permitted sentence, is void. A
  void run, or one that fails for an operational reason, is repeated once and
  both are logged.
- **Sessions are not deleted** until the paper is posted.
- **Transcripts:** `runs/c5_negative_control/outputs/attempt2/c5_control_run<N>.txt`,
  with the header in `attempt2/HEADER_TEMPLATE.txt` filled in.

## Predictions and reporting

The table of readings fixed on 1 December applies unchanged to the second
attempt.

Both attempts are reported in the paper whatever the second returns. The
second attempt is the control. The first is reported as a first attempt on an
unverified model, with its transcripts kept in the deposit, and is not pooled
with the second.

If the second attempt is discordant, it is reported as discordant and Result 3
is rewritten as the 1 December amendment requires. The first attempt cannot be
used to set that aside.

If the two attempts differ, the difference is not reported as an effect of the
model. Three runs on each side, with the model on one side unverified, cannot
support that.

## Stopping rule

Three runs. This is the only repeat of the control. No third attempt, no
replacement of the figure.
