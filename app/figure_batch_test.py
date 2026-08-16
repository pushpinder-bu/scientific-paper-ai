# app/figure_batch_test.py

import os
import re
import argparse
import json
import time

from .figure_cropper import (
    crop_figure_from_registry,
    load_figure_registry,
)

from .figure_vision import (
    analyze_scientific_figure,
)


# ============================================================
# HELPERS
# ============================================================

def sanitize_name(text):
    return (
        str(text)
        .replace(" ", "_")
        .replace(".", "")
        .replace("/", "_")
    )


# ============================================================
# FIGURE NUMBER PARSING
# ============================================================

def figure_sort_key(value):
    """
    Natural-ish sorting for figure numbers.

    Examples
    --------
    1
    2
    10
    2A

    rather than lexical:
    1
    10
    2
    """

    text = str(value).strip()

    match = re.match(
        r"^(\d+)([A-Za-z]*)$",
        text
    )

    if match:

        number = int(
            match.group(1)
        )

        suffix = (
            match.group(2)
            .lower()
        )

        return (
            number,
            suffix
        )

    return (
        10**9,
        text.lower()
    )


# ============================================================
# AUTOMATIC FIGURE DISCOVERY
# ============================================================

def discover_main_figures(
    registry_path
):
    """
    Read figure_registry.json and identify all main-paper figures.

    Supplementary / Extended Data figures are excluded.

    Returns
    -------
    list[str]

    Example
    -------
    ["1", "2", "3", "4", "5", "6"]
    """

    registry = load_figure_registry(
        registry_path
    )

    figures = []

    for entry in registry:

        # ----------------------------------------------------
        # Preferred: use explicit registry kind
        # ----------------------------------------------------

        kind = str(
            entry.get(
                "kind",
                ""
            )
        ).strip().lower()

        figure_name = str(
            entry.get(
                "figure",
                ""
            )
        ).strip()

        number = str(
            entry.get(
                "number",
                ""
            )
        ).strip()

        # ----------------------------------------------------
        # Exclude Supplementary / Extended Data
        # ----------------------------------------------------

        lower_name = (
            figure_name.lower()
        )

        is_supplementary = (
            kind in {
                "supplementary",
                "extended"
            }

            or

            "supplement" in lower_name

            or

            "extended data" in lower_name
        )

        if is_supplementary:
            continue

        # ----------------------------------------------------
        # Explicit main figure
        # ----------------------------------------------------

        if kind == "main":

            if number:
                figures.append(
                    number
                )

            continue

        # ----------------------------------------------------
        # Fallback for older registries that may not
        # contain "kind".
        # ----------------------------------------------------

        match = re.match(
            r"^Figure\s+([0-9]+[A-Za-z]?)$",
            figure_name,
            re.IGNORECASE
        )

        if match:

            figures.append(
                match.group(1)
            )

    # --------------------------------------------------------
    # Deduplicate
    # --------------------------------------------------------

    figures = list(
        dict.fromkeys(
            figures
        )
    )

    # --------------------------------------------------------
    # Natural sorting
    # --------------------------------------------------------

    figures.sort(
        key=figure_sort_key
    )

    if not figures:

        raise RuntimeError(
            "\nNo main figures were found in:\n"
            f"{registry_path}\n\n"
            "Check figure_registry.json to confirm that "
            "figures were detected correctly."
        )

    return figures


# ============================================================
# SAVE ANALYSIS
# ============================================================

