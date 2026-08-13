# app/figure_batch_test.py

import os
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
        suffix = "image_plus_legend"

    elif mode == "no-legend":
        suffix = "image_only"

    else:
        suffix = mode

    output_path = os.path.join(
        output_dir,
        f"{safe_name}_{suffix}.md"
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as f:

        f.write(
            result["analysis"]
        )

    return output_path


def save_batch_summary(
    records,
    output_path,
):
    """
    Save API usage / cost information for all calls.
    """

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
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Batch-test scientific figure analysis "
            "with and/or without figure legends."
        )
    )

    parser.add_argument(
        "--figures",
        nargs="+",
        required=True,
        help=(
            "Figures to analyze. Example: "
            "--figures 2 3"
        ),
    )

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

    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
    )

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

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Extract figures but do not call the API."
        ),
    )

    args = parser.parse_args()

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

    # ========================================================
    # LOOP THROUGH FIGURES
    # ========================================================

    for figure_number in args.figures:

        print(
            "\n"
            + "=" * 80
        )

        print(
            f"PREPARING FIGURE {figure_number}"
        )

        print(
            "=" * 80
        )

        # ----------------------------------------------------
        # Crop only once
        # ----------------------------------------------------

        figure_data = (
            crop_figure_from_registry(
                figure=figure_number,
                registry_path=args.registry,
                rendered_dir=args.rendered_dir,
                output_dir=args.figure_dir,
                dpi=args.dpi,
            )
        )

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

        # ----------------------------------------------------
        # Dry-run: crop only
        # ----------------------------------------------------

        if args.dry_run:

            print(
                "\nDRY RUN — API NOT CALLED."
            )

            continue

        # ====================================================
        # RUN REQUESTED MODES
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
            # API call
            # ------------------------------------------------

            result = (
                analyze_scientific_figure(
                    image_path=image_path,
                    figure_name=figure_name,
                    caption=caption_for_model,
                    manuscript_context=None,
                    model=args.model,
                    reasoning_effort=args.reasoning,
                    image_detail=args.detail,
                )
            )

            # ------------------------------------------------
            # Save analysis
            # ------------------------------------------------

            analysis_path = (
                save_analysis(
                    figure_name=figure_name,
                    result=result,
                    output_dir=args.analysis_dir,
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
            # Cost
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

            # Small pause between API calls
            time.sleep(
                1
            )

    # ========================================================
    # SAVE BATCH SUMMARY
    # ========================================================

    if not args.dry_run:

        summary_path = os.path.join(
            args.analysis_dir,
            "batch_summary.json",
        )

        os.makedirs(
            args.analysis_dir,
            exist_ok=True,
        )

        save_batch_summary(
            batch_records,
            summary_path,
        )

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

        print(
            f"\nBatch summary:"
        )

        print(
            summary_path
        )


if __name__ == "__main__":
    main()
