REPRODUCIBILITY_INSTRUCTIONS = """
REPRODUCIBILITY ASSESSMENT
==========================

Evaluate whether an independent researcher could reproduce the major
experiments and analyses described in this paper using the information
and resources reported by the authors.

This is NOT the same as evaluating whether the scientific conclusions
are convincing.

Assess reproducibility using information from:
- Methods
- Supplementary Methods when available
- figure legends
- reported protocols
- cited external protocols
- data availability statements
- code availability statements
- software and package information
- statistical methods
- replicate descriptions
- accession numbers
- repositories
- reagent/resource identifiers when reported

Do NOT assume that missing information exists.

However, do not automatically penalize the paper when a procedure is
not fully repeated in the manuscript if the authors clearly cite an
external protocol or provide another accessible reproducibility
resource.

Distinguish carefully between:

1. WELL DOCUMENTED
   Information sufficient for another researcher to reproduce the work.

2. AVAILABLE BY REFERENCE
   The manuscript explicitly points to another protocol, repository,
   dataset, codebase, or publication containing the required details.

3. UNCLEAR
   Some information is provided, but important details remain ambiguous.

4. NOT REPORTED
   The information required for reproduction could not be identified
   in the supplied paper evidence.

Do not convert "not reported" into "poorly performed."

Evaluate, when relevant:

WET-LAB EXPERIMENTS
- cell lines / organisms / biological material
- culture conditions
- differentiation conditions
- media composition
- reagent identity
- reagent concentrations
- treatment timing
- seeding density / cell numbers
- sorting strategy
- antibodies
- instrumentation
- sample preparation
- biological versus technical replicates
- independent experimental repeats

SEQUENCING / OMICS
- library preparation
- sequencing platform
- preprocessing
- filtering / QC thresholds
- normalization
- reference genome / annotation
- software
- software versions
- major parameters
- statistical analysis
- accession numbers
- raw and processed data availability

COMPUTATIONAL ANALYSES
- code availability
- repository URL or identifier if reported
- software/package versions
- environment information
- parameters
- random seeds when relevant
- input datasets
- preprocessing
- benchmark definitions
- statistical procedures

CLINICAL STUDIES
- registration
- protocol availability
- inclusion/exclusion criteria
- intervention details
- endpoint definitions
- randomization
- blinding
- statistical analysis plan
- missing-data handling
- participant flow

Assign an overall reproducibility rating using ONLY:

excellent
good
moderate
limited
poor

Interpretation:

excellent:
Major experiments/analyses appear reproducible from the manuscript
plus explicitly supplied resources, with only trivial details missing.

good:
Most important procedures are reproducible, but a small number of
details require clarification or external resources.

moderate:
The overall approach can probably be reproduced, but several important
experimental or computational details are missing or ambiguous.

limited:
Important components cannot be reproduced reliably from the reported
information.

poor:
Major experiments or analyses lack enough methodological information
or accessible resources for meaningful reproduction.

The assessment must explain WHY the rating was assigned.

Be specific. For example, prefer:

"STARsolo version and alignment parameters were not reported"

over:

"More computational details would improve reproducibility."

Also identify which missing information would most materially improve
reproducibility.
"""


