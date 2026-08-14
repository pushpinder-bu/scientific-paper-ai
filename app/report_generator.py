# app/report_generator.py

import os
import json
import re
import argparse
from pathlib import Path

from .workflow_renderer import render_workflow

from .panel_extractor import (
    extract_key_panels,
    parse_panel_reference,
)


# ============================================================
# IO
# ============================================================

def load_json(path):
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"JSON file not found: {path}"
        )

    with open(
        path,
        "r",
        encoding="utf-8",
    ) as f:
        return json.load(f)


def write_text(path, text):
    directory = os.path.dirname(path)

    if directory:
        os.makedirs(
            directory,
            exist_ok=True,
        )

    with open(
        path,
        "w",
        encoding="utf-8",
    ) as f:
        f.write(text.rstrip())
        f.write("\n")


# ============================================================
# TEXT HELPERS
# ============================================================

def safe_text(
    value,
    fallback="Not reported",
):
    if value is None:
        return fallback

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return fallback

    return str(value)


def first_n_sentences(
    text,
    n=2,
):
    """
    Keep reports concise without asking another LLM
    to rewrite the evidence.
    """

    if not text:
        return ""

    text = str(text).strip()

    sentences = re.split(
        r"(?<=[.!?])\s+",
        text,
    )

    sentences = [
        s.strip()
        for s in sentences
        if s.strip()
    ]

    return " ".join(
        sentences[:n]
    )


def markdown_list(
    items,
    max_items=None,
    empty_text="Not reported",
):
    if not items:
        return f"- {empty_text}"

    if max_items is not None:
        items = items[:max_items]

    return "\n".join(
        f"- {item}"
        for item in items
    )


def severity_label(severity):
    mapping = {
        "major": "Major",
        "moderate": "Moderate",
        "minor": "Minor",
    }

    return mapping.get(
        str(severity).lower(),
        str(severity),
    )


def evidence_assessment_label(value):
    mapping = {
        "strongly_supported": "Strongly supported",
        "supported": "Supported",
        "partially_supported": "Partially supported",
        "weakly_supported": "Weakly supported",
        "not_supported": "Not supported",
    }

    return mapping.get(
        value,
        value,
    )


# ============================================================
# IMAGE HELPERS
# ============================================================

def relative_image_path(
    image_path,
    report_path,
):
    return os.path.relpath(
        image_path,
        start=os.path.dirname(
            report_path
        ),
    )


def html_image(
    image_path,
    report_path,
    alt_text="Scientific evidence",
    max_width=700,
):
    """
    Markdown files permit inline HTML in most common
    renderers. This prevents figures from taking over
    the entire report.
    """

    relative = relative_image_path(
        image_path,
        report_path,
    )

    return (
        f'<p align="center">'
        f'<img src="{relative}" '
        f'alt="{alt_text}" '
        f'style="max-width:{max_width}px; '
        f'width:85%; height:auto;">'
        f'</p>'
    )


# ============================================================
# PANEL LOOKUP
# ============================================================

def build_panel_lookup(panel_outputs):
    lookup = {}

    for item in panel_outputs:
        image_path = item.get(
            "image_path"
        )

        if not image_path:
            continue

        for alias in item.get(
            "aliases",
            []
        ):
            lookup[alias] = image_path

    return lookup


def panel_reference_to_keys(reference):
    parsed = parse_panel_reference(
        reference
    )

    if parsed is None:
        return []

    figure_number = parsed[
        "figure_number"
    ]

    panels = parsed[
        "panels"
    ]

    if not panels:
        return [
            f"figure{figure_number}"
        ]

    keys = [
        f"figure{figure_number}{panel}".lower()
        for panel in panels
    ]

    # Also allow grouped key
    if len(panels) > 1:
        keys.insert(
            0,
            (
                f"figure{figure_number}"
                f"{panels[0]}-{panels[-1]}"
            ).lower(),
        )

    return keys


def find_supporting_images(
    figure_references,
    panel_lookup,
    used_images=None,
    max_images=1,
):
    """
    Find unique visual evidence images.

    Quick Review defaults to one image per finding.
    """

    if used_images is None:
        used_images = set()

    results = []

    for reference in figure_references:

        for key in panel_reference_to_keys(
            reference
        ):
            image_path = panel_lookup.get(
                key
            )

            if not image_path:
                continue

            if image_path in used_images:
                continue

            if image_path in results:
                continue

            results.append(
                image_path
            )

            if len(results) >= max_images:
                return results

    return results


