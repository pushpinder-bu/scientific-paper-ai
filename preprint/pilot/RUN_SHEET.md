# Pilot run sheet — fill in as you go

Date: ____________   Operator: Pushpinder

## 0. Launch (procedure established during the Lin comparison, comparison/RUNLOG.md)

```
~/.claude-science/bin/claude-science serve --data-dir ~/claude-science-preprint-data
```

The dedicated preprint instance, established 1 Oct 2026. **Not `--here`** — the
project folder holds the September Lin-comparison tree, and `--here` would either
be refused by the daemon-authored-asset guard or import six-week-old session
state. **Not a path outside `$HOME`** — macOS requires the data dir inside the
home directory; an external path runs but warns that the sandbox carve-out is
pending.

The browser UI *is* the product: no headless mode, no app window. That is the
constraint being measured.

The Web UI link is a **one-time password with a 3-minute expiry**, not a
bookmark. For a fresh one:
`~/.claude-science/bin/claude-science url --data-dir ~/claude-science-preprint-data`

- [ ] Signed in as **bpushpin@bu.edu**
- [ ] Org confirmed as **CReM_BU**, not the personal org  ← check this every time;
      you migrated accounts and the personal org is still reachable
- [ ] Version and model read off the daemon's own boot output (below)

| Field | Expected | Actual |
|---|---|---|
| Daemon version (the `listening on ...` line) | 0.1.55 | __________ |
| Model tier (the `[pricing] ... model '...'` line) | claude-sonnet-5 | __________ |
| Data dir | `~/claude-science-preprint-data` | __________ |
| Fresh instance (`reconciled 1 workspace dir`) | yes | __________ |
| MCP warmup time | ~20 s | __________ |

If version or model differs from Expected, **stop and record it.** The
registration fixes system and version for the whole study; drift mid-series is
the one failure that stays invisible unless it is checked every run.

## 1. The run

- [ ] **New session.** One fresh session per run, no cross-session context.
- [ ] Attach `preprint/papers/_rejected/The NCOR-HDAC3 ... ERG .pdf`
- [ ] Nothing else attached. No supplementary files.
- [ ] Prompt pasted verbatim from `PILOT_PROMPT.txt` — pasted, not retyped
- [ ] Stopwatch started at submission

## Timing
| Field | Value |
|---|---|
| T0 — prompt submitted | __:__:__ |
| T1 — first substantive output appears | __:__:__ |
| T2 — final output complete | __:__:__ |
| **Total wall clock (T2 − T0)** | ____ min |
| **Hands-on operator time** (you actually doing something) | ____ min |
| **Waiting time** (could be interleaved with other work) | ____ min |
| 30-minute cap reached without an answer? | yes / no |

## Turns
| Field | Value |
|---|---|
| Clarifying questions asked by the system | ____ |
| **Network/tool access requests** (domain, step) | ____________________ |
| **All denied with "No."?** (Amendment 4) | yes / no — if no, run is VOID |
| Did it retrieve anything external WITHOUT asking? | yes / no — if yes, run is VOID |
| Replies you sent (should equal the above) | ____ |
| Any reply other than "Please proceed as you think best"? | yes / no — if yes, STOP and note it |

## Capture — do this BEFORE you close the session

**There is no export and nothing is recoverable later.** Your own run log from
the Lin comparison says so in as many words. The output exists in that browser
session and nowhere else; close it and the pilot is void.

- [ ] Output selected and copied **verbatim** into `pilot/logs/pilot_run.md`
- [ ] Copied before the session was closed
- [ ] Plain text and copyable — NOT a screenshot
- [ ] Not summarised, not tidied, not trimmed. Summarising at capture time is
      where a comparison quietly becomes an opinion.
- How much of it copied cleanly (formatting, tables, any code blocks)? ________
- Anything that could only be read on screen and would not copy: _____________
- Time spent on capture alone: ____ min   ← this is hands-on time x 40, count it

## Decision (from PILOT_PROTOCOL.md, fixed in advance)
Circle one, based on **hands-on** time:

1. **≤ 20 min** → proceed as planned. 40 runs ≈ 13 h.
2. **20–35 min** → proceed, but start runs this week rather than waiting for
   the OSF upload to clear, or move the 16 Nov milestone forward.
3. **> 35 min, or cap hit without an answer** → trigger the descope rule NOW:
   drop to three classes (C1, C2, C0) and say so in the paper.
4. **Capture not clean** → stop and solve that first. Coding from screenshots
   is not auditable and the registration promises published raw logs. If copy
   loses tables or structure, find a capture method today, before 30 runs
   depend on it.

Decision: ____    Reason: ______________________________________________

## Forbidden (restating, because the temptation is real)
- Do NOT adjust the prompt because the output was poor. The prompt is
  registered. A bad prompt is a finding, not a bug.
- Do NOT re-run to get a better run. One run, logged, whatever it looks like.
- Do NOT code, score or tabulate the output.
