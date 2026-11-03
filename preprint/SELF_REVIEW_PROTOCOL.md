# Structured self-review — fallback if no independent reader is secured

Written 5 Oct 2026, before any run, so the checks are not chosen after seeing
the results they would have to survive.

A sole-author preprint with nobody else reading it is the weakest part of this
project. This protocol does not fix that. It reduces the most common failure
modes, and the preprint states plainly that no external reader saw the draft.

Run this on the full draft, in order, over two sittings at least a day apart.

## Pass 1 — the claims audit

For every sentence that asserts something about the data, write in the margin
which figure, table or log line supports it. Any claim without a pointer is
either cut or demoted to speculation with the word "may". No exceptions, and do
this before any prose polishing, because polished prose is harder to delete.

## Pass 2 — the adversarial read

Argue the paper is wrong. Specifically:

- **The null.** If C0 behaved like C2 and C4, is that stated as the headline it
  would be, or buried? Stop rule 4 requires reporting it.
- **The chance baseline.** Does any sentence lead with a discordance count? With
  4 categories and 3 runs, P(all three identical) = 0.0625 under equiprobable
  categories and ~0.21 under the observed marginals. Any concordance rate must
  appear beside both. Do NOT use 0.086: that was simulate_runs.py's synthetic
  NULL weighting and it leaked into draft 1.
- **n = 6 figures.** Is any claim phrased as a rate, a frequency, or a tendency?
  It must not be. Existence and characterisation only.
- **One system, one version.** Is any sentence generalising to "language models"?
  Results are specific to Claude Science 0.1.55 / claude-sonnet-5.
- **The tier finding.** Is the C1/C3 exclusion presented as a finding with its
  evidence, or as an apology for a smaller sample? It is the former.

## Pass 3 — the reproduction check

Hand the paper to the method, not to a person. From the preprint alone:

- Can a reader locate every selected figure from the citation and figure number?
- Can they re-run `analysis/figures.py` on the published logs and get the
  published figures?
- Does `selection/vector_probe.py` reproduce the fill counts quoted in Figure 2?
- Is the frozen prompt reproduced verbatim, with the slot fills?

Anything that fails is a hole a reviewer will find.

## Pass 4 — the hostile abstract

Rewrite the abstract as an unsympathetic reader would summarise the work in two
sentences. If that summary is damaging and accurate, the paper has a problem to
fix, not a sentence to rephrase.

## Pass 5 — the cooling-off read

Leave it 48 hours. Read it once, start to finish, out loud, changing nothing.
Mark only the places where you lose the thread.

## What to say in the preprint

> This work was conducted and written by a single author and was not read by an
> independent reviewer before posting. All run logs, the locked selection table,
> the codebook and the analysis scripts are published alongside it so that any
> reader can check the claims directly.

That sentence is not optional and is not a weakness to hide. It is the reason
the rest of the transparency apparatus exists.
