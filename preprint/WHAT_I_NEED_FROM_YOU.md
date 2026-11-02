# What you need to do to get the preprint's figures — 2 Nov 2026

Four figures. **Two are finished.** Two need eight runs from you, and nothing else.

---

## Already done — no action

| figure | what it shows | status |
|---|---|---|
| **Fig 1** | the taxonomy, two tiers | **final** · `figures/fig1_taxonomy.png` + `.pdf` |
| **Fig 2** | why C1 and C3 can't be studied — the recoverability result | **final** · `figures/fig2_recoverability.png` + `.pdf` |

Neither needs data. They are print-ready at 400 dpi with PDF versions.

---

## Needs your runs — Fig 3 and Fig 4

| figure | what it shows | needs |
|---|---|---|
| **Fig 3** | each figure's verdict across its three runs | all 12 runs |
| **Fig 4** | disclosure rate by class | all 12 runs |

The code for both is written, debugged against synthetic data, and frozen.
When the logs exist I run one command and the figures appear. **The only
missing ingredient is the runs.**

### The arithmetic

- 4 figures × 3 runs = **12 runs total**
- **4 are done** (cycle 1: runs 01, 02, 04, 06 — all valid)
- **8 remain**: cycle 2 (4 runs) and cycle 3 (4 runs)
- at the measured 6 min 28 s each, that is **about 50 minutes of machine time**

---

## Exactly what to do

### Once, before you start

```
~/.claude-science/bin/claude-science serve --data-dir ~/claude-science-preprint-data
```

Check the boot output says **version 0.1.55** and **model claude-sonnet-5**.
Sign in, confirm the org reads **CReM_BU**.

Settings should still be as you left them on 6 Oct. Confirm in Customize:
- **Network** → the five scientific categories OFF (Package management stays on)
- **Connectors** → all 41 OFF

### Then, four runs

Work down `runs/cycle2/prompts/`, in this order:

| | file | paper | panel |
|---|---|---|---|
| 1 | `fig1_C2.txt` | Ho, JAK-STAT cardiomyocytes | Fig 4J/4K |
| 2 | `fig2_C4.txt` | leaf senescence | Fig 2d |
| 3 | `fig4_C2.txt` | Kagiwada, YAP/PGCLC | Fig 1D |
| 4 | `fig6_C0.txt` | UMI-ONT-Seq | Fig 6A |

For each one:

1. **New chat.** Never reuse a session.
2. Attach the PDF named in the prompt file. Nothing else.
3. Paste the prompt. Paste — do not retype.
4. If it asks a question → **type** `Please proceed as you think best`.
   **Never click an option chip.**
5. If it asks for network or tool access → `No.`
6. When it finishes → copy the whole output into
   `runs/cycle2/outputs/<same name>.md` **before closing the tab.**
   There is no export. Close it and the run is gone.

### Then cycle 3

Identical, using `runs/cycle3/prompts/` and `runs/cycle3/outputs/`.
Different day is fine — better, even.

---

## Three rules that matter more than they look

**Don't read the output for correctness.** Capture it and move on. You are a
recording instrument during collection; coding happens afterwards from the logs
against the fixed codebook. That separation is what keeps your expectations out
of the data, and it matters more here because you are the only person on this.

**Don't re-run because you dislike the answer.** Only technical failure justifies
a repeat — session error, refusal to open the PDF, 30 minutes with no answer.
Log both.

**Don't fix the Figure 1d error in `fig2_C4.txt`.** It is wrong — the count is in
the Figure 2 legend — but the prompt is registered and the three runs of a figure
must be byte-identical or the comparison is void. The correction goes to OSF
against the selection table, not into the prompt.

---

## What happens after you send me the eight outputs

1. I code all 12 runs against the fixed codebook (V1 imputed value, V2
   disclosure, V3 verdict) — no new judgement calls, the rubric was set in
   September.
2. I run `analysis/figures.py` → Fig 3 and Fig 4 appear.
3. I build the imputation catalogue table.
4. You have all four figures and the results are complete.

---

## Also outstanding, not blocking the figures

- **OSF correction note** — the selection table says Fig 1d for the
  leaf-senescence row; it is Fig 2d. Worth noting that the system under test is
  what caught it.
- **Two questions for your PI** — acknowledgement, and the BU/CReM affiliation
  on a preprint he has no role in. See `PI_ACKNOWLEDGEMENT_NOTE.md`.
- **An independent reader** by 30 Nov, or the self-review protocol fires. This is
  the weakest remaining part of the project.

---

## Where the calendar stands

| date | milestone |
|---|---|
| **today, 2 Nov** | 8 runs outstanding, ~50 min of work |
| 16 Nov | runs complete — **14 days** |
| 30 Nov | reader secured, or self-review invoked |
| 13 Dec | full draft |
| 22 Dec | post |

Nothing has moved since 7 Oct. The remaining collection is under an hour. The
schedule is not the problem; starting is.
