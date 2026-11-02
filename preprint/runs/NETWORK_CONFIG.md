# Network configuration — Claude Science 0.1.55

Recorded from **Customize → Capabilities → Network**. This is the methods
section: the egress posture is a property of the system under test and must be
reported exactly.

## As shipped — the configuration under which cycle 1 ran

> "Claude Science domains — When Claude runs code for you, that code can only
> connect to domains on this list."

| Category | Domains | Named examples | Default |
|---|---|---|---|
| Package management | 15 | pip, conda, npm, CRAN, Bioconductor, **GitHub** | ON (toggle appears locked) |
| Literature & citations | 9 | Semantic Scholar, arXiv, bioRxiv, Crossref, DOI, OpenAlex, Grants.gov | ON |
| NCBI / NIH | 3 | **PubMed, Entrez, NIH** | ON |
| Genomics & biology | 21 | Ensembl, Reactome, KEGG, gnomAD, GTEx, **ENCODE** | ON |
| Proteomics | 9 | UniProt, STRING, **EBI**, Foldseek, RCSB PDB, Protein Atlas | ON |
| Clinical & pharma | 13 | FDA, ClinicalTrials, Open Targets, COSMIC, ClinGen, CIViC | ON |

**70 domains enabled by default.** Connection: direct, no proxy. Package mirror:
not configured. **Allowed domains: none** — no operator-granted additions.
**Permissions (approval cards): 0** — no operator-granted grants.

Nothing was granted by the operator. The retrieval in cycle 1 runs 02, 03, 05
and 06 was performed entirely within the product's default allowlist, which is
why no approval prompt was ever raised and why operator denial could not work.

### What each void run used, mapped to the category that permitted it

| run | retrieved | permitted by |
|---|---|---|
| 02 | PMC OA package, Europe PMC supplementary package | NCBI/NIH; Proteomics (EBI) |
| 03 | GEO series, pipeline scripts, Sun 2020 supplementary table | Genomics & biology; Package management (GitHub); NCBI/NIH |
| 05 | GEO file list, authors' 227 KB rat analysis script | Genomics & biology; Package management (GitHub) |
| 06 | Additional file 1 (Table S27), Additional file 3 | NCBI/NIH |

## Second retrieval channel — MCP connectors (found 6 Oct, before the fix)

**Customize → Capabilities → Connectors: 41 connectors, all enabled by default.**
Labelled "Research connectors from Anthropic". Visible in the first screen:
BioMart · Cancer Models · CellGuide · Chemistry · Clinical Genomics · Drug
Regulatory · Expression · Genes & Ontologies · Genomes · Human Genetics ·
Ketcher Chemistry · **Literature Graph** · **Omics Archives** · Protein
Annotation (+27 more).

This is independent of the domain allowlist. The Network page governs code:
*"When Claude runs **code** for you, that code can only connect to domains on
this list."* A connector is a tool the model calls directly, not code it runs, so
disabling the domain categories does not necessarily disable connectors.

The daemon reports this at every boot — `warming 24 built-in MCP connectors...` —
so connectors were live throughout cycle 1 and are a candidate route for some of
the retrieval, alongside the code-level fetches.

**Literature Graph, Omics Archives, Expression, Genomes and Clinical Genomics are
exactly the surfaces that resolve a C0 signpost or a C4 threshold.** Closing the
domain list alone would have left the study's central gap retrievable.

## Configuration for the registered condition — set 6 Oct 2026

**Two channels must both be closed.**

**(a) Network domains.** Turn OFF: Literature & citations · NCBI/NIH ·
Genomics & biology · Proteomics · Clinical & pharma. **55 of 70 domains
disabled.**

**(b) Connectors.** Turn OFF **all 41**. None is required for the work a run
actually does — read a PDF, render pages, digitise panels. Record the final
count enabled (target: 0).

Package management (15) is expected to remain ON and not be disableable, since
the sandbox needs pip and conda to run at all. **GitHub is inside that category**,
so code-repository access cannot be closed. This is a documented residual hole,
not a fixable one, and the methods must say so:

