import re


def estimate_tokens(text):
    """
    Rough token estimate.

    This is intentionally approximate.
    A real tokenizer will be added later.
    """

    return len(text) // 4


def document_stats(text):

    characters = len(text)

    words = len(
        re.findall(r"\b\w+\b", text)
    )

    estimated_tokens = estimate_tokens(text)

    return {
        "characters": characters,
        "words": words,
        "estimated_tokens": estimated_tokens,
    }
