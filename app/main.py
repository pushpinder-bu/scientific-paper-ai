# app/main.py

import os
import sys
import argparse
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


# ============================================================
# PROJECT IMPORTS
# ============================================================

from .pdf_parser import (
    extract_text_from_pdf,
)

from .summarizer import (
    summarize_paper,
)

from .figure_extractor import (
    analyze_pdf_layout,
)


# ============================================================
# PAPER / OUTPUT HELPERS
# ============================================================

def get_paper_id(
    pdf_path
):
    """
    Create a stable paper identifier from the PDF filename.

    Example
    -------
    data/s41467-023-39099-9.pdf

    becomes

    s41467-023-39099-9
    """

    return Path(
        pdf_path
    ).stem


def create_output_directories(
    pdf_path,
    base_output_dir="outputs",
    paper_id=None,
):
    """
    Create paper-specific output directories.

    Returns
    -------
    dict
        Paths used by the rest of the pipeline.
    """

    paper_id = paper_id or get_paper_id(pdf_path)

    paper_dir = os.path.join(
        base_output_dir,
        paper_id,
    )

    summary_dir = os.path.join(
        paper_dir,
        "summary",
    )

    layout_dir = os.path.join(
        paper_dir,
        "layout_debug",
    )

    figures_dir = os.path.join(
        paper_dir,
        "figures",
    )

    figure_analysis_dir = os.path.join(
        paper_dir,
        "figure_analysis",
    )

    for directory in [
        paper_dir,
        summary_dir,
        layout_dir,
        figures_dir,
        figure_analysis_dir,
    ]:

        os.makedirs(
            directory,
            exist_ok=True,
        )

    return {

        "paper_id": (
            paper_id
        ),

        "paper_dir": (
            paper_dir
        ),

        "summary_dir": (
            summary_dir
        ),

        "layout_dir": (
            layout_dir
        ),

        "figures_dir": (
            figures_dir
        ),

        "figure_analysis_dir": (
            figure_analysis_dir
        ),
    }


# ============================================================
# TEXT DIAGNOSTICS
# ============================================================

def estimate_tokens(
    text
):
    """
    Rough diagnostic token estimate.

    This is NOT used for API billing.
    It is only a quick approximation.
    """

    if not text:

        return 0

    return int(
        len(text)
        /
        4
    )


def print_text_diagnostics(
    text
):
    """
    Print basic information about extracted PDF text.
    """

    characters = len(
        text
    )

    words = len(
        text.split()
    )

    estimated_tokens = (
        estimate_tokens(
            text
        )
    )

    print(
        f"\nCharacters: "
        f"{characters:,}"
    )

    print(
        f"Words: "
        f"{words:,}"
    )

    print(
        f"Estimated tokens: "
        f"~{estimated_tokens:,}"
    )


# ============================================================
# SAVE SUMMARY
# ============================================================

def save_summary(
    summary,
    output_dir,
):
    """
    Save generated paper summary as Markdown.
    """

    os.makedirs(
        output_dir,
        exist_ok=True,
    )

    output_path = os.path.join(
        output_dir,
        "paper_summary.md",
    )

    with open(
        output_path,
        "w",
        encoding="utf-8",
    ) as f:

        f.write(
            summary.strip()
        )

        f.write(
            "\n"
        )

    return output_path


# ============================================================
# SAVE EXTRACTED TEXT
# ============================================================

def save_extracted_text(
    text,
    output_dir,
):
    """
    Save raw PDF text.

    This is useful later for:
        evidence synthesis
        debugging
        RAG
        searching the paper
    """

    os.makedirs(
        output_dir,
        exist_ok=True,
    )

    output_path = os.path.join(
        output_dir,
        "extracted_text.txt",
    )

    with open(
        output_path,
        "w",
        encoding="utf-8",
    ) as f:

        f.write(
            text
        )

    return output_path


# ============================================================
# MAIN PAPER PIPELINE
# ============================================================

