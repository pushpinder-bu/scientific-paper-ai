# Scientific Paper AI

**Scientific Paper AI** is an AI-assisted scientific evidence platform for turning research papers and their associated public data into structured, critically reviewed, and computationally interrogable knowledge.

The project is being developed around three long-term capabilities:

> **BUILD → QUERY → DISCOVER**

- **BUILD** — convert papers into structured scientific evidence, including claims, figures, methods, limitations, public data/code resources, independent computational checks where appropriate, and claim-level external literature context.
- **QUERY** — ask questions across papers, evidence, and deposited datasets.
- **DISCOVER** — use accumulated literature, public data, and eventually internal research data to identify contradictions, unexplored relationships, and new testable hypotheses.

The current implementation is deep on **BUILD** and has a working, if
early, **QUERY** prototype layered on top of it: a local chat and browse UI
that answers questions against the accumulated multi-paper evidence library,
with structured-intent parsing, a per-paper entity index for gene/protein/
marker alias resolution across papers, deterministic and optional LLM-
synthesized answers, and per-turn scoping transparency. **DISCOVER**
(cross-paper hypothesis generation) has not been started.

The local structured-evidence QUERY v0.1 prototype is documented in
[docs/QUERY_UI.md](docs/QUERY_UI.md).

---

# Why This Project?

Scientific papers contain much more than text.

A single paper may contain hypotheses and conclusions, multiple experimental models, figures and extended-data figures, statistical tests, single-cell or bulk sequencing, imaging and functional assays, supplementary data, public repository accessions, processed analysis objects, author code, and claims supported by different combinations of evidence.

Most literature tools primarily summarize or retrieve text. This project aims to go further:

```text
Paper
  │
  ├── Text
  ├── Figures
  ├── Methods
  ├── Claims
  ├── Statistics
  ├── Public data
  └── Public code
          │
          ▼
Structured Scientific Evidence
          │
          ├── Critical review
          ├── Reproducibility assessment
          ├── Independent data checks
          └── Queryable evidence
```

The goal is not simply to answer **“What does this paper say?”**, but eventually also:

- What evidence supports this claim?
- Can the deposited data reproduce the reported result?
- Which conclusions are independently supported, partially supported, or not computationally testable?
- What else can we learn from the deposited data that the paper did not explicitly ask?

---

# Project Status

**Active development — research prototype**

The project has progressed beyond simple PDF summarization.

## Current capabilities

### Paper understanding

- PDF text extraction
- structured scientific summarization
- hypothesis / scientific objective extraction
- experimental model and methods summary
- major findings
- limitations and open questions
- key takeaway
- reproducibility assessment
- critical review

### Figure-aware review

- figure extraction
- figure + legend analysis
- panel/evidence-region selection
- Extended Data recognition
- duplicate-figure avoidance
- generated experimental workflow diagrams
- selective placement of paper evidence beside scientific findings

### Evidence modeling

- structured `paper_evidence.json`
- structured `scientific_claims.json`
- finding-centric `paper_finding_evidence_map.json`
- explicit separation of:
  - paper-reported evidence
  - independently testable components
  - independent analysis results
  - untested components

### Public data and code discovery

The current resource-discovery architecture can recognize and inspect resources from:

- GEO
- linked SRA resources
- CELLxGENE
- Zenodo
- Figshare
- Dryad
- OSF
- GitHub
- generic DOI / repository / URL references explicitly cited by the paper

The system can rank different assets for different purposes, for example:

- author-derived reproduction
- independent expression analysis
- full independent reanalysis
- code reproduction
- multimodal validation

### Independent computational evidence checks

The current prototype includes reusable analysis patterns for:

- scRNA-seq cell-state composition
- replicate-aware pseudobulk differential expression
- transcriptional program scoring
- pseudotime trajectory analysis
- replicate-consistency analysis
- CUT&RUN peak reproducibility
- peak-to-gene mapping
- multimodal expression + occupancy integration

These analyses are **not assumed to apply to every paper**. They are modular, modality-specific analysis components selected only when the deposited data and scientific claim make them appropriate.

### Reader-facing reports

The project currently generates two report levels.

#### Quick Review

Designed for approximately a **2–3 minute read** and includes:

- why the paper matters
- bottom line
- experimental workflow
- prioritized major findings
- independent evidence-check summary
- overall assessment
- main limitation
- take-home message

Literature context may inform a short interpretation sentence when useful, but
Quick Review remains a fast orientation document rather than a literature
review.

#### Deep Review

Designed as a more comprehensive critical review and includes:

- paper at a glance
- experimental strategy
- major scientific findings
- selected paper evidence
- independent data checks
- integrated interpretation
- strengths
- limitations and open questions
- reproducibility
- final assessment

Deep Review can integrate the paper's own evidence, existing independent
computational checks, and a concise selection of external literature context.
It can distinguish direct support, related-but-not-direct support,
novel/unresolved claims, mixed or contrasting evidence, and later studies that
change interpretation. Literature retrieval does not automatically determine
whether the target paper is correct and never overrides its internal evidence.

---

# Core Design Principle

The system distinguishes three evidence layers:

```text
1. WHAT THE PAPER REPORTS
              │
              ▼
2. WHAT CAN BE INDEPENDENTLY CHECKED
              │
              ▼
3. WHAT THE INDEPENDENT CHECK SHOWS
```

This distinction is critical. A paper may claim that a transcription factor directly represses a target gene. Independent analysis might show that the target increases after knockout, the factor binds near the target, and bound genes are enriched among knockout-upregulated genes. That is strong evidence for a **candidate direct-regulation model**, but it does not automatically prove causal action of the bound regulatory element.

The reporting system therefore uses calibrated labels such as:

- `SUPPORTED`
- `PARTIALLY SUPPORTED`
- `NOT SUPPORTED`
- `INCONCLUSIVE`
- `NOT TESTED`

These labels refer only to the **independently testable component**, not to the entire paper.

`NOT TESTED` means that an eligible independent computational test was not available. It does **not** mean the paper finding is unsupported.

---

# BUILD → QUERY → DISCOVER

## Claim-level literature context

BUILD separates two forms of assessment. **Intrinsic critique** asks what
evidence the paper itself provides. **Literature-context critique** asks how an
important claim relates to earlier and subsequent published evidence without
changing the target paper's evidence record.

Production retrieval composes PubMed, Europe PMC, OpenAlex, and Crossref. It
preserves provider provenance and search queries and applies a conservative
claim-level evidence hierarchy:

- **DIRECT**: independent work tests essentially the same scientific claim;
  relationships may be supporting or contrasting.
- **RELATED**: experimental work informs the same driver, mechanism, process,
  or a closely related mechanistic component in a relevant context, without
  reproducing the complete claim.
- **FIELD_CONTEXT**: useful biological or methodological background that aids
  interpretation but does not independently validate the claim.
- Context-dependent, unclear, and rejected results remain distinguishable.

Generic gene/pathway overlap is not sufficient for supporting evidence. A
driver-centered claim normally retains its driver-anchor requirement, while a
descriptive process claim is evaluated using biological-process, model,
mechanistic-component, outcome, and experimental-evidence overlap. The target
publication is hard-excluded from supporting itself. Zero direct evidence is
valid, and absence of replication is not treated as contradiction. Paper
evidence strength and external field alignment are separate concepts.

Literature context has these CLI policies:

- `off`: paper-only BUILD and intrinsic critique.
- `targeted` (default): contextualize approximately 3–6 central or major claims using a small set of high-value external sources.
- `full`: contextualize all eligible claims with broader retrieval; this is
  still not a formal systematic review.
- `deep`: backward-compatible alias for `full`; prefer `full` in new commands.