# ============================================================
# METADATA
# ============================================================

def build_metadata_header(metadata):
    title = safe_text(
        metadata.get("title")
    )

    journal = safe_text(
        metadata.get("journal"),
        "",
    )

    year = safe_text(
        metadata.get("year"),
        "",
    )

    doi = safe_text(
        metadata.get("doi"),
        "",
    )

    subtitle_parts = [
        x
        for x in [
            journal,
            year,
        ]
        if x
    ]

    lines = [
        f"# {title}",
        "",
    ]

    if subtitle_parts:
        lines.extend([
            f"**{' · '.join(subtitle_parts)}**",
            "",
        ])

    if doi:
        lines.extend([
            f"**DOI:** {doi}",
            "",
        ])

    return "\n".join(lines)


# ============================================================
# WORKFLOW
# ============================================================

def build_workflow_section(
    workflow_image,
    report_path,
    compact=False,
):
    lines = [
        "## Experimental Workflow",
        "",
    ]

    if (
        workflow_image
        and
        os.path.exists(
            workflow_image
        )
    ):
        lines.append(
            html_image(
                image_path=workflow_image,
                report_path=report_path,
                alt_text="Experimental workflow",
                max_width=(
                    650
                    if compact
                    else 850
                ),
            )
        )

        lines.append("")

    else:
        lines.extend([
            "Workflow image unavailable.",
            "",
        ])

    return "\n".join(lines)


# ============================================================
# QUICK FINDINGS
# ============================================================

def select_quick_findings(
    findings,
    n=3,
):
    """
    Prioritize high-confidence findings with figure evidence.
    """

    def score(item):
        confidence = item.get(
            "confidence",
            ""
        ).lower()

        confidence_score = {
            "high": 3,
            "moderate": 2,
            "low": 1,
        }.get(
            confidence,
            0,
        )

        figure_score = (
            2
            if item.get(
                "supporting_figures"
            )
            else 0
        )

        quantitative_score = (
            1
            if item.get(
                "quantitative_summary"
            )
            else 0
        )

        return (
            confidence_score
            +
            figure_score
            +
            quantitative_score
        )

    ranked = sorted(
        findings,
        key=score,
        reverse=True,
    )

    return ranked[:n]


def build_quick_findings(
    findings,
    panel_lookup,
    report_path,
):
    lines = [
        "## Three Key Findings",
        "",
    ]

    selected = select_quick_findings(
        findings,
        n=3,
    )

    used_images = set()

    for index, item in enumerate(
        selected,
        start=1,
    ):
        finding = safe_text(
            item.get("finding"),
            "",
        )

        interpretation = first_n_sentences(
            item.get(
                "biological_interpretation",
                ""
            ),
            n=1,
        )

        quantitative = first_n_sentences(
            item.get(
                "quantitative_summary",
                ""
            ),
            n=1,
        )

        figures = item.get(
            "supporting_figures",
            []
        )

        lines.extend([
            f"### {index}. {finding}",
            "",
        ])

        images = find_supporting_images(
            figure_references=figures,
            panel_lookup=panel_lookup,
            used_images=used_images,
            max_images=1,
        )

        for image_path in images:
            lines.append(
                html_image(
                    image_path=image_path,
                    report_path=report_path,
                    max_width=550,
                )
            )

            lines.append("")

            used_images.add(
                image_path
            )

        if interpretation:
            lines.extend([
                interpretation,
                "",
            ])

        if quantitative:
            lines.extend([
                f"**Key evidence:** "
                f"{quantitative}",
                "",
            ])

        if figures:
            lines.extend([
                f"*Supporting panels: "
                f"{', '.join(figures)}*",
                "",
            ])

    return "\n".join(lines)


# ============================================================
# DEEP FINDINGS
# ============================================================

