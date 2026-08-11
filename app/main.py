import sys

from .pdf_parser import extract_text_from_pdf
from .summarizer import summarize_paper


def main():

    if len(sys.argv) != 2:
        print("Usage:")
        print("python -m app.main path/to/paper.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]

    print(f"\nReading PDF: {pdf_path}")

    paper_text = extract_text_from_pdf(pdf_path)

    print(f"Extracted {len(paper_text):,} characters.")

    print("\nGenerating summary...\n")

    try:
        summary = summarize_paper(paper_text)
    except RuntimeError as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)

    print(summary)


if __name__ == "__main__":
    main()
