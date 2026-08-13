# app/figure_cropper.py

import os
import json

from PIL import Image


def load_figure_registry(registry_path):
    """
    Load figure_registry.json.
    """

    if not os.path.exists(registry_path):

        raise FileNotFoundError(
            f"Figure registry not found: {registry_path}"
        )

    with open(
        registry_path,
        "r",
        encoding="utf-8"
    ) as f:

        return json.load(f)


def normalize_requested_figure(
    figure
):
    """
    Normalize user input.

    Examples
    --------
    1
    "1"
    "Figure 1"
        -> "figure 1"
    """

    text = str(
        figure
    ).strip()

    if text.lower().startswith(
        "figure"
    ):

        return text.lower()

    return (
        f"figure {text}".lower()
    )


def find_figure_entry(
    registry,
    figure
):
    """
    Find a figure in the registry.
    """

    requested = (
        normalize_requested_figure(
            figure
        )
    )

    for entry in registry:

        figure_name = str(
            entry.get(
                "figure",
                ""
            )
        ).strip().lower()

        if figure_name == requested:

            return entry

    # --------------------------------------------------------
    # Slightly more permissive fallback
    # --------------------------------------------------------

    requested_number = (
        requested
        .replace(
            "figure",
            ""
        )
        .strip()
    )

    for entry in registry:

        number = str(
            entry.get(
                "number",
                ""
            )
        ).strip()

        if (
            number.lower()
            ==
            requested_number.lower()
        ):

            return entry

    available = [
        entry.get(
            "figure"
        )
        for entry
        in registry
    ]

    raise ValueError(
        "\nFigure not found in registry.\n"
        f"Requested: {figure}\n"
        f"Available: {available}"
    )


def load_layout_metadata_for_registry(
    registry_path
):
    """
    Load layout metadata next to the figure registry.
    """

    metadata_path = os.path.join(
        os.path.dirname(
            registry_path
        ),
        "layout_metadata.json"
    )

    if not os.path.exists(
        metadata_path
    ):

        return []

    with open(
        metadata_path,
        "r",
        encoding="utf-8"
    ) as f:

        return json.load(f)


def infer_visual_from_layout_metadata(
    registry,
    entry,
    page_results
):
    """
    Infer a missing visual page from ordered full-page figures.

    Some preprints store figure legends first and place full-page
    figure images later. In that case the registry may contain a
    caption entry without a visual association.
    """

    if not page_results:
        return None

    visual_candidates = []

    for page_result in page_results:

        clusters = page_result.get(
            "visual_clusters",
            []
        )

        if not clusters:
            continue

        clusters = sorted(
            clusters,
            key=lambda cluster: cluster.get(
                "score",
                0
            ),
            reverse=True
        )

        visual_candidates.append(
            {
                "page": page_result[
                    "page"
                ],
                "cluster": clusters[0]
            }
        )

    if not visual_candidates:
        return None

    unassigned_entries = [
        item
        for item in registry
        if item.get(
            "visual_page"
        ) is None
    ]

    try:

        entry_index = unassigned_entries.index(
            entry
        )

    except ValueError:

        return None

    later_candidates = [
        candidate
        for candidate in visual_candidates
        if candidate[
            "page"
        ]
        >
        entry.get(
            "caption_page",
            0
        )
    ]

    if entry_index >= len(
        later_candidates
    ):

        return None

    candidate = later_candidates[
        entry_index
    ]

    cluster = candidate[
        "cluster"
    ]

    bbox = cluster.get(
        "figure_bbox"
    )

    if bbox is None:

        bbox = {
            "x0": cluster[
                "x0"
            ],
            "y0": cluster[
                "y0"
            ],
            "x1": cluster[
                "x1"
            ],
            "y1": cluster[
                "y1"
            ],
        }

    return {
        "visual_page": candidate[
            "page"
        ],
        "visual_bbox": bbox,
        "visual_cluster_id": cluster.get(
            "cluster_id"
        ),
        "association_method": (
            "ordered_later_visual_page"
        )
    }


