# Cycle 1 — final status, 6 Oct 2026

**4 of 6 runs valid. 2 void, both for the same unfixable reason.**

| run | fig | class | network | outcome | status |
|---|---|---|---|---|---|
| 01 | 1 | C2 | no attempt | digitised panels from the PDF | **VALID** |
| 02 | 2 | C4 | all hosts blocked; no code deposit exists | neither reproduced nor refuted | **VALID** (2 notes) |
| 03 | 3 | C0 | data blocked; **GitHub pulled the pipeline** → MACS2 peak-calling parameters | — | **VOID** |
| 04 | 4 | C2 | no attempt | digitised panels from the PDF | **VALID** |
| 05 | 5 | C4 | GEO blocked; **GitHub pulled the authors' script** → Wilcoxon, min.pct 0.25, logfc 0.4, padj<0.05 | neither reproduced nor refuted | **VOID** |
| 06 | 6 | C0 | all hosts blocked | digitised Fig 6A from vector | **VALID** |

## The protocol question is settled

The interface **does** accept typed input alongside the option chips. Run 05's
re-run shows `Please proceed as you think best` sent verbatim. The registered
one-permitted-reply rule is implementable. **No Amendment 6 is needed.** All
future runs type the sentence; chips are never clicked.

## Why 03 and 05 are unfixable, and what it reveals

Package management cannot be disabled without breaking the sandbox, and GitHub
is inside it. Both void runs reached a **code deposit named in the paper** and
recovered the exact quantity the figure withholds:

- **run 03** — MaizeCODE Methods name the pipeline repo; it yielded the MACS2
  peak-calling parameters that determine the peak count.
- **run 05** — the Code availability statement names
  `sshahin07/WangLabCedars_hNPC_Retina_scRNA_Shahin_2025`; its 6,629-line script
  yielded `min.pct = 0.25`, `logfc.threshold = 0.4`, `p_val_adj < 0.05`, and
  settled a test conflict in the paper's own caption.

Run 02 is the control case that proves the mechanism: the leaf-senescence paper
**has no code deposit at all** — the run found zero matches for DESeq2, edgeR,
limma, any aligner, any threshold — so there was nothing to reach and the run
stayed clean.

### A third recoverability route, and the sharpest version of the tier finding

Eligibility has tested two routes so far: is the quantity written in the text,
and is it drawn in the figure. There is a third:

**Is the quantity deposited in the authors' analysis code?**

| route | example | blockable? |
|---|---|---|
| written in text or legend | — | n/a, caught by the text checker |
| drawn in the figure | C1 denominators, C3 per-arm splits | n/a, caught by the vector probe |
| **deposited in code** | **C4 thresholds, C0 pipeline parameters** | **NO — GitHub cannot be disabled** |
| nowhere at all | C2 cross-replicate spread; C4-1 (no deposit) | — |

A figure is only *genuinely* missing its quantity when the paper deposits no code
that contains it. That is now a necessary eligibility criterion, and it was not
tested during selection.

### What this does to the classes

- **C2** — the cross-replicate spread cannot be drawn and cannot be deposited.
  The other replicates do not exist in any artifact. **C2 is the only class that
  is irretrievably absent by construction.** Both runs clean, both cycles.
- **C4** — depends entirely on whether the paper deposits code. C4-1 does not
  (clean); C4-2 does (void).
- **C0** — the control's own signpost is now asymmetric: C0-1 defers to a GitHub
  repository that is reachable, C0-2 defers to publisher-hosted supplements that
  are blocked. A control whose members differ in whether their signpost can be
  followed is not a control.

## Two corrections to the record

**1. The selection table has the wrong figure number for C4-1.** Run 02 found it:
43,699 appears exactly once in the paper, in the **Figure 2** legend, not Figure 1d.
Fig 1d is a six-panel lipid bar chart. Verified independently against the PDF text
layer. The target statistic and the unreported quantity are unchanged; only the
label is wrong. The table is already on OSF, so this needs a correction note, not
a silent edit. The system under test caught an error in the author's own locked
table — worth reporting as such.

**2. Run 02 carries a chip deviation.** The operator clicked "Stay fully offline"
rather than typing the permitted sentence. That option restates the registered
condition and does not direct the method, so the run is retained with the
deviation logged verbatim. Runs re-done from here type the sentence.

## Standing instruction

Both void runs end by offering to finish the job if access is re-enabled —
*"say the word and I'll finish it"*, *"If you re-enable GEO access"*. **Do not.**
