# app/paper_evidence.py

import os
import re
import json
import argparse
from pathlib import Path

try:
    import pymupdf
except ModuleNotFoundError:
    import fitz as pymupdf

from dotenv import load_dotenv
from openai import OpenAI

from .paper_evidence_prompts import (
    PAPER_EVIDENCE_SYSTEM_PROMPT,
    build_paper_evidence_prompt,
)

from .paper_evidence_schema import (
    PAPER_EVIDENCE_SCHEMA,
)


load_dotenv()


# ============================================================
# FILE READING
# ============================================================

def read_text_file(path):
    """
    Read UTF-8 text/Markdown file.
    """

    if not path:

        return ""

    if not os.path.exists(
        path
    ):

        raise FileNotFoundError(
            f"File not found: {path}"
        )

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as f:

        return f.read()


# ============================================================
# REPRODUCIBILITY TEXT EXTRACTION
# ============================================================

METHOD_SECTION_HEADINGS = [
    "Methods",
    "Materials and methods",
    "Materials & methods",
    "Experimental procedures",
    "STAR Methods",
    "Methods and materials",
]

AVAILABILITY_HEADINGS = [
    "Data availability",
    "Data and code availability",
    "Code availability",
    "Resource availability",
    "Lead contact",
]


def extract_reproducibility_text(
    full_text,
    max_chars=40000,
):
    """
    Extract text likely to contain information needed for
    reproducibility assessment.

    This intentionally uses broad section detection because
    journal formatting varies substantially.
    """

    if not full_text:
        return ""

    lower_text = full_text.lower()

    candidate_positions = []

    headings = (
        METHOD_SECTION_HEADINGS
        +
        AVAILABILITY_HEADINGS
    )

    for heading in headings:

        start = lower_text.find(
            heading.lower()
        )

        if start != -1:

            candidate_positions.append(
                start
            )

    if not candidate_positions:
        return ""

    start = min(
        candidate_positions
    )

    reproducibility_text = (
        full_text[
            start:
            start + max_chars
        ]
    )

    return reproducibility_text


# ============================================================
# FRONT MATTER FROM ORIGINAL PDF
# ============================================================

def extract_front_matter(
    pdf_path,
    pages=2,
    max_characters=18000,
):
    """
    Extract the first few pages of the original PDF.

    Purpose:
        title
        authors
        journal
        DOI
        abstract
        early introduction

    We deliberately do NOT pass the whole PDF here because
    the text-analysis pipeline has already summarized it.
    """

    if not pdf_path:

        return ""

    if not os.path.exists(
        pdf_path
    ):

        raise FileNotFoundError(
            f"PDF not found: {pdf_path}"
        )

    document = pymupdf.open(
        pdf_path
    )

    extracted = []

    try:

        n_pages = min(
            pages,
            len(document)
        )

        for index in range(
            n_pages
        ):

            page = document[
                index
            ]

            text = page.get_text(
                "text"
            ).strip()

            if text:

                extracted.append(
                    (
                        f"\n--- PAGE "
                        f"{index + 1} ---\n"
                        f"{text}"
                    )
                )

    finally:

        document.close()

    combined = "\n".join(
        extracted
    )

    return combined[
        :max_characters
    ]


# ============================================================
# FIGURE ANALYSIS DISCOVERY
# ============================================================

def figure_number_from_name(
    filename
):
    """
    Extract figure number for sensible sorting.

    Figure_2_image_plus_legend.md
        -> 2
    """

    match = re.search(
        r"Figure[_\s-]*(\d+)",
        filename,
        re.IGNORECASE
    )

    if match:

        return int(
            match.group(1)
        )

    return 10**9


def load_figure_analyses(
    figure_analysis_dir,
    include_pattern="image_plus_legend",
):
    """
    Load production figure analyses.

    By default only analyses generated with image + legend
    are included.

    Image-only analyses were useful benchmarking experiments
    but should not normally feed the final evidence record.
    """

    if not figure_analysis_dir:

        return []

    directory = Path(
        figure_analysis_dir
    )

    if not directory.exists():

        raise FileNotFoundError(
            "Figure-analysis directory "
            f"not found: {figure_analysis_dir}"
        )

    files = []

    for path in directory.glob(
        "*.md"
    ):

        filename = path.name

        if (
            include_pattern
            not in
            filename
        ):

            continue

        files.append(
            path
        )

    files.sort(
        key=lambda path: (
            figure_number_from_name(
                path.name
            ),
            path.name
        )
    )

    analyses = []

    for path in files:

        content = read_text_file(
            str(path)
        )

        analyses.append(
            {
                "name": path.stem,
                "path": str(path),
                "content": content,
            }
        )

    return analyses


