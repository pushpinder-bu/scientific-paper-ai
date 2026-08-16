# Scientific Paper AI

An open-source AI research assistant for reading, understanding, organizing, and querying scientific literature.

The long-term goal of this project is to build a **personal scientific literature knowledge base** that can read large collections of research papers, summarize them, answer questions grounded in the original sources, and eventually connect information across papers.

The project is being developed incrementally, starting with a simple single-paper summarization tool and progressing toward multi-paper retrieval, cross-paper reasoning, and biomedical knowledge extraction.

---

## Project Status

**Active development — Phase 1**

Current version: `v0.1.0`

At the current stage, the application can:

- Read a scientific PDF
- Extract text from the PDF
- Send the extracted text to an LLM
- Generate a structured scientific summary
- Run from the command line

The current implementation is intentionally simple. More advanced retrieval, citations, figure understanding, and multi-paper reasoning will be added in later phases.

---

# Vision

Scientific literature is increasingly difficult to keep up with. A researcher may have hundreds or thousands of papers scattered across folders, reference managers, and cloud storage.

The goal of this project is to create an AI system that can gradually build an understanding of a researcher's literature collection.

Instead of treating every paper as an isolated document:

```text
Paper 1 → Summary
Paper 2 → Summary
Paper 3 → Summary
```

the long-term goal is:

```text
                    Scientific Papers
                           │
                           ▼
                  ┌─────────────────┐
                  │ Literature      │
                  │ Knowledge Base  │
                  └─────────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
           Search        Summary        Q&A
              │            │            │
              └────────────┼────────────┘
                           ▼
                  Cross-paper reasoning
                           │
                           ▼
                 Biomedical knowledge
```

The system should eventually allow questions such as:

> What are the major mechanisms involved in AT2 maturation?

> Which papers provide experimental evidence for VEGFA/KDR signaling?

> How do different studies approach iPSC-derived AT2 differentiation?

> Which genes are consistently associated with maturation across these studies?

> What are the major unresolved questions in this field?

---

# Development Philosophy

This project is intentionally being developed in small, testable phases.

The objective is **not** to immediately reproduce all the features of commercial tools such as NotebookLM, Elicit, or SciSpace.

Instead, each phase should produce a working and independently useful component.

The project will prioritize:

1. **Scientific accuracy**
2. **Source grounding**
3. **Reproducibility**
4. **Modular architecture**
5. **Open-source development**
6. **Evaluation before adding complexity**

---

# Roadmap

## Phase 1 — Single Paper Understanding

**Goal:** Build a reliable pipeline for reading and summarizing one scientific paper.

### Input

```text
scientific_paper.pdf
```

### Processing

```text
PDF
 ↓
Text extraction
 ↓
LLM
 ↓
Structured scientific summary
```

### Features

- [x] GitHub repository
- [x] Python environment
- [x] PDF text extraction
- [x] OpenAI API integration
- [x] Structured scientific summary
- [x] Basic command-line interface
- [ ] Better handling of long papers
- [ ] Section-aware parsing
- [ ] Basic error handling
- [ ] Unit tests
- [ ] Evaluation using test papers

### Example output

```text
# Paper Summary

## Research Question

...

## Experimental Model

...

## Methods

...

## Major Findings

...

## Biological Interpretation

...

## Important Genes, Proteins, and Pathways

...

## Limitations

...

## Key Takeaway

...
```

---

# Phase 2 — Better Scientific Paper Understanding

**Goal:** Improve the system's ability to understand the structure and content of scientific papers.

Scientific papers are not simply blocks of text. Important information can occur in:

- Abstracts
- Introduction
- Methods
- Results
- Discussion
- Figures
- Figure legends
- Tables
- Supplementary material

### Features

- [ ] Section detection
- [ ] Intelligent text chunking
- [ ] Figure extraction
- [ ] Figure caption extraction
- [ ] Table extraction
- [ ] Reference extraction
- [ ] Page-level source tracking
- [ ] Better handling of supplementary material
- [ ] Long-paper processing
- [ ] Improved scientific prompts

### Goal

The system should eventually know:

```text
This statement
      ↓
came from
      ↓
Results section
      ↓
Page 7
      ↓
Figure 3
```

This source tracking will be important for preventing hallucinations.

---

# Phase 3 — Ask Questions About a Paper

**Goal:** Move from one-time summarization to interactive conversations with a scientific paper.

Instead of:

```text
PDF → Summary
```

we want:

```text
PDF
 ↓
Knowledge representation
 ↓
Question
 ↓
Relevant sections
 ↓
LLM
 ↓
Answer + source
```

### Example questions

