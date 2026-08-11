import sys

from .pdf_parser import extract_text_from_pdf
from .summarizer import summarize_paper


def main():

    if len(sys.argv) != 2:

        print(
            "Usage:\n"
            "python -m app.main path/to/paper.pdf"
        )

        sys.exit(1)

    pdf_path = sys.argv[1]

    try:

        print(
            f"\nReading PDF: {pdf_path}"
        )

        paper_text = extract_text_from_pdf(
            pdf_path
        )

        if not paper_text.strip():

            raise ValueError(
                "No text could be extracted from the PDF."
            )

        print(
            f"Extracted "
            f"{len(paper_text):,} characters."
        )

        print(
            "\nGenerating scientific summary...\n"
        )

        summary = summarize_paper(
            paper_text
        )

        print(summary)

    except FileNotFoundError:

        print(
            f"Error: PDF not found: {pdf_path}"
        )

        sys.exit(1)

    except Exception as error:

        print(
            "\nError while processing the paper:"
        )

        print(error)

        sys.exit(1)


if __name__ == "__main__":
    main()
