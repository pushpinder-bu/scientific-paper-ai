try:
    from openai import OpenAI
except ModuleNotFoundError:
    OpenAI = None

from .chunker import (
    create_chunks
)

from .prompts import (
    build_chunk_prompt,
    build_synthesis_prompt
)


def prepare_chunk_prompts(chunks):

    prompts = []

    total_chunks = len(chunks)

    for chunk in chunks:

        prompt = build_chunk_prompt(
            chunk_id=chunk["chunk_id"],
            total_chunks=total_chunks,
            start_page=chunk["start_page"],
            end_page=chunk["end_page"],
            text=chunk["text"]
        )

        prompts.append(
            {
                "chunk_id": chunk["chunk_id"],
                "start_page": chunk["start_page"],
                "end_page": chunk["end_page"],
                "estimated_tokens": chunk[
                    "estimated_tokens"
                ],
                "prompt": prompt
            }
        )

    return prompts


def summarize_chunk(
    client,
    prompt,
    model="gpt-5.4-mini"
):
    """
    Analyze one scientific-paper chunk.
    """

    response = client.responses.create(
        model=model,
        input=prompt
    )

    return response.output_text


def synthesize_summaries(
    client,
    chunk_summaries,
    model="gpt-5.4-mini"
):
    """
    Synthesize chunk-level scientific evidence
    into a paper-level summary.
    """

    combined = "\n\n".join(
        f"""
================ CHUNK {i + 1} ================

{summary}
"""
        for i, summary in enumerate(
            chunk_summaries
        )
    )

    prompt = build_synthesis_prompt(
        combined
    )

    response = client.responses.create(
        model=model,
        input=prompt
    )

    return response.output_text


def text_to_pages(
    text
):
    """
    Wrap plain extracted text in the page-aware structure
    used by the chunker.
    """

    return [
        {
            "page": 1,
            "text": text
        }
    ]


def summarize_paper(
    paper_text,
    model="gpt-5.4-mini",
    max_tokens_per_chunk=5000
):
    """
    Generate a paper-level scientific summary from PDF text.
    """

    chunks = create_chunks(
        text_to_pages(
            paper_text
        ),
        max_tokens=max_tokens_per_chunk
    )

    if not chunks:
        return ""

    if OpenAI is None:

        raise ModuleNotFoundError(
            "The openai package is required for text summarization. "
            "Install dependencies with pip install -r requirements.txt, "
            "or run app.main with --no-summary."
        )

    client = OpenAI()

    chunk_prompts = prepare_chunk_prompts(
        chunks
    )

    chunk_summaries = []

    for chunk_prompt in chunk_prompts:

        print(
            "  Summarizing chunk "
            f"{chunk_prompt['chunk_id']}/"
            f"{len(chunk_prompts)} "
            f"(pages {chunk_prompt['start_page']}-"
            f"{chunk_prompt['end_page']})..."
        )

        chunk_summaries.append(
            summarize_chunk(
                client=client,
                prompt=chunk_prompt[
                    "prompt"
                ],
                model=model
            )
        )

    if len(
        chunk_summaries
    ) == 1:

        return chunk_summaries[
            0
        ]

    print(
        "  Synthesizing chunk summaries..."
    )

    return synthesize_summaries(
        client=client,
        chunk_summaries=chunk_summaries,
        model=model
    )
