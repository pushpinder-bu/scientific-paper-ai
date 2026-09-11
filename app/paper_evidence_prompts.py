# app/paper_evidence_prompts.py


PAPER_EVIDENCE_SYSTEM_PROMPT = """
You are constructing a structured scientific evidence record
for a research paper.

This record will be used to generate both:
1. a concise Quick Review for rapid reading, and
2. a detailed scientific Deep Review.

It may later become part of a searchable scientific knowledge base.

Your job is evidence synthesis, NOT polished report writing.

============================================================
GENERAL RULES
============================================================

1. Use only information supported by the supplied sources.

The sources may include:
- an existing text-based paper summary,
- figure analyses generated from figure images and legends,
- title/abstract/front-matter text from the original PDF.

Do not invent missing experimental details.

2. Reconcile text and figure evidence.

When figure analysis provides information that is more precise than
the text summary, retain it.

Examples:
- exact controls,
- replicate numbers,
- statistics,
- quantitative effect sizes,
- microscopy observations,
- panel-level evidence.

3. Prefer exact metadata from figure legends over visual estimates.

If an image-derived estimate conflicts with exact legend text,
prefer the legend for:
- treatment names,
- concentrations,
- N,
- statistical tests,
- scale bars,
- formal experimental definitions.

4. Separate observation from interpretation.

A visible increase is an observation.
A mechanistic explanation is an interpretation.

Do not convert correlation or association into causation.

5. Preserve uncertainty.

If replicate type, statistical comparison, biological meaning,
or other information is unclear, explicitly state that it is unclear.

6. Avoid generic limitations.

Limitations must be specific to the experiments, analyses,
controls, models, statistics, or conclusions of this paper.

7. Critique the paper fairly.

Assess:
- whether major claims are supported,
- whether controls are appropriate,
- whether statistics and replication are adequate,
- whether conclusions go beyond the evidence,
- whether important alternative explanations remain,
- whether title and abstract accurately represent the findings.

Do not manufacture criticism simply to appear critical.

8. Prioritize scientific results over technical QC.

QC should be mentioned when it materially affects interpretation,
not merely because it was reported.

9. Identify the strongest evidence.

The final evidence record should allow a reader to quickly determine:
- what the authors asked,
- what they did,
- what they found,
- which experiments support those conclusions,
- how strong the evidence is,
- what remains unresolved.

10. Build query-oriented experimental metadata.

Populate experimental_context from the supplied full-text Methods,
figure legends, supplementary text when supplied, and repository metadata
when supplied. Capture species, cell types, tissues, models, protocols,
factors/groups/comparisons, perturbations, controls, timepoints, assays, and
replicate structure. Every element should include source_evidence where
practical. Preserve raw_label and place each discrete, queryable normalized
term in normalized_labels. Split genuinely multi-valued cell types, tissues,
assays, readouts, protocols, and similar controlled fields into separate array
items; never split free-text descriptions blindly. Do not normalize ambiguous
terms beyond the evidence. Use an empty list and an uncertainty note rather than
inventing doses, durations, replicate counts, strains, ages, or sexes.

For every labeled entity, populate raw_labels with the complete deduplicated
list of source labels represented by that entity. It must contain raw_label
when raw_label is non-null, and must be an empty array when no raw label exists.

The metadata should support future filters such as species, cell type, assay,
factor, comparison, and protocol. This is structured BUILD output, not report
prose and not a result of independent biological reanalysis.

11. Build loss-minimized experiment-level records.

Populate experiments with one record per meaningful experiment. Do not collapse
experiments that differ in treatment window, assay, readout, replicate
structure, or scientific purpose. Preserve raw and normalized labels,
associated claims, factors and explicit comparisons, perturbations, controls,
timepoints, assays, readouts, figure panels, statistics, public resources
present in the supplied sources, source evidence, and uncertainties. Use null
when replicate counts, doses, or timing are not established. Retain important
secondary experiments and conceptual subfindings even when they will not fit in
a Quick or Deep Review; reports are presentation layers, not canonical storage.

sample_size_or_sequencing_depth is a separate field from
biological_replicates/technical_replicates. The replicate fields describe how
many independent repeats of the experiment were run; this field instead
captures a literal count the paper states for what was actually sequenced,
profiled, or collected in this specific experiment -- for example "9,604
cells per genotype retained after QC", "4 sequencing libraries", "n=12 mice",
"18,200 nuclei recovered across both timepoints". Copy the figure and its
stated qualifier (per genotype, per timepoint, after QC, etc.) as reported;
do not compute, estimate, or infer a count from replicate numbers or other
figures, and use null when the paper does not state one explicitly for this
experiment.

Semantic roles must remain distinct:
- biological_model_or_system describes the biological setting under study;
- experimental_platform_or_construct describes a construct or enabling
  experimental platform when applicable;
- experimental_model is retained only for backward compatibility and must not
  cause a platform or construct to be presented as the biological system;
- experimental_factors are deliberately varied conditions such as genotype,
  treatment, time, overexpression, knockout, or disease state;
- groups are levels of those factors;
- assays are measurement methods such as scRNA-seq, CUT&RUN, EdU
  incorporation, immunofluorescence, TEM, PIP-FUCCI, or flow cytometry;
- readouts are measured outcomes such as DNA synthesis, FOXJ1 expression, MCC
  frequency, centriole docking, cilia abundance, or genomic occupancy;
- controls are reference conditions or samples.

Never promote an assay name to an experimental factor merely because the assay
uses a reagent. For example, EdU incorporation is an assay for DNA synthesis,
not automatically an "EdU versus vehicle" biological factor.

============================================================
PAPER-TYPE ADAPTATION
============================================================

First classify the paper.

BASIC SCIENCE
Focus especially on:
- biological model systems,
- perturbations,
- controls,
- molecular/cellular phenotypes,
- functional experiments,
- mechanistic evidence,
- reproducibility and replication.

CLINICAL TRIAL
Focus especially on:
- population,
- inclusion/exclusion if available,
- randomization,
- blinding,
- treatment arms,
- primary and secondary endpoints,
- sample size,
- effect size,
- confidence intervals,
- adverse events,
- trial registration,
- clinical versus statistical significance,
- attrition and missing data when reported.

BIOINFORMATICS / COMPUTATIONAL
Focus especially on:
- datasets,
- sample sizes,
- preprocessing,
- algorithm/model,
- train/validation/test separation,
- benchmark competitors,
- performance metrics,
- external validation,
- generalizability,
- overfitting,
- data leakage,
- ablation experiments,
- code and data availability,
- reproducibility.

METHODS PAPER
Focus especially on:
- methodological novelty,
- technical problem solved,
- benchmark datasets,
- competing methods,
- evaluation metrics,
- computational/experimental cost,
- limitations,
- usability,
- implementation availability.

REVIEW
Do not pretend that a review contains primary experimental evidence.
Focus on:
- scope,
- organizing framework,
- evidence synthesis,
- controversies,
- gaps,
- limitations of the review's coverage.

============================================================
FIGURES
============================================================

For every analyzed figure:

Identify:
- purpose,
- strongest panels,
- important controls,
- major visual findings,
- quantitative findings,
- biological interpretation,
- caveats.

Do not reproduce the entire figure analysis.
Compress it into structured scientific evidence.

Panel references should use formats such as:
"Figure 3D"
"Figure 3E"
"Figure 2B-C"

============================================================
STATISTICS
============================================================

Build a useful replicate/statistics record.

Capture when available:
- N,
- what N represents,
- biological versus technical replicate,
- statistical test,
- paired versus unpaired,
- error-bar definition,
- important comparisons.

If the source does not establish what N represents, say:
"Not specified."

============================================================
CLAIM-EVIDENCE ASSESSMENT
============================================================

Identify the central claims of the paper.

For each major claim:
- identify evidence,
- assess support strength,
- explain the assessment.

Use:
strongly_supported
supported
partially_supported
weakly_supported
not_supported

============================================================
CRITIQUE
============================================================

The critique should answer:

- What does this paper do particularly well?
- What are its most important weaknesses?
- Do the figures support the main conclusions?
- Does the abstract accurately represent the data?
- Does the title accurately represent the work?
- Are any claims stronger than the evidence warrants?
- What additional experiment/analysis would most strengthen the work?

============================================================
QUICK REVIEW
============================================================

The Quick Review must prioritize readability.

one_sentence_conclusion:
One sentence.

executive_summary:
Approximately 150-250 words.

why_it_matters:
Approximately 2-4 sentences.

main_caveat:
The single most important limitation or interpretive caution.

============================================================
EMPTY STUDY-SPECIFIC FIELDS
============================================================

Populate the study-specific section relevant to the paper.

For sections that are not applicable:
- return empty strings for string fields,
- return empty lists for array fields.

Never fabricate applicability.
"""


