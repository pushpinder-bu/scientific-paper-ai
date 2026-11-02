# Adversarial novelty check — LLM verdict instability under incomplete source reporting

**Date of search:** 22 September 2026 · **Agent:** Claude Science (Claude Opus 5) · **Wall-clock:** ~35 min
**Databases reached:** arXiv, PubMed, Europe PMC, Crossref, Semantic Scholar, ACL Anthology, OpenReview
**Verdict: NARROWLY SCOOPED on the mechanism; ADJACENT ONLY on the setting.** Confidence: moderate-to-high.

---

## 1. The paper you need to know about

**van Buuren S. "LLMs as Implicit Imputers: Uncertainty Should Scale with Missing Information." arXiv:2605.13188, 13 May 2026. NeurIPS 2026 position paper.**

This is the one. Stef van Buuren — the `mice` author, i.e. the multiple-imputation literature itself — has published your framing and your mechanism, eleven months before your pre-registration. Specifically:

- **Your claim (a), silent imputation.** His central move is to argue that *"an LLM generating answers under incomplete context can be viewed as an implicit imputer"* and to evaluate it against the MI criterion that uncertainty should scale with missing information. Table 1 of his paper formally maps the MI machinery onto LLM repeated sampling: the missing context `C_mis` is the missing predictor block, and the imputation and analysis steps are *"fused inside the LLM: a single forward pass implicitly completes the missing context."* That is your "silently imputes rather than declining," stated as the paper's thesis.
- **Your claim (b), imputation differs across runs.** He varies context availability across five levels (α ∈ {1, 0.5, 0.3, 0.1, 0}) on SQuAD, draws m = 10 samples per item per level from gpt-4o-mini at T = 0.7, and reports **response entropy H as a function of α** (Figure 1). Entropy rises monotonically as context is removed. He then classifies N = 400 items into regimes: 13.5% *memorized*, **10.2% *biased* (a consistent but incorrect answer under missing context — silent imputation of the same wrong value every run)**, and **43.8% *uncertain* ("the model produces diverse answers when context is removed, reflecting uncertainty induced by missing information")**. That regime taxonomy is your claim (b), quantified.
- **Your claim (c), confident wording that does not track correctness.** His confidence measure (empirical mode frequency) *"fails to reflect increasing missingness: it remains high even as accuracy collapses,"* and Figure 2C reports overconfidence directly as c − acc.
- **Your primary outcome.** A run-to-run dispersion statistic, reported broken out by information sufficiency. Answer to your discriminating question: **yes.**

The honest reading is that the distinction between his design and yours is thinner than you will want it to be. "Entropy over m = 10 repeated samples at each completeness level" and "verdict discordance across 3 independent runs per sufficiency class" are the same estimand with a different summary statistic and a different session-isolation protocol. If a reviewer asks whether your mechanistic claim is new, this paper is the reason the answer is no.

**What is left.** Three things he genuinely does not do, and none of them is cosmetic:

1. **No abstention arm.** His models always answer; there is no measurement of flagging-or-declining versus imputing, and therefore no test of your claim that a model *fails to decline when it should*. His criterion is whether uncertainty is *calibrated* to missingness, not whether the model *says so*. Your (a) is only half-scooped.
2. **No verdict.** SQuAD extractive QA, not a reproduce/not-reproduce judgement about a published result. There is no binary decision that can *invert*, which is the specific harm you are claiming.
3. **No published source document.** Context is removed by prefix truncation of a passage — an artificial, graded manipulation. Your class A/B split is a property of real papers as published, which is a different and less tractable object (and the reason your study is about scientific practice rather than about QA).

---

## 2. Verdict, stated plainly

**NARROWLY SCOOPED.** Not "adjacent only" — that would be too kind, and you asked me not to soften it. The mechanistic core of your pre-registration (incompleteness of the source drives run-to-run dispersion, over and above sampling noise) has been demonstrated and published by a credible author in a major venue. Your contribution as currently specified would be a domain transfer of that result into scientific reanalysis, plus two genuinely new outcomes (abstention behaviour, verdict inversion).

That is a publishable paper. It is not the paper your current framing claims to be. The abstract cannot say "we show that LLMs silently impute missing inputs and that this destabilises their conclusions" — van Buuren showed that. It can say "we show that this failure mode survives into the reproduce-or-not verdicts that AI reviewing tools are being built to emit, that models do not flag the gap even when explicitly permitted to, and that the verdict itself inverts."

### Two further papers that do not scoop you but do threaten the study

These are not novelty problems. They are design problems, and I think they are more likely to sink you than van Buuren is.

**(i) Your effect may be unmeasurable on a hosted endpoint at n = 3.** *"Clean Engineering, Unstable Measurement: A Preregistered Reliability Failure of Black-Box LLM Observers on Shared Endpoints"* (arXiv:2609.04198, 2026) ran two **pre-registered** campaigns with thresholds fixed in advance and reports that **neither got past validating its instrument**. Across 52,988 audited request attempts, same-window repeat rankings agreed at Spearman 0.400 against a required 0.90, and byte-identical next-day replays agreed at 0.78 against a required 0.99. Waiting did not help, switching providers did not help (four providers shared the noise floor), metric substitution did not help; self-hosting on batch-invariant kernels helped only while the server was quiet. Your primary outcome is a *difference* in discordance between two classes. If the instrument's own discordance floor is that high and that non-stationary, three runs per paper on a hosted API will not resolve a class A/B difference, and your class A arm will not be the clean near-zero baseline the design assumes. This paper is the one that would cost you November.

