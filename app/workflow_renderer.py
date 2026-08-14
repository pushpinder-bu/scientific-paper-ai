# app/workflow_renderer.py

import os
import textwrap

from PIL import (
    Image,
    ImageDraw,
    ImageFont,
)


# ============================================================
# FONT HELPERS
# ============================================================

def get_font(
    size=28,
    bold=False,
):
    """
    Try common system fonts, then fall back to PIL default.
    """

    candidates = []

    if bold:

        candidates = [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Helvetica Bold.ttf",
            "/Library/Fonts/Arial Bold.ttf",
        ]

    else:

        candidates = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Helvetica.ttf",
            "/Library/Fonts/Arial.ttf",
        ]

    for path in candidates:

        if os.path.exists(
            path
        ):

            return ImageFont.truetype(
                path,
                size
            )

    return ImageFont.load_default()


# ============================================================
# TEXT WRAPPING
# ============================================================

def wrap_text(
    text,
    width=48,
):
    return "\n".join(
        textwrap.wrap(
            str(text),
            width=width,
        )
    )


# ============================================================
# ARROW
# ============================================================

def draw_arrow(
    draw,
    x,
    y1,
    y2,
):
    """
    Draw vertical arrow.
    """

    draw.line(
        (
            x,
            y1,
            x,
            y2 - 12,
        ),
        fill="black",
        width=4,
    )

    draw.polygon(
        [
            (
                x,
                y2,
            ),
            (
                x - 8,
                y2 - 14,
            ),
            (
                x + 8,
                y2 - 14,
            ),
        ],
        fill="black",
    )


# ============================================================
# WORKFLOW RENDERER
# ============================================================

def render_workflow(
    workflow_steps,
    output_path,
    title="Experimental Workflow",
    width=1400,
):
    """
    Render workflow_steps from paper_evidence.json
    as a clean vertical scientific workflow.

    Parameters
    ----------
    workflow_steps : list
        Evidence workflow steps.

    output_path : str
        PNG output path.
    """

    if not workflow_steps:

        return None

    workflow_steps = sorted(
        workflow_steps,
        key=lambda x: x.get(
            "step",
            999
        )
    )

    title_font = get_font(
        size=40,
        bold=True,
    )

    label_font = get_font(
        size=28,
        bold=True,
    )

    text_font = get_font(
        size=22,
        bold=False,
    )

    step_number_font = get_font(
        size=24,
        bold=True,
    )

    margin_x = 120

    box_width = (
        width
        -
        2 * margin_x
    )

    box_padding = 28

    gap = 70

    title_height = 110

    # --------------------------------------------------------
    # Estimate box heights
    # --------------------------------------------------------

    box_heights = []

    wrapped_steps = []

    for step in workflow_steps:

        label = wrap_text(
            step.get(
                "label",
                ""
            ),
            width=42,
        )

        description = wrap_text(
            step.get(
                "description",
                ""
            ),
            width=85,
        )

        wrapped_steps.append(
            (
                label,
                description,
            )
        )

        label_lines = max(
            1,
            label.count("\n") + 1,
        )

        description_lines = max(
            1,
            description.count("\n") + 1,
        )

        height = (
            box_padding * 2
            +
            label_lines * 36
            +
            14
            +
            description_lines * 29
        )

        box_heights.append(
            max(
                height,
                150,
            )
        )

    total_height = (
        title_height
        +
        sum(
            box_heights
        )
        +
        gap
        *
        (
            len(
                workflow_steps
            )
            -
            1
        )
        +
        100
    )

    image = Image.new(
        "RGB",
        (
            width,
            total_height,
        ),
        "white",
    )

    draw = ImageDraw.Draw(
        image
    )

    # --------------------------------------------------------
    # Title
    # --------------------------------------------------------

    title_bbox = draw.textbbox(
        (
            0,
            0,
        ),
        title,
        font=title_font,
    )

    title_width = (
        title_bbox[
            2
        ]
        -
        title_bbox[
            0
        ]
    )

    draw.text(
        (
            (
                width
                -
                title_width
            )
            /
            2,
            35,
        ),
        title,
        fill="black",
        font=title_font,
    )

    current_y = (
        title_height
    )

    # --------------------------------------------------------
    # Steps
    # --------------------------------------------------------

    for index, (
        step,
        wrapped,
        box_height,
    ) in enumerate(
        zip(
            workflow_steps,
            wrapped_steps,
            box_heights,
        )
    ):

        label, description = (
            wrapped
        )

        x0 = margin_x
        x1 = (
            width
            -
            margin_x
        )

        y0 = current_y
        y1 = (
            current_y
            +
            box_height
        )

        # ----------------------------------------------------
        # Box
        # ----------------------------------------------------

        draw.rounded_rectangle(
            (
                x0,
                y0,
                x1,
                y1,
            ),
            radius=25,
            outline="black",
            width=3,
            fill="white",
        )

        # ----------------------------------------------------
        # Step circle
        # ----------------------------------------------------

        circle_radius = 28

        circle_x = (
            x0
            +
            48
        )

        circle_y = (
            y0
            +
            48
        )

        draw.ellipse(
            (
                circle_x
                -
                circle_radius,

                circle_y
                -
                circle_radius,

                circle_x
                +
                circle_radius,

                circle_y
                +
                circle_radius,
            ),
            outline="black",
            width=3,
            fill="white",
        )

        number = str(
            step.get(
                "step",
                index + 1
            )
        )

        number_bbox = (
            draw.textbbox(
                (
                    0,
                    0,
                ),
                number,
                font=step_number_font,
            )
        )

        number_width = (
            number_bbox[
                2
            ]
            -
            number_bbox[
                0
            ]
        )

        number_height = (
            number_bbox[
                3
            ]
            -
            number_bbox[
                1
            ]
        )

        draw.text(
            (
                circle_x
                -
                number_width
                /
                2,

                circle_y
                -
                number_height
                /
                2
                -
                2,
            ),
            number,
            fill="black",
            font=step_number_font,
        )

        # ----------------------------------------------------
        # Label
        # ----------------------------------------------------

        text_x = (
            x0
            +
            100
        )

        text_y = (
            y0
            +
            25
        )

        draw.multiline_text(
            (
                text_x,
                text_y,
            ),
            label,
            fill="black",
            font=label_font,
            spacing=6,
        )

        label_lines = (
            label.count(
                "\n"
            )
            +
            1
        )

        description_y = (
            text_y
            +
            label_lines
            *
            36
            +
            12
        )

        draw.multiline_text(
            (
                text_x,
                description_y,
            ),
            description,
            fill="black",
            font=text_font,
            spacing=6,
        )

        # ----------------------------------------------------
        # Arrow
        # ----------------------------------------------------

        if (
            index
            <
            len(
                workflow_steps
            )
            -
            1
        ):

            arrow_x = (
                width
                //
                2
            )

            draw_arrow(
                draw,
                arrow_x,
                y1 + 8,
                y1 + gap - 8,
            )

        current_y = (
            y1
            +
            gap
        )

    # ========================================================
    # SAVE
    # ========================================================

    directory = os.path.dirname(
        output_path
    )

    if directory:

        os.makedirs(
            directory,
            exist_ok=True,
        )

    image.save(
        output_path
    )

    return output_path