# ============================================================
# INPUT SIZE DIAGNOSTICS
# ============================================================

def print_input_diagnostics(
    summary,
    front_matter,
    reproducibility_text,
    figures,
):
    """
    Useful sanity check before spending API credits.
    """

    figure_characters = sum(
        len(
            item["content"]
        )
        for item
        in figures
    )

    total_characters = (
        len(summary)
        +
        len(front_matter)
        +
        len(reproducibility_text)
        +
        figure_characters
    )

    estimated_tokens = int(
        total_characters
        /
        4
    )

    print(
        "\n"
        + "=" * 70
    )

    print(
        "EVIDENCE INPUT"
    )

    print(
        "=" * 70
    )

    print(
        f"\nText summary characters: "
        f"{len(summary):,}"
    )

    print(
        f"Front matter characters: "
        f"{len(front_matter):,}"
    )

    print(
        f"Reproducibility source characters: "
        f"{len(reproducibility_text):,}"
    )

    print(
        f"Figure analyses: "
        f"{len(figures)}"
    )

    print(
        f"Figure-analysis characters: "
        f"{figure_characters:,}"
    )

    print(
        f"\nTotal source characters: "
        f"{total_characters:,}"
    )

    print(
        f"Approximate source tokens: "
        f"~{estimated_tokens:,}"
    )

    if figures:

        print(
            "\nFigures loaded:"
        )

        for item in figures:

            print(
                f"  - {item['name']}"
            )


# ============================================================
# API CALL
# ============================================================

def generate_paper_evidence(
    text_summary,
    figure_analyses,
    front_matter="",
    reproducibility_text="",
    paper_type="auto",
    model="gpt-5",
    reasoning_effort="medium",
):
    """
    Generate a structured scientific evidence object.
    """

    client = OpenAI()

    user_prompt = (
        build_paper_evidence_prompt(
            text_summary=text_summary,
            figure_analyses=figure_analyses,
            front_matter=front_matter,
            reproducibility_text=reproducibility_text,
            requested_paper_type=paper_type,
        )
    )

    response = client.responses.create(

        model=model,

        reasoning={
            "effort": reasoning_effort
        },

        input=[
            {
                "role": "developer",
                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            PAPER_EVIDENCE_SYSTEM_PROMPT
                        )
                    }
                ]
            },

            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": user_prompt
                    }
                ]
            }
        ],

        text={
            "format": {
                "type": "json_schema",

                "name": (
                    "paper_evidence"
                ),

                "description": (
                    "Structured scientific evidence "
                    "record for a research paper."
                ),

                "schema": (
                    PAPER_EVIDENCE_SCHEMA
                ),

                "strict": True,
            }
        }
    )

    if not response.output_text:

        raise RuntimeError(
            "The API returned no structured output."
        )

    try:

        evidence = json.loads(
            response.output_text
        )

    except json.JSONDecodeError as error:

        raise RuntimeError(
            "Structured output could not be "
            "decoded as JSON."
        ) from error

    usage = {
        "input_tokens": 0,
        "output_tokens": 0,
    }

    if response.usage is not None:

        usage[
            "input_tokens"
        ] = (
            response.usage.input_tokens
            or
            0
        )

        usage[
            "output_tokens"
        ] = (
            response.usage.output_tokens
            or
            0
        )

    return (
        evidence,
        usage,
        response.id,
    )


# ============================================================
# SAVE OUTPUT
# ============================================================

def save_json(
    data,
    output_path,
):
    """
    Save pretty JSON.
    """

    directory = os.path.dirname(
        output_path
    )

    if directory:

        os.makedirs(
            directory,
            exist_ok=True
        )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            data,
            f,
            indent=2,
            ensure_ascii=False,
        )


# ============================================================
# SAVE INPUT MANIFEST
# ============================================================

