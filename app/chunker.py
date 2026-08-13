import re


def estimate_tokens(text):
    """
    Rough estimate of token count.

    This is only used for planning chunk sizes.
    A real tokenizer will be added later.
    """

    return len(text) // 4


def split_text_into_paragraphs(text):
    """
    Split page text into paragraphs.
    """

    paragraphs = re.split(
        r"\n\s*\n",
        text
    )

    return [
        paragraph.strip()
        for paragraph in paragraphs
        if paragraph.strip()
    ]


def create_chunks(
    pages,
    max_tokens=5000
):
    """
    Create page-aware, paragraph-preserving chunks.

    Parameters
    ----------
    pages : list of dict
        Output from extract_pages_from_pdf().

    max_tokens : int
        Approximate maximum number of tokens per chunk.

    Returns
    -------
    list of dict
        Chunk information including page range and text.
    """

    chunks = []

    current_text = []
    current_pages = []

    current_tokens = 0

    for page in pages:

        page_number = page["page"]
        page_text = page["text"]

        paragraphs = split_text_into_paragraphs(
            page_text
        )

        for paragraph in paragraphs:

            paragraph_tokens = estimate_tokens(
                paragraph
            )

            # If adding this paragraph would make the
            # chunk too large, finalize the current chunk.
            if (
                current_text
                and
                current_tokens + paragraph_tokens
                > max_tokens
            ):

                chunks.append(
                    {
                        "chunk_id": len(chunks) + 1,
                        "start_page": min(current_pages),
                        "end_page": max(current_pages),
                        "estimated_tokens": current_tokens,
                        "text": "\n\n".join(
                            current_text
                        )
                    }
                )

                current_text = []
                current_pages = []
                current_tokens = 0

            current_text.append(
                paragraph
            )

            current_pages.append(
                page_number
            )

            current_tokens += paragraph_tokens

    # Add final chunk
    if current_text:

        chunks.append(
            {
                "chunk_id": len(chunks) + 1,
                "start_page": min(current_pages),
                "end_page": max(current_pages),
                "estimated_tokens": current_tokens,
                "text": "\n\n".join(
                    current_text
                )
            }
        )

    return chunks
