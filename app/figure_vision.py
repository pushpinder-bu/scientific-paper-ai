model="gpt-5.6-terra"
reasoning="medium"
detail="high"

# app/figure_vision.py

import os
import base64
import mimetypes

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    def load_dotenv():
        return False

try:
    from openai import OpenAI
except ModuleNotFoundError:
    OpenAI = None

from .figure_prompts import (
    FIGURE_ANALYSIS_SYSTEM_PROMPT,
    build_figure_analysis_prompt
)


load_dotenv()


# ============================================================
# CURRENT STANDARD API PRICES
#
# USD per 1,000,000 tokens
# ============================================================

MODEL_PRICING = {

    "gpt-5.6-sol": {
        "input": 5.00,
        "output": 30.00,
    },

    "gpt-5.6": {
        "input": 5.00,
        "output": 30.00,
    },

    "gpt-5.6-terra": {
        "input": 2.50,
        "output": 15.00,
    },

    "gpt-5.6-luna": {
        "input": 1.00,
        "output": 6.00,
    },
}


# ============================================================
# IMAGE ENCODING
# ============================================================

def image_to_data_url(
    image_path
):
    """
    Encode a local image as a base64 data URL.
    """

    if not os.path.exists(
        image_path
    ):

        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    mime_type, _ = (
        mimetypes.guess_type(
            image_path
        )
    )

    if mime_type is None:

        mime_type = (
            "image/png"
        )

    with open(
        image_path,
        "rb"
    ) as f:

        encoded = (
            base64.b64encode(
                f.read()
            )
            .decode(
                "utf-8"
            )
        )

    return (
        f"data:{mime_type};base64,"
        f"{encoded}"
    )


# ============================================================
# COST CALCULATION
# ============================================================

def estimate_api_cost(
    model,
    input_tokens,
    output_tokens
):
    """
    Estimate request cost from reported token usage.

    Returns None if model pricing is unknown.
    """

    pricing = MODEL_PRICING.get(
        model
    )

    if pricing is None:

        return None

    input_cost = (
        input_tokens
        /
        1_000_000
        *
        pricing[
            "input"
        ]
    )

    output_cost = (
        output_tokens
        /
        1_000_000
        *
        pricing[
            "output"
        ]
    )

    return {
        "input_cost": (
            input_cost
        ),

        "output_cost": (
            output_cost
        ),

        "total_cost": (
            input_cost
            +
            output_cost
        )
    }


# ============================================================
# VISION ANALYSIS
# ============================================================

def analyze_scientific_figure(
    image_path,
    figure_name,
    caption,
    manuscript_context=None,
    model="gpt-5.6-terra",
    reasoning_effort="medium",
    image_detail="high",
    max_output_tokens=5000
):
    """
    Send one scientific figure to the OpenAI Responses API.

    Returns
    -------
    dict
        analysis
        response_id
        model
        input_tokens
        output_tokens
        cost
    """

    if OpenAI is None:

        raise ModuleNotFoundError(
            "The openai package is required for API analysis. "
            "Install dependencies with pip install -r requirements.txt."
        )

    client = OpenAI()

    image_url = image_to_data_url(
        image_path
    )

    user_prompt = (
        build_figure_analysis_prompt(
            figure_name=figure_name,
            caption=caption,
            manuscript_context=(
                manuscript_context
            )
        )
    )

    response = client.responses.create(

        model=model,

        reasoning={
            "effort": reasoning_effort
        },

        max_output_tokens=(
            max_output_tokens
        ),

        input=[
            {
                "role": "developer",

                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            FIGURE_ANALYSIS_SYSTEM_PROMPT
                        )
                    }
                ]
            },

            {
                "role": "user",

                "content": [
                    {
                        "type": "input_text",
                        "text": user_prompt
                    },

                    {
                        "type": "input_image",

                        "image_url": (
                            image_url
                        ),

                        "detail": (
                            image_detail
                        )
                    }
                ]
            }
        ]
    )

    # --------------------------------------------------------
    # Usage
    # --------------------------------------------------------

    input_tokens = 0
    output_tokens = 0

    if response.usage is not None:

        input_tokens = (
            response.usage.input_tokens
            or
            0
        )

        output_tokens = (
            response.usage.output_tokens
            or
            0
        )

    cost = estimate_api_cost(
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens
    )

    return {
        "analysis": (
            response.output_text
        ),

        "response_id": (
            response.id
        ),

        "model": model,

        "input_tokens": (
            input_tokens
        ),

        "output_tokens": (
            output_tokens
        ),

        "cost": cost
    }