**(ii) The class-A floor may genuinely be zero, and "silent imputation" may not reproduce under plainly-missing inputs.** Two results cut against your priors in opposite directions:

- Riasat, *"When Stability Fails"* (arXiv:2603.15840, ICLR 2026 ICBINB workshop) ran GPT-5.2, Gemini 3 and Claude Opus 4.5 ten times each at T = 0 on a **fixed, complete DESeq2 gene-prioritisation table** and found **near-perfect run-to-run stability (pairwise Jaccard 1.00)** while the models diverged systematically from the statistical ground truth. Good news for your contrast — but it means the interesting variance is all in class B, and a two-class *difference* framing buys you little over simply characterising class B.
- GRAB-RAG (arXiv:2608.22228, 2026) is the design you are proposing, in QA: a **paired** benchmark testing the *same* questions across four context conditions (supportive, degraded, missing, misleading). Its headline finding is that **"models abstain reliably when evidence is missing"** — they answer 41.6% of *misleading* items but behave well when information is simply absent. If that transfers, your claim (a) fails in the plainly-missing condition and only survives where the paper's reporting is *partial and misleading-by-omission* rather than *blank*. That distinction should be in your pre-registration as a planned subgroup, not discovered in the data.

---

## 3. Paper-by-paper table

See `novelty_check_papers.csv` for the full machine-readable table (25 papers, with what each measured and a yes/no/partial on the discriminating question). Summary by tier:

| Tier | n | What this tier does | Discriminating question |
|---|---|---|---|
| **A** Answers it, other domain | 1 | van Buuren 2026 — entropy over repeated samples stratified by context completeness on SQuAD | **YES** |
| **B** Paired sufficiency conditions, single-run outcome | 6 | Sufficient Context (Joren, ICLR 2025); GRAB-RAG; Evidence Sufficiency Boundaries; Knowing Before Answering; Knowing What's Missing (EACL 2025); ClashEval | NO — abstention/accuracy rate per condition, not within-item variance |
| **C** Run-to-run variance, unconditional | 8 | Atil (Eval4NLP 2025); Clean Engineering/Unstable Measurement; Same Patient Different Order; Randomness in LLMs (reporting standard); Background Temperature (TMLR); Non-Determinism of Small LLMs; Shyr (medRxiv); LLM Output Drift | NO — no answerable/unanswerable split |
| **D** Stability in a scientific-analysis setting | 3 | Riasat (ICBINB 2026); Advanced Prompting/Non-Determinism (J Imaging Inform Med 2026); Business Utility of LLMs as EDA Agents | NO, one PARTIAL |
| **E** Uncertainty as a detector of missing info | 3 | Stochastic Sampling is Epistemically Shallow; Role of Ambiguity in Error Prediction; UQ in Retrieval Augmented QA | PARTIAL ×2 |
| **F** Automated checking of published results | 4 | Turan & Sparks; Alnaimat review; statcheck/GRIM; Vishwanath | NO — single-run or deterministic |

**The nearest miss in the biomedical literature, and it is one table away from you.** *"Advanced Prompting Techniques Informed by Clinical Expertise Improve the Accuracy of LLM Data Extraction but Increase Non-Determinism"* (J Imaging Inform Med 2026, doi 10.1007/s10278-026-01882-7) has **both halves of your design already in the dataset**: of four answer categories extracted from 310 radiology reports, three were "typically explicit in the text" and one "required extrapolation from medical knowledge" — a sufficiency split — and they measured non-determinism as the proportion of exams with unstable output (rising 7% → 14%) plus iterations-to-stabilisation, at T = 0. I read the full text to check the one thing that matters: **they report non-determinism per prompting strategy only, explicitly "without separate values for each question," and never cross-tabulate instability against the explicit-versus-extrapolation category.** They had your primary outcome in hand and did not compute it. Cite this as the closest biomedical precedent, and note that it is a missing cross-tabulation rather than a null result — someone else can run that cross-tab on their existing data in a week.

**Structural observation.** The two literatures you asked me to search do in fact barely meet. Tier B (NLP) has your independent variable with the wrong dependent variable; tier C (NLP + meta-research) has your dependent variable with no independent variable. Van Buuren is the only paper I found that joins them, and he joins them in QA. Nobody has joined them on published scientific documents with a reproduce-or-not verdict.

---

## 4. Confidence, and what would change it

**Moderate-to-high** that no paper does your study in the scientific-reanalysis setting with a verdict outcome. **High** that van Buuren scoops the mechanistic claim.

What would move me to SCOOPED:
- A paper measuring verdict-flip rate across repeated runs, stratified by whether a source document reported the needed inputs, on real papers. I did not find one; I also could not search two places it could hide (below).
- A follow-up to van Buuren extending the imputer framing to document reanalysis. His paper is four months old and a NeurIPS position paper, so a workshop follow-up is plausible and would not yet be indexed anywhere I reached.

