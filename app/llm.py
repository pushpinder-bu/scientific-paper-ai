# app/llm.py
"""
Provider-independent interface for communicating with an LLM.

Every OpenAI call in the pipeline goes through this module: plain text
generation, JSON-schema-constrained structured generation, and image+text
vision analysis. Centralizing calls here (instead of each module
instantiating its own OpenAI client with its own hardcoded model name) is
what lets retries, model configuration, and cost tracking apply uniformly
across figure_vision, paper_evidence, scientific_claims, summarizer, and
literature_context.
"""

import base64
import json
import mimetypes
import os
import time

from dotenv import load_dotenv

try:
    from openai import OpenAI
except ModuleNotFoundError:
    OpenAI = None

try:
    from openai import (
        APIConnectionError,
        APITimeoutError,
        InternalServerError,
        RateLimitError,
    )
    RETRYABLE_ERRORS = (APIConnectionError, APITimeoutError, InternalServerError, RateLimitError)
except ImportError:
    RETRYABLE_ERRORS = (Exception,)


load_dotenv()


# ============================================================
# CURRENT STANDARD API PRICES
#
# USD per 1,000,000 tokens. Extend this table when a new model is adopted.
# estimate_cost() returns None for an unrecognized model rather than
# guessing at a price.
# ============================================================

MODEL_PRICING = {
    "gpt-5": {"input": 5.00, "output": 30.00},
    "gpt-5-mini": {"input": 1.00, "output": 6.00},
    "gpt-5.4-mini": {"input": 1.00, "output": 6.00},
    "gpt-5.6": {"input": 5.00, "output": 30.00},
    "gpt-5.6-sol": {"input": 5.00, "output": 30.00},
    "gpt-5.6-terra": {"input": 2.50, "output": 15.00},
    "gpt-5.6-luna": {"input": 1.00, "output": 6.00},
}


# ============================================================
# PER-TASK MODEL DEFAULTS
#
# Each pipeline stage historically hardcoded its own model string in its
# own file. They now share one lookup: every task is still independently
# overridable via its own environment variable, but there is one place
# that knows what every stage currently uses.
# ============================================================

TASK_MODEL_ENV = {
    "summarizer": "SUMMARIZER_MODEL",
    "paper_evidence": "PAPER_EVIDENCE_MODEL",
    "scientific_claims": "SCIENTIFIC_CLAIMS_MODEL",
    "literature_classification": "LITERATURE_CLASSIFICATION_MODEL",
    "literature_query_expansion": "LITERATURE_QUERY_EXPANSION_MODEL",
    "figure_vision": "FIGURE_VISION_MODEL",
    "entity_index_extraction": "ENTITY_INDEX_MODEL",
}

TASK_MODEL_FALLBACK = {
    "summarizer": "gpt-5.4-mini",
    "paper_evidence": "gpt-5",
    "scientific_claims": "gpt-5",
    "literature_classification": "gpt-5",
    "literature_query_expansion": "gpt-5-mini",
    "figure_vision": "gpt-5.6-terra",
    # Correctly canonicalizing gene/protein aliases (e.g. recognizing PROCR,
    # EPCR, and CD201 as one entity rather than three) benefits from the
    # same tier as claims/evidence extraction, not the mini tier used for
    # best-effort brainstorming like literature_query_expansion.
    "entity_index_extraction": "gpt-5",
}


def default_model(task=None):
    """
    Resolve the model to use for a named pipeline task.

    OPENAI_MODEL is the general fallback for a task with no configured
    default; each task also has its own environment variable so an
    operator can swap one stage's model without touching code.
    """

    general_default = os.getenv("OPENAI_MODEL", "gpt-5-mini")

    if task is None:
        return general_default

    env_name = TASK_MODEL_ENV.get(task)

    if env_name is None:
        return general_default

    fallback = TASK_MODEL_FALLBACK.get(task, general_default)
    return os.getenv(env_name, fallback)


def estimate_cost(model, input_tokens, output_tokens):
    """
    Estimate request cost from reported token usage.

    Returns None if model pricing is unknown.
    """

    pricing = MODEL_PRICING.get(model)

    if pricing is None:
        return None

    input_cost = input_tokens / 1_000_000 * pricing["input"]
    output_cost = output_tokens / 1_000_000 * pricing["output"]

    return {
        "input_cost": input_cost,
        "output_cost": output_cost,
        "total_cost": input_cost + output_cost,
    }


