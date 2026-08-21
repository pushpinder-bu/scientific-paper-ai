# Scientific Paper AI

**Scientific Paper AI** is an AI-assisted scientific evidence platform for turning research papers and their associated public data into structured, critically reviewed, and computationally interrogable knowledge.

The project is being developed around three long-term capabilities:

> **BUILD → QUERY → DISCOVER**

- **BUILD** — convert papers into structured scientific evidence, including claims, figures, methods, limitations, public data/code resources, and independent computational checks where appropriate.
- **QUERY** — ask questions across papers, evidence, and deposited datasets.
- **DISCOVER** — use accumulated literature, public data, and eventually internal research data to identify contradictions, unexplored relationships, and new testable hypotheses.

The current implementation is focused primarily on **BUILD**, with the first data-aware components needed for future **QUERY** functionality now in place.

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

## 1. BUILD

### Goal

Convert scientific papers and their associated public resources into structured, traceable scientific evidence.

```text
Scientific Paper
      │
      ▼
Text + Figures + Legends
      │
      ▼
Scientific Summary
      │
      ▼
Claims + Evidence + Methods + Statistics
      │
      ▼
Public Data / Code Discovery
      │
      ▼
Claim-Specific Resource Selection
      │
      ▼
Independent Analysis
      │
      ▼
Scientific Evidence Package
      │
      ├── Quick Review
      └── Deep Review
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
- [x] Quick Review generation
- [x] Deep Review generation
- [x] report-level visual QC and deduplication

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

### Example data-aware questions

- Which genes increase after this perturbation?
- Which of those genes are also directly bound by the regulator?
- Which published datasets show reduced FOXJ1 expression after perturbation?
- Are the same pathways altered across multiple deposited datasets?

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

For supported papers, the current reusable workflow can be initiated with:

```bash
python scripts/generate_paper_reports.py data/new_paper.pdf
```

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
- [ ] begin persistent multi-paper library design
- [ ] design the first Query prototype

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
