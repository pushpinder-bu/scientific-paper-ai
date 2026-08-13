from openai import OpenAI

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