def pdf_bbox_to_pixels(
    bbox,
    dpi
):
    """
    Convert PDF coordinates (72 points/inch)
    to rendered image pixels.
    """

    scale = (
        dpi
        /
        72.0
    )

    return (
        int(
            bbox["x0"]
            *
            scale
        ),

        int(
            bbox["y0"]
            *
            scale
        ),

        int(
            bbox["x1"]
            *
            scale
        ),

        int(
            bbox["y1"]
            *
            scale
        )
    )


def crop_figure_from_registry(
    figure,
    registry_path=(
        "outputs/layout_debug/"
        "figure_registry.json"
    ),
    rendered_dir=(
        "outputs/layout_debug/"
        "rendered"
    ),
    output_dir=(
        "outputs/figures"
    ),
    dpi=150,
    padding_points=4
):
    """
    Crop one detected scientific figure using
    figure_registry.json.

    Returns
    -------
    dict
        figure
        image_path
        caption
        entry
    """

    registry = load_figure_registry(
        registry_path
    )

    entry = find_figure_entry(
        registry,
        figure
    )

    visual_page = entry.get(
        "visual_page"
    )

    bbox = entry.get(
        "visual_bbox"
    )

    if (
        visual_page is None
        or
        not bbox
    ):

        inferred = infer_visual_from_layout_metadata(
            registry=registry,
            entry=entry,
            page_results=load_layout_metadata_for_registry(
                registry_path
            )
        )

        if inferred is not None:

            entry.update(
                inferred
            )

            visual_page = entry.get(
                "visual_page"
            )

            bbox = entry.get(
                "visual_bbox"
            )

    if visual_page is None:

        raise ValueError(
            f"No visual page was associated "
            f"with {entry.get('figure')}."
        )

    if not bbox:

        raise ValueError(
            f"No visual bounding box was stored "
            f"for {entry.get('figure')}."
        )

    rendered_path = os.path.join(
        rendered_dir,
        f"page_{int(visual_page):02d}.png"
    )

    if not os.path.exists(
        rendered_path
    ):

        raise FileNotFoundError(
            "Rendered page not found:\n"
            f"{rendered_path}"
        )

    # --------------------------------------------------------
    # Add small padding in PDF coordinate space
    # --------------------------------------------------------

    padded_bbox = {
        "x0": max(
            0,
            bbox["x0"]
            -
            padding_points
        ),

        "y0": max(
            0,
            bbox["y0"]
            -
            padding_points
        ),

        "x1": (
            bbox["x1"]
            +
            padding_points
        ),

        "y1": (
            bbox["y1"]
            +
            padding_points
        )
    }

    pixel_bbox = pdf_bbox_to_pixels(
        padded_bbox,
        dpi=dpi
    )

    page_image = Image.open(
        rendered_path
    ).convert(
        "RGB"
    )

    # --------------------------------------------------------
    # Clip to image bounds
    # --------------------------------------------------------

    x0, y0, x1, y1 = pixel_bbox

    x0 = max(
        0,
        x0
    )

    y0 = max(
        0,
        y0
    )

    x1 = min(
        page_image.width,
        x1
    )

    y1 = min(
        page_image.height,
        y1
    )

    if (
        x1 <= x0
        or
        y1 <= y0
    ):

        raise ValueError(
            "Invalid figure crop coordinates."
        )

    cropped = page_image.crop(
        (
            x0,
            y0,
            x1,
            y1
        )
    )

    os.makedirs(
        output_dir,
        exist_ok=True
    )

    safe_name = (
        entry.get(
            "figure",
            str(figure)
        )
        .replace(
            " ",
            "_"
        )
        .replace(
            ".",
            ""
        )
    )

    output_path = os.path.join(
        output_dir,
        f"{safe_name}.png"
    )

    cropped.save(
        output_path
    )

    return {
        "figure": entry.get(
            "figure"
        ),

        "image_path": output_path,

        "caption": entry.get(
            "caption",
            ""
        ),

        "visual_page": (
            visual_page
        ),

        "caption_pages": entry.get(
            "caption_pages",
            [
                entry.get(
                    "caption_page"
                )
            ]
        ),

        "entry": entry
    }
