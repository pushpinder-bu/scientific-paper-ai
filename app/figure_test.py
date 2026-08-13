# app/figure_test.py

import os
import argparse

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    def load_dotenv():
        return False

from .figure_cropper import (
    crop_figure_from_registry
)

from .figure_vision import (
    analyze_scientific_figure
)


load_dotenv()


def save_analysis(
    figure_name,
    result,
    output_dir,
    suffix=""
):
    """
    Save vision analysis as Markdown.
    """

    os.makedirs(
        output_dir,
        exist_ok=True
    )

    safe_name = (
        figure_name
        .replace(
            " ",
            "_"
        )
        .replace(
            ".",
            ""
        )
    )

    output_path = os.path.join(
        output_dir,
        f"{safe_name}_analysis{suffix}.md"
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


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Analyze one scientific figure "
            "with a vision-capable OpenAI model."
        )
    )

    parser.add_argument(
        "--figure",
        required=True,
        help=(
            "Figure number, e.g. 1 or "
            "'Figure 1'."
        )
    )

    parser.add_argument(
        "--registry",
        default=(
            "outputs/layout_debug/"
            "figure_registry.json"
        ),
        help=(
            "Path to figure_registry.json"
        )
    )

    parser.add_argument(
        "--rendered-dir",
        default=(
            "outputs/layout_debug/"
            "rendered"
        ),
        help=(
            "Directory containing rendered pages."
        )
    )

    parser.add_argument(
        "--figure-dir",
        default=(
            "outputs/figures"
        ),
        help=(
            "Directory for cropped figures."
        )
    )

    parser.add_argument(
        "--analysis-dir",
        default=(
            "outputs/figure_analysis"
        ),
        help=(
            "Directory for LLM figure analyses."
        )
    )

    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
        help=(
            "DPI used when pages were rendered."
        )
    )

    parser.add_argument(
        "--model",
        default="gpt-5.6-terra",
        choices=[
            "gpt-5.6-luna",
            "gpt-5.6-terra",
            "gpt-5.6-sol",
            "gpt-5.6",
        ],
        help=(
            "OpenAI model."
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
            "max",
        ],
        help=(
            "Reasoning effort."
        )
    )

    parser.add_argument(
        "--detail",
        default="high",
        choices=[
            "low",
            "high",
            "auto",
        ],
        help=(
            "Image detail."
        )
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Crop and inspect the figure "
            "without calling the API."
        )
    )

    parser.add_argument(
        "--no-legend",
        action="store_true",
        help=(
            "Do not provide the extracted figure legend "
            "to the vision model."
        )
    )

    parser.add_argument(
        "--context-file",
        default=None,
        help=(
            "Optional text file containing "
            "Results/manuscript context."
        )
    )

    args = parser.parse_args()

    # ========================================================
    # CROP FIGURE
    # ========================================================

    print(
        "\n"
        + "=" * 70
    )

    print(
        "PREPARING FIGURE"
    )

    print(
        "=" * 70
    )

    figure_data = (
        crop_figure_from_registry(
            figure=args.figure,
            registry_path=args.registry,
            rendered_dir=args.rendered_dir,
            output_dir=args.figure_dir,
            dpi=args.dpi
        )
    )

    print(
        f"\nFigure: "
        f"{figure_data['figure']}"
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
        f"Image: "
        f"{figure_data['image_path']}"
    )

    caption = (
        figure_data[
            "caption"
        ]
    )

    # Keep original caption for diagnostics
    original_caption = caption

    if args.no_legend:

        caption = (
            "FIGURE LEGEND INTENTIONALLY WITHHELD. "
            "Analyze the scientific figure using only information "
            "visible in the image. Do not infer experimental details "
            "that cannot be determined from the figure itself."
        )

    if args.no_legend:

        print(
            "\nFigure legend: WITHHELD"
        )

        print(
            "Vision model will analyze the image only."
        )

    else:

        print(
            f"\nLegend characters: "
            f"{len(original_caption):,}"
        )

        print(
            "\nLegend preview:"
        )

        print(
            "-" * 70
        )

        print(
            original_caption[:800]
        )

        print(
            "-" * 70
        )

    # ========================================================
    # DRY RUN
    # ========================================================

    if args.dry_run:

        print(
            "\nDRY RUN — API NOT CALLED."
        )

        print(
            "\nOpen the cropped figure:"
        )

        print(
            f"open {figure_data['image_path']}"
        )

        return

    # ========================================================
    # OPTIONAL MANUSCRIPT CONTEXT
    # ========================================================

    manuscript_context = None

    if args.context_file:

        if not os.path.exists(
            args.context_file
        ):

            raise FileNotFoundError(
                f"Context file not found: "
                f"{args.context_file}"
            )

        with open(
            args.context_file,
            "r",
            encoding="utf-8"
        ) as f:

            manuscript_context = (
                f.read()
            )

    # ========================================================
    # API CALL
    # ========================================================

    print(
        "\n"
        + "=" * 70
    )

    print(
        "RUNNING VISION ANALYSIS"
    )

    print(
        "=" * 70
    )

    print(
        f"\nModel: "
        f"{args.model}"
    )

    print(
        f"Reasoning: "
        f"{args.reasoning}"
    )

    print(
        f"Image detail: "
        f"{args.detail}"
    )

    result = (
        analyze_scientific_figure(

            image_path=(
                figure_data[
                    "image_path"
                ]
            ),

            figure_name=(
                figure_data[
                    "figure"
                ]
            ),

            caption=caption,

            manuscript_context=(
                manuscript_context
            ),

            model=args.model,

            reasoning_effort=(
                args.reasoning
            ),

            image_detail=(
                args.detail
            )
        )
    )

    # ========================================================
    # PRINT RESULT
    # ========================================================

    print(
        "\n"
        + "=" * 70
    )

    print(
        "FIGURE ANALYSIS"
    )

    print(
        "=" * 70
    )

    print(
        "\n"
        + result[
            "analysis"
        ]
    )

    # ========================================================
    # SAVE RESULT
    # ========================================================

    if args.no_legend:

        suffix = "_image_only"

    else:

        suffix = "_image_plus_legend"

    analysis_path = save_analysis(
        figure_name=(
            figure_data[
                "figure"
            ]
        ),
        result=result,
        output_dir=(
            args.analysis_dir
        ),
        suffix=suffix
    )

    # ========================================================
    # USAGE
    # ========================================================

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
        f"{result['input_tokens']:,}"
    )

    print(
        f"Output tokens: "
        f"{result['output_tokens']:,}"
    )

    if (
        result[
            "cost"
        ]
        is not None
    ):

        cost = (
            result[
                "cost"
            ]
        )

        print(
            "\nEstimated standard API cost:"
        )

        print(
            f"  Input:  "
            f"${cost['input_cost']:.4f}"
        )

        print(
            f"  Output: "
            f"${cost['output_cost']:.4f}"
        )

        print(
            f"  Total:  "
            f"${cost['total_cost']:.4f}"
        )

    else:

        print(
            "\nCost calculation unavailable "
            "for this model."
        )

    print(
        "\nSaved analysis:"
    )

    print(
        analysis_path
    )


if __name__ == "__main__":
    main()