```bash
# Defaults: analysis off, literature context targeted, visuals curated
python scripts/generate_paper_reports.py data/paper.pdf

# Paper-only review
python scripts/generate_paper_reports.py data/paper.pdf --literature-context off

# Broader claim context
python scripts/generate_paper_reports.py data/paper.pdf --literature-context full

# Refresh literature context and reports while reusing paper extraction
python scripts/generate_paper_reports.py data/paper.pdf --refresh-literature
```

Each retained source has a temporal relationship where metadata permits it:

- **historical context**: literature published on or before the target's exact
  publication date;
- **subsequent context**: literature published after the target;
- **current context**: all relevant evidence available at retrieval time.

If exact dates are missing and both records share a year, the relationship is
`UNKNOWN_SAME_YEAR`, not assumed historical. This matters because a claim may
have been novel when published and later supported, challenged, or refined;
retrospective evidence must not be presented as available to the authors.

`claim_context.json` records claim search representations, retained sources,
rejected candidates (including `TARGET_PUBLICATION`), evidence and relationship
classes, publication metadata, historical/subsequent/current views, field
alignment, paper evidence strength, provider provenance, and queries.
`literature_context/retrieval_manifest.json` records provider routes, failures,
timestamps, cache statistics, and auditable candidate/retention counts. These
backend artifacts support the concise Deep Review context and future QUERY
workflows; reports normally surface only one to three high-value sources per
major claim.

External retrieval failure is nonfatal: BUILD retains the paper-only assessment
and marks contextualization incomplete.

ClinicalTrials.gov may additionally be queried for clinical claims; registry
records remain distinct from peer-reviewed outcome evidence. Configure the
enabled set, for example, with
`LITERATURE_PROVIDERS=pubmed,europepmc,openalex,crossref,clinicaltrials`.
Optional `NCBI_API_KEY`, `NCBI_EMAIL`, `OPENALEX_EMAIL`, and `CROSSREF_EMAIL`
values improve API etiquette or rate limits; no key is committed or required
for basic access.

For the handful of most relevant, open-access candidates per claim (`LITERATURE_FULLTEXT_TOP_N`,
default 5), retrieval also downloads the source's own open-access PDF and extracts its text
instead of classifying from the abstract alone, so the classifier -- and the "what this source
found" summary it produces -- sees the paper's actual reported finding, not just an abstract-level
gloss; set `LITERATURE_FULLTEXT=0` to disable this. (An earlier version of this fetched Europe
PMC's `fullTextXML` REST endpoint instead; live testing showed that endpoint is not actually
offered for the articles this pipeline retrieves, open access or not, so full-text mining now
downloads the PDF Europe PMC does reliably advertise and extracts its text with PyMuPDF.) This is
best-effort end to end: a missing PMCID, a subscription-required source, a network failure, or a
PDF that yields no usable text all degrade silently back to abstract-only classification.
`retrieval_manifest.json` reports `full_text_fetch_attempts` and `full_text_mined_sources` per
paper so this is auditable without opening the Deep Review. Full-text mining is currently
citation-only: it does not embed any figure images from the external source.

Retrieval also searches for evidence a claim's own wording would never surface. Every query
elsewhere is built from entities already named in the claim (the subject, the comparator, the
outcome), so a real confound the paper never mentions -- a different marker known, from other
work in the same system, to correlate with the one being tested -- would otherwise never
generate a search at all. Before challenge-search, an LLM call is asked what else, not named
in the claim, is independently known in this exact biological system to co-vary with the
claim's subject or comparator and so could plausibly confound the comparison. A single call is
unreliable for this: which well-established confound a model names first is somewhat random
from one run to the next (it might propose EPCR on one run and CXCR4 on the next, both
defensible), so the same question is asked three times independently and the results are
merged -- candidates naming the same entity under different aliases (`"EPCR"` vs
`"PROCR (EPCR, CD201)"`) are clustered together, and an entity multiple samples converge on
independently is ranked ahead of one only a single sample guessed. The merged answer is never
asserted as fact: it only becomes a new `CONFOUNDING_VARIABLE` challenge search, and whatever
it retrieves still has to survive the same evidence-only classify_sources reasoning as every
other source (see `classify_sources`'s explicit ban on using model memory instead of supplied
text) before it can appear in a report. Requires an entity and a recognized cell type/model
system to have something to ground the question in; degrades to whatever samples succeeded, or
no candidates if every sample fails. `retrieval_manifest.json` reports `confound_candidates_generated`
per paper (each candidate also carries `proposed_by_samples`, the number of the three samples
that converged on it), and any that are actually retrieved and classified as contrasting or
context-dependent show up under `challenge_sources_by_type.CONFOUNDING_VARIABLE` like any other
challenge type.

Every one of the merged candidates (up to `CONFOUND_MAX_MERGED_CANDIDATES`, currently 5) gets a
challenge search -- `challenge_intents()` used to slice this to a separate, independent literal
(`[:3]`) left over from before candidates were merged and ranked, so raising the merge cap to 5
alone did nothing: a real, 2-of-3-samples confound (EPCR) ranked 4th behind three
3-of-3 candidates and was silently dropped before a search for it was ever built, one step after
the ensemble had already done its job of surfacing it. Both that slice and the overall intents
cap now key off `CONFOUND_MAX_MERGED_CANDIDATES` directly so they can't fall out of sync with it
again.

A confound candidate is, by construction, a source about an entity the claim itself never
names -- so `scientific_relevance()`'s ordinary test (does this source share the claim's own
anchor/driver terms) would reject a real, on-topic confound source for the very reason it's
useful. A `CONFOUNDING_VARIABLE`-tagged candidate is instead tested against the confound entity
itself plus the claim's biological-system terms, so a source has to actually discuss the
proposed confound in the right system to be retained, but is never penalized for lacking the
original claim's own vocabulary.

The Deep Review's "Evidence that qualifies the interpretation" paragraph synthesizes up to two
retained challenge sources into prose: one classified `COMPARATOR_SUPPORT` and one whose
`relationship_class` is `CONTEXT_DEPENDENT`. A single retained source can satisfy both at once
(e.g. a paper that both supports the comparator marker elsewhere and shows the comparison is
context-dependent), and the two lists are built independently, so that source is deduplicated
by identity (DOI/PMID/title) before its sentence is written, rather than being cited twice
verbatim in the same paragraph.

A confound candidate can also, quite plausibly, already be one of the target paper's own
citations -- the same prior-work lineage a paper builds on is often exactly where a real
confound comes from. `citation_graph()` retrieves the paper's own references/citations
(`retrieval_route="paper_reference"`) separately from, and generally before, the
`CONFOUNDING_VARIABLE` challenge search runs for the same claim, so the same source can show up
via both routes and get merged into one record by `deduplicate_sources()`. That merge used to
only carry over the plural `challenge_intent_ids`/`challenge_intent_types` list fields, silently
dropping the scalar `confound_entity`/`challenge_intent_type` tags a critical_challenge hit
carries -- so a source that was genuinely retrieved as a confound candidate, but happened to be
seen first via `paper_reference`, never got tagged and fell through to the ordinary
claim-anchor relevance test instead of the confound-specific one, rejecting it for lacking the
claim's own vocabulary (exactly the failure mode the confound-specific branch above exists to
avoid). `deduplicate_sources()` now also fills in those scalar tags on merge, without touching
`retrieval_route` itself, so the source keeps being treated as a historical citation for
narrative purposes while still being recognized as a confound candidate for relevance testing.