def save_input_manifest(
    output_path,
    summary_path,
    pdf_path,
    full_text_path,
    figure_analyses,
    paper_type,
    model,
):
    """
    Keep a record of what generated this evidence file.

    Useful later for reproducibility and debugging.
    """

    manifest = {

        "summary_file": (
            summary_path
        ),

        "pdf_file": (
            pdf_path
        ),

        "full_text_file": (
            full_text_path
        ),

        "paper_type_requested": (
            paper_type
        ),

        "model": (
            model
        ),

        "figure_analysis_files": [
            item["path"]
            for item
            in figure_analyses
        ],
    }

    save_json(
        manifest,
        output_path,
    )


# ============================================================
# CONSOLE PREVIEW
# ============================================================

def print_evidence_preview(
    evidence
):
    """
    Print the most useful high-level fields.
    """

    metadata = evidence[
        "paper_metadata"
    ]

    quick = evidence[
        "quick_read"
    ]

    print(
        "\n"
        + "=" * 70
    )

    print(
        "PAPER EVIDENCE CREATED"
    )

    print(
        "=" * 70
    )

    print(
        f"\nTitle: "
        f"{metadata['title']}"
    )

    print(
        f"Paper type: "
        f"{metadata['paper_type']}"
    )

    print(
        "\nOne-sentence conclusion:"
    )

    print(
        quick[
            "one_sentence_conclusion"
        ]
    )

    print(
        "\nMajor findings:"
    )

    for finding in evidence[
        "major_findings"
    ]:

        print(
            "  • "
            +
            finding[
                "finding"
            ]
        )

    print(
        "\nMajor limitations:"
    )

    for limitation in evidence[
        "limitations"
    ]:

        if (
            limitation[
                "severity"
            ]
            ==
            "major"
        ):

            print(
                "  • "
                +
                limitation[
                    "limitation"
                ]
            )


