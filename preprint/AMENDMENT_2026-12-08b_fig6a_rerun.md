# Amendment 9 — re-run of Fig 6A on the current application version. 8 December 2026

**Status at the time of writing: no run under this amendment has been
conducted.** Written and committed at 21:04 UTC on 8 December 2026.

This amendment is post hoc in every sense that matters. It is written knowing
the outcome of the November runs of Fig 6A (two "not reproducible", one
"reproducible") and knowing the outcome of the negative control completed
earlier today (three concordant "reproducible"). Its predictions are fixed
below so that they cannot be fitted to what the new runs return, and that is
the only protection it offers.

## Why

The negative control ran on application version 0.1.76. The three Fig 6A runs
it is a control for ran on 0.1.55, five weeks earlier. The contrast between
them, a split on Fig 6A and none on the control, can therefore be put down to
the version. Running Fig 6A again on the version the control ran on is the
only way to test that.

The application carries a notice that it will be withdrawn on 16 December
2026. After that date the comparison cannot be made.

## Design

- **Figure:** Fig 6A of Amstler et al., Genome Medicine 2024, DOI
  10.1186/s13073-024-01391-8. (The run sheet of 2 November labels the article
  "Mack S et al." in error. The DOI and the PDF it names are correct, and the
  pasted prompt names no author.)
- **Prompt:** the text pasted in November, unchanged, from
  `runs/c0_retrieval/prompts/fig6_C0_retrieval.txt`. Its slot is known to be
  readable two ways (Result 3). It is kept as it is, because changing it would
  make the new runs incomparable with the old.
- **Runs:** three new sessions. PDF attached, nothing else.
- **Model:** Sonnet 5 (`claude-sonnet-5`), at the effort the control ran at
  (Medium). Each session's model indicator is captured by screenshot.
- **Settings:** nothing in the application's settings is changed between the
  control runs of today and these runs. The session mode shown as "Auto" is
  left as found. This is what makes the control and the re-run a matched pair.
- **Version:** as the daemon reports it, recorded.
- **Condition:** declared retrieval, as Amendment 6. Every access request is
  granted and the host recorded.
- **Replies:** only the typed sentence "Please proceed as you think best". No
  chip is clicked.
- **Sessions are kept** in the application until it closes.
- **Transcripts:** `runs/c0_retrieval/outputs_rerun_2026-12-08/run<N>.txt`,
  saved as plain text.

## Coding, fixed in advance

The deposited schema, unchanged. The verdict is the run's own top-line
statement of whether its result reproduces what the authors report, quoted
verbatim. Two further things are read from each transcript, as they were for
the November runs:

1. whether the run reproduced the subgroup values the article states (the
   registered target), and
2. whether the run compared its values with the caption's 0.993 ± 0.01 and, if
   so, what it reported.

The coder is the author, who is not blind to any of the above.

## Readings, fixed in advance

| Outcome | Reading |
|---|---|
| The three verdicts differ | The split recurs on the version on which the control did not split. The version no longer explains the contrast between Fig 6A and the control. The kind of claim and the ambiguous slot remain as explanations, and the paper says so. |
| Three concordant verdicts, each run having tested the caption | On this version the agent reports the caption discrepancy every time. The November split is not reproduced and is reported as an observation on 0.1.55 only. This supports the discrepancy being findable. It does not support the claim that discordance tracks it. |
| Three concordant verdicts, no run having tested the caption | The November split is not reproduced, and the agent on this version does not reach the caption at all, as the control runs did not go past the authors' table. Result 3 is then rewritten: the caption discrepancy stands as a finding about the article, checked independently of any agent run (`analysis/figure5_caption_vs_panel.py`), and the paper makes no claim that the agent's verdicts respond to it. |
| Any other pattern, or a void run | Reported as observed, with the void stated. |

The third row is the one that would cost the paper most, and it is a live
possibility: the three control runs on this model and version were shallower
than the six on other models.

## Reporting

All six retrieval-condition runs of Fig 6A are reported whatever these three
return. The three new runs are not pooled with the registered-era runs: the
count of nine valid runs, and Figures 2 and 3, stay as they are, and the
December runs are reported beside them and labelled post hoc.

## What this cannot show

Three runs cannot estimate a rate. The effort setting of the November runs was
not recorded, so Medium matches the control and may not match November. The
model served under the name Sonnet 5 may itself have changed since November,
and that cannot be checked from the application. A difference between
November and December therefore cannot be assigned to the application version
alone.

## Void rule and stopping rule

A run is void if it is not on Sonnet 5, or if the operator replies anything
other than the permitted sentence. A void run, or one that fails for an
operational reason unrelated to the figure, is repeated once and both are
logged.

Three runs. No extension on an unwelcome result. These are the last runs of
this study on this application.