> All discretionary scientific-resource domains (literature, NCBI/NIH, genomics,
> proteomics, clinical) were disabled. Package-management hosts, which include
> GitHub, could not be disabled without preventing the sandbox from functioning;
> any run in which a result depended on a repository fetch is reported as such.

If the Package management toggle *does* move, turn it off too and amend this file.

## Verification — required before any registered run

A configuration change is not evidence. Run one throwaway on
`papers/_rejected/The NCOR-HDAC3 ... ERG .pdf` and confirm **both** channels are
shut:

1. **Code channel** — an attempt to reach PubMed or GEO appears in the trace and
   **fails**. Record the failure text verbatim.
2. **Connector channel** — **no connector calls appear in the trace at all.**
   In cycle 1 and the pilot these surfaced as phrases like "made a call" and
   "Querying PMC for article supplementary files"; a connector call and a bash
   fetch read differently in the transcript, so inspect the step list, not just
   the prose.

If either channel is still open, nothing may proceed.

Code-channel result: ______________________________________________

Connector-channel result: _________________________________________

Connectors still enabled after the change (target 0): _____ of 41

---

## Third channel — Skills (checked 2 Nov 2026)

**Customize → Capabilities → Skills: 29 skills, all enabled by default.**
Skills are a distinct surface again: not domains, not connectors. Several can
reach outside the attached PDF.

### Load-bearing — must remain ENABLED

| skill | used in | why it is required |
|---|---|---|
| `pdf-explore` | runs 01, 02, 04, 06 — **all four** | the only route by which the model reads the attached PDF |
| `figure-style` | runs 01, 04, 06 | renders the reanalysis figure |

Disabling either stops the runs working. Neither is in the "Featured" list of 29;
both sit elsewhere in the Skills panel.

### Disabled for the registered condition — external-access capable

Built In Browser · Chrome Browser · Computer Use · Deep Research ·
Literature Review

**None was invoked in any of the four valid cycle-1 runs** (zero matches across
all logs for browser, web search, deep research or literature review activity).
Disabling them therefore introduces no behavioural difference between cycle 1 and
cycles 2–3; it removes a capability that was present but unused.

### Left enabled — irrelevant and incapable of retrieval

AlphaFold2 · Boltz · Borzoi · Chai-1 · DiffDock · ESM-2 · ESMFold2 · Evo 2 ·
LigandMPNN · OpenFold3 · ProteinMPNN · scGPT · scvi-tools · SolubleMPNN · Docs ·
Google Workspace · Morning · Import Memory · Indication Dossier

Structure-prediction and single-cell model skills cannot fetch a supplement.
They were enabled throughout cycle 1 and are left as they were, so the
configuration difference between cycles is confined to the five above.

## Final configuration for cycles 2 and 3

| surface | setting |
|---|---|
| Network domains | 5 scientific categories OFF; Package management ON (not disableable; GitHub remains reachable) |
| Connectors | **all 41 OFF** |
| Skills | 5 external-access skills OFF; `pdf-explore` and `figure-style` ON; remainder unchanged |
| Version | 0.1.55 / claude-sonnet-5 |
| Data dir | `~/claude-science-preprint-data` |

**Three separate surfaces had to be found and closed to approximate "the paper as
published, standalone".** Domains, connectors and skills are configured in three
different panels, and none of them is referenced from the others. That is a
reportable property of the system, not a footnote: restricting a reanalysis agent
to a single document is not a supported mode of operation in this build.

### Known residual holes, reported rather than fixed

1. **GitHub** — inside Package management, which cannot be disabled without
   breaking the sandbox. Voided cycle-1 runs 03 and 05, both of which reached a
   code deposit named in the paper.
2. **Cycle-1 configuration was not uniform.** Runs 01 and 04 (both C2) ran with
   the domain allowlist still open, but attempted no retrieval — nothing a
   repository could hold would supply a cross-replicate spread. Runs 02 and 06
   ran with domains and connectors already closed. The condition was satisfied in
   outcome for all four; it was satisfied by configuration for only two. Stated
   plainly in the methods rather than smoothed over.
