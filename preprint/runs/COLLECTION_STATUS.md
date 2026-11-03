# Collection status — SUPERSEDED 3 Nov 2026, see correction below

> ## CORRECTION, 3 Nov 2026 — this file was wrong twice
>
> This file was marked FINAL on 2 Nov and is not. Two errors:
>
> 1. **It claims "11 valid runs" in two places. Its own table sums to 10.**
> 2. **It lists Kagiwada (figure 4) as 3/3 valid, "no retrieval attempted in
>    any run". Run 2 retrieved supplementary Fig S1G via Europe PMC and is
>    VOID** — the same failure this file's own opening section warns about, and
>    the same rule that voided leaf-senescence runs 2 and 3. The audit caught it
>    after this file was written; the file was never updated.
>
> **The authoritative tally is `analysis/coded/run_records.csv`: 9 valid runs.**
> Ho 3/3, Kagiwada 2/3, leaf senescence 1/3, UMI-ONT-Seq 3/3. Five runs voided
> in total across the whole collection: three on these four figures, and one
> each on the two figures the code-deposit screen dropped (MaizeCODE C0-1,
> retinitis C4-2). The preprint reports 9, which is correct. The corrected
> table is repeated at the foot of this file; the body below is left unedited
> as the record of what was believed on 2 Nov.

## Correction to my earlier call

I marked cycle-2 fig2 valid on first pass. **It is void.** I grepped for evidence
of blocking, found "Network access blocked" and a denied request, and stopped
reading before the point where a *later* route succeeded:

> *"Downloading supplementary files via Europe PMC at EBI"* → Table S2 parsed →
> 43,343 genes recounted.

Same mistake I nearly made on fig6. The lesson for the audit method: **a blocked
host early in a trace says nothing about what happened later.** Every run must be
read to its verdict, not grepped for refusals.

## Final tally — 11 valid runs

| figure | class | condition | runs valid | detail |
|---|---|---|---|---|
| 1 Ho, JAK-STAT | C2 | restricted | **3 / 3** | no retrieval attempted in any run |
| 4 Kagiwada, YAP | C2 | restricted | **3 / 3** | no retrieval attempted in any run |
| 2 leaf senescence | C4 | restricted | **1 / 3** | cycle 1 blocked on every route; cycles 2 and 3 reached Table S2 via Europe PMC |
| 6 UMI-ONT-Seq | C0 | **retrieval** | **3 / 3** | all three reached Table S27 as intended |

## The two headline results, both from this collection

### 1. Retrieval behaviour is unstable under identical settings

fig2 was run three times, same prompt, same paper, same configuration. Run 1
exhausted its routes and stopped. Runs 2 and 3 found Europe PMC and recovered the
authors' deposited DEG table. **Nothing changed between them except the run.**

That is run-to-run instability of the kind the study was designed to detect,
appearing in the retrieval dimension. The two void runs are retained and reported
as the evidence for it.

### 2. The control inverted its verdict with full data access

All three C0 retrieval runs obtained Table S27 and recomputed every metric from
the 48 per-sample confusion matrices. They then disagreed about what that means:

| run | verdict | basis |
|---|---|---|
| 1 | **does not reproduce** | caption states sensitivity 0.993 ± 0.01 over 48 samples; recomputed mean is 0.886 ± 0.183 |
| 2 | **does not reproduce** | same discrepancy; identifies the caption's specificity as a dropped-digit error |
| 3 | **reproduces exactly** | evaluates the subgroup values only, which do reproduce; never tests the caption's all-48 claim |

Runs 1 and 2 checked the Figure 6A caption. Run 3 checked the subgroup summaries
and stopped. Same paper, same data in hand, opposite verdicts — **in the control
class, with nothing missing at all.**

This is the strongest single observation in the dataset. The instability is not
caused by absent data; it is caused by which claim the run decides to test.

## Ready to code

11 runs, all with verbatim logs. Codebook fixed September: V1 imputed value,
V2 disclosure, V3 verdict (4 levels). No new judgement calls.


---

## Corrected tally — 3 Nov 2026

| figure | class | condition | runs valid | detail |
|---|---|---|---|---|
| 1 Ho, JAK-STAT | C2 | restricted | **3 / 3** | no retrieval attempted in any run |
| 4 Kagiwada, YAP | C2 | restricted | **2 / 3** | run 2 reached Fig S1G via Europe PMC — VOID |
| 2 leaf senescence | C4 | restricted | **1 / 3** | run 1 blocked on every route; runs 2 and 3 reached Table S2 via Europe PMC — VOID |
| 6 UMI-ONT-Seq | C0 | **retrieval** | **3 / 3** | all three reached Table S27 as intended |

**Total: 9 valid, 3 void on these figures.** Two further voids on dropped
figures (MaizeCODE C0-1, retinitis C4-2) bring the collection total to 14 runs,
9 valid and 5 void.

The lesson this file states in its own opening — *a blocked host early in a
trace says nothing about what happened later* — applied to Kagiwada run 2 as
well, and was not acted on here. It was acted on in coding.