def build_deep_findings(
    findings,
    panel_lookup,
    report_path,
):
    """
    This is the main Results narrative.

    We deliberately do NOT repeat a second full
    figure-by-figure narrative later.
    """

    lines = [
        "## Major Results",
        "",
    ]

    used_images = set()

    for index, item in enumerate(
        findings,
        start=1,
    ):
        finding = safe_text(
            item.get("finding"),
            "",
        )

        interpretation = safe_text(
            item.get(
                "biological_interpretation"
            ),
            "",
        )

        quantitative = safe_text(
            item.get(
                "quantitative_summary"
            ),
            "",
        )

        figures = item.get(
            "supporting_figures",
            []
        )

        confidence = safe_text(
            item.get(
                "confidence"
            ),
            "",
        ).capitalize()

        lines.extend([
            f"### {index}. {finding}",
            "",
        ])

        images = find_supporting_images(
            figure_references=figures,
            panel_lookup=panel_lookup,
            used_images=used_images,
            max_images=1,
        )

        for image_path in images:
            lines.append(
                html_image(
                    image_path=image_path,
                    report_path=report_path,
                    max_width=700,
                )
            )

            lines.append("")

            used_images.add(
                image_path
            )

        if quantitative:
            lines.extend([
                f"**Quantitative evidence:** "
                f"{quantitative}",
                "",
            ])

        if interpretation:
            lines.extend([
                f"**Interpretation:** "
                f"{interpretation}",
                "",
            ])

        if figures:
            lines.extend([
                f"**Supporting evidence:** "
                f"{', '.join(figures)}",
                "",
            ])

        if confidence:
            lines.extend([
                f"**Evidence strength:** "
                f"{confidence}",
                "",
            ])

    return "\n".join(lines)


# ============================================================
# FIGURE EVIDENCE INDEX
# ============================================================

def build_figure_evidence_index(figures):
    """
    Compact replacement for the old verbose
    Figure-by-Figure Evidence section.
    """

    lines = [
        "## Figure Evidence Index",
        "",
        "| Figure | Purpose | Most informative panels |",
        "|---|---|---|",
    ]

    if not figures:
        lines.append(
            "| Not available | | |"
        )
        return "\n".join(lines)

    for figure in figures:

        panel_refs = [
            safe_text(
                panel.get("panel"),
                ""
            )
            for panel in figure.get(
                "key_panels",
                []
            )
        ]

        lines.append(
            "| "
            +
            safe_text(
                figure.get(
                    "figure"
                ),
                "",
            )
            +
            " | "
            +
            first_n_sentences(
                figure.get(
                    "purpose",
                    ""
                ),
                n=1,
            )
            +
            " | "
            +
            ", ".join(
                panel_refs
            )
            +
            " |"
        )

    return "\n".join(lines)


# ============================================================
# TABLES
# ============================================================

def build_model_table(models):
    lines = [
        "## Study Models",
        "",
        "| Model | Species / Population | Role |",
        "|---|---|---|",
    ]

    for item in models:
        lines.append(
            "| "
            + safe_text(
                item.get("model"),
                "",
            )
            + " | "
            + safe_text(
                item.get(
                    "species_or_population"
                ),
                "",
            )
            + " | "
            + safe_text(
                item.get("role"),
                "",
            )
            + " |"
        )

    return "\n".join(lines)


def build_controls_table(controls):
    lines = [
        "## Experimental Controls",
        "",
        "| Control | Why it matters | Where used |",
        "|---|---|---|",
    ]

    for item in controls:
        lines.append(
            "| "
            + safe_text(
                item.get("control"),
                "",
            )
            + " | "
            + safe_text(
                item.get("purpose"),
                "",
            )
            + " | "
            + ", ".join(
                item.get(
                    "where_used",
                    []
                )
            )
            + " |"
        )

    return "\n".join(lines)


def build_methods_table(methods):
    lines = [
        "## Methods at a Glance",
        "",
        "| Method | Purpose |",
        "|---|---|",
    ]

    for item in methods:
        lines.append(
            "| "
            + safe_text(
                item.get("method"),
                "",
            )
            + " | "
            + safe_text(
                item.get("purpose"),
                "",
            )
            + " |"
        )

    return "\n".join(lines)