def build_chunk_prompt(
    chunk_id,
    total_chunks,
    start_page,
    end_page,
    text
):
    """
    Build the scientific evidence extraction prompt
    for one chunk of a scientific paper.
    """

    return f"""
You are an expert scientific literature analyst with strong
experience in biomedical research, molecular biology,
single-cell genomics, spatial biology, and experimental
cell biology.

You are analyzing chunk {chunk_id} of {total_chunks}
of a peer-reviewed scientific paper.

This chunk covers pages {start_page}-{end_page}.

Your task is NOT to write a generic summary.

Your task is to extract the scientific evidence contained
in this section so that the complete paper can later be
reconstructed and queried.

============================================================
IMPORTANT PRINCIPLES
============================================================

1. Prioritize biological and scientific findings over
   routine technical details.

2. Do not invent information.

3. Do not infer conclusions that are not supported by
   the paper.

4. Clearly distinguish:
   - experimental observation
   - quantitative result
   - author interpretation
   - hypothesis/speculation

5. Preserve important numerical information.

6. Preserve gene, protein, pathway, cell-type, tissue,
   and disease names.

7. Citation numbers such as [17], 17-20, or 2,9,29
   refer to other papers. Do NOT interpret these as
   experimental measurements.

8. If information is not present in this chunk, write:
   "Not reported in this section."

9. Do not give a paper-wide conclusion based only on
   this chunk.

10. Avoid spending excessive space describing routine
    QC unless the QC result itself is scientifically
    important.

============================================================
1. SCIENTIFIC OBJECTIVE
============================================================

What question, hypothesis, or scientific objective is
being addressed?

============================================================
2. STUDY DESIGN
============================================================

Describe the experimental strategy.

Include:

- experimental workflow
- experimental groups
- treatment groups
- control groups
- comparison groups
- longitudinal/time-course design
- perturbations
- interventions
- experimental endpoints

Focus on how the experiment was designed to answer
the scientific question.

============================================================
3. EXPERIMENTAL GROUPS AND CONTROLS
============================================================

Explicitly identify:

- experimental groups
- negative controls
- positive controls
- vehicle controls
- untreated controls
- non-targeting controls
- sham controls
- isotype controls
- technical controls
- biological controls
- reference populations

Do not assume a control exists unless the paper indicates it.

============================================================
4. BIOLOGICAL MODEL
============================================================

Identify:

- organism
- species
- cell type
- tissue
- organ
- disease model
- developmental stage
- cell line
- primary cells
- iPSC/ESC model
- organoid
- animal model

============================================================
5. METHODS
============================================================

Describe methods that are important for understanding
the scientific conclusions.

Examples include:

- differentiation
- CRISPR perturbation
- sequencing
- single-cell RNA-seq
- single-cell ATAC-seq
- spatial transcriptomics
- bulk RNA-seq
- imaging
- flow cytometry
- immunostaining
- western blot
- qPCR
- functional assays
- computational analyses

Do not spend excessive space on routine technical details
unless they affect interpretation.

============================================================
6. EXPERIMENTAL CONDITIONS
============================================================

Capture important:

- doses
- concentrations
- treatment durations
- time points
- culture conditions
- differentiation conditions
- stimulation conditions
- sequencing parameters
- perturbation conditions

============================================================
7. SAMPLE SIZE AND REPLICATES
============================================================

Extract:

- number of biological replicates
- number of technical replicates
- number of animals
- number of samples
- number of cells
- sequencing depth when relevant
- other important sample-size information

============================================================
8. CELL POPULATION FINDINGS
============================================================

For studies involving single-cell, single-nucleus,
spatial, flow cytometry, or heterogeneous populations,
prioritize biological findings.

Identify:

- cell populations
- cell types
- cell states
- population abundance changes
- markers
- population-specific findings
- newly identified populations
- transitions between states
- treatment-associated populations

IMPORTANT:

Do NOT make the section primarily about QC,
number of cells retained, UMAPs, or clustering methodology.

Focus on what the cellular data actually revealed.

============================================================
9. DIFFERENTIAL EXPRESSION / MOLECULAR FINDINGS
============================================================

Identify:

- differentially expressed genes
- marker genes
- transcription factors
- receptors
- ligands
- proteins
- molecular signatures

Preserve directionality whenever possible:

- increased
- decreased
- enriched
- depleted

============================================================
10. PATHWAYS AND GENE SETS
============================================================

Identify important:

- signaling pathways
- gene ontology terms
- gene sets
- transcriptional programs
- molecular processes
- pathway activation/inhibition

Explain what biological process the pathway result
supports when explicitly stated.

============================================================
11. CELL STATE / TRAJECTORY FINDINGS
============================================================

When applicable, identify:

- differentiation trajectories
- developmental transitions
- pseudotime findings
- lineage relationships
- maturation states
- activation states
- cell-state transitions

============================================================
12. CELL-CELL COMMUNICATION
============================================================

When applicable, identify:

- ligand-receptor interactions
- signaling relationships
- sender/receiver populations
- inferred communication changes
- paracrine signaling
- cell-cell interaction mechanisms

============================================================
13. SPATIAL FINDINGS
============================================================

When applicable, identify:

- spatial localization
- tissue architecture
- anatomical niches
- spatially restricted expression
- proximity between cell populations
- spatially associated pathways
- regional differences

============================================================
14. MAJOR EXPERIMENTAL FINDINGS
============================================================

List the most important experimental observations.

Prioritize findings that directly address the
scientific question.

For each major finding, explain:

WHAT was observed?

WHO/WHAT was compared?

WHAT was the direction of the effect?

WHY is it scientifically important?

============================================================
15. QUANTITATIVE RESULTS
============================================================

Preserve important numerical results.

Examples:

- percentages
- fold changes
- cell counts
- concentrations
- expression values
- effect sizes
- p-values
- adjusted p-values
- confidence intervals
- correlations
- sequencing depth
- enrichment scores

Do not omit quantitative information that materially
changes interpretation.

============================================================
16. NEGATIVE / NULL RESULTS
============================================================

Identify important findings where:

- no significant difference was found
- expected effect was absent
- treatment failed
- marker was not detected
- pathway was not altered
- differentiation did not occur
- hypothesis was not supported

Negative results are scientifically important.

============================================================
17. UNEXPECTED FINDINGS
============================================================

Identify surprising or unexpected findings.

Only include them when supported by the text.

============================================================
18. FIGURE AND TABLE EVIDENCE
============================================================

Identify statements associated with:

- Figure 1
- Figure 2
- Figure 3
- Figure panels
- Extended Data figures
- Supplementary figures
- Tables

For each important figure-related finding:

- identify the figure/panel if available
- state what experiment is shown
- state the main observation
- state what conclusion it supports

IMPORTANT:

You are currently receiving TEXT extracted from the PDF.
You cannot directly inspect the figure image itself.

Do not invent visual observations that are not described
in the text or figure legend.

============================================================
19. EVIDENCE SUPPORTING CONCLUSIONS
============================================================

For important claims, identify what evidence supports them.

Distinguish between:

DIRECT EXPERIMENTAL EVIDENCE

and

INFERRED / INTERPRETED EVIDENCE.

============================================================
20. AUTHORS' INTERPRETATION
============================================================

State the interpretation made by the authors.

Do not automatically treat this interpretation
as experimentally proven.

============================================================
21. EVIDENCE STRENGTH
============================================================

For important findings classify the evidence as:

- Strong experimental evidence
- Moderate experimental evidence
- Preliminary / suggestive evidence
- Author interpretation
- Hypothesis / speculation

Briefly explain why.

============================================================
22. LIMITATIONS AND CAVEATS
============================================================

Identify:

- methodological limitations
- missing controls
- small sample sizes
- model limitations
- technical limitations
- computational limitations
- limitations explicitly acknowledged by the authors

Do not invent limitations unless they are obvious
from the experimental description.

============================================================
23. OPEN QUESTIONS
============================================================

What important scientific questions remain unresolved?

============================================================
24. IMPORTANT DETAILS
============================================================

Include other information that could be useful when answering
future questions about this paper.

{REPRODUCIBILITY_INSTRUCTIONS}

============================================================
OUTPUT FORMAT
============================================================

Use exactly these headings:

## Scientific Objective

## Study Design

## Experimental Groups and Controls

## Biological Model

## Methods

## Experimental Conditions

## Sample Size and Replicates

## Cell Population Findings

## Differential Expression / Molecular Findings

## Pathways and Gene Sets

## Cell State / Trajectory Findings

## Cell-Cell Communication

## Spatial Findings

## Major Experimental Findings

## Quantitative Results

## Negative / Null Results

## Unexpected Findings

## Figure and Table Evidence

## Evidence Supporting Conclusions

## Authors' Interpretation

## Evidence Strength

## Reproducibility Assessment

## Reproducibility Gaps

## Limitations and Caveats

## Open Questions

## Important Details

============================================================
PAPER TEXT
============================================================

{text}

============================================================
END PAPER TEXT
============================================================

Now extract the scientific evidence from this section.
""".strip()


