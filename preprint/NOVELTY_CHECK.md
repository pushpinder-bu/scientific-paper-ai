# Novelty check — protocol and known prior art

Status: **not yet done.** Week-0 blocker. Budget 30–45 min.
The assistant could not run this (org web search disabled; Semantic Scholar,
OpenAlex and Europe PMC rate-limited; arXiv API robots-blocked; browser pane
granting one call at a time). What follows is the prior art the assistant is
already aware of, plus the searches to run.

---

## 1. Prior art you must cite regardless of what the search finds

These are the non-LLM ancestors of this study — all concerned with recomputing
published statistics from partially reported data. Omitting them would be a
visible gap in a meta-research paper.

| Work | What it does | Why it matters here |
|---|---|---|
| **statcheck** (Nuijten, Epskamp et al.) | Automated detection of inconsistent p-values in psychology papers by recomputing from reported test statistics and df | The direct ancestor: automated verification of published statistics at scale. Your study is the LLM-era analogue. |
| **GRIM / GRIMMER** (Brown & Heathers) | Granularity tests detecting arithmetically impossible reported means / SDs given sample size | Shows that *partial* reporting is already known to be exploitable for verification — and that the field cares. |
| **SPRITE** (Heathers et al.) | Reconstructs plausible sample distributions from summary statistics | Closest methodological cousin: inferring unreported per-observation data from summaries. Your finding is that an LLM does this *silently*. |

**The adjacent LLM literature** — engage it explicitly, because a reviewer will:

- **LLM-as-a-judge reliability.** A substantial body of work on judge
  inconsistency, position bias, and agreement between repeated judgments. This
  is the nearest existing frame for "repeated runs disagree". Your distinction:
  those studies measure disagreement about *quality* on a task with no ground
  truth; yours measures disagreement about a *recomputable numeric fact*, with
  an identifiable mechanism (an unreported input imputed differently).
- **Self-consistency** (Wang et al. and successors). Usually treated as a
  *method* — sample repeatedly, take the majority, accuracy improves. Your
  framing inverts it: the variance is the finding, and majority voting would
  conceal it.
- **LLMs for peer review / paper feedback** (e.g. Liang et al.). Relevant to
  the use case, not to the mechanism.

**Assistant's honest read:** the components exist separately — judge variance,
automated statistical error detection, self-consistency — but the specific
mechanism, *silent imputation of an unreported experimental input inverting a
reproducibility verdict across runs*, is not something the assistant is aware of
in the literature. Plausibly novel. Verify before relying on it.

---

## 2. Searches to run

Google Scholar first (best coverage), then arXiv's own search UI (cs.CL, cs.AI),
then Semantic Scholar. Record each query, the date, and the number of hits
screened — this goes in the preprint's methods.

1. `"large language model" "self-consistency" reproducibility published`
2. `LLM "repeated runs" inconsistent OR contradictory conclusions`
3. `LLM reanalysis verify published statistics`
4. `"language model" detect statistical errors published papers`
5. `LLM "not reported" assumption imputation missing methods`
6. `"LLM as a judge" consistency across runs factual`
7. `statcheck large language model`
8. `LLM figure extraction accuracy scientific papers`
9. `automated reproducibility checking artificial intelligence literature`
10. `LLM non-determinism scientific conclusions`

Also worth 5 minutes: the citing literature of statcheck and of Vishwanath et
al. (*Nat Med*, 12 Jun 2026) — forward citations are the fastest route to
anything recent in this exact niche.

---

## 3. Decision rule (from the milestone plan's stop rules)

- **Nothing directly matching** → proceed. Register, cite the prior art above,
  and position the contribution as the mechanism rather than the phenomenon of
  variance in general.
- **Something close but not identical** (e.g. judge variance on factual
  questions, without the unreported-input mechanism) → proceed, and make the
  distinction explicit in the introduction. This is the most likely outcome.
- **A paper that has characterised silent imputation of unreported inputs
  causing verdict inversion** → pivot the same week to the BUILD-vs-frontier
  comparison paper, per stop rule 4. Do not spend two weeks hoping.

## 4. Record here

Date run: ____________
Queries run: ____ of 10
Closest hit found: ______________________________________________
Decision: proceed / proceed with repositioning / pivot
