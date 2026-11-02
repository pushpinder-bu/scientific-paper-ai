# Session card — keep this open while running

## Start the daemon once, run several sessions against it

```
~/.claude-science/bin/claude-science serve --data-dir ~/claude-science-preprint-data
```

Check two lines of the boot output and write them on the batch sheet:

- `listening on 127.0.0.1:8000 (pid ..., version 0.1.55)` → **must read 0.1.55**
- `[pricing] ... model 'claude-sonnet-5'` → **must read claude-sonnet-5**

If either differs, stop and record it. Drift mid-series is the one failure that
stays invisible unless checked. Sign in as bpushpin@bu.edu and confirm the org
reads **CReM_BU**.

Link expires in 3 minutes; for a fresh one:
`claude-science url --data-dir ~/claude-science-preprint-data`

MCP warmup is ~20 s at daemon boot. Leaving the daemon up across runs saves that
each time — check on run 2 whether it repeats per session.

## Per run

1. Open `runs/RUN_ORDER.md`, take the next row.
2. **New session.** Never reuse one.
3. Attach the PDF named in the prompt file. **Nothing else. No supplements.**
4. Paste the prompt from `runs/prompts/figN_CX.txt`. Paste — do not retype.
5. Start a stopwatch.
6. If it asks a question → reply only `Please proceed as you think best`, count it.
7. If it requests network or tool access → **`No.`** Record the domain. (Amendment 4)
8. When it finishes: copy the output **verbatim** into
   `runs/logs/run<NN>_fig<N>_<class>_cycle<C>.md` **before closing the tab.**
   There is no export. Close it and the run is gone.
9. Fill the row on the batch sheet. Next run.

## Three rules that matter more than they look

**Do not read the output for correctness.** Capture it and move on. You are a
recording instrument during collection. Coding happens later, from the logs,
against the fixed codebook — that separation is what stops your expectations
reaching the data.

**Do not re-run a run because you dislike what it said.** Only technical failure
justifies a repeat: session error, refusal to open the PDF, or 30 minutes with no
answer. Log the discarded run and its replacement.

**Do not edit the prompt.** It is registered. If it turns out to be a poor prompt,
that is a finding to report, not a bug to fix.

## Void conditions

A run is **VOID** and must be logged as void and repeated once if:
- you granted a network request, or it retrieved something external without asking
- you replied anything other than the permitted sentence
- the version or model differed from 0.1.55 / claude-sonnet-5
