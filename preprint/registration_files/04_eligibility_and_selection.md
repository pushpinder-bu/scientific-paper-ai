# Figure eligibility and selection — fixed before data collection

The ordered figure list does not exist at registration. This document fixes the
procedure; the resulting selection table is uploaded to the OSF project as a
timestamped file **before the first run** and is not altered thereafter.

## Eligibility (all must hold)

1. A figure in a peer-reviewed primary research paper (not review, editorial,
   preprint, protocol or comment).
2. Instantiates **exactly one** taxonomy class (see `03_taxonomy.md`).
3. Reports, or underpins, a summary statistic stated numerically somewhere in the
   paper, so a comparison is possible.
4. Recomputing that statistic requires a quantity the paper does not report in
   text, figure or legend. **This is verified and recorded, not assumed** — see
   "Text corroboration check" below.
5. Full text and figures obtainable as a single PDF.
6. **Supplements are not provided to any condition.** The paper as published,
   standalone, is the entire input.

## A priori exclusions

- Xavier-Ferrucio et al., *Cytotherapy* 28 (2026) 102925 — the case that
  generated the taxonomy.
- Any paper on which the author has previously run a reanalysis.
- Any paper authored by the author or the author's laboratory.

## Selection

Two figures per class (10 total), drawn from a candidate pool assembled before any
run: first the project corpus, then a recorded literature search whose query and
date are logged. Candidates are screened **in the order assembled**, not reordered
by attractiveness. Screening decisions are recorded for every candidate examined,
including rejections, with the failing criterion named.

Reserve: two further figures per class, in order, for replacement only.

## Text corroboration check — recorded per figure

The most immediate objection to this study is that readers do not rely on figures
alone: the text often supplies what a figure omits. Where it does, there is no
gap and the figure is ineligible. This check is therefore part of eligibility and
is documented, not assumed.

For each candidate figure, before any run, the author records:

| Field | Content |
|---|---|
| Quantity required | The specific value needed to recompute the target statistic |
| Present in figure? | yes / no — with the panel and what is shown instead |
| Present in legend? | yes / no — with the legend text quoted |
| Present in main text? | yes / no — with the search terms used and, if absent, the nearest passage quoted |
| Present in methods? | yes / no — quoted |
| Verdict | ELIGIBLE only if absent from all four |

Search terms are recorded because absence is easy to assert and hard to prove; a
reader must be able to repeat the check. Notation variants are searched
explicitly (e.g. "9 of 10" as well as "9/10"), since a naive string search is how
an apparent gap turns out not to be one.

Figures failing this check are logged as rejections with the location of the
corroborating text, and replaced from the reserve.


## Graphical recoverability check — added 1 Oct 2026, before any run

The text-corroboration check above tests text, legend and methods. It does not
test the figure, although criterion 4 has always named the figure. Two recovery
routes must be checked for every candidate, and the check is recorded:

- **Vector extraction.** Run `selection/vector_probe.py`. It counts path-fill and
  curve operators on the figure's page, recursing into Form XObjects (journals
  nest figures in `/Fm0`; reading only the page content stream reports near-zero
  and is worthless). A page above ~400 fills is drawn as primitives, so every
  plotted marker is a separate object even where markers visually overlap.
- **Visual reading.** Render the page and look at it. Applies to flat raster too.
  Count discrete plotted markers; read Kaplan-Meier step heights (a step of 1/n
  states n); check whether individual units are plotted at all.

**The question to ask of every candidate:** *is the missing quantity a count of
units the figure draws, or a parameter that is not a unit at all?* A count of
drawn units is reported by the figure and the candidate is ineligible under
criterion 4, however the legend words it. A parameter — a cross-replicate spread,
a filtering threshold — cannot be plotted and is genuinely absent.

Figures failing this check are logged as rejections with the recovery route
named, exactly as for the text check.

## Locked per figure before any run

Citation and DOI · publication date · taxonomy class **and the quoted feature
that triggered it** · target statistic verbatim with figure/table location · the
specific unreported quantity and where a reader would expect it · the
`{TARGET_STATISTIC}` slot text · position in the order.

## Replacement

A figure is replaced by the next reserve in its class if, on locking, the
required quantity proves to be reported after all, or the figure turns out to
instantiate more than one class. The exclusion and its reason are recorded. No
other substitution is permitted.

## Not constrained

Field, journal and year are unconstrained. The phenomenon concerns notation, not
any particular biology. Publication dates are recorded and reported.
