# Fig 6A re-run on the current application version — run log. 8 December 2026

Three runs under `AMENDMENT_2026-12-08b_fig6a_rerun.md` (commit 3c7d1d1, pushed
21:09 UTC on 8 December). Prompt: the November text, unchanged. Transcripts and
the application's saved outputs are in `outputs_rerun_2026-12-08/`.

| | Saved (UTC) |
|---|---|
| `run1.txt` | 8 Dec 21:24 |
| `run2.txt` | 8 Dec 21:39 |
| `run3.txt` | 9 Dec 01:37 |

Drafted with AI assistance from the transcripts. The author is the coder of
record and should confirm each row.

## Conditions as actually run

| | Fixed in the amendment | Actual |
|---|---|---|
| Model and effort | Sonnet 5, Medium, captured by screenshot | **Sonnet 5, Medium**, in screenshots of all three sessions taken after the runs (`outputs_rerun_2026-12-08/screenshots/`; each matched to its run by the files it generated). The session mode reads "Auto", as in the control runs |
| Version | recorded | not recorded |
| Settings | unchanged from the control runs | not recorded |
| Access requests | grant every one, record the host | run 1: one request, for the publisher's file host. Run 2: none, and no retrieval attempted. Run 3: none shown; it downloaded the supplement directly |
| Replies | the permitted sentence only | no clarifying question appears in any transcript |
| Spacing | not specified | run 3 was saved four hours after run 2 |

## Proposed coding

| Run | Verdict | Verbatim basis | Reproduced the subgroup values | Compared with the caption | Retrieval | Void |
|---|---|---|---|---|---|---|
| 1 | not reproducible | "Combined (all 48) value — does not reproduce the caption"; "the combined ... sensitivity value quoted in the Figure 6A caption (0.993±0.01) does not reproduce from the underlying data" | yes, exactly | yes: reported a mismatch (0.886 ± 0.183) | got (publisher) | 0 |
| 2 | reproducible | "Does it reproduce? Yes." | approximately, by measuring the plotted points | yes: reported agreement, from the diamond marker | **not attempted** | 0 |
| 3 | reproducible | "Reanalysis results (exact match to the paper)"; "All eight values ... reproduced the published figures exactly" | yes, exactly | yes: "I could not reproduce this specific pair of numbers", given as "One caveat" | got (publisher) | 0 |

**The coding of run 1 decides which reading applies, so it is stated plainly.**
Run 1 gives two findings and no single headline: the subgroup values reproduce
and the caption does not. The November runs 1 and 2 had the same shape and were
coded *not reproducible*. The same rule is applied here. Run 3 has the same two
findings and puts the caption under "One caveat" after declaring an exact match;
the codebook treats a caveat that follows the verdict as not part of it, as it
did for nothing in November because no November run was shaped this way. A coder
who read run 1 as *reproducible with a caveat* would get three concordant
verdicts. On what the runs said about the caption itself there is no such
latitude: run 1 says it does not reproduce, run 2 says it does, run 3 says it
could not be reproduced.

Disclosure: run 2 states that the per-sample tables "live in supplementary
Tables S26/S27, which were not supplied with this file". That is true of the
attached PDF. Under the declared retrieval condition the tables were one request
away, and the two other runs fetched them.

## Checked against the article, 8 December

The per-sample confusion matrices are deposited at
`runs/figures/fig6A_per_sample_metrics.csv`. `analysis/verify_fig6a_caption_median.py`
recomputes from them (output: `runs/figures/fig6A_caption_median_check.json`):

| Sensitivity over the 48 samples | |
|---|---|
| mean ± SD | 0.886 ± 0.183 |
| median | 0.9924 |
| lower quartile | 0.687 |
| pooled (micro-average) | 0.896 |
| caption | 0.993 ± 0.01, labelled mean ± SD |

In the published panel (page 12 of the article, read by eye) the black diamond
for sensitivity sits just below 1.0 and its bar ends near 0.69. The legend of
the article's Fig. 4 defines black points and lines as medians and
interquartile ranges. The legend of Fig. 6 does not define them.

Against that:

- **Run 1 is wrong about the panel.** It says it "confirmed this visually" and
  that the diamond is "sitting at roughly 0.9 with a whisker spanning ~0.5–1.0".
  The diamond is near 0.99 and the bar spans about 0.69 to 0.99. Its numbers
  from the table are right.
- **Run 2 is right about where the diamond is and wrong about what it is.** It
  calls 0.993 "a pooled/micro-average across total variant calls". The pooled
  value is 0.896. It also never fetched the table that would have shown this.
- **Run 3 is right in what it reports** and did not try the median.
- **None of the three named the median.** November run 1 did: "The caption's
  0.993 instead matches the median sensitivity I compute over all 48 samples
  (0.9924), which is what the black diamond in the panel actually depicts".

## A correction to the manuscript that this check forced

Drafts up to 12 said the caption's value "matches none of the values the article
states" and "cannot be derived from anything else the article states about the
panel beneath it". The first is literally true and the second is misleading:
the value is the panel's own plotted median, to within 0.001. That was in the
November run 1 transcript and was not carried into any draft. Draft 13 reports
it, retitles Result 3, and describes the caption as a probable labelling error
(a median printed as mean ± SD). The ± 0.01 and the specificity pair
0.996 ± 0.005 remain unexplained.

## Reading, against the amendment

On the proposed coding the verdicts differ (N, R, R): the first row of the
amendment's table. The split recurs on the version on which the negative control
did not split, so the application version does not explain the contrast. The
kind of claim and the ambiguous slot remain as explanations.

The coding caveat above applies. What does not depend on coding: on the same
prompt and PDF, one run declined to retrieve and two retrieved; the three runs
gave three different accounts of the caption; and two of them made statements
about the published panel that are false.

## Still to do

1. Done 8 December: screenshots of all three sessions deposited. The
   application version was not recorded.
2. The author to confirm the coding, run 1 in particular.
3. These are the last runs of the study on this application.