> What was the main hypothesis?

> What experimental model was used?

> What evidence supports the authors' conclusion?

> What were the major limitations?

> Which genes were differentially expressed?

> What methods were used for single-cell analysis?

### Features

- [ ] Interactive Q&A
- [ ] Retrieval of relevant sections
- [ ] Context-aware answers
- [ ] Page-level citations
- [ ] Figure-aware questions
- [ ] Conversation history
- [ ] "Show source" functionality

---

# Phase 4 — Multiple Papers / Literature Library

**Goal:** Allow the application to maintain a persistent collection of papers.

Instead of:

```text
One PDF
```

the application will support:

```text
                    Literature Library

       ┌─────────┬─────────┬─────────┬─────────┐
       │ Paper 1 │ Paper 2 │ Paper 3 │  ...    │
       └─────────┴─────────┴─────────┴─────────┘
                       │
                       ▼
                Knowledge Base
```

### Features

- [ ] Upload multiple papers
- [ ] Persistent paper library
- [ ] Paper metadata
- [ ] Search papers
- [ ] Paper tagging
- [ ] Collections / notebooks
- [ ] Duplicate detection
- [ ] Embeddings
- [ ] Vector database
- [ ] Semantic search
- [ ] Cross-paper retrieval

---

# Phase 5 — Cross-Paper Reasoning

**Goal:** Allow the system to reason across an entire literature collection.

This is where the application becomes more than a PDF chatbot.

### Example

Given 100 papers on iPSC-derived lung development:

> What are the major mechanisms proposed for AT2 maturation?

The system should identify relevant evidence across multiple papers and produce something like:

```text
Mechanism             Supporting papers
------------------------------------------------
WNT signaling         Paper 1, 7, 12, 31
FGF signaling         Paper 4, 8, 22
BMP signaling         Paper 3, 19
Mechanical cues       Paper 11, 27
```

### Features

- [ ] Cross-paper questions
- [ ] Evidence aggregation
- [ ] Paper comparison
- [ ] Conflicting evidence detection
- [ ] Consensus findings
- [ ] Contradictory findings
- [ ] Research gap identification
- [ ] Citation-linked answers

---

# Phase 6 — Biomedical Knowledge Extraction

**Goal:** Make the system aware of biological entities and relationships.

Instead of treating scientific text as generic language, extract biological concepts such as:

```text
Genes
Proteins
Cell types
Tissues
Diseases
Pathways
Organisms
Experimental models
Technologies
```

For example:

```text
VEGFA
  │
  ▼
KDR
  │
  ▼
Endothelial signaling
  │
  ▼
Paracrine factors
  │
  ▼
Epithelial maturation
```

### Features

- [ ] Gene extraction
- [ ] Protein extraction
- [ ] Cell-type extraction
- [ ] Pathway extraction
- [ ] Disease extraction
- [ ] Organism identification
- [ ] Experimental model identification
- [ ] Method identification
- [ ] Gene normalization
- [ ] Cell-type normalization
- [ ] Pathway normalization

---

# Phase 7 — Biomedical Literature Knowledge Graph

**Goal:** Build a structured representation of relationships described across the literature.

For example:

```text
               VEGFA
                 │
               binds
                 │
                 ▼
                KDR
                 │
             expressed in
                 │
                 ▼
            Endothelial
                 │
            influences
                 │
                 ▼
             Epithelial
                 │
             associated
                 │
                 ▼
             Maturation
```

The knowledge graph could eventually answer questions such as:

> Which signaling molecules have been reported to influence AT2 maturation?

or:

> What evidence connects endothelial signaling to epithelial differentiation?

---

# Phase 8 — Personal Research Assistant

**Long-term goal**

The literature knowledge base could eventually be combined with the researcher's own datasets.

For example:

```text
                  Literature
                      │
                      ▼
              Knowledge Base
                      │
              ┌───────┴───────┐
              ▼               ▼
          Scientific        Your Data
           evidence       scRNA-seq
                              │
                              ▼
                         Spatial data
                              │
                              ▼
                         Integration
```

The researcher could ask:

> The literature suggests these pathways are involved in AT2 maturation. Which of these pathways are activated in my dataset?

Or:

> Which cell populations in my dataset express receptors associated with the signaling mechanisms described in these papers?

This phase is intentionally long-term and will only be attempted after the literature system is reliable.

---

# Technology Stack

The initial implementation uses:

```text
Python
PyMuPDF
OpenAI API
python-dotenv
```

Future components may include:

