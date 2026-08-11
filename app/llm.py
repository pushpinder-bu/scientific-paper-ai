import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


class LLMClient:
    """
    Provider-independent interface for communicating with an LLM.
    """

    def __init__(self):

        self.provider = os.getenv(
            "LLM_PROVIDER",
            "openai"
        ).lower()

        if self.provider == "openai":

            api_key = os.getenv("OPENAI_API_KEY")

            if not api_key:
                raise ValueError(
                    "OPENAI_API_KEY is not set. "
                    "Add it to your .env file."
                )

            self.model = os.getenv(
                "OPENAI_MODEL",
                "gpt-5-mini"
            )

            self.client = OpenAI(
                api_key=api_key
            )

        else:

            raise ValueError(
                f"Unsupported LLM provider: {self.provider}"
            )

    def generate(
        self,
        system_prompt,
        user_prompt
    ):
        """
        Send a prompt to the configured LLM.
        """

        if self.provider == "openai":

            response = self.client.responses.create(
                model=self.model,
                instructions=system_prompt,
                input=user_prompt
            )

            return response.output_text

        raise RuntimeError(
            f"Provider '{self.provider}' is not implemented."
        )