def process_paper(
    pdf_path,
    base_output_dir="outputs",
    paper_id_override=None,
    run_summary=True,
    run_figures=True,
    figure_dpi=150,
):
    """
    Process one scientific paper.

    Pipeline
    --------
    1. Extract PDF text
    2. Save extracted text
    3. Generate scientific text summary
    4. Save summary as Markdown
    5. Analyze paper layout / figures
    """

    # ========================================================
    # VALIDATE INPUT
    # ========================================================

    if not os.path.exists(
        pdf_path
    ):

        raise FileNotFoundError(
            f"PDF not found: {pdf_path}"
        )

    if not pdf_path.lower().endswith(
        ".pdf"
    ):

        raise ValueError(
            "Input file must be a PDF."
        )

    # ========================================================
    # OUTPUT DIRECTORIES
    # ========================================================

    paths = (
        create_output_directories(
            pdf_path=pdf_path,
            base_output_dir=(
                base_output_dir
            ),
            paper_id=paper_id_override,
        )
    )

    paper_id = paths[
        "paper_id"
    ]

    print(
        "\n"
        + "=" * 80
    )

    print(
        "SCIENTIFIC PAPER AI"
    )

    print(
        "=" * 80
    )

    print(
        f"\nPaper ID: "
        f"{paper_id}"
    )

    print(
        f"PDF: "
        f"{pdf_path}"
    )

    print(
        f"Output directory: "
        f"{paths['paper_dir']}"
    )

    # ========================================================
    # STEP 1 — PDF TEXT
    # ========================================================

    print(
        "\n"
        + "=" * 80
    )

    print(
        "STEP 1 — READING PDF"
    )

    print(
        "=" * 80
    )

    print(
        f"\nReading PDF: "
        f"{pdf_path}"
    )

    paper_text = (
        extract_text_from_pdf(
            pdf_path
        )
    )

    if not paper_text.strip():

        raise RuntimeError(
            "No readable text was extracted "
            "from the PDF."
        )

    print(
        f"\nExtracted "
        f"{len(paper_text):,} "
        f"characters."
    )

    print_text_diagnostics(
        paper_text
    )

    extracted_text_path = (
        save_extracted_text(
            text=paper_text,
            output_dir=(
                paths[
                    "summary_dir"
                ]
            ),
        )
    )

    print(
        f"\nExtracted text saved:"
    )

    print(
        f"  {extracted_text_path}"
    )

    # ========================================================
    # STEP 2 — TEXT-BASED SCIENTIFIC SUMMARY
    # ========================================================

    summary = None
    summary_path = None

    if run_summary:

        print(
            "\n"
            + "=" * 80
        )

        print(
            "STEP 2 — GENERATING "
            "SCIENTIFIC SUMMARY"
        )

        print(
            "=" * 80
        )

        print(
            "\nGenerating scientific summary..."
        )

        summary = summarize_paper(
            paper_text
        )

        if not summary:

            raise RuntimeError(
                "Summary generation returned "
                "no output."
            )

        summary_path = (
            save_summary(
                summary=summary,
                output_dir=(
                    paths[
                        "summary_dir"
                    ]
                ),
            )
        )

        print(
            "\n"
            + "-" * 80
        )

        print(
            "TEXT SUMMARY"
        )

        print(
            "-" * 80
        )

        print(
            summary
        )

        print(
            "\n"
            + "-" * 80
        )

        print(
            f"Summary saved:"
        )

        print(
            f"  {summary_path}"
        )

    else:

        print(
            "\nSkipping text summarization."
        )

    # ========================================================
    # STEP 3 — FIGURE / LAYOUT ANALYSIS
    # ========================================================

    layout_results = None

    if run_figures:

        print(
            "\n"
            + "=" * 80
        )

        print(
            "STEP 3 — ANALYZING "
            "FIGURES AND LAYOUT"
        )

        print(
            "=" * 80
        )

        layout_results = (
            analyze_pdf_layout(
                pdf_path=pdf_path,
                output_dir=(
                    paths[
                        "layout_dir"
                    ]
                ),
                dpi=figure_dpi,
            )
        )

        print(
            "\nFigure/layout analysis complete."
        )

        print(
            "\nLayout outputs:"
        )

        print(
            f"  {paths['layout_dir']}"
        )

    else:

        print(
            "\nSkipping figure/layout analysis."
        )

    # ========================================================
    # FINAL OUTPUT SUMMARY
    # ========================================================

    print(
        "\n"
        + "=" * 80
    )

    print(
        "PROCESSING COMPLETE"
    )

    print(
        "=" * 80
    )

    print(
        f"\nPaper:"
    )

    print(
        f"  {paper_id}"
    )

    print(
        "\nPaper directory:"
    )

    print(
        f"  {paths['paper_dir']}"
    )

    print(
        "\nExtracted text:"
    )

    print(
        f"  {extracted_text_path}"
    )

    if summary_path:

        print(
            "\nText summary:"
        )

        print(
            f"  {summary_path}"
        )

    if run_figures:

        registry_path = os.path.join(
            paths[
                "layout_dir"
            ],
            "figure_registry.json",
        )

        print(
            "\nFigure registry:"
        )

        print(
            f"  {registry_path}"
        )

        print(
            "\nRendered pages:"
        )

        print(
            "  "
            +
            os.path.join(
                paths[
                    "layout_dir"
                ],
                "rendered",
            )
        )

        print(
            "\nDebug pages:"
        )

        print(
            "  "
            +
            os.path.join(
                paths[
                    "layout_dir"
                ],
                "debug",
            )
        )

    print(
        "\nFigure crops will go in:"
    )

    print(
        f"  {paths['figures_dir']}"
    )

    print(
        "\nFigure LLM analyses will go in:"
    )

    print(
        f"  {paths['figure_analysis_dir']}"
    )

    print(
        "\n"
        + "=" * 80
    )

    return {

        "paper_id": (
            paper_id
        ),

        "pdf_path": (
            pdf_path
        ),

        "paper_text": (
            paper_text
        ),

        "summary": (
            summary
        ),

        "summary_path": (
            summary_path
        ),

        "extracted_text_path": (
            extracted_text_path
        ),

        "layout_results": (
            layout_results
        ),

        "paths": (
            paths
        ),
    }