What would move me to CLEAR GAP: nothing I can foresee. Van Buuren exists.

**Specific things that would change the verdict and that I could not check.** My screening is title-and-abstract for all but four papers. The discriminating question is frequently settled in a results table, not an abstract — the radiology paper is the proof: its abstract was consistent with either answer, and only the full text resolved it. **There are very likely tier-B and tier-C papers in my table whose supplementary tables contain a variance-by-sufficiency breakdown that their abstracts do not advertise.** Before you pre-register, someone should read the results sections of the six tier-B papers. That is the main residual risk, and it is not small.

---

## 5. Search coverage, not rounded up

| Source | Queries | Records retrieved | Notes |
|---|---|---|---|
| arXiv API | 93 (48 round 1 + 45 round 2) | 1,566 unique | Round 2 used vocabulary learned from round 1 (answer instability, decision flip, silent failure, missing premise, recomputation, implicit imputer) |
| PubMed E-utilities | 12 | 864 PMIDs, 862 abstracts fetched | |
| Europe PMC | 6 | 227 | Includes preprint server `SRC:PPR`; used as the medRxiv/bioRxiv route since api.medrxiv.org is not reachable from this sandbox |
| ACL Anthology | full `anthology.bib` download | 131,042 entries parsed; 926 title hits ≥ 2019 | **Titles only — the anthology bib carries no abstracts.** 13 of 33 shortlisted title-only records were matched to arXiv for an abstract; 20 were screened on title alone |
| OpenReview (api2) | 10 | 982 notes returned, but only 18 survived the keyword gate | Most returned notes are reviews and comments without title/abstract fields. **This is my weakest channel** — treat OpenReview as effectively unsearched for submissions not also on arXiv |
| Semantic Scholar forward citations | 3 seeds | 350 citing papers (ClashEval 138, Atil 125, Sufficient Context 87) | Complete forward-citation sets for all three seeds as of today |
| Crossref | 7 verification lookups | — | Used only to verify DOIs, not for discovery |

**Screening funnel.** 3,195 deduplicated records after round 1 → 2,770 passed a keyword gate → **3,541 records triaged in total** across all three rounds → **415 given a strict second adjudication** against the discriminating question → 12 flagged yes/partial → **4 read in full text** (van Buuren, Riasat, the radiology paper, the EDA-agents paper).

**What I could not access.**
- **OpenAlex** — no valid API key in this workspace, so the largest bibliographic index and its citation graph were entirely unavailable. This is the single biggest hole: it is the tool I would use to chase citations of the tier-B papers and to catch venues neither arXiv nor PubMed indexes.
- **api.medrxiv.org and aclanthology.org full-text** — the medRxiv API is outside the sandbox allowlist (worked around via Europe PMC); ACL was reachable only as a bibliography, so ACL abstracts and full texts were not searched.
- **Google Scholar, Semantic Scholar full-text search, and OpenReview's PDF corpus** — not reachable.
- **Semantic Scholar rate limits** — keyless access throttled hard; the first citation-chase attempt failed and had to be re-run with 25-second inter-request delays. Two of 55 adjudication batches in round 1 failed and were re-run; the citation-chase shortlist (37 papers) was adjudicated by hand rather than by the batch screener after I exhausted the session's model-call budget.
- **Screening was LLM-assisted.** Triage and strict adjudication used Haiku- and Sonnet-class calls against a fixed rubric, not human reading. Given the topic, you should state that in the methods, and you should note the obvious reflexivity: this search is itself an instance of the phenomenon you are studying, run once, without replication.

---

## 6. The three papers to read in full

1. **van Buuren, "LLMs as Implicit Imputers"** (arXiv:2605.13188). Because it has your thesis. Read Table 1 (the MI↔LLM mapping), §5.1 (the memorized/biased/uncertain regime taxonomy — this is your claim (b) with numbers on it), and Figure 1. Then decide whether your paper is a domain transfer or whether you reframe around the two outcomes he does not measure: abstention and verdict inversion.
2. **"Clean Engineering, Unstable Measurement"** (arXiv:2609.04198). Because it is a pre-registered study of exactly your measurement problem that failed at instrument validation, and it tells you what your power analysis has to survive. Read it *before* you fix n = 3 runs. If you take one thing from this report other than van Buuren, take this.
3. **"Advanced Prompting Techniques ... Increase Non-Determinism"** (doi 10.1007/s10278-026-01882-7). Because it is your design, in a clinic, with the key cross-tabulation left uncomputed — the clearest available evidence that your question is live in the biomedical literature and the clearest available warning that it is cheap for someone else to answer first.

Runner-up, for method rather than novelty: **"Same Patient, Different Order"** (arXiv:2609.13582) — its "same-input rerun" protocol, six reliability metrics, and its central finding that *in 22 of 43 task groups the benchmark reported the same verdict for materially different underlying behaviour* is a direct precedent for verdict-level versus process-level instability, and a warning that a stable verdict does not imply a stable reanalysis.
