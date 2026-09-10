# app/figure_vision.py
"""
Send scientific figures to a vision-capable LLM for analysis.

The actual API call, retry behavior, model selection, and cost estimation
now live in app.llm.LLMClient so every stage of the pipeline shares one
call path. MODEL_PRICING, estimate_api_cost, and image_to_data_url are kept
here as thin aliases in case anything imports them directly from this
module.
"""

from .figure_prompts import (
    FIGURE_ANALYSIS_SYSTEM_PROMPT,
    build_figure_analysis_prompt,
)
from .llm import LLMClient, MODEL_PRICING, _image_to_data_url, estimate_cost

# Backward-compatible aliases: this module used to own pricing/cost/encoding.
image_to_data_url = _image_to_data_url
estimate_api_cost = estimate_cost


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
    max_output_tokens=5000,
):
    """
    Send one scientific figure to the configured vision-capable LLM.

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

    user_prompt = build_figure_analysis_prompt(
        figure_name=figure_name,
        caption=caption,
        manuscript_context=manuscript_context,
    )

    client = LLMClient()

    return client.generate_vision(
        system_prompt=FIGURE_ANALYSIS_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        image_path=image_path,
        model=model,
        reasoning_effort=reasoning_effort,
        image_detail=image_detail,
        max_output_tokens=max_output_tokens,
    )