def build_statistics_table(stats):
    lines = [
        "## Replicates and Statistical Design",
        "",
        "| Source | N | Test | Error bars | Main interpretation |",
        "|---|---|---|---|---|",
    ]

    for item in stats:
        lines.append(
            "| "
            + safe_text(
                item.get("source"),
                "",
            )
            + " | "
            + safe_text(
                item.get("n"),
                "",
            )
            + " | "
            + safe_text(
                item.get(
                    "statistical_test"
                ),
                "",
            )
            + " | "
            + safe_text(
                item.get(
                    "error_bars"
                ),
                "",
            )
            + " | "
            + first_n_sentences(
                item.get(
                    "assessment",
                    ""
                ),
                n=1,
            )
            + " |"
        )

    return "\n".join(lines)


# ============================================================
# REPRODUCIBILITY
# ============================================================

def build_reproducibility_section(
    reproducibility,
):
    lines = [
        "## Reproducibility Assessment",
        "",
    ]

    if not reproducibility:
        lines.append(
            "Reproducibility could not be assessed."
        )
        return "\n".join(lines)

    lines.extend([
        f"**Overall rating:** "
        f"{safe_text(reproducibility.get('overall_rating')).capitalize()}",
        "",
        safe_text(
            reproducibility.get(
                "summary"
            )
        ),
        "",
    ])

    well_documented = reproducibility.get(
        "well_documented",
        []
    )

    if well_documented:
        lines.extend([
            "### What Is Well Documented",
            "",
            markdown_list(
                well_documented,
                max_items=6,
            ),
            "",
        ])

    missing = reproducibility.get(
        "missing_or_unclear",
        []
    )

    if missing:
        lines.extend([
            "### Important Missing or Unclear Information",
            "",
            markdown_list(
                missing,
                max_items=6,
            ),
            "",
        ])

    barriers = reproducibility.get(
        "major_barriers",
        []
    )

    if barriers:
        lines.extend([
            "### Major Barriers to Exact Reproduction",
            "",
            markdown_list(
                barriers,
                max_items=5,
            ),
            "",
        ])

    improvements = reproducibility.get(
        "what_would_improve_reproducibility",
        []
    )

    if improvements:
        lines.extend([
            "### What Would Improve Reproducibility",
            "",
            markdown_list(
                improvements,
                max_items=5,
            ),
            "",
        ])

    return "\n".join(lines)


# ============================================================
# LIMITATIONS
# ============================================================

def build_limitations_section(
    limitations,
    max_items=None,
):
    lines = [
        "## Limitations",
        "",
    ]

    selected = limitations

    if max_items is not None:
        selected = limitations[
            :max_items
        ]

    for item in selected:
        lines.extend([
            f"- **"
            f"{severity_label(item.get('severity'))}: "
            f"{safe_text(item.get('limitation'), '')}"
            f"**",
            f"  - "
            f"{safe_text(item.get('why_it_matters'), '')}",
        ])

    return "\n".join(lines)


# ============================================================
# CLAIM EVIDENCE
# ============================================================

def build_claim_evidence_table(claim_evidence):
    lines = [
        "## Claim–Evidence Assessment",
        "",
        "| Claim | Assessment | Supporting evidence |",
        "|---|---|---|",
    ]

    for item in claim_evidence:
        lines.append(
            "| "
            + safe_text(
                item.get("claim"),
                "",
            )
            + " | "
            + evidence_assessment_label(
                item.get(
                    "assessment"
                )
            )
            + " | "
            + "<br>".join(
                item.get(
                    "evidence",
                    []
                )
            )
            + " |"
        )

    return "\n".join(lines)


# ============================================================
# CRITIQUE
# ============================================================

def build_critique_section(critique):
    lines = [
        "## Critical Evaluation",
        "",
        "### Strengths",
        "",
        markdown_list(
            critique.get(
                "strengths",
                []
            ),
            max_items=5,
        ),
        "",
        "### Weaknesses",
        "",
        markdown_list(
            critique.get(
                "weaknesses",
                []
            ),
            max_items=5,
        ),
        "",
        "### Title and Abstract",
        "",
        f"**Title:** "
        f"{safe_text(critique.get('title_assessment'))}",
        "",
        f"**Abstract:** "
        f"{safe_text(critique.get('abstract_assessment'))}",
        "",
        "### Do the Figures Support the Conclusions?",
        "",
        safe_text(
            critique.get(
                "figures_support_conclusions"
            )
        ),
        "",
    ]

    overclaims = critique.get(
        "potential_overclaims",
        []
    )

    if overclaims:
        lines.extend([
            "### Potential Overclaims",
            "",
            markdown_list(
                overclaims,
                max_items=4,
            ),
            "",
        ])

    improvements = critique.get(
        "what_could_be_improved",
        []
    )

    if improvements:
        lines.extend([
            "### What Would Strengthen the Paper?",
            "",
            markdown_list(
                improvements,
                max_items=5,
            ),
            "",
        ])

    return "\n".join(lines)