def _image_to_data_url(image_path):
    """
    Encode a local image as a base64 data URL.
    """

    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    mime_type, _ = mimetypes.guess_type(image_path)

    if mime_type is None:
        mime_type = "image/png"

    with open(image_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")

    return f"data:{mime_type};base64,{encoded}"


class LLMClient:
    """
    Provider-independent interface for communicating with an LLM.
    """

    def __init__(self, provider=None, max_retries=2, retry_base_delay=1.5):

        self.provider = (provider or os.getenv("LLM_PROVIDER", "openai")).lower()

        if self.provider != "openai":
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

        if OpenAI is None:
            raise ModuleNotFoundError(
                "The openai package is required for LLM calls. "
                "Install dependencies with pip install -r requirements.txt."
            )

        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY is not set. "
                "Add it to your .env file."
            )

        self.model = default_model()
        self.client = OpenAI(api_key=api_key)
        self.max_retries = max_retries
        self.retry_base_delay = retry_base_delay

    # ------------------------------------------------------------------
    # internal helpers
    # ------------------------------------------------------------------

    def _with_retries(self, call):
        """
        Retry a request a small number of times on transient failures
        (rate limits, connection drops, timeouts, 5xx responses).

        Before this, a structured or vision call had no retry at all: one
        rate-limit response meant an immediate, silent fallback to a much
        weaker heuristic somewhere downstream. Errors that are not in
        RETRYABLE_ERRORS (bad schema, bad arguments, auth failures) are
        raised immediately without wasting retries.
        """

        last_error = None

        for attempt in range(self.max_retries + 1):

            try:
                return call()

            except RETRYABLE_ERRORS as error:
                last_error = error

                if attempt >= self.max_retries:
                    raise

                time.sleep(self.retry_base_delay * (2 ** attempt))

        raise last_error

    @staticmethod
    def _usage(response):
        input_tokens = 0
        output_tokens = 0

        if getattr(response, "usage", None) is not None:
            input_tokens = response.usage.input_tokens or 0
            output_tokens = response.usage.output_tokens or 0

        return input_tokens, output_tokens

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------

    def generate(
        self,
        system_prompt,
        user_prompt,
        model=None,
        reasoning_effort=None,
        task=None,
    ):
        """
        Send a plain-text prompt to the configured LLM.

        Returns the output text only.
        """

        model = model or default_model(task)

        kwargs = {
            "model": model,
            "input": user_prompt,
        }

        if system_prompt:
            kwargs["instructions"] = system_prompt

        if reasoning_effort:
            kwargs["reasoning"] = {"effort": reasoning_effort}

        response = self._with_retries(lambda: self.client.responses.create(**kwargs))

        return response.output_text

    def generate_structured(
        self,
        system_prompt,
        user_prompt,
        schema,
        schema_name,
        schema_description="",
        model=None,
        reasoning_effort="medium",
        task=None,
    ):
        """
        JSON-schema-constrained structured generation.

        Returns (parsed_dict, usage, response_id).
        """

        model = model or default_model(task)

        def call():
            messages = []

            if system_prompt:
                messages.append({
                    "role": "developer",
                    "content": [{"type": "input_text", "text": system_prompt}],
                })

            messages.append({
                "role": "user",
                "content": [{"type": "input_text", "text": user_prompt}],
            })

            kwargs = {
                "model": model,
                "input": messages,
                "text": {
                    "format": {
                        "type": "json_schema",
                        "name": schema_name,
                        "description": schema_description,
                        "schema": schema,
                        "strict": True,
                    }
                },
            }

            if reasoning_effort:
                kwargs["reasoning"] = {"effort": reasoning_effort}

            return self.client.responses.create(**kwargs)

        response = self._with_retries(call)

        if not response.output_text:
            raise RuntimeError("The API returned no structured output.")

        try:
            parsed = json.loads(response.output_text)
        except json.JSONDecodeError as error:
            raise RuntimeError("Structured output could not be decoded as JSON.") from error

        input_tokens, output_tokens = self._usage(response)
        usage = {"input_tokens": input_tokens, "output_tokens": output_tokens}

        return parsed, usage, response.id

    def generate_vision(
        self,
        system_prompt,
        user_prompt,
        image_path,
        model=None,
        reasoning_effort="medium",
        image_detail="high",
        max_output_tokens=5000,
        task="figure_vision",
    ):
        """
        Send one image + prompt to a vision-capable model.

        Returns
        -------
        dict
            analysis, response_id, model, input_tokens, output_tokens, cost
        """

        model = model or default_model(task)
        image_url = _image_to_data_url(image_path)

        def call():
            return self.client.responses.create(
                model=model,
                reasoning={"effort": reasoning_effort},
                max_output_tokens=max_output_tokens,
                input=[
                    {
                        "role": "developer",
                        "content": [{"type": "input_text", "text": system_prompt}],
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": user_prompt},
                            {
                                "type": "input_image",
                                "image_url": image_url,
                                "detail": image_detail,
                            },
                        ],
                    },
                ],
            )

        response = self._with_retries(call)
        input_tokens, output_tokens = self._usage(response)
        cost = estimate_cost(model, input_tokens, output_tokens)

        return {
            "analysis": response.output_text,
            "response_id": response.id,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": cost,
        }