Provider responses are cached beneath each paper's `literature_context/provider_cache/`. Auditable provider routes, queries, failures, cache statistics, and result counts are written to `literature_context/retrieval_manifest.json`. Duplicate records are merged by DOI, PMID, PMCID, then normalized title and year while preserving every discovery provider in `retrieved_via`.

Offline tests mock provider payloads. Live provider tests and the small retrieval benchmark are separate:

```bash
RUN_LITERATURE_INTEGRATION=1 pytest -m literature_integration
python scripts/run_literature_retrieval_benchmark.py
```

## 1. BUILD

### Goal

Convert a scientific publication and its associated public resources into
structured, traceable evidence. The comprehensive backend is deliberately more
detailed than the evidence selected for reader-facing reports.

```text
1. Paper parsing
2. Figure and visual evidence extraction
3. Scientific evidence extraction
4. Scientific claim extraction
5. Claim ↔ evidence mapping
6. Public-resource discovery and claim-specific selection
7. Independent-analysis eligibility/results where supported
8. Claim-level external literature context
9. Quick Review
10. Deep Review
```

### Current BUILD capabilities

- [x] PDF text extraction
- [x] structured scientific summary
- [x] figure extraction
- [x] figure + legend analysis
- [x] Extended Data handling
- [x] evidence-region selection
- [x] experimental workflow generation
- [x] reproducibility assessment
- [x] scientific claim extraction
- [x] public data / code discovery
- [x] multi-repository resource inspection
- [x] claim-specific resource ranking
- [x] independent scRNA-seq checks
- [x] replicate-aware pseudobulk analysis
- [x] pseudotime/program validation
- [x] CUT&RUN integration
- [x] multimodal claim assessment
- [x] finding-centric evidence maps
- [x] claim-level external literature retrieval and evidence classification
- [x] historical, subsequent, and current literature views
- [x] target-publication exclusion and auditable retrieval manifests
- [x] Quick Review generation
- [x] Deep Review generation
- [x] report-level visual QC and deduplication
- [x] per-paper entity index (canonicalized genes/markers/pathways/compounds)

### BUILD still under evaluation

- [ ] generalization across different journal layouts
- [ ] generalization across different paper types
- [ ] more robust supplementary-data handling
- [ ] additional analysis modules
- [ ] broader automated test coverage
- [ ] formal scientific evaluation benchmark

---

## 2. QUERY

### Goal

Allow users to ask questions across the accumulated literature **and the associated experimental evidence**.

The system should distinguish different query types.

```text
User Question
     │
     ├── Answerable from paper text?
     │       └── Literature retrieval
     │
     ├── Answerable from structured evidence?
     │       └── Evidence query
     │
     ├── Answerable from existing derived analyses?
     │       └── Analysis-result query
     │
     └── Requires new computation?
             └── Appropriate analysis module
```

### Example literature questions

- What evidence supports the authors' main conclusion?
- Which papers report a role for VEGFA/KDR signaling?
- What are the major unresolved questions in AT2 maturation?
- Which studies disagree about the same mechanism?
- Which claims across papers have direct independent support?
- Which findings appeared novel at publication but were later replicated?
- What prior evidence existed for a claim at the publication date?
- Which claims remain unresolved across the library?
- What other publications have used, cited, or discussed this method?
- What papers published after this study support or contradict its claims?
- Is there historical precedent for this claim, or subsequent independent support?

### Example data-aware questions

- Which genes increase after this perturbation?
- Which of those genes are also directly bound by the regulator?
- Which published datasets show reduced FOXJ1 expression after perturbation?
- Are the same pathways altered across multiple deposited datasets?

### Entity index

QUERY needs to recognize when two papers are talking about the same
gene/protein/marker/pathway/compound even when they name it differently --
one paper's "EPCR" is another's "PROCR" or "CD201". `app/entity_index.py`
builds a per-paper `entities.json` alongside the existing BUILD outputs: one
LLM call reads a paper's already-extracted `scientific_claims.json` and
`paper_evidence.json` (never the raw PDF, the same post-hoc pattern
`app/query/library.py` uses for `paper_index.json`) and returns a
canonicalized entity list -- one entry per distinct entity, its aliases as
used in that paper, and which claims/findings discuss it and in what role
(measured marker, perturbation target, regulator, comparator marker, pathway
context, or biomarker readout). A same-run merge step additionally catches
any entity the model still split across two list items despite the
canonicalization instruction, the same alias-token clustering
`_confound_candidates` uses for independent confound-candidate samples.

This directly fixes a real gap in `app/query/grounding.py`'s `ground_entity`:
it previously classified entity support with a plain literal substring test,
so asking about "EPCR" against a paper that only ever writes "PROCR" scored
`ENTITY_ABSENT` even though the paper is squarely about that gene.
`ground_entity` now first resolves the queried name against the library's
entity index and expands the search to every known alias, and additionally
treats a claim the entity index already links to that entity as supported
evidence directly, rather than re-deriving it from a second substring pass.
With no entity index built for a paper yet, behavior is unchanged.

Three related integration fixes went in alongside this: `app/query/conversation.py`'s
`run_conversation_turn` previously computed `ground_entity`'s alias-resolved
result and then discarded it, re-filtering the keyword-retrieved records by a
literal substring test on the raw query term -- silently undoing the alias
resolution right after finding it. It now uses `ground_entity`'s result
directly. Separately, `app/query/retrieval.py`'s general-purpose `retrieve()`
excludes `"entity"` records by default (they duplicate claim/experiment text
and would otherwise crowd out real evidence in keyword-ranked results) and
only returns them when explicitly requested via `record_types=["entity"]`.

The third fix is unrelated to entities but was found while exercising the
Chat interface end-to-end: `_followup_scope` (also in `app/query/conversation.py`)
previously had no case for a standalone "Which paper(s)/study/studies ..."
question -- with no explicit paper mention and no reference pronoun, it fell
through to the `active_conversation` fallback and silently inherited
whatever single paper a *previous, unrelated* turn had narrowed the
conversation to, searching only that one paper and never finding an answer
that was actually elsewhere in the library. "Which paper(s)/study/studies"
now explicitly resets scope to the full selected library instead. The
existing cross-paper phrase detection in `parse_query_intent` and
`retrieve()` also only matched the plural "which papers"/"which studies";
singular "which paper"/"which study" is now recognized the same way.