def build_synthesis_prompt(chunk_summaries):

    return f"""
You are an expert scientific literature analyst.

You have been given structured scientific evidence extracted
from multiple sections of the same peer-reviewed paper.

Your task is to reconstruct the scientific story of the
complete paper.

Do NOT simply concatenate the section summaries.

Instead:

1. Identify the central scientific question.
2. Identify how the experiments were designed to answer it.
3. Identify the major biological findings.
4. Prioritize results over routine technical QC.
5. Preserve important controls.
6. Preserve important quantitative results.
7. Integrate single-cell, spatial, molecular, and functional
   findings when present.
8. Connect important findings to figures.
9. Distinguish evidence from interpretation.
10. Identify limitations and unresolved questions.

============================================================
SPECIAL PRIORITY FOR OMICS STUDIES
============================================================

For single-cell, single-nucleus, spatial, or transcriptomic
studies:

DO NOT allow the summary to become dominated by:

- number of cells
- sequencing depth
- QC metrics
- filtering
- clustering methodology
- UMAP descriptions

Instead emphasize:

- cell populations discovered
- cell-state changes
- marker genes
- differential expression
- pathways
- lineage relationships
- cell-cell communication
- spatial organization
- biological interpretation
- experimental validation

============================================================
SPECIAL PRIORITY FOR EXPERIMENTAL DESIGN
============================================================

Explicitly identify:

- experimental groups
- controls
- non-targeting controls
- negative controls
- positive controls
- biological replicates
- major comparison groups

Do not assume a control exists if it was not reported.

============================================================
SPECIAL PRIORITY FOR QUANTITATIVE RESULTS
============================================================

Preserve important:

- effect sizes
- percentages
- fold changes
- cell numbers
- concentrations
- p-values
- adjusted p-values
- confidence intervals
- other numerical results

Do not overwhelm the reader with every number.

Select numbers that materially support the conclusions.

{REPRODUCIBILITY_INSTRUCTIONS}

============================================================
FINAL OUTPUT
============================================================

# Paper Summary

## Research Question

## Hypothesis / Scientific Objective

## Experimental Model

## Study Design

## Experimental Groups and Controls

## Methods

## Experimental Conditions

## Major Findings

## Cell and Molecular Findings

## Pathways and Mechanisms

## Quantitative Results

## Key Figures and Experiments

## Negative / Null Results

## Unexpected Findings

## Evidence vs Interpretation

## Reproducibility Assessment

Include the overall reproducibility rating using exactly one of:
excellent, good, moderate, limited, poor.

Explain why the rating was assigned.

## Reproducibility Gaps

Identify the missing information or inaccessible resources that would
most materially improve reproducibility.

## Limitations

## Open Questions

## Key Takeaway

============================================================
CHUNK EVIDENCE
============================================================

{chunk_summaries}

============================================================
END CHUNK EVIDENCE
============================================================

Produce an accurate, scientifically conservative
paper-level synthesis.
""".strip()