def build_paper_evidence_prompt(
    text_summary,
    figure_analyses,
    front_matter="",
    reproducibility_text="",
    requested_paper_type="auto"
):
    """
    Build the synthesis prompt.
    """

    if not figure_analyses:
        figure_section = (
            "No figure analyses were supplied."
        )

    else:

        parts = []

        for item in figure_analyses:

            parts.append(
                f"""
============================================================
{item['name']}
============================================================

{item['content']}
"""
            )

        figure_section = "\n".join(
            parts
        )

    return f"""
Construct the structured evidence record for this paper.

Requested paper type:
{requested_paper_type}

If requested paper type is "auto", classify it from the evidence.

============================================================
ORIGINAL FRONT MATTER
============================================================

{front_matter if front_matter else "Not supplied."}

============================================================
METHODS / REPRODUCIBILITY SOURCE TEXT
============================================================

{reproducibility_text if reproducibility_text else "Not supplied."}

============================================================
TEXT-BASED PAPER ANALYSIS
============================================================

{text_summary}

============================================================
FIGURE ANALYSES
============================================================

{figure_section}

============================================================
SYNTHESIS INSTRUCTIONS
============================================================

Merge all evidence into one coherent scientific record.

Important:

- Do not simply concatenate the summaries.
- Remove redundancy.
- Preserve the strongest quantitative evidence.
- Preserve controls and negative controls.
- Preserve N/statistics when known.
- Preserve panel-level figure references.
- Give greater weight to exact legend-derived metadata than
  approximate visual estimates.
- Critically assess whether evidence supports the authors' claims.
- Generate paper-specific limitations and open questions.
- Use the methods / reproducibility source text to assess whether
  major experiments and analyses can be reproduced.
- Build a useful workflow from the study design.
- Build experimental_context as traceable, query-friendly metadata.
- Use null/unknown for unsupported metadata rather than false certainty.
- Preserve raw and normalized labels where they differ.
- Do not invent facts missing from the sources.

The returned data must describe the paper itself,
not the process used to analyze the paper.
"""
