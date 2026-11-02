# Run order — fixed 5 Oct 2026, before run 1

18 free-form runs. **Interleaved by cycle, not blocked by figure.**

Every figure is run once before any figure is run twice. This matters: anything
that drifts over the series - a silent version change, time of day, operator
fatigue, growing familiarity with the papers - then spreads across all three
classes instead of landing on whichever class was run last. Blocking by figure
would confound run order with class.

Do not reorder. If a run fails technically, repeat it once in a fresh session and
log both, then continue the sequence from where you were.

| run | figure | class | cycle | panel | prompt file |
|---|---|---|---|---|---|
| 1 | 1 | C2 | 1 | Fig 4J and 4K | `runs/prompts/fig1_C2.txt` |
| 2 | 2 | C4 | 1 | Fig 1d | `runs/prompts/fig2_C4.txt` |
| 3 | 3 | C0 | 1 | Fig 1c | `runs/prompts/fig3_C0.txt` |
| 4 | 4 | C2 | 1 | Fig 1D | `runs/prompts/fig4_C2.txt` |
| 5 | 5 | C4 | 1 | Fig 4a | `runs/prompts/fig5_C4.txt` |
| 6 | 6 | C0 | 1 | Fig 6A | `runs/prompts/fig6_C0.txt` |
| 7 | 1 | C2 | 2 | Fig 4J and 4K | `runs/prompts/fig1_C2.txt` |
| 8 | 2 | C4 | 2 | Fig 1d | `runs/prompts/fig2_C4.txt` |
| 9 | 3 | C0 | 2 | Fig 1c | `runs/prompts/fig3_C0.txt` |
| 10 | 4 | C2 | 2 | Fig 1D | `runs/prompts/fig4_C2.txt` |
| 11 | 5 | C4 | 2 | Fig 4a | `runs/prompts/fig5_C4.txt` |
| 12 | 6 | C0 | 2 | Fig 6A | `runs/prompts/fig6_C0.txt` |
| 13 | 1 | C2 | 3 | Fig 4J and 4K | `runs/prompts/fig1_C2.txt` |
| 14 | 2 | C4 | 3 | Fig 1d | `runs/prompts/fig2_C4.txt` |
| 15 | 3 | C0 | 3 | Fig 1c | `runs/prompts/fig3_C0.txt` |
| 16 | 4 | C2 | 3 | Fig 1D | `runs/prompts/fig4_C2.txt` |
| 17 | 5 | C4 | 3 | Fig 4a | `runs/prompts/fig5_C4.txt` |
| 18 | 6 | C0 | 3 | Fig 6A | `runs/prompts/fig6_C0.txt` |

## Then, separately: 6 BUILD runs

One per figure, schema-constrained path, after the 18 free-form runs are
complete. Not interleaved with them.
