import sys
import os

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    def load_dotenv():
        return False

from .figure_extractor import (
    analyze_pdf_layout,
    extract_pages_from_pdf
)

from .document import (
    document_stats
)

load_dotenv()


def main():

    if len(sys.argv) != 2:

        print(
            "\nUsage:"
        )

        print(
            "python -m app.main "
            "path/to/paper.pdf"
        )

        sys.exit(1)

    pdf_path = sys.argv[1]

    if not os.path.exists(
        pdf_path
    ):

        print(
            f"\nPDF not found: {pdf_path}"
        )

        sys.exit(1)

    # ======================================================
    # PDF text diagnostics
    # ======================================================

    print(
        f"\nReading PDF: {pdf_path}"
    )

    pages = extract_pages_from_pdf(
        pdf_path
    )

    paper_text = "\n\n".join(
        page["text"]
        for page in pages
    )

    stats = document_stats(
        paper_text
    )

    print(
        f"\nPages with text: "
        f"{len(pages)}"
    )

    print(
        f"Characters: "
        f"{stats['characters']:,}"
    )

    print(
        f"Words: "
        f"{stats['words']:,}"
    )

    print(
        f"Estimated tokens: "
        f"~{stats['estimated_tokens']:,}"
    )

    # ======================================================
    # Layout analysis
    # ======================================================

    print(
        "\n"
        + "=" * 70
    )

    print(
        "ANALYZING PDF VISUAL LAYOUT"
    )

    print(
        "=" * 70
    )

    results = analyze_pdf_layout(
        pdf_path,
        output_dir=(
            "outputs/layout_debug"
        ),
        dpi=150
    )

    # ======================================================
    # Summary
    # ======================================================

    print(
        "\n"
        + "=" * 70
    )

    print(
        "LAYOUT SUMMARY"
    )

    print(
        "=" * 70
    )

    for result in results:

        clusters = result[
            "visual_clusters"
        ]

        captions = result.get(
            "caption_blocks",
            result.get(
                "captions",
                []
            )
        )

        if (
            clusters
            or captions
        ):

            print(
                f"\nPage {result['page']}"
            )

            print(
                f"  Raster objects: "
                f"{len(result['raster_objects'])}"
            )

            print(
                f"  Vector objects: "
                f"{len(result['vector_objects'])}"
            )

            print(
                f"  Visual clusters: "
                f"{len(clusters)}"
            )

            print(
                f"  Caption candidates: "
                f"{len(captions)}"
            )

            # Show the strongest candidate regions

            for i, cluster in enumerate(
                clusters[:5],
                start=1
            ):

                print(
                    f"\n    Visual region {i}:"
                )

                print(
                    f"      bbox = "
                    f"({cluster['x0']:.1f}, "
                    f"{cluster['y0']:.1f}, "
                    f"{cluster['x1']:.1f}, "
                    f"{cluster['y1']:.1f})"
                )

                print(
                    f"      objects = "
                    f"{len(cluster['objects'])}"
                )

                print(
                    f"      nearby text = "
                    f"{len(cluster.get('text_objects', []))}"
                )

                print(
                    f"      score = "
                    f"{cluster['score']:.2f}"
                )

    # ======================================================
    # Output
    # ======================================================

    print(
        "\n"
        + "=" * 70
    )

    print(
        "DEBUG OUTPUT"
    )

    print(
        "=" * 70
    )

    print(
        "\nRendered pages:"
    )

    print(
        "outputs/layout_debug/rendered/"
    )

    print(
        "\nLayout debug images:"
    )

    print(
        "outputs/layout_debug/debug/"
    )

    print(
        "\nGeometry diagnostics:"
    )

    print(
        "outputs/layout_debug/geometry/"
    )

    print(
        "\nMetadata:"
    )

    print(
        "outputs/layout_debug/"
        "layout_metadata.json"
    )

    print(
        "\n"
        + "=" * 70
    )

    print(
        "LLM NOT CALLED."
    )

    print(
        "VISION MODEL NOT CALLED."
    )

    print(
        "=" * 70
    )


if __name__ == "__main__":
    main()