def save_analysis(
    figure_name,
    result,
    output_dir,
    mode,
):
    """
    Save one figure analysis as Markdown.
    """

    os.makedirs(
        output_dir,
        exist_ok=True
    )

    safe_name = sanitize_name(
        figure_name
    )

    if mode == "legend":

        suffix = (
            "image_plus_legend"
        )

    elif mode == "no-legend":

        suffix = (
            "image_only"
        )

    else:

        suffix = mode

    output_path = os.path.join(
        output_dir,
        (
            f"{safe_name}_"
            f"{suffix}.md"
        )
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as f:

        f.write(
            result[
                "analysis"
            ]
        )

    return output_path


# ============================================================
# SAVE BATCH SUMMARY
# ============================================================

def save_batch_summary(
    records,
    output_path,
):
    """
    Save API usage / cost information for all calls.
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
            records,
            f,
            indent=2,
            ensure_ascii=False,
        )


# ============================================================
# DISPLAY DISCOVERED FIGURES
# ============================================================

def print_figure_selection(
    figures,
    automatic=False,
):
    print(
        "\n"
        + "=" * 80
    )

    print(
        "FIGURE SELECTION"
    )

    print(
        "=" * 80
    )

    if automatic:

        print(
            "\nAutomatically discovered "
            "main figures:"
        )

    else:

        print(
            "\nManually requested figures:"
        )

    print(
        "\n  "
        +
        ", ".join(
            f"Figure {x}"
            for x
            in figures
        )
    )

    print(
        f"\nTotal figures: "
        f"{len(figures)}"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Batch-test scientific figure analysis "
            "with and/or without figure legends."
        )
    )

    # ========================================================
    # FIGURE SELECTION
    # ========================================================

    figure_group = (
        parser.add_mutually_exclusive_group(
            required=True
        )
    )

    figure_group.add_argument(
        "--all",
        action="store_true",
        help=(
            "Automatically discover and analyze "
            "all main figures in figure_registry.json. "
            "Supplementary and Extended Data figures "
            "are excluded."
        ),
    )

    figure_group.add_argument(
        "--figures",
        nargs="+",
        help=(
            "Analyze only selected figures. "
            "Useful for debugging. "
            "Example: --figures 2 3"
        ),
    )

    # ========================================================
    # MODE
    # ========================================================

    parser.add_argument(
        "--mode",
        choices=[
            "legend",
            "no-legend",
            "both",
        ],
        default="legend",
        help=(
            "legend = image + legend; "
            "no-legend = image only; "
            "both = run both experiments."
        ),
    )

    # ========================================================
    # INPUT / OUTPUT PATHS
    # ========================================================

    parser.add_argument(
        "--registry",
        default=(
            "outputs/layout_debug/"
            "figure_registry.json"
        ),
    )

    parser.add_argument(
        "--rendered-dir",
        default=(
            "outputs/layout_debug/"
            "rendered"
        ),
    )

    parser.add_argument(
        "--figure-dir",
        default=(
            "outputs/figures"
        ),
    )

    parser.add_argument(
        "--analysis-dir",
        default=(
            "outputs/figure_analysis"
        ),
    )

    # ========================================================
    # IMAGE SETTINGS
    # ========================================================

    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
    )

    # ========================================================
    # LLM SETTINGS
    # ========================================================

    parser.add_argument(
        "--model",
        default="gpt-5.6-terra",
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
            "max",
        ],
    )

    parser.add_argument(
        "--detail",
        default="high",
        choices=[
            "low",
            "high",
            "auto",
        ],
    )

    # ========================================================
    # DRY RUN
    # ========================================================

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Extract figures but do not call the API."
        ),
    )

    args = parser.parse_args()

    # ========================================================
    # DETERMINE FIGURES
    # ========================================================

    if args.all:

        figures = (
            discover_main_figures(
                registry_path=(
                    args.registry
                )
            )
        )

        automatic = True

    else:

        figures = [
            str(x)
            for x
            in args.figures
        ]

        automatic = False

    print_figure_selection(
        figures=figures,
        automatic=automatic,
    )

    # ========================================================
    # DETERMINE MODES
    # ========================================================

    if args.mode == "both":

        modes = [
            "legend",
            "no-legend",
        ]

    else:

        modes = [
            args.mode
        ]

    # ========================================================
    # BATCH RECORDS
    # ========================================================

    batch_records = []

    total_input_tokens = 0
    total_output_tokens = 0
    total_cost = 0.0

    successful_figures = []
    failed_figures = []

    # ========================================================
    # LOOP THROUGH FIGURES
    # ========================================================

    for figure_number in figures:

        print(
            "\n"
            + "=" * 80
        )

        print(
            f"PREPARING FIGURE "
            f"{figure_number}"
        )

        print(
            "=" * 80
        )

        # ----------------------------------------------------
        # Crop figure
        # ----------------------------------------------------

        try:

            figure_data = (
                crop_figure_from_registry(
                    figure=figure_number,
                    registry_path=(
                        args.registry
                    ),
                    rendered_dir=(
                        args.rendered_dir
                    ),
                    output_dir=(
                        args.figure_dir
                    ),
                    dpi=args.dpi,
                )
            )

        except Exception as error:

            print(
                "\nWARNING: Figure "
                f"{figure_number} "
                "could not be prepared."
            )

            print(
                f"Reason: {error}"
            )

            failed_figures.append(
                {
                    "figure": (
                        figure_number
                    ),

                    "stage": (
                        "crop"
                    ),

                    "error": (
                        str(error)
                    ),
                }
            )

            # ------------------------------------------------
            # Don't let one problematic figure stop
            # the entire paper.
            # ------------------------------------------------

            continue

        figure_name = (
            figure_data[
                "figure"
            ]
        )

        image_path = (
            figure_data[
                "image_path"
            ]
        )

        original_caption = (
            figure_data.get(
                "caption",
                ""
            )
        )

        print(
            f"\nFigure: "
            f"{figure_name}"
        )

        print(
            f"Image: "
            f"{image_path}"
        )

        print(
            f"Visual page: "
            f"{figure_data['visual_page']}"
        )

        print(
            f"Caption pages: "
            f"{figure_data['caption_pages']}"
        )

        print(
            f"Legend characters: "
            f"{len(original_caption):,}"
        )

        successful_figures.append(
            figure_name
        )

        # ====================================================
        # DRY RUN
        # ====================================================

        if args.dry_run:

            print(
                "\nDRY RUN — API NOT CALLED."
            )

            continue

        # ====================================================
        # LLM ANALYSIS
        # ====================================================

        for mode in modes:

            print(
                "\n"
                + "-" * 80
            )

            print(
                f"{figure_name}: "
                f"{mode.upper()}"
            )

            print(
                "-" * 80
            )

            # ------------------------------------------------
            # Caption
            # ------------------------------------------------

            if mode == "legend":

                caption_for_model = (
                    original_caption
                )

            else:

                caption_for_model = (
                    "FIGURE LEGEND INTENTIONALLY WITHHELD. "
                    "Analyze this figure using only information "
                    "visible in the image. Do not assume sample "
                    "sizes, statistical methods, treatment "
                    "definitions, pathway identities, or other "
                    "metadata that are not directly visible."
                )

            # ------------------------------------------------
            # API CALL
            # ------------------------------------------------

            try:

                result = (
                    analyze_scientific_figure(
                        image_path=(
                            image_path
                        ),
                        figure_name=(
                            figure_name
                        ),
                        caption=(
                            caption_for_model
                        ),
                        manuscript_context=None,
                        model=args.model,
                        reasoning_effort=(
                            args.reasoning
                        ),
                        image_detail=(
                            args.detail
                        ),
                    )
                )

            except Exception as error:

                print(
                    "\nWARNING: LLM analysis "
                    f"failed for {figure_name}."
                )

                print(
                    f"Reason: {error}"
                )

                failed_figures.append(
                    {
                        "figure": (
                            figure_name
                        ),

                        "mode": mode,

                        "stage": (
                            "llm"
                        ),

                        "error": (
                            str(error)
                        ),
                    }
                )

                continue

            # ------------------------------------------------
            # SAVE
            # ------------------------------------------------

            analysis_path = (
                save_analysis(
                    figure_name=(
                        figure_name
                    ),
                    result=result,
                    output_dir=(
                        args.analysis_dir
                    ),
                    mode=mode,
                )
            )

            print(
                f"\nSaved:"
            )

            print(
                analysis_path
            )

            print(
                f"\nInput tokens: "
                f"{result['input_tokens']:,}"
            )

            print(
                f"Output tokens: "
                f"{result['output_tokens']:,}"
            )

            # ------------------------------------------------
            # COST
            # ------------------------------------------------

            call_cost = None

            if (
                result.get(
                    "cost"
                )
                is not None
            ):

                call_cost = (
                    result[
                        "cost"
                    ][
                        "total_cost"
                    ]
                )

                print(
                    f"Estimated cost: "
                    f"${call_cost:.4f}"
                )

                total_cost += (
                    call_cost
                )

            total_input_tokens += (
                result[
                    "input_tokens"
                ]
            )

            total_output_tokens += (
                result[
                    "output_tokens"
                ]
            )

            # ------------------------------------------------
            # RECORD
            # ------------------------------------------------

            batch_records.append(
                {
                    "figure": (
                        figure_name
                    ),

                    "mode": mode,

                    "image": (
                        image_path
                    ),

                    "analysis_file": (
                        analysis_path
                    ),

                    "input_tokens": (
                        result[
                            "input_tokens"
                        ]
                    ),

                    "output_tokens": (
                        result[
                            "output_tokens"
                        ]
                    ),

                    "estimated_cost": (
                        call_cost
                    ),

                    "model": (
                        args.model
                    ),
                }
            )

            # ------------------------------------------------
            # SMALL PAUSE
            # ------------------------------------------------

            time.sleep(
                1
            )

    # ========================================================
    # DRY-RUN SUMMARY
    # ========================================================

    if args.dry_run:

        print(
            "\n"
            + "=" * 80
        )

        print(
            "DRY RUN COMPLETE"
        )

        print(
            "=" * 80
        )

        print(
            f"\nFigures discovered/requested: "
            f"{len(figures)}"
        )

        print(
            f"Figures successfully prepared: "
            f"{len(successful_figures)}"
        )

        if successful_figures:

            print(
                "\nPrepared:"
            )

            for name in successful_figures:

                print(
                    f"  - {name}"
                )

        if failed_figures:

            print(
                "\nFailures:"
            )

            for failure in failed_figures:

                print(
                    f"  - "
                    f"{failure['figure']}: "
                    f"{failure['error']}"
                )

        print(
            "\nAPI NOT CALLED."
        )

        return

    # ========================================================
    # SAVE BATCH SUMMARY
    # ========================================================

    summary_path = os.path.join(
        args.analysis_dir,
        "batch_summary.json",
    )

    os.makedirs(
        args.analysis_dir,
        exist_ok=True,
    )

    summary_data = {
        "figures_requested": (
            figures
        ),

        "automatic_figure_discovery": (
            automatic
        ),

        "successful_figures": (
            successful_figures
        ),

        "failed_figures": (
            failed_figures
        ),

        "model": (
            args.model
        ),

        "mode": (
            args.mode
        ),

        "total_input_tokens": (
            total_input_tokens
        ),

        "total_output_tokens": (
            total_output_tokens
        ),

        "estimated_total_cost": (
            total_cost
        ),

        "analyses": (
            batch_records
        ),
    }

    save_batch_summary(
        summary_data,
        summary_path,
    )

    # ========================================================
    # FINAL SUMMARY
    # ========================================================

    print(
        "\n"
        + "=" * 80
    )

    print(
        "BATCH COMPLETE"
    )

    print(
        "=" * 80
    )

    print(
        f"\nFigures discovered/requested: "
        f"{len(figures)}"
    )

    print(
        f"Figures successfully prepared: "
        f"{len(successful_figures)}"
    )

    print(
        f"Figure analyses completed: "
        f"{len(batch_records)}"
    )

    print(
        f"\nTotal input tokens: "
        f"{total_input_tokens:,}"
    )

    print(
        f"Total output tokens: "
        f"{total_output_tokens:,}"
    )

    print(
        f"Estimated total cost: "
        f"${total_cost:.4f}"
    )

    if failed_figures:

        print(
            f"\nFailures: "
            f"{len(failed_figures)}"
        )

        for failure in failed_figures:

            print(
                f"  - "
                f"{failure.get('figure')}: "
                f"{failure.get('error')}"
            )

    print(
        f"\nBatch summary:"
    )

    print(
        summary_path
    )


if __name__ == "__main__":
    main()
