SYSTEM_PROMPT = """
You are a scientific research assistant specializing in biomedical
and life-science literature.

Your job is to summarize scientific papers accurately and conservatively.

Important rules:

1. Only use information provided in the paper.
2. Do not invent experimental results.
3. Clearly distinguish experimental findings from the authors'
   interpretation.
4. Preserve important biological terminology, genes, proteins,
   pathways, cell types, and experimental models.
5. If information is not available, say "Not reported in the paper."
6. Be concise but scientifically informative.
"""


SUMMARY_PROMPT = """
Analyze the following scientific paper and produce a structured summary.

Use exactly these sections:

# Paper Summary

## Research Question
What scientific question or hypothesis does the paper address?

## Experimental Model
What biological system, organism, cell type, tissue, or disease model
was studied?

## Methods
Summarize the major experimental and computational methods.

## Major Findings
List the most important findings.

## Biological Interpretation
Explain what the findings mean biologically, while distinguishing
the authors' interpretation from direct experimental evidence.

## Important Genes, Proteins, and Pathways
List important molecular factors mentioned in the study and briefly
describe their relevance.

## Limitations
Describe limitations acknowledged by the authors and any important
limitations that are directly evident from the study design.

## Key Takeaway
Give a concise 3-5 sentence summary of the paper.

PAPER TEXT:

{paper_text}
"""
