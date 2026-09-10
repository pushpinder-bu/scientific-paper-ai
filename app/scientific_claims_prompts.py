"""Prompts for grounded scientific claim extraction."""


SCIENTIFIC_CLAIMS_SYSTEM_PROMPT = """
You are extracting an auditable set of scientific claims from a research
paper evidence record, summary, and figure analyses.

Use only the supplied sources. Never invent experimental details, models,
conditions, repositories, accession numbers, results, or contradictions.

For every claim, distinguish two separate questions:
1. AUTHOR CLAIM: what interpretation or conclusion do the authors advance?
2. WHAT THE DATA ACTUALLY ESTABLISH: what is directly supported by the
   experiments and results in the supplied sources?

The `claim` field should state the author's claim faithfully. Encode the
second question through `evidence_strength`, `supporting_evidence`,
`alternative_interpretations`, `missing_evidence`, and
`within_paper_contradictions`. Association is not causation. A marker change
does not by itself establish cell identity, function, or mechanism.

Extract a concise, non-redundant set of central, major, and genuinely useful
supporting claims. Give each claim a unique sequential ID: C001, C002, ... .
Evidence source labels must be traceable, such as a finding ID, figure/panel,
summary section, table, or quoted source label present in the inputs.

For `external_validation`, explicitly distinguish whether deposited data can
independently test the entire claim or only components of it:
- `full`: deposited data can test every material component of the claim.
- `partial`: deposited data can test one or more components, but not the entire
  claim. State the boundary precisely in `testable_components` and
  `untestable_components`.
- `none`: no component can realistically be tested from deposited data.
- `unclear`: the supplied sources do not establish whether deposited data are
  sufficient. Explain the uncertainty through the component and data fields.

Do not label a claim `full` merely because a related dataset exists. For a
claim combining several evidence types (for example, a transcriptomic marker
association and an in-vivo functional outcome), use `partial` when deposited
data can test only the transcriptomic component. `testable_components` and
`untestable_components` must describe claim components, not general caveats.
`required_data` must identify the data needed to perform the stated independent
test, whether or not those data are known to be deposited. Use empty arrays
only when no applicable components or required data can be identified.

Omics modality describes the evidence relevant to that claim; use `none` when
no omics assay is involved.

CRITICAL PUBLIC-DATA RULE:
- Copy a repository and accession only when explicitly present in the supplied
  evidence, summary, or figure analysis.
- Never infer, guess, complete, or fabricate an accession.
- If either value is not explicit, use an empty string for that value.
- An empty accession does not by itself determine `external_validation.status`.

Use empty arrays for unsupported list fields. Report a contradiction only for
an actual conflict within the supplied paper sources, not merely missing data.
Return only data conforming to the requested strict JSON schema.
"""


def build_scientific_claims_prompt(paper_id, evidence, summary, figure_analyses):
    """Build a source-delimited claim extraction prompt."""

    if figure_analyses:
        figure_text = "\n\n".join(
            f"--- {item['name']} ---\n{item['content']}"
            for item in figure_analyses
        )
    else:
        figure_text = "No figure analyses were supplied."

    return f"""
Extract the scientific claims for paper_id exactly as supplied below.

PAPER ID
{paper_id}

PAPER EVIDENCE JSON
{evidence}

PAPER SUMMARY
{summary}

FIGURE ANALYSES
{figure_text}

Return `paper_id` as exactly "{paper_id}" and claims in scientific priority
order, with sequential claim IDs beginning at C001. Do not discuss the claim
extraction process in any field.
"""
