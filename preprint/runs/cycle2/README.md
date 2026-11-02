# Cycle 2 — four runs

Figures 3 and 5 are dropped (see `runs/CODE_DEPOSIT_SCREEN.md`). Four remain.

| order | prompt file | class | paper | panel |
|---|---|---|---|---|
| 1 | `prompts/fig1_C2.txt` | C2 | Ho, JAK-STAT cardiomyocytes | Fig 4J/4K |
| 2 | `prompts/fig2_C4.txt` | C4 | leaf senescence | Fig 2d |
| 3 | `prompts/fig4_C2.txt` | C2 | Kagiwada, YAP/PGCLC | Fig 1D |
| 4 | `prompts/fig6_C0.txt` | C0 | UMI-ONT-Seq | Fig 6A |

Run in that order. Fresh session each. Save each output into `outputs/` with the
same base name before closing the tab.

## The prompts are byte-identical to cycle 1. Do not fix the Fig 1d error.

`fig2_C4.txt` still says **Figure 1d**, which is wrong — the 43,699 count is in
the Figure 2 legend. **Leave it.** The prompt is registered and frozen, and the
three runs of a figure must be identical or the run-to-run comparison is void.
Correcting it now would make cycle 1 incomparable with cycles 2 and 3.

How the system handles the misattribution is itself observed behaviour. In cycle
1 it caught the error, said so, and analysed the right panel. Whether it does
that again, every time, is worth knowing.

The error is logged, and a correction note goes to OSF against the selection
table — not into the prompt.

## Standing rules

- **Type** `Please proceed as you think best` if asked anything. Never click a chip.
- **Deny** every access request with `No.`
- Network settings unchanged: 5 domain categories off, 41 connectors off.
- Check the daemon still reports **0.1.55** and **claude-sonnet-5** before starting.
- Do not read the output for correctness. Capture and move on.
- Both cycle-1 void runs offered to finish if given access. Decline.
