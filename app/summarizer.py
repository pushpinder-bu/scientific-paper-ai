from .llm import LLMClient
from .prompts import (
    SYSTEM_PROMPT,
    SUMMARY_PROMPT
)


def summarize_paper(paper_text):

    llm = LLMClient()

    prompt = SUMMARY_PROMPT.format(
        paper_text=paper_text
    )

    return llm.generate(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=prompt
    )