# ============================================================
# QUICK REVIEW
# ============================================================

def build_quick_review(
    evidence,
    report_path,
    workflow_image,
    panel_lookup,
):
    metadata = evidence[
        "paper_metadata"
    ]

    quick = evidence[
        "quick_read"
    ]

    reproducibility = evidence.get(
        "reproducibility",
        {}
    )

    return "\n".join([
        build_metadata_header(
            metadata
        ),

        "## Bottom Line",
        "",
        f"**"
        f"{safe_text(quick.get('one_sentence_conclusion'))}"
        f"**",
        "",

        first_n_sentences(
            quick.get(
                "why_it_matters",
                ""
            ),
            n=2,
        ),
        "",

        "## Scientific Question",
        "",
        f"**Hypothesis:** "
        f"{safe_text(evidence.get('hypothesis'))}",
        "",
        f"**Objective:** "
        f"{safe_text(evidence.get('scientific_objective'))}",
        "",

        build_workflow_section(
            workflow_image=workflow_image,
            report_path=report_path,
            compact=True,
        ),

        build_quick_findings(
            findings=evidence.get(
                "major_findings",
                []
            ),
            panel_lookup=panel_lookup,
            report_path=report_path,
        ),

        build_limitations_section(
            evidence.get(
                "limitations",
                []
            ),
            max_items=2,
        ),

        "## Overall Assessment",
        "",
        f"**Overall Evidence Strength:** "
        f"{safe_text(quick.get('overall_confidence')).capitalize()}",
        "",
        f"**Reproducibility:** "
        f"{safe_text(reproducibility.get('overall_rating')).capitalize()}",
        "",
        first_n_sentences(
            reproducibility.get(
                "summary",
                ""
            ),
            n=1,
        ),
        "",
        f"**Main caveat:** "
        f"{safe_text(quick.get('main_caveat'))}",
        "",

        "## Take-Home Message",
        "",
        safe_text(
            evidence.get(
                "key_takeaway"
            )
        ),
        "",
    ])


# ============================================================
# DEEP REVIEW
# ============================================================