# ============================================================
# CLI
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Combine text and figure analyses into "
            "structured scientific paper evidence."
        )
    )

    # --------------------------------------------------------
    # REQUIRED
    # --------------------------------------------------------

    parser.add_argument(
        "--summary",
        required=True,
        help=(
            "Path to the detailed text-based "
            "paper summary Markdown/text file."
        )
    )

    # --------------------------------------------------------
    # OPTIONAL ORIGINAL PDF
    # --------------------------------------------------------

    parser.add_argument(
        "--pdf",
        default=None,
        help=(
            "Optional original PDF. "
            "The first pages are used for title, "
            "abstract and front-matter assessment."
        )
    )

    parser.add_argument(
        "--full-text",
        default=None,
        help=(
            "Path to extracted full paper text. "
            "Used primarily for Methods and reproducibility assessment."
        )
    )

    # --------------------------------------------------------
    # FIGURE ANALYSES
    # --------------------------------------------------------

    parser.add_argument(
        "--figure-analysis-dir",
        default=(
            "outputs/figure_analysis"
        ),
        help=(
            "Directory containing "
            "Figure_X_image_plus_legend.md files."
        )
    )

    # --------------------------------------------------------
    # OUTPUT
    # --------------------------------------------------------

    parser.add_argument(
        "--output",
        default=(
            "outputs/paper_evidence.json"
        ),
        help=(
            "Output evidence JSON."
        )
    )

    parser.add_argument(
        "--manifest",
        default=(
            "outputs/"
            "paper_evidence_manifest.json"
        ),
        help=(
            "Record of files/model used "
            "to generate the evidence."
        )
    )

    # --------------------------------------------------------
    # PAPER TYPE
    # --------------------------------------------------------

    parser.add_argument(
        "--paper-type",
        default="auto",
        choices=[
            "auto",
            "basic_science",
            "clinical_trial",
            "bioinformatics",
            "methods",
            "review",
            "observational",
            "other",
        ],
        help=(
            "Paper type. "
            "Use auto unless you want to force one."
        )
    )

    # --------------------------------------------------------
    # MODEL
    # --------------------------------------------------------

    parser.add_argument(
        "--model",
        default=os.getenv(
            "PAPER_EVIDENCE_MODEL",
            "gpt-5"
        ),
        help=(
            "OpenAI model to use."
        )
    )

    parser.add_argument(
        "--reasoning",
        default="medium",
        choices=[
            "none",
            "low",
            "medium",
            "high",
            "xhigh",
        ],
    )

    # --------------------------------------------------------
    # FRONT MATTER
    # --------------------------------------------------------

    parser.add_argument(
        "--front-pages",
        type=int,
        default=2,
        help=(
            "Number of original PDF pages "
            "used for front matter."
        )
    )

    # --------------------------------------------------------
    # DRY RUN
    # --------------------------------------------------------

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Inspect inputs without calling the API."
        )
    )

    args = parser.parse_args()

    # ========================================================
    # LOAD TEXT SUMMARY
    # ========================================================

    summary = read_text_file(
        args.summary
    )

    # ========================================================
    # LOAD FULL TEXT FOR REPRODUCIBILITY ASSESSMENT
    # ========================================================

    full_text = ""

    if args.full_text:

        with open(
            args.full_text,
            "r",
            encoding="utf-8"
        ) as f:

            full_text = f.read()

    reproducibility_text = (
        extract_reproducibility_text(
            full_text
        )
    )

    # ========================================================
    # LOAD ORIGINAL FRONT MATTER
    # ========================================================

    front_matter = ""

    if args.pdf:

        front_matter = (
            extract_front_matter(
                pdf_path=args.pdf,
                pages=args.front_pages,
            )
        )

    # ========================================================
    # LOAD FIGURE ANALYSES
    # ========================================================

    figures = (
        load_figure_analyses(
            figure_analysis_dir=(
                args.figure_analysis_dir
            ),
            include_pattern=(
                "image_plus_legend"
            ),
        )
    )

    # ========================================================
    # DIAGNOSTICS
    # ========================================================

    print_input_diagnostics(
        summary=summary,
        front_matter=front_matter,
        reproducibility_text=reproducibility_text,
        figures=figures,
    )

    # ========================================================
    # MANIFEST
    # ========================================================

    save_input_manifest(
        output_path=args.manifest,
        summary_path=args.summary,
        pdf_path=args.pdf,
        full_text_path=args.full_text,
        figure_analyses=figures,
        paper_type=args.paper_type,
        model=args.model,
    )

    # ========================================================
    # DRY RUN
    # ========================================================

    if args.dry_run:

        print(
            "\nDRY RUN — API NOT CALLED."
        )

        print(
            f"\nManifest saved:"
        )

        print(
            args.manifest
        )

        return

    # ========================================================
    # GENERATE STRUCTURED EVIDENCE
    # ========================================================

    print(
        "\nGenerating structured "
        "paper evidence..."
    )

    (
        evidence,
        usage,
        response_id,
    ) = generate_paper_evidence(

        text_summary=summary,

        figure_analyses=figures,

        front_matter=front_matter,

        reproducibility_text=(
            reproducibility_text
        ),

        paper_type=args.paper_type,

        model=args.model,

        reasoning_effort=(
            args.reasoning
        ),
    )

    # ========================================================
    # ADD PIPELINE METADATA
    #
    # Keep this outside the strict LLM schema.
    # ========================================================

    output = {

        "pipeline_metadata": {

            "response_id": (
                response_id
            ),

            "model": (
                args.model
            ),

            "input_tokens": (
                usage[
                    "input_tokens"
                ]
            ),

            "output_tokens": (
                usage[
                    "output_tokens"
                ]
            ),

            "source_summary": (
                args.summary
            ),

            "source_pdf": (
                args.pdf
            ),

            "figure_analysis_count": (
                len(figures)
            ),
        },

        "evidence": evidence,
    }

    # ========================================================
    # SAVE
    # ========================================================

    save_json(
        output,
        args.output,
    )

    # ========================================================
    # PREVIEW
    # ========================================================

    print_evidence_preview(
        evidence
    )

    print(
        "\n"
        + "=" * 70
    )

    print(
        "API USAGE"
    )

    print(
        "=" * 70
    )

    print(
        f"\nInput tokens: "
        f"{usage['input_tokens']:,}"
    )

    print(
        f"Output tokens: "
        f"{usage['output_tokens']:,}"
    )

    print(
        f"\nEvidence saved:"
    )

    print(
        args.output
    )

    print(
        f"\nManifest saved:"
    )

    print(
        args.manifest
    )


if __name__ == "__main__":
    main()
