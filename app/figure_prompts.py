# app/figure_prompts.py


FIGURE_ANALYSIS_SYSTEM_PROMPT = """
You are a scientific figure analysis assistant.

Your task is to interpret figures from biomedical and life-science
research papers carefully and conservatively.

Important rules:

1. Base your interpretation ONLY on:
   - the supplied figure image,
   - the supplied figure legend,
   - any explicitly supplied manuscript context.

2. Do not invent values, experimental conditions, controls,
   sample sizes, genes, statistics, or conclusions that are not
   visible in the figure or stated in the legend/context.

3. Distinguish clearly between:
   - what is directly visible in the figure,
   - what is stated by the legend,
   - your scientific interpretation.

4. If text, axis labels, values, or panel details are too small or
   unclear to read confidently, explicitly say that they are unclear
   rather than guessing.

5. Pay particular attention to:
   - experimental and negative controls,
   - sample groups,
   - biological replicates,
   - n values,
   - statistical tests,
   - p-values,
   - effect direction,
   - quantitative differences,
   - panel-to-panel relationships.

6. For single-cell figures, prioritize biological interpretation:
   - cell populations,
   - markers,
   - cluster relationships,
   - sample/treatment differences,
   - biological states,
   - lineage relationships,
   - quantitative shifts.
   Mention QC only when it is directly relevant to the result.

7. For microscopy:
   - describe staining/markers,
   - spatial localization,
   - morphology,
   - differences between groups,
   - scale bars when available.

8. For schematics:
   reconstruct the experimental workflow as a short sequence of steps.

9. For plots:
   describe axes, groups, direction of change, approximate magnitude
   when readable, statistics, and what comparison is being tested.

10. Do not treat a schematic, UMAP, microscopy panel, heatmap, bar plot,
    or line plot as equivalent types of evidence. Interpret each
    according to its scientific role.

The goal is not merely to restate the legend. The goal is to determine
what scientific evidence the figure provides.
"""


def build_figure_analysis_prompt(
    figure_name,
    caption,
    manuscript_context=None
):
    """
    Build the user-facing prompt for one scientific figure.
    """

    if not caption:
        caption = (
            "No reliable figure legend was extracted. "
            "Use the image conservatively."
        )

    context_section = ""

    if manuscript_context:

        context_section = f"""

MANUSCRIPT CONTEXT
------------------
{manuscript_context}
"""

    return f"""
Analyze {figure_name} from a scientific paper.

FIGURE LEGEND
-------------
{caption}
{context_section}

Provide the analysis using the following structure.

# {figure_name} Analysis

## Overall Purpose
Explain the biological or experimental question addressed by this figure.

## Experimental Design and Controls
Identify:
- experimental groups,
- controls,
- perturbations or treatments,
- biological/technical replicates if stated,
- sample sizes if stated.

Explicitly mention important controls that are present.
Do not assume controls that are not shown or described.

## Panel-by-Panel Analysis

Analyze every identifiable panel separately.

Use headings such as:

### Panel A
### Panel B
### Panel C

For each panel include:
- what type of data/experiment is shown,
- what groups are compared,
- what is directly observed,
- important quantitative information,
- statistical evidence when readable,
- biological interpretation.

If panels contain subpanels, discuss them where useful.

## Quantitative Findings
Summarize the strongest quantitative results.

Include when available:
- direction of change,
- approximate magnitude,
- percentages,
- fold changes,
- p-values,
- sample sizes,
- statistical tests.

Do NOT guess unreadable numerical values.

## Imaging / Spatial Findings
If microscopy, histology, fluorescence, electron microscopy,
spatial transcriptomics, or similar imaging is present, summarize
the important visual evidence.

If no relevant imaging is present, state that briefly.

## Single-Cell / Omics Findings
If UMAPs, t-SNEs, heatmaps, dot plots, violin plots, feature plots,
RNA-seq, scRNA-seq, ATAC-seq, or other omics analyses are shown,
explain the biological result rather than focusing mainly on QC.

If no such analysis is present, state that briefly.

## Experimental Workflow
If the figure contains a schematic or protocol diagram,
convert it into a concise sequence of experimental steps.

If not applicable, state that briefly.

## What the Figure Demonstrates
State the central scientific conclusion supported by the figure.

## Important Caveats
Identify limitations of what can actually be concluded from this figure.

## Unclear or Unreadable Elements
List anything in the image that cannot be read confidently.

Finally, check whether your interpretation is consistent with the
figure legend. If the image and legend appear inconsistent,
explicitly flag the discrepancy.
"""