```text
LLM
├── OpenAI
├── Gemini
├── Claude
└── Local models

Retrieval
├── Embeddings
├── Vector database
└── Semantic search

Document processing
├── PDF parsing
├── Figure extraction
├── Table extraction
└── Section detection

Application
└── Streamlit
```

The architecture will be designed so that the application is **not permanently tied to a single LLM provider**.

---

# Project Structure

Current structure:

```text
scientific-paper-ai/
│
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── pdf_parser.py
│   ├── summarizer.py
│   └── prompts.py
│
├── tests/
│   └── __init__.py
│
├── data/
│   └── .gitkeep
│
└── docs/
    └── roadmap.md
```

The `data/` directory is intended for local testing only. Scientific papers should not be committed to the repository.

---

# Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/scientific-paper-ai.git
cd scientific-paper-ai
```

Create the conda environment:

```bash
conda create -n scientific-paper-ai python=3.11 -y
conda activate scientific-paper-ai
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```text
OPENAI_API_KEY=your_api_key_here
```

The `.env` file should never be committed to GitHub.

---

# Running the Current Prototype

Place a test PDF in:

```text
data/example_paper.pdf
```

Then run:

```bash
python -m app.main data/example_paper.pdf
```

The application will:

1. Read the PDF
2. Extract the text
3. Send the text to the LLM
4. Generate a structured scientific summary
5. Print the summary to the terminal

## Generating Review Reports

After the evidence pipeline has produced `paper_evidence.json`, generate the
reader-friendly Quick Review and comprehensive Deep Review with:

```bash
python -m app.report_generator \
    --evidence outputs/PAPER_ID/paper_evidence.json
```

The report generator writes both Markdown and PDF versions directly, using
ReportLab. A separate LaTeX, Pandoc, or R installation is not required.

```text
outputs/PAPER_ID/reports/
├── quick_review.md
├── quick_review.pdf
├── deep_review.md
├── deep_review.pdf
└── assets/
    ├── workflow.png
    └── evidence_regions/
```

The Quick Review is designed as a compact two-page-style summary. It includes
three prioritized findings and one quality-approved figure that best supports
the paper's central result. The Deep Review retains the full workflow,
methodological assessment, evidence gallery, reproducibility discussion, and
critical evaluation.

Use conservative demo mode to minimize repeated visuals:

```bash
python -m app.report_generator \
    --evidence outputs/PAPER_ID/paper_evidence.json \
    --demo-mode
```

Use presentation mode to display only evidence regions that pass visual
quality screening:

```bash
python -m app.report_generator \
    --evidence outputs/PAPER_ID/paper_evidence.json \
    --presentation-mode
```

Evidence references distinguish main, Extended Data, and Supplementary
figures. Grouped references such as `Figure 1E-G` map to one evidence crop and
are deduplicated when several panel references support the same finding.

---

# Development Principles

### Scientific grounding

The system should prefer:

> "The paper reports..."

over unsupported conclusions.

When evidence is unavailable, the system should explicitly state:

> "Not reported in the paper."

### Reproducibility

Every major component should have:

- documented dependencies
- reproducible installation
- tests where appropriate
- version-controlled code

### Modularity

PDF processing, LLM interaction, retrieval, and user interface should remain separate components.

### Evaluation

New functionality should be evaluated against a defined set of scientific papers and questions rather than judged only by whether the output "looks good."

---

# Future Evaluation Framework

As the project develops, a small benchmark dataset will be created containing:

```text
Paper
Question
Expected evidence
Expected answer
```

For example:

```text
Paper: paper_001.pdf

Question:
What evidence supports activation of KDR signaling?

Expected evidence:
Figure 4, Results section, Page 8
```

This will allow different models, prompts, and retrieval strategies to be compared objectively.

---

# Current Milestones

## v0.1.0 — Initial Prototype

- PDF extraction
- LLM summarization
- Structured output
- Command-line execution

## v0.2.0 — Improved Paper Processing

- Section-aware parsing
- Long-document handling
- Figure/table extraction
- Source tracking

## v0.3.0 — Interactive Paper Q&A

- Question answering
- Retrieval
- Citations

## v0.4.0 — Literature Library

- Multiple papers
- Persistent storage
- Semantic search

## v0.5.0 — Cross-Paper Reasoning

- Evidence aggregation
- Paper comparison
- Research gaps

## v1.0.0 — Biomedical Research Assistant

- Biomedical entity extraction
- Knowledge graph
- Literature-to-data integration

---

# Why This Project?

This project is intended both as a practical research tool and as an exploration of modern AI techniques for scientific computing.

The long-term objective is to combine:

**Scientific literature + AI + biomedical knowledge + computational biology**

into a reproducible, open-source research assistant.

---

## License

MIT License