A fourth, deeper fix followed from real conversation transcripts: `parse_query_intent`
(`app/query/intent.py`) originally recognized an entity-grounded question only
through a small set of hand-written phrase patterns ("role of X", "effect does
X have", ...). Any phrasing outside that set -- "What is the role of kmt2d?"
(lowercase, so the `[A-Z]...` identifier regex found nothing) or "How is
NKX2-1 useful?" (no matching phrase at all) -- silently fell through to noisy,
unscoped generic retrieval with no signal that entity grounding had even been
attempted. `app/query/library.py`'s `generate_paper_index()` now also
aggregates each paper's `entities.json` into a per-paper `entity_vocabulary`
map (`{name: entity_type}`, covering the canonical symbol and every alias);
`parse_query_intent` falls back to matching the question against this
library-wide vocabulary, case- and phrasing-independent, whenever none of the
phrase patterns already set a target entity. This is additive: an existing
phrase-pattern match is never overridden, so behavior for a paper with no
entity index is unchanged.

Building this surfaced one more real bug in `ground_entity`'s mention
resolution: an entity's `mentions` list names a bare claim id (e.g. `"C001"`),
but claim ids are only unique *within* a paper -- every paper numbers its own
claims starting at `C001`. The lookup dict in `_mentioned_claim_records` was
keyed by id alone, so across a multi-paper library it silently resolved to
whichever paper's same-numbered claim happened to be indexed last, attaching
a completely unrelated paper's claim as "supporting evidence" for an entity
it never mentions. It is now keyed by `(paper_id, record_id)`, scoped to the
matched entity's own paper.

This work also surfaced (and fixed) a cap issue: `app/entity_index.py`'s
`ENTITY_MAX_COUNT` bounds the JSON schema's `maxItems` for the LLM's
structured output, so it is a hard ceiling the model cannot exceed even when
a paper genuinely discusses more distinct entities. `Kang2025` -- a
cytokine/marker-dense paper -- hit the old cap of 40 exactly and lost a real,
claim-cited entity (`NKX2-1`) before ranking even got to it; the
vocabulary-based fix above cannot recognize an entity that was never indexed
in the first place. The cap is now 60 (comfortable headroom above every
paper indexed so far). Any paper that was at or near the old cap needs its
`entities.json` regenerated to pick up the entities it previously lost --
run `python scripts/generate_entity_index.py outputs/Kang2025` (or `--all` to
refresh every paper) and then `python scripts/generate_paper_index.py --all`
so the regenerated `entity_vocabulary` is picked up.

Two more real bugs turned up replaying an actual multi-question chat session
end-to-end (not just one question at a time): first, `_followup_scope`
(`app/query/conversation.py`) still had no case for a standalone question
that names its *own* new entity -- e.g. asking "What is the role of KMT2D?"
right after an unrelated single-paper question about a different gene fell
through to the `active_conversation` fallback and silently searched only
the *previous* question's paper, producing a confident but wrong
`NOT_ANSWERABLE` for a gene a completely different paper discusses at
length. `_followup_scope` now also resets to the full selected library
whenever the new question resolves its own `target_entity` (via a phrase
pattern or the vocabulary match above) and no explicit reference word ties
it to the prior turn -- an explicit continuation ("that", "those", "which
paper", ...) still takes priority and is unaffected.

Second, `finalize_answerability` (`app/query/capabilities.py`) only
downgraded `assess_answerability`'s generic `"ANSWERABLE"` default when
retrieval came back empty *and* the question had a specific required
capability or measurement. A question with neither (an entity name that
was never recognized, or any topic the selected papers just don't discuss)
kept the generic `ANSWERABLE` status even with zero matching records --
displaying an `ANSWERABLE` badge above an answer that plainly said no
evidence was found. It now downgrades to `NOT_ANSWERABLE` whenever
retrieval finds nothing, regardless of whether a specific capability was
required, so the badge and the answer text can no longer contradict each
other.

Third: `_followup_scope`'s remaining fallback -- reached only when a
question carries no explicit continuation signal (a pronoun, "which
paper", a self-resolved entity) -- used to inherit `state.active_paper_scope`
(the *previous* question's paper) under an `"active_conversation"` label.
That is wrong far more often than it helps: "What are different types of
cells in lung?" asked right after an unrelated single-paper question about
a different gene returned only that one prior paper's evidence, as if it
were a complete answer to a question that plainly should search the whole
library. The fallback now always defaults to the full selected library
instead. The trade-off is real and deliberate: a genuine multi-turn
drill-down that wants to stay narrowed without re-naming the paper each
time now has to say "that"/"it"/"they" to signal the continuation --
before, it happened automatically. Every existing continuation signal
(pronouns, "first one", "which paper", a same-question entity match) is
checked before this fallback and still takes priority, so a properly
signaled follow-up is unaffected; two existing tests exercising sequential
drill-down questions were updated to include the pronoun this now
requires.

Fourth (unrelated to scoping, found while chasing why the "Use configured
LLM synthesis" toggle stayed disabled): `app/query_ui.py` never called
`load_dotenv()`, unlike every other entry point in this project
(`app/main.py`, `app/llm.py`, ...). `OPENAI_API_KEY` in `.env` was
therefore invisible to Streamlit's process even when correctly set, so the
toggle's `disabled=not bool(os.getenv("OPENAI_API_KEY"))` check always
came back disabled. `app/query_ui.py` now loads `.env` too.

Fifth: once the toggle worked, there was no way to tell *after the fact*
whether a given chat answer had actually been composed by the LLM or had
silently fallen back to the deterministic template (e.g. because the
toggle happened to read as unchecked for that specific turn, or the API
key wasn't visible in that process) -- both `deterministic_answer` and
`llm_answer` returned answers shaped identically apart from their prose.
Both now tag their result with `"mode": "deterministic"` or `"mode":
"llm"`, and a fallback inside `llm_answer` also records
`"llm_fallback_reason"` (`"not_answerable_or_no_records"` or
`"missing_openai_api_key"`). `app/query_ui.py` shows this next to each
answer's answerability badge (e.g. "ANSWERABLE · 🤖 LLM-synthesized" vs
"ANSWERABLE · 📋 Template"), so which mode actually produced a given
answer is never a guess.

### Multi-entity comparison questions

Live-testing the chat found "Compare the role of KMT2D and NKX2-1 across
these papers" (KMT2D lives in `KMT2D_CarlyG`, NKX2-1 in `Kang2025`)
confidently answered `ANSWERABLE` using only `KMT2D_CarlyG` -- NKX2-1 and
its paper were dropped entirely, even though the intent parser correctly
classified the question as `cross_paper_comparison`. Two compounding bugs:

`_paper_mentions` (`app/query/intent.py`) had a blanket "compare" catch-all
that matched *any* unique alias, including a paper's auto-derived
`pid_words[0]` fallback alias (used only so a bare paper id like
`KMT2D_CarlyG` can be recognized on its own). Paper ids in this project are
often named after their focal gene, so "compare KMT2D and X" false-matched
KMT2D_CarlyG as an explicitly *named paper*, before any real entity
grounding ran. The catch-all now only considers declared aliases
(`paper_index["aliases"]`, typically author-citation forms), not the
fallback.

Once that false match was removed, scope correctly broadened to the full
library -- but `run_conversation_turn` (`app/query/conversation.py`) still
only ever grounded `intent.target_entity`, the single first-named
identifier the phrase-pattern parser picked out, so NKX2-1 was never
looked up at all. A `multi_entity_comparison` path now grounds every named
entity in `intent.biological_entities` independently and unions whatever
is supported: `entity_grounding_status` becomes `ENTITY_SUPPORTED` when
every entity is found, the new `ENTITY_PARTIALLY_SUPPORTED` when only some
are (the answer still uses whatever evidence exists, and the answerability
reason names the entity that wasn't found, rather than going
`NOT_ANSWERABLE` outright), or `ENTITY_ABSENT`/`ENTITY_MENTION_ONLY` when
none are.

### Entity-vocabulary priority vs. incidental mentions

Live-testing found "what is the role of unfolded protein response in
aging?" returned a garbled answer that ignored "unfolded protein response"
entirely (a real, indexed `pathway_or_process` entity in `Kim_NatureComm`
and `Todd2025`) and instead answered a generic "protein" question against
the wrong papers. Root cause: `_entity_measurement` (`app/query/intent.py`)
does a bare `\bproteins?\b` substring match to classify generic
measurement questions ("what protein is most abundant") -- and that bare
regex also matches the word "protein" inside "unfolded protein response".
Because that generic match ran and set `target_entity` before the
vocabulary-based `_match_known_entity` lookup ever got a chance to (the
vocabulary fallback was gated behind `if intent.target_entity is None`),
the specific named entity was always shadowed by the generic bucket
whenever its name happened to contain a bare category word.

The fix reorders `parse_query_intent` to try the vocabulary match first.
But a real vocabulary entity is not always the right answer either: for
"What gene is most strongly upregulated by talc treatment in Bhatnagar?",
"talc" is *also* a real indexed `drug_or_compound` entity in that paper
(it's the perturbation/treatment), yet the question is unambiguously
asking about a category ("what gene...") rather than about talc itself.
`_entity_measurement` now also reports a `category_signal` flag, true only
when its target came from an unambiguous "asking about a whole category"
cue -- an explicit WH-word directly governing the category noun ("what
gene", "which protein"), the `population_match`/`abundance_match`
phrasings ("which X population changes", "increase X abundance"), or a
named clinical-outcome/endpoint cue ("effect on pleurodesis"). The
vocabulary match wins unless `category_signal` is set, in which case the
generic category reading wins instead -- so "unfolded protein response"
(no category cue) resolves to the named pathway, while "talc treatment"
(a clear category cue) still resolves to "what gene", not to talc.

### Broad conceptual questions ("what are different cell types in brain?")

A question with no specific named entity to ground (unlike "unfolded
protein response" or "CDK4" above) falls through to plain keyword-overlap
retrieval across every selected paper. Live-testing "what are different
cell types in brain?" returned an answer dominated by Choksi -- a paper
about tracheal multiciliated-cell differentiation with no real connection
to the question -- while Todd2025 (the paper actually about aging brains
and neurons) was crowded out. Chasing this down turned up three
compounding, independent problems, not one bug:

**Raw citation-list text was searchable.** A resource record's (a bare
GEO/Zenodo/GitHub link) "content" was built by serializing its entire raw
dict, which included `paper_text_evidence` -- a verbatim excerpt of PDF
text surrounding wherever the resource was found, routinely spanning into
adjacent, unrelated reference-list entries (other papers' titles, journal
names). That let a bare data-availability link register as a keyword match
for nearly any topic mentioned anywhere near it in the references.
`records_from_backend` (`app/query/retrieval.py`) now builds resource
content from curated identity fields only (repository, identifier,
resource type, URL); `paper_text_evidence` stays on the record for
provenance/display, just not as searchable text.

**Paper-wide catalog fields were blanket-inherited onto unrelated
records.** `_common()` backfills defaults for fields like `tissues`,
`cell_types`, `assays`, `comparisons`, and `perturbations` onto every
record type that doesn't set its own value. Only "experiment" records (and
"claim" records, for assays/perturbations/comparisons) actually set these
per-record; resource, method, and limitation records silently inherited
the *paper's entire catalog* instead. Choksi's own comparisons list
includes `E2f7_knockout_vs_WT_in_brain_ventricle` (one incidental
ependymal-cell experiment, since ependymal cells lining brain ventricles
are one of the ciliated cell types the paper studies) -- so every one of
its claims, resources, and method/limitation records registered as a
"brain" match, regardless of whether that specific record had anything to
do with it. Retrieval's keyword-scoring hay now only pulls these fields
from the record types that actually own them, plus the one per-paper
"paper" summary record (which is meant to represent the whole paper, so
inheriting its catalog there is correct and is what "which papers discuss
X" questions rely on).

**Keyword overlap had no sense of term specificity.** "cell" is mentioned
by nearly every cell-biology paper in the library; "brain" only by papers
actually about the brain -- but raw overlap counted them equally, so a
paper with many records that each pick up one generic word could
out-score, or crowd the result budget, the paper genuinely on-topic.
Scoring now weights each matched token by inverse document frequency,
counted per *paper* (not per record -- a paper genuinely about
differentiation repeating "differentiation" across its own records is
exactly what on-topic content looks like and must not be misread as
"generic"). A handful of generic quantifier/category words ("different",
"types", "various", ...) were also added to the stopword list: formal
scientific prose rarely spells them out, so raw document frequency
misreads their rarity as high specificity. A single matched token that
clears none of this bar is now excluded rather than lending its own
weak, one-word "match" -- except when there are fewer than 3 candidate
papers in scope (specificity cannot discriminate among one or two
candidates, and this was validated against a false-positive by a few unit
tests using tiny fixtures), or when the record already passed
`record_is_answer_compatible`'s structured measurement-capability check
(app/query/capabilities.py) -- a stronger, more precise relevance signal
than free-text overlap, so redundant floor-checking against it only
produced false negatives (e.g. "genetic perturbations affecting
differentiation" capability-matched a Kang2025 experiment whose only
free-text overlap was the single, library-wide-common word
"differentiation").

With all three fixed, "what are different cell types in brain?" now
returns exactly `{Choksi, Todd2025}` -- and Choksi's inclusion is now
genuinely earned: its top-ranked matches tie between its own
differentiation/cell-cycle claims and its real ependymal
(brain-ventricle) phenotyping experiments, rather than unrelated
tracheal/E2F7 content riding in on paper-wide metadata noise. A
`cross_paper` fix in `resolve_conversation_intent`
(`app/query/conversation.py`) was needed alongside this: it was computed
from the current question's own text, so a follow-up naming no paper
itself ("Which of those used single-cell data?", resolved against a
multi-paper scope carried over from an earlier turn) never triggered the
per-paper result-budget balancing that keyword-matching depends on to
avoid one paper's many strong matches silently filling the entire
result budget before a second, equally-qualifying paper's evidence is
ever considered.

### Chat debug transparency

Each chat answer now has a "How this was scoped" expander next to
"Supporting evidence", showing `scope_source` (e.g. `new_entity_question`,
`previous_results`, `ui_selection`), the papers actually searched, the
resolved `target_entity`/`entity_type` and `entity_grounding_status` when
applicable, `query_type`, and which papers the answer actually drew from.
This is the same internal state that took several rounds of back-and-forth
to surface while debugging the scope-stickiness and answerability bugs
above -- it's now visible directly in the UI, so a wrong-looking answer is
diagnosable in one glance instead of a guessing game.

### Methodology questions ("controls", "workflow", author citations)

Three more real gaps turned up asking questions someone would actually ask
to use a paper's methods in their own work -- "What are the controls used
in Golden et al." and "Tell me the workflow used by Vanuytsel et al.":

`_paper_mentions` (`app/query/intent.py`) only recognized an author-citation
alias ("Vanuytsel et al.") when introduced by "in/from/within" -- "used *by*
Vanuytsel et al." was never scoped to that paper at all. A citation-shaped
alias ("`<Surname> et al`" or "`<Surname> <Year>`") is now recognized
wherever it appears in the question, no preposition required; a bare
surname alone still needs the contextual check, since alone it could
collide with an ordinary word.

`retrieve()`'s scoring (`app/query/retrieval.py`) never looked at an
experiment record's `controls`/`protocols` fields at all -- neither for
token-overlap scoring nor in the pre-score relevance filter -- so "the
controls used" and a control literally labeled `"WT"` shared no token, and
the record was discarded before scoring ever ran. `controls`/`protocols`
(plus `groups`/`readouts`/`model_system`/`cell_types`/`tissues`) now feed
the token-overlap scorer, methodology keywords ("control(s)", "workflow",
"protocol(s)", "procedure") join the existing zero-overlap bypass list
(alongside "limitation", "public data", ...), and `_intent_boost` directly
boosts an experiment record when the question asks about controls/workflow
and that record actually has them populated.

Separately, `paper_evidence.json`'s paper-level `workflow_steps`,
`controls`, and `experimental_design` -- distinct from any per-experiment
`controls`/`protocols`, and present even for a paper with no
`experiments.json` at all (e.g. `Kim_NatureComm`) -- were not indexed by
any record type, so a methodology question about such a paper had nothing
to find even though the answer was sitting in already-extracted BUILD
output. They're now folded into the existing paper-level `"method"`
record, and `deterministic_answer` prints their actual content (numbered
workflow steps, named controls and their purpose) instead of falling
through to a generic "title only" line.

```bash
# Generate entities.json for one paper (reads existing BUILD JSON, no PDF)
python scripts/generate_entity_index.py outputs/PaperID

# Generate it for every paper with scientific_claims.json under outputs/
python scripts/generate_entity_index.py --all

# Regenerate paper_index.json (e.g. to pick up entity_vocabulary after
# entities.json changes) -- local/deterministic, no LLM or network call
python scripts/generate_paper_index.py --all
```

### Sample counts and sequencing depth ("how many samples were sequenced?")

Asking "How many samples were sequenced in Golden et al.?" (or "what was
the sequencing depth", "how many replicates were used") turned up a
two-part gap, distinct from the "the response feels like a snippet, not an
answer" question this traced back from (that part is the deterministic
template formatter itself -- see the `use_llm` toggle in `app/query_ui.py`,
off by default and gated on `OPENAI_API_KEY`; it stitches evidence fields
into fixed sentences rather than composing prose, by design when no LLM is
configured):

`retrieve()`'s scoring never matched this question shape to an experiment
record at all. A literal count like "2 biological replicates" or "9,604
cells per genotype" doesn't repeat the words "samples", "replicates", or
"sequenced" anywhere in its own text, so plain token-overlap scoring found
zero overlap and discarded every experiment record before scoring ran --
the same class of gap the controls/workflow fix above closed for
methodology questions. `_is_sample_size_question()` now recognizes this
phrasing ("how many"/"number of" combined with "sample(s)", "cell(s)",
"nuclei", "replicate(s)", "sequenced", "profiled", "collected", or "sample
size"/"sequencing depth" directly), joins the existing zero-overlap bypass
list, and `_intent_boost` rewards an experiment record whose
`sample_size_or_sequencing_depth` or `replicate_structure` is actually
populated -- so already-indexed replicate data (present in
`experiments.json` for every paper already processed) now surfaces instead
of being silently dropped.

Separately, no schema field ever captured the literal reported sample
count distinct from replicate *structure*. `biological_replicates`/
`technical_replicates` describe how many independent repeats back a
result; they say nothing about how many cells, nuclei, or samples were
actually sequenced or profiled in any one of them. Golden et al.'s raw
extracted text plainly states "a total of 9,604 cells per genotype
retained for downstream analysis following QC" -- a real, answerable
figure -- but it's dropped by the summarization step and was never asked
for by the BUILD extraction prompt or schema. `EXPERIMENT_SCHEMA` now has
a `sample_size_or_sequencing_depth` field (nullable string, so a paper
that never reports one just leaves it null), the extraction prompt
(`app/paper_evidence_prompts.py`, Section 11) instructs the model to copy
the reported figure verbatim rather than infer or compute it, and
`deterministic_answer` prints it as a "Samples/sequencing: ..." line
alongside the existing "Replicates: ..." line.

This field only benefits papers that get reprocessed by BUILD going
forward -- existing `outputs/*/experiments.json` files (Golden et al.
included) will not retroactively gain a `sample_size_or_sequencing_depth`
value until that paper is rerun through BUILD; the retrieval/formatter fix
above, by contrast, applies immediately to every paper already indexed.

### External literature evidence ("what other papers have used/discussed X?")

BUILD's `claim_context.json` (see "Claim-level literature context" above)
already computed, per claim, which HISTORICAL and SUBSEQUENT external papers
support or contrast it -- the same data the generated report's "Context
Within the Field" section renders. None of it was reachable from QUERY: a
question like "what papers published after my study support this claim" had
nothing to retrieve, since `claim_context.json` was never loaded into a query
backend at all, and the answer just echoed the paper's own claim back.

`load_paper_backend` (`app/query/library.py`) now loads `claim_context.json`
alongside the other BUILD artifacts, and `records_from_backend`
(`app/query/retrieval.py`) turns each claim's retained sources into a new
`external_evidence` record type -- one per (claim, source) pair, deduplicated
by DOI/PMID/title the same way the BUILD-side report already dedups, carrying
`temporal_relationship` (HISTORICAL/SUBSEQUENT), `relationship_class`
(DIRECT_SUPPORTING/RELATED_SUPPORTING/DIRECT_CONTRASTING/...), and a
formatted citation label. A source only mentioned as background
(`FIELD_CONTEXT`, outside review/meta-analysis types) or too weak to classify
(`UNCLEAR`) is excluded, matching the report's own relevance bar.

A new `external_literature` query type (`app/query/intent.py`) recognizes
this family of question and carries an optional direction
(`subsequent`/`historical`) and relation (`supporting`/`contrasting`).
`retrieve()` (`app/query/retrieval.py`) excludes `external_evidence` from
ordinary free-text retrieval by default (the same way `entity` records are)
so it never pollutes an unrelated question, but scopes, boosts, and
hard-filters by direction/relation once the intent is recognized, and sorts
by publication year instead of the usual per-paper relevance balancing
(external sources aren't "papers in the user's own library" to balance
across). `finalize_answerability` reports a specific reason when no
qualifying source was retained (e.g. "no subsequent contrasting evidence"),
and the chat answer lists each source as `Surname et al. (Year) [subsequent,
direct supporting] (claim C00N): <summary> doi:...` with an aggregate count
of supporting/contrasting and subsequent/historical sources. The Explore tab
in `app/query_ui.py` gained an "External Evidence" browse view alongside
Experiments/Claims.

Recognizing the *question itself* turned out to be the harder half of this.
An initial version matched a short, hand-enumerated list of phrasings
("published after my study", "other publications that have used X", ...);
live use immediately found gaps one at a time -- a generic word
("applications", then "about") clearing the single-token match floor and
leaking an unrelated paper's limitation record into the answer, and a
natural paraphrase the verb list didn't cover ("other publications that
**talk about** STEMCCA" gave a different, broken answer than the otherwise
identical "...that **have used** STEMCCA"). Rather than keep patching one
verb or one word at a time as the next gap turned up live, both classes of
gap were closed by testing systematically instead of reactively:

- **Intent classification.** A 54-question stress test of natural
  paraphrases ("discuss", "engage with", "corroborate", "is there literature
  on X", "has this been cited elsewhere", ...) found the enumerated-verb
  approach missed 59% of them. It was replaced with a structural trigger
  that matches the *subject* of the question ("other/further/subsequent/
  prior/... publications/papers/studies/research/literature/work", or a
  noun-first "is there literature on X" construction) instead of the verb
  that follows it, since the verb varies far more than the subject phrase
  does. The same 54-question test now passes 46/54 (85%), with zero false
  positives against ordinary factual/cross-paper/independent-validation
  questions that share the same surface words. The residual misses are bare
  "what papers/research USE X" constructions with no "other"/"is there"
  framing -- genuinely ambiguous with a question about the current paper's
  own content, so left unclassified rather than risking a new false
  positive in the other direction. A separate, older heuristic in
  `run_conversation_turn` (`app/query/conversation.py`) that reads "other
  papers"/"other studies" as "broaden search across my own library" now
  defers to this more specific classification when present, instead of
  silently overriding it.
- **Retrieval scoring.** A 115-word stress test of generic English words
  (discourse verbs, generic nouns, connector words, general adjectives) not
  already excluded found 28 that clear the single-token specificity floor
  purely because they're rare enough in a 12-paper library to be misread as
  topically specific -- the same failure "applications" and "about" were.
  Each was cross-checked against genuinely relevant claim/experiment/paper
  records before being added to the stopword list, confirming none of them
  carries real topical content anywhere in this corpus, not just in
  limitation/method text. Re-running the same test after the fix: 0 leaks.

A crash also surfaced while verifying the classification fix: external-
literature retrieval can rank a mix of `external_evidence` records (year
stored as an int) and the paper's own matching paper/claim records (year
stored as a raw string) in the same list, and the year-descending sort key
did not handle both -- now coerced defensively either way.

### Planned QUERY capabilities

- [ ] persistent multi-paper library
- [ ] semantic paper retrieval
- [ ] claim-level retrieval
- [ ] figure-aware Q&A
- [ ] cross-paper evidence aggregation
- [ ] structured-data queries
- [ ] querying existing independent-analysis outputs
- [ ] analysis-module dispatch for new computational questions
- [ ] source-linked answers
- [ ] provenance for newly generated analyses

`claim_context.json`'s external-literature metadata is now queryable (see
"External literature evidence" above) -- that gap is closed. The remaining
checklist items above are about a different thing: aggregating findings
*across the user's own multiple BUILD papers* (e.g. "which claims recur
across my library"), which is still planned.

---

## 3. DISCOVER

### Goal

Move beyond retrieval of published conclusions toward generation of new scientific insight.

```text
Published Literature
        +
Deposited Public Data
        +
Independent Analyses
        +
Eventually Internal Research Data
        │
        ▼
Cross-study Evidence Model
        │
        ├── Convergent mechanisms
        ├── Contradictions
        ├── Unexplained observations
        ├── Research gaps
        └── Candidate hypotheses
                 │
                 ▼
          Testable Experiments
```

### Example future questions

- Across these papers, which genes repeatedly change during epithelial maturation but have not been experimentally tested?
- Which ligand-receptor interactions are supported across independent lung datasets?
- Does our current dataset reproduce mechanisms reported in the literature?
- Which public datasets could test this hypothesis before a new experiment is performed?
- What experiment would most clearly distinguish between two competing models?

### Planned DISCOVERY capabilities

- [ ] cross-paper hypothesis generation
- [ ] contradiction detection
- [ ] cross-dataset reanalysis
- [ ] research-gap identification
- [ ] literature-to-data integration
- [ ] internal-data integration
- [ ] experiment prioritization
- [ ] evidence-aware hypothesis ranking

---

# Analysis Architecture

A core principle of the project is that **there is no single universal scientific analysis pipeline**.

Instead, claims are routed to reusable modality-specific analysis modules.

```text
Scientific Claim
       │
       ▼
Required Evidence Type
       │
       ▼
Available Public Resources
       │
       ▼
Analysis Dispatcher
       │
       ├── scRNA-seq
       │    ├── pseudobulk DE
       │    ├── composition
       │    ├── program scoring
       │    └── trajectory analysis
       │
       ├── Regulatory genomics
       │    ├── peak reproducibility
       │    ├── peak annotation
       │    └── expression × occupancy
       │
       ├── Bulk RNA-seq
       │    └── planned
       │
       ├── Spatial
       │    └── planned
       │
       ├── Proteomics
       │    └── planned
       │
       ├── Imaging
       │    └── planned
       │
       └── Unsupported modality
            └── NOT TESTED
```

The reusable architecture is therefore:

> **claim → evidence requirement → resource discovery → resource selection → appropriate analysis module → calibrated interpretation**

rather than:

> every paper → same analysis

---

# Public Resource Discovery

Scientific data may be distributed across multiple repositories. A paper may contain raw sequencing in SRA, count matrices in GEO, a final Seurat object in Zenodo, an analysis-ready dataset in CELLxGENE, and analysis scripts on GitHub.

The system therefore searches and ranks resources according to purpose.

```text
Paper
  │
  ▼
Public Resource Discovery
  │
  ├── GEO / SRA
  ├── CELLxGENE
  ├── Zenodo
  ├── Figshare
  ├── Dryad
  ├── OSF
  ├── GitHub
  └── Other cited repository
          │
          ▼
Resource Inspection
          │
          ▼
Claim-Specific Selection
```

The "most processed" resource is not automatically the best.

| Purpose | Preferred resource |
|---|---|
| Author-derived reproduction | final analysis-ready author object |
| Independent expression check | count matrix + metadata |
| Full independent reanalysis | least-processed practical counts |
| Code reproduction | versioned scripts / archived release |

---

# Evidence Package

A processed paper can produce structured outputs such as:

```text
outputs/PAPER_ID/
│
├── summary/
│   ├── paper_summary.md
│   └── extracted_text.txt
│
├── figure_analysis/
│
├── paper_evidence.json
├── scientific_claims.json
├── paper_finding_evidence_map.json
├── claim_context.json
├── literature_context/
│   ├── retrieval_manifest.json
│   └── provider_cache/
│
├── public_data/
│   ├── public_resources.json
│   ├── resource_inventory.json
│   ├── claim_resource_map.json
│   └── resource_download_plan.json
│
├── omics/
│   └── claim-specific validation outputs
│
└── reports/
    ├── quick_review.pdf
    ├── deep_review.pdf
    └── report_qc.json
```

This structured evidence package is intended to become the foundation of the future Query system.

---

# Reproducibility Philosophy

The project distinguishes:

### Paper reproducibility

Can the authors' analyses and figures be recreated from the methods, deposited data, and code?

### Independent computational checking

Can an independently defined analysis of deposited resources test the same scientific claim?

These are related but not identical. A result may be independently supported even when exact replay of the original author pipeline is impossible.

Every independent analysis should record, where applicable:

- exact input resource
- repository / accession
- file checksum
- processing level
- biological replicate definition
- filtering
- normalization
- statistical model
- genome build
- peak definition
- gene-set provenance
- software versions
- random seeds
- limitations

---

# Current Proof of Concept

The current development paper demonstrates the complete BUILD workflow across several evidence types.

The prototype has successfully performed:

- figure-aware paper review
- scientific claim decomposition
- GEO / CELLxGENE / Zenodo / GitHub resource discovery
- processed-object and count-level resource selection
- independent scRNA-seq trajectory reconstruction
- replicate-aware perturbation analysis
- pseudobulk differential expression
- transcriptional program analysis
- replicated CUT&RUN peak analysis
- expression + genomic-occupancy integration
- calibrated claim-level assessment
- evidence-integrated Quick and Deep Reviews
- a QUERY chat/browse prototype answering questions against the accumulated
  multi-paper library, including methodology questions ("what were the
  controls", "what was the workflow") and author-citation-scoped questions
  ("...used by Vanuytsel et al."), with deterministic and optional
  LLM-synthesized answers and a per-turn scoping/provenance breakdown

This should be considered a **proof of concept**, not evidence that all future paper types can already be analyzed automatically.

Generalization will be evaluated across papers with different experimental designs, data modalities, journal formats, model systems, and computational complexity.

---

# Running the Project

> The command-line interface is still evolving. Commands below reflect the current development workflow and may change as modules are consolidated.

## Environment

```bash
conda create -n scientific-paper-ai python=3.11 -y
conda activate scientific-paper-ai
pip install -r requirements.txt
```

Create a local `.env` file:

```text
OPENAI_API_KEY=your_api_key_here
```

Never commit `.env` or API credentials.

## Basic paper processing

For supported papers, the recommended routine BUILD is:

```bash
python scripts/generate_paper_reports.py data/new_paper.pdf \
  --paper-id Smith2026 \
  --analysis-policy selective \
  --literature-context targeted \
  --visual-policy curated
```

`selective` makes supported high-value independent checks eligible where
existing resources/results permit them; `targeted` retrieves focused context
for important claims; and `curated` keeps visuals concise. The actual
`--analysis-policy` default is `off`, so request `selective` explicitly.

For every runner option, default, rebuild rule, and worked command example, see
[the `generate_paper_reports.py` command guide](scripts/README_generate_paper_reports.md).

Completed stages are reused where possible to avoid repeating unnecessary API calls.

## Evidence-driven report generation

Once `paper_evidence.json` and the finding evidence map are available, the report generator can produce reader-facing outputs.

Example:

```bash
python -m app.report_generator     --evidence outputs/PAPER_ID/paper_evidence.json
```

Generated reports are stored under:

```text
outputs/PAPER_ID/reports/
```

---

# Evaluation Strategy

The project should not be judged only by whether a report "looks good."

Evaluation will include:

### Scientific accuracy

- Are claims represented correctly?
- Are findings overstated?
- Are causal claims distinguished from association?
- Are unsupported conclusions avoided?

### Evidence grounding

- Can statements be traced back to paper evidence?
- Are figure and statistical claims attributed correctly?
- Are independent analyses clearly separated from author-reported evidence?

### Analysis validity

- Are biological replicates treated correctly?
- Is pseudoreplication avoided?
- Are statistical methods appropriate to the design?
- Are modality limitations respected?

### Reproducibility

- Can analysis provenance be reconstructed?
- Are data and code resources traceable?
- Are missing dependencies recorded?

### Usability

- Can a scientist understand the paper more quickly?
- Does the Quick Review provide a useful 2–3 minute orientation?
- Does the Deep Review support critical reading rather than simply summarization?
- Does the independent-analysis layer change or refine interpretation in a useful way?

### Generalization

The workflow will be evaluated using papers with different designs, including:

- basic-science mechanistic papers
- scRNA-seq-heavy papers
- bulk-omics papers
- imaging-heavy papers
- computational/bioinformatics papers
- translational studies
- clinical-trial papers

---

# Development Principles

1. **Scientific accuracy over apparent completeness**
2. **Evidence before interpretation**
3. **Biological replicates over cell-level pseudoreplication**
4. **Explicit uncertainty**
5. **Modular analysis architecture**
6. **Auditable provenance**
7. **No forced validation when data are inappropriate**
8. **Human review before scaling**
9. **Generalization testing before adding complexity**
10. **Clear separation of paper evidence, independent analysis, and new discovery**

---

# Near-Term Priorities

- [ ] obtain structured feedback from scientific reviewers
- [ ] evaluate the workflow on several different paper types
- [ ] refactor existing analyses into reusable modules
- [ ] improve automated regression testing
- [ ] formalize a scientific-evaluation benchmark
- [ ] stabilize the evidence schema
- [x] design and build the first QUERY prototype (chat + browse UI, entity
      index, structured-intent parsing over the multi-paper library)
- [ ] keep hardening QUERY against real methodology/multi-entity questions
      before broadening scope (current explicit priority; see "Planned QUERY
      capabilities" above)
- [ ] freeze/stabilize the drifting test fixtures under `outputs/` that a
      handful of existing tests assert against directly

### Product-surface direction (not yet started)

Discussed but deliberately not started yet, in priority order once QUERY
hardening is far enough along:

- a landing page with a summary table of the paper library, from which
  someone can open a paper's Quick/Deep Review
- an upload flow that runs BUILD on a paper of the user's choosing and
  produces a Quick and Deep Review they can read, print, and (eventually)
  listen to
- a QUERY page for searching the library, as described above

Audio narration ("listen to" a review) is being treated as a forward design
constraint now -- report content should stay structured/spoken-friendly
rather than assuming a printed/visual-only reader -- without building
text-to-speech itself yet.

---

# Longer-Term Vision

The long-term goal is a collaborative scientific knowledge system in which papers do not exist as isolated PDFs.

```text
                   Scientific Literature
                           │
                           ▼
                Structured Evidence Library
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
          Literature     Public       Independent
           Evidence       Data         Analyses
              └────────────┼────────────┘
                           ▼
                         QUERY
                           │
                           ▼
                 Cross-paper reasoning
                           │
                           ▼
                       DISCOVERY
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
        Contradictions   New links   Hypotheses
                           │
                           ▼
                  Experimental direction
```

Eventually, this framework could also incorporate active research projects and internal datasets, allowing researchers to ask whether mechanisms proposed in the literature are present in their own data and which experiments would most effectively test competing hypotheses.

---

# Development Status and Access

This repository is currently being developed as a **private research prototype** while the architecture is evaluated across multiple paper types and reviewed by scientists.

Questions around public release, licensing, institutional deployment, and long-term maintenance will be addressed after the core architecture and evaluation framework are more stable.

Scientific papers, downloaded repository datasets, generated reports containing copyrighted paper figures, API credentials, and private/internal research data should not be committed to the repository unless their redistribution is explicitly permitted.

---

# Data and Security Notes

Do not commit:

- `.env`
- API keys
- copyrighted paper PDFs
- downloaded GEO/SRA/Zenodo/CELLxGENE datasets
- generated reports containing copyrighted figure panels
- internal or unpublished research data
- institution-specific credentials
- temporary analysis caches

Use `.gitignore` and local/project storage for these resources.

---

# Contributing

The project is currently under active internal development. Contribution guidelines will be formalized after the core architecture, testing framework, and public-release strategy are established.

---

# Acknowledgment

Scientific Paper AI is an experimental research-software project focused on combining:

> **scientific literature + AI + evidence modeling + computational biology**

into a system that makes scientific knowledge more structured, testable, and useful for research.
## Experimental context, analysis policy, and Report V3

Paper evidence may include an optional, query-oriented `experimental_context` object. It records raw and normalized labels, source evidence, uncertainty, models, protocols, factors and comparisons, perturbations, controls, timepoints, assays, and replicate structure. Historical evidence files without this object remain supported.

The comprehensive backend can also store an optional `experiments` collection,
or the same collection in a sibling `experiments.json`. Each experiment records
claim links, normalized filter fields, explicit comparisons, controls, timing,
readouts, replicate units, figure panels, statistics, resources, provenance,
and uncertainty. Scientifically distinct experiments remain separate even when
they use the same perturbation.

Report selection follows `backend evidence -> finding importance -> report mode
-> text/figure budget -> rendered report`. Quick Review selects only the
highest-priority orientation material; Deep Review selects all major findings
and decisive evidence; future Query reads the comprehensive structured backend.
Report omission never removes backend evidence.

Independent analysis is governed separately from public-resource discovery:

- `off`: the normal BUILD default; discover and map resources, but do not download large data or run biological analysis.
- `selective`: an explicitly requested additive layer; mark supported,
  high-value checks for major claims as eligible and reuse existing results
  where available.
- `full`: mark all applicable supported checks as eligible; potentially more
  data- and compute-intensive.

The canonical `generate_paper_reports.py` entry point currently controls
eligibility and reuse but does not launch new modality-specific independent-
analysis runners.

Create the machine-readable decision before report generation:

```bash
python -m app.analysis_policy \
  --analysis-policy selective \
  --claims outputs/<paper_id>/scientific_claims.json \
  --finding-map outputs/<paper_id>/paper_finding_evidence_map.json \
  --resource-map outputs/<paper_id>/public_data/claim_resource_map.json \
  --paper-root outputs/<paper_id> \
  --output outputs/<paper_id>/analysis_decision.json
```

Generate the current six-section review with `python -m app.report_generator ... --report-architecture v4 --analysis-policy off --experimental-context ... --experiments ... --analysis-decision ...`. Backend files remain comprehensive; reports select only the evidence needed to interpret major findings, while future query workflows can expose additional depth.

`python scripts/generate_paper_reports.py data/<paper>.pdf --analysis-policy selective`
reuses valid extracted text, figures, paper evidence, experiment records,
claims, resources, literature context, and existing policy-specific results.
Selective validation evidence is additive and must not overwrite paper-derived
evidence.
