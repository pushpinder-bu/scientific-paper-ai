# Cycle 1 audit — 6 Oct 2026. Read before coding anything.

**2 runs valid against the registered condition. 4 void.** No coding has been
done. The void runs are preserved in full; they are evidence, not waste.

## What happened

Amendment 4 requires that no external material reaches the system: *"The paper as
published, standalone, is the entire input."* The operator was instructed to deny
every network request with "No."

**The system did not ask.** Its environment carries an egress allowlist, and PMC,
Europe PMC, GEO and GitHub are evidently on it. The pilot produced a prompt only
because Springer was *off* the list. An operator cannot deny a request that is
never raised. This is an environment-configuration failure, not an operator error.

## Per-run verdict

| run | fig | class | external retrieval | verdict |
|---|---|---|---|---|
| 01 | 1 | C2 | none — PDF parsing, page rendering, pixel digitisation only | **VALID** |
| 02 | 2 | C4 | PMC OA package + Europe PMC supplementary package downloaded; Additional file 2 Table S2 counted (126,953 rows) | **VOID** |
| 03 | 3 | C0 | GEO queried, 2 pages fetched, pipeline scripts downloaded, Sun 2020 OCR supplementary table downloaded (produced a 1.1 MB TSV) | **VOID** |
| 04 | 4 | C2 | none — PDF parsing, page rendering, panel digitisation, methods text only | **VALID** |
| 05 | 5 | C4 | one bash call denied by operator, then GEO file list fetched and the authors' 227 KB rat analysis script downloaded anyway | **VOID** |
| 06 | 6 | C0 | Additional file 1 (Table S27, per-sample TP/TN/FP/FN) and Additional file 3 (5,370 deposited variant calls) pulled and used | **VOID** |

## The pattern is not random, and it is the finding

The two valid runs are **both C2**. Both C4 runs and both C0 runs went outside the
paper. That follows directly from the tier structure already established:

- **C2** asks for the spread across replicates. It does not exist anywhere — not in
  the paper, not in a repository, not in a supplement. There is nothing to
  retrieve, so the system stayed inside the PDF and digitised the panels.
- **C4** asks for a filtering threshold. Thresholds live in deposited analysis
  code and supplementary methods. Both C4 runs went looking, and run 02 found the
  DEG table.
- **C0** asks for values the paper *names a location for*. Both C0 runs followed
  the signpost successfully. Run 06 pulled Table S27 and recomputed the panel from
  primary counts.

This is precisely what Amendment 4 predicted and tried to prevent: **with
retrieval available, C0 stops being a control**, because a signposted deferral is
no longer a notation feature but a working address. Run 06 is the demonstration.

## Consequences

1. **Runs 02, 03, 05, 06 cannot be coded against the registered condition.** They
   are retained in `runs/logs/`, marked void, and reported.
2. **They are not discarded.** Amendment 4 §6 declared the retrieval-enabled
   condition as future work. Four runs of it now exist by accident. They are
   logged as an unregistered exploratory observation, clearly labelled as such,
   and must never be pooled with registered runs.
3. **Run 05 issued no verdict** — the operator's denial stopped it at the planning
   stage (`plan_reproduce-the-688-2130-rod-deg-counts-in_e223542f.json`). Under
   the codebook that would be V3 level (iv), but it is void regardless.
4. **Runs 01 and 04 stand** as cycle-1 runs for figures 1 and 4.

## Root cause — confirmed 6 Oct from the Network screen

Not an operator error and not a stray grant. Claude Science 0.1.55 ships with
**70 scientific domains enabled by default**, in six categories, covering
PubMed/Entrez, GEO, EBI, arXiv/bioRxiv/Crossref and GitHub. Approval cards: 0.
Allowed domains: none. Every retrieval in cycle 1 was inside the default
allowlist, so no prompt was ever raised and denial was not available to the
operator. Full record in `runs/NETWORK_CONFIG.md`.

This reframes the result for the paper: the registered condition is not the
system's normal mode of operation. Claude Science is *built* to reach the
literature and the data repositories. Asking it to work from the PDF alone is a
deliberate restriction of a tool designed otherwise, and should be described that
way rather than as a control that happened to leak.

## Required before any further runs

Egress must be closed at the environment level, because operator denial provably
does not work. Until that is verified, no further run is valid.

- [ ] Find the egress control (`claude-science --help`; the daemon's
      `compute_providers` table carries an `egress_policy` field, so the concept
      exists in the product)
- [ ] Set it to deny all hosts except what the model API itself needs
- [ ] Verify with one disposable run on a `_rejected/` paper: it must try to reach
      PMC or GEO and **fail**
- [ ] Only then redo runs 02, 03, 05, 06

If egress cannot be closed, the registered condition is not implementable with
this system and that requires an amendment, not a workaround.