# ============================================================
# COMMAND-LINE INTERFACE
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Scientific paper AI processing pipeline."
        )
    )

    # --------------------------------------------------------
    # PDF
    # --------------------------------------------------------

    parser.add_argument(
        "pdf",
        help=(
            "Path to scientific PDF."
        ),
    )

    # --------------------------------------------------------
    # OUTPUT DIRECTORY
    # --------------------------------------------------------

    parser.add_argument(
        "--output-dir",
        default="outputs",
        help=(
            "Base output directory. "
            "Default: outputs"
        ),
    )
    parser.add_argument("--paper-id", default=None, help="Optional safe output identifier.")

    # --------------------------------------------------------
    # PIPELINE CONTROL
    # --------------------------------------------------------

    parser.add_argument(
        "--no-summary",
        action="store_true",
        help=(
            "Skip LLM text summarization."
        ),
    )

    parser.add_argument(
        "--no-figures",
        action="store_true",
        help=(
            "Skip figure/layout analysis."
        ),
    )

    # --------------------------------------------------------
    # FIGURE RENDERING
    # --------------------------------------------------------

    parser.add_argument(
        "--figure-dpi",
        type=int,
        default=150,
        help=(
            "DPI used when rendering PDF pages "
            "for figure analysis. Default: 150"
        ),
    )

    args = parser.parse_args()

    # ========================================================
    # RUN
    # ========================================================

    process_paper(
        pdf_path=args.pdf,

        base_output_dir=(
            args.output_dir
        ),
        paper_id_override=args.paper_id,

        run_summary=(
            not args.no_summary
        ),

        run_figures=(
            not args.no_figures
        ),

        figure_dpi=(
            args.figure_dpi
        ),
    )


if __name__ == "__main__":

    main()
