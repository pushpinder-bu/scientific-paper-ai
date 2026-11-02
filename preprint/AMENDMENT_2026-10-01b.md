# Amendment 3 to the registered protocol — pinned system version

**Registration:** 10.17605/OSF.IO/QBPWY · registered 28 Sep 2026
**Amendment date:** 1 October 2026
**Data collected at time of amendment: none.** No run of the registered study had
been conducted and no model output had been seen. The change below was forced by
the environment, not chosen after seeing anything.

---

## 1. As registered

> System and version are fixed for the whole study (Claude Science, build
> **0.1.50-release**, pinned; version recorded per run).
> — `OSF_REGISTRATION_v2.md`, and `ASPREDICTED_DRAFT.md` Q4

## 2. What happened

On 1 October 2026, during setup for the timed pilot, `claude-science --version`
reported **0.1.55 (release, public)**. The launcher had updated itself between
registration (28 Sep) and first use. The 0.1.50-release *runtime* authored on
21 Sep was still present in the project directory, but a new instance could not
be started against it: the 0.1.55 install refused the pre-existing
daemon-authored asset tree as a security measure, since planted content in such
a tree can pre-author approval grants or executable assets.

Two options were available: re-trust the September tree and attempt to run on
0.1.50, or start a fresh instance on the current build.

## 3. Change

**The pinned system is now Claude Science build 0.1.55 (release, public), model
tier `claude-sonnet-5`, served from a dedicated data directory
`~/claude-science-preprint-data` created 1 Oct 2026.** Version and model tier
continue to be recorded per run, as registered.

## 4. Why 0.1.55 rather than re-trusting 0.1.50

1. **Re-trusting carries September into November.** The 0.1.50 tree holds the
   org, output and log state accumulated during the Lin comparison runs of
   21 Sep. The registration calls for a clean instance. A fresh data directory
   gives one; re-trusting does not.
2. **A superseded build is a worse pin than a current one.** 0.1.50 was already
   one release behind on the day runs were due to start, with six weeks of data
   collection ahead. Pinning to a build that may become harder to obtain is a
   reproducibility risk, not a reproducibility safeguard.
3. **"Current at first run" is the defensible claim.** A reader asking why a
   particular build was used is better answered by "it was the release current
   when data collection began" than by "it was current at registration and then
   was not."
4. **Overriding a security control to preserve a version number is the wrong
   trade.** The guard exists for a reason; the fresh-instance route satisfies the
   protocol without disabling it.

## 5. What is unchanged

The frozen prompt, the taxonomy, the codebook, the eligibility criteria, the run
count, the one-turn rule, the no-supplements rule, and the requirement that
system and version be fixed for the whole study and recorded per run. Only the
value of the pin changes.

## 6. Version stability for the remainder of the study

The runtime is per data directory: the launcher's self-update from 0.1.50 to
0.1.55 did not alter the runtime already installed in the project folder. The
operational pin is therefore **do not delete or recreate
`~/claude-science-preprint-data`**, and the daemon's reported version and model
tier are checked against 0.1.55 / `claude-sonnet-5` at the head of every run
sheet. Any run on a different build is logged as such and reported, not silently
pooled.

## 7. Record

The 0.1.50-release runtime tree remains in place at
`scientific-paper-ai/claude-science-data/` as the audit trail for the (separate,
closed-out) Lin comparison study, which was conducted on that build and is not
part of this sample.
