try:
    import pymupdf
except ModuleNotFoundError:
    import fitz as pymupdf


def extract_text_from_pdf(pdf_path):
    """
    Extract text from a PDF file.

    Parameters
    ----------
    pdf_path : str
        Path to the PDF file.

    Returns
    -------
    str
        Extracted text.
    """

    document = pymupdf.open(pdf_path)

    pages = []

    for page_number, page in enumerate(document):
        text = page.get_text()

        if text.strip():
            pages.append(
                f"\n--- Page {page_number + 1} ---\n{text}"
            )

    document.close()

    return "\n".join(pages)
