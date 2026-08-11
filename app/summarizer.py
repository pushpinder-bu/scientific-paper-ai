import os

from dotenv import load_dotenv
from openai import OpenAI

from .prompts import SYSTEM_PROMPT, SUMMARY_PROMPT


load_dotenv()


def get_openai_client():
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Add it to your environment or create "
            "a .env file in the project root with OPENAI_API_KEY=your_api_key."
        )

    return OpenAI(api_key=api_key)


def summarize_paper(paper_text):
    """
    Generate a scientific summary from extracted paper text.
    """
    client = get_openai_client()

    prompt = SUMMARY_PROMPT.format(
        paper_text=paper_text
    )

    response = client.responses.create(
        model="gpt-5-mini",
        instructions=SYSTEM_PROMPT,
        input=prompt
    )

    return response.output_text
