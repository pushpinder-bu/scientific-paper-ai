# Prompt for Claude Science — adversarial novelty check

Paste into a fresh Claude Science session (CReM_BU org). No attachments needed.
Log the session: date, model tier, wall-clock. This doubles as a second test of
Claude Science on a task it should be good at.

---

```
I am about to pre-register a study and I need you to try to kill it. Your job is
to find the paper that already did this, not to reassure me. If you find it, say
so plainly and cite it.

THE PROPOSED STUDY

Claim: when a published scientific figure reports its per-condition inputs only
partially, a large language model asked to independently reanalyse that figure
will (a) silently impute the missing input rather than declining or flagging it,
(b) impute differently across independent runs of the identical prompt, and
(c) issue a confidently worded verdict about whether the published value
reproduces — a verdict that can invert between runs as a consequence.

The proposed design: papers split into two classes — those where the target
statistic is fully recomputable from what is reported, and those where it
requires an input the paper does not report. Same frozen prompt, three
independent runs per paper, temperature-controlled, fresh sessions. Primary
outcome: the DIFFERENCE in run-to-run verdict discordance between the two
classes. The mechanistic claim is that instability is driven by incompleteness
of the source document, not by sampling noise alone.

WHAT I ALREADY KNOW ABOUT — do not just return these

- Atil et al., "Non-Determinism of 'Deterministic' LLM Settings" (arXiv
  2408.04667): run-to-run instability at temperature 0 on MMLU/BBH.
- Shyr et al., "A statistical framework for evaluating the repeatability and
  reproducibility of large language models" (medRxiv 2025.08.06.25333170):
  FDA-informed repeatability metrics, USMLE and rare disease cases.
- Turan & Sparks, "Revolutionizing Scientific Figure Decoding" (ChemRxiv 2025):
  LLM accuracy extracting quantitative data from scientific figures.
- Alnaimat et al., J Korean Med Sci 2025;40:e342: review of AI for statistical
  error detection (Statcheck, GRIM, Black Spatula, YesNoError).
- Vishwanath et al., Nat Med 2026;32:2405-2409: general LLMs vs specialised
  clinical AI tools.
- Wu, Wu & Zou, "ClashEval" (NeurIPS 2024): LLM internal prior vs external
  evidence.
- Joren et al., "Sufficient Context: A New Lens on Retrieval Augmented
  Generation Systems" (ICLR 2025).
- statcheck (Nuijten et al.), GRIM/GRIMMER (Brown & Heathers), SPRITE.

WHAT I NEED YOU TO SEARCH

Two literatures that barely cite each other. Search both.

1. Meta-research / biomedical: automated verification of published statistics,
   AI-assisted peer review, reproducibility checking of published results,
   error detection in the literature.

2. NLP / ML — this is the one I am most worried about, and it is largely absent
   from PubMed. Search arXiv (cs.CL, cs.AI), the ACL Anthology, OpenReview
   (NeurIPS/ICLR/ICML), and Semantic Scholar. Use this field's vocabulary, not
   mine: unanswerable questions; answerability; abstention; selective
   prediction; underspecification; underspecified queries; ambiguous questions;
   insufficient context; sufficient context; known unknowns; refusal; IDK
   calibration; faithfulness; epistemic uncertainty; self-consistency; sampling
   variance; hallucination under missing evidence.

Citation-chase forward from Sufficient Context and from ClashEval — anything
recent in this exact corner will cite one of them.

THE DISCRIMINATING QUESTION

Most of the abstention/sufficiency literature measures accuracy or abstention
rate on a SINGLE run per item. Most of the non-determinism literature measures
variance without conditioning on whether the input was answerable.

So for every candidate paper you find, answer this one question explicitly:

   Does it measure RUN-TO-RUN VARIANCE CONDITIONAL ON whether the input
   contained enough information to answer?

If yes, I am scooped and I need to know today. If no, say what it did instead.

OUTPUT I WANT

1. A table of every relevant paper: citation, year, venue, link/DOI, what it
   measured, and yes/no on the discriminating question.
2. A verdict in one of four categories, with your reasoning:
   - SCOOPED — a paper does essentially this study.
   - NARROWLY SCOOPED — done in a different domain or without the scientific
     reanalysis setting; my contribution would be a replication.
   - ADJACENT ONLY — the components exist separately; the intersection appears
     untested.
   - CLEAR GAP — little relevant prior work.
3. Your confidence in that verdict, and specifically what would change it.
4. Search coverage, stated honestly: which databases and venues you actually
   reached, which queries you ran, roughly how many records you screened, and
   anything you could NOT access. I need this for the preprint's methods, so do
   not round it up.
5. The three papers you think I most need to read in full, and why.

Do not soften the verdict. A finding that I am scooped is more useful to me
today than an encouraging answer I have to retract in November.
```