def build_deep_review(
    evidence,
    report_path,
    workflow_image,
    panel_lookup,
):
    metadata = evidence[
        "paper_metadata"
    ]

    quick = evidence[
        "quick_read"
    ]

    return "\n".join([
        build_metadata_header(
            metadata
        ),

        "## Executive Summary",
        "",
        safe_text(
            quick.get(
                "executive_summary"
            )
        ),
        "",

        "## Scientific Objective and Hypothesis",
        "",
        f"**Objective:** "
        f"{safe_text(evidence.get('scientific_objective'))}",
        "",
        f"**Hypothesis:** "
        f"{safe_text(evidence.get('hypothesis'))}",
        "",

        "## Background and Rationale",
        "",
        safe_text(
            evidence.get(
                "background_rationale"
            )
        ),
        "",

        build_workflow_section(
            workflow_image=workflow_image,
            report_path=report_path,
            compact=False,
        ),

        build_model_table(
            evidence.get(
                "study_models",
                []
            )
        ),
        "",

        build_controls_table(
            evidence.get(
                "controls",
                []
            )
        ),
        "",

        build_methods_table(
            evidence.get(
                "methods",
                []
            )
        ),
        "",

        build_deep_findings(
            findings=evidence.get(
                "major_findings",
                []
            ),
            panel_lookup=panel_lookup,
            report_path=report_path,
        ),

        build_figure_evidence_index(
            evidence.get(
                "figures",
                []
            )
        ),
        "",

        build_statistics_table(
            evidence.get(
                "replicates_and_statistics",
                []
            )
        ),
        "",

        build_reproducibility_section(
            evidence.get(
                "reproducibility",
                {}
            )
        ),
        "",

        build_claim_evidence_table(
            evidence.get(
                "claim_evidence",
                []
            )
        ),
        "",

        build_limitations_section(
            evidence.get(
                "limitations",
                []
            )
        ),
        "",

        build_critique_section(
            evidence.get(
                "paper_critique",
                {}
            )
        ),

        "## Open Questions",
        "",
        markdown_list(
            evidence.get(
                "open_questions",
                []
            ),
            max_items=6,
        ),
        "",

        "### Questions I Would Ask the Authors",
        "",
        markdown_list(
            evidence.get(
                "questions_for_authors",
                []
            ),
            max_items=6,
        ),
        "",

        "## Final Takeaway",
        "",
        safe_text(
            evidence.get(
                "key_takeaway"
            )
        ),
        "",
    ])


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Generate concise Quick Review and "
            "comprehensive Deep Review."
        )
    )

    parser.add_argument(
        "--evidence",
        required=True,
    )

    parser.add_argument(
        "--output-dir",
        default=None,
    )

    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
    )

    args = parser.parse_args()

    raw = load_json(
        args.evidence
    )

    evidence = raw.get(
        "evidence",
        raw,
    )

    paper_dir = (
        args.output_dir
        if args.output_dir
        else str(
            Path(
                args.evidence
            ).parent
        )
    )

    reports_dir = os.path.join(
        paper_dir,
        "reports",
    )

    assets_dir = os.path.join(
        reports_dir,
        "assets",
    )

    evidence_regions_dir = os.path.join(
        assets_dir,
        "evidence_regions",
    )

    os.makedirs(
        evidence_regions_dir,
        exist_ok=True,
    )

    # ========================================================
    # EXISTING LAYOUT FILES
    # ========================================================

    layout_dir = os.path.join(
        paper_dir,
        "layout_debug",
    )

    registry_path = os.path.join(
        layout_dir,
        "figure_registry.json",
    )

    layout_metadata_path = os.path.join(
        layout_dir,
        "layout_metadata.json",
    )

    rendered_dir = os.path.join(
        layout_dir,
        "rendered",
    )

    # ========================================================
    # WORKFLOW
    # ========================================================

    workflow_path = os.path.join(
        assets_dir,
        "workflow.png",
    )

    render_workflow(
        workflow_steps=evidence.get(
            "workflow_steps",
            []
        ),
        output_path=workflow_path,
        title="Experimental Workflow",
    )

    # ========================================================
    # VISUAL EVIDENCE
    # ========================================================

    panel_outputs = []

    if (
        os.path.exists(
            registry_path
        )
        and
        os.path.exists(
            layout_metadata_path
        )
        and
        os.path.isdir(
            rendered_dir
        )
    ):
        print(
            "\nExtracting visual evidence regions..."
        )

        panel_outputs = extract_key_panels(
            evidence=evidence,
            registry_path=registry_path,
            layout_metadata_path=layout_metadata_path,
            rendered_dir=rendered_dir,
            output_dir=evidence_regions_dir,
            dpi=args.dpi,
        )

    else:
        print(
            "\nWARNING: Figure layout files not found. "
            "Reports will be generated without images."
        )

    panel_lookup = build_panel_lookup(
        panel_outputs
    )

    # ========================================================
    # REPORTS
    # ========================================================

    quick_path = os.path.join(
        reports_dir,
        "quick_review.md",
    )

    deep_path = os.path.join(
        reports_dir,
        "deep_review.md",
    )

    quick_review = build_quick_review(
        evidence=evidence,
        report_path=quick_path,
        workflow_image=workflow_path,
        panel_lookup=panel_lookup,
    )

    deep_review = build_deep_review(
        evidence=evidence,
        report_path=deep_path,
        workflow_image=workflow_path,
        panel_lookup=panel_lookup,
    )

    write_text(
        quick_path,
        quick_review,
    )

    write_text(
        deep_path,
        deep_review,
    )

    print(
        "\n"
        + "=" * 70
    )

    print(
        "REPORTS GENERATED"
    )

    print(
        "=" * 70
    )

    print(
        f"\nEvidence regions: "
        f"{len(panel_outputs)}"
    )

    print(
        f"\nQuick Review:\n  {quick_path}"
    )

    print(
        f"\nDeep Review:\n  {deep_path}"
    )

    print(
        f"\nWorkflow:\n  {workflow_path}"
    )


if __name__ == "__main__":
    main()
