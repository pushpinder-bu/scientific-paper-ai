# app/panel_extractor.py

import os
import re
import json
from pathlib import Path

from PIL import Image


# ============================================================
# BASIC IO
# ============================================================

def load_json(path):

    if not os.path.exists(path):

        raise FileNotFoundError(
            f"File not found: {path}"
        )

    with open(
        path,
        "r",
        encoding="utf-8",
    ) as f:

        return json.load(f)


def save_json(
    data,
    path,
):

    directory = os.path.dirname(path)

    if directory:

        os.makedirs(
            directory,
            exist_ok=True,
        )

    with open(
        path,
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            data,
            f,
            indent=2,
            ensure_ascii=False,
        )


# ============================================================
# REFERENCE NORMALIZATION
# ============================================================

def normalize_dashes(text):

    return (
        str(text)
        .replace("–", "-")
        .replace("—", "-")
        .replace("−", "-")
    )


def normalize_reference_key(text):
    """
    Examples
    --------
    Figure 1E -> figure1e
    1E       -> figure1e
    1E-G     -> figure1e-g
    """

    text = normalize_dashes(text)

    text = re.sub(
        r"\bfigure\b",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"\bfig\.?\b",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"\s+",
        "",
        text,
    )

    return (
        "figure"
        +
        text.lower()
    )


# ============================================================
# PANEL REFERENCE PARSING
# ============================================================

def expand_panel_expression(expression):
    """Expand panel expressions such as A-C or A,C,E-G."""

    if not expression:

        return []

    expression = normalize_dashes(
        expression
    )
    panels = []

    for part in re.split(
        r"\s*,\s*",
        expression,
    ):
        part = part.strip()

        if not part:

            continue

        range_match = re.fullmatch(
            r"([A-Za-z])\s*-\s*([A-Za-z])",
            part,
        )

        if range_match:
            first = range_match.group(1).lower()
            last = range_match.group(2).lower()
            start = ord(first)
            end = ord(last)

            if end < start:
                expanded = [first]

            else:
                expanded = [
                    chr(code)
                    for code in range(
                        start,
                        end + 1,
                    )
                ]

        else:
            single_match = re.fullmatch(
                r"[A-Za-z]",
                part,
            )
            expanded = (
                [part.lower()]
                if single_match
                else []
            )

        for panel in expanded:
            if panel not in panels:
                panels.append(panel)

    return panels


def parse_panel_reference(reference):
    """
    Parse references such as:

        1C
        Figure 1C
        1E-G
        Figure 2B-D
        Figure 3

    Returns
    -------
    dict or None
    """

    if not reference:

        return None

    original = str(reference)
    text = normalize_dashes(
        original
    ).strip()

    # ========================================================
    # TABLES
    # ========================================================

    extended_table_match = re.search(
        r"\bextended\s+data\s+table\s*(\d+)",
        text,
        flags=re.IGNORECASE,
    )

    if extended_table_match:
        number = int(
            extended_table_match.group(1)
        )

        return {
            "kind": "extended_table",
            "number": number,
            "panels": [],
            "canonical": f"Extended Data Table {number}",
            "original": original,
        }

    table_match = re.search(
        r"\btable\s*(\d+)",
        text,
        flags=re.IGNORECASE,
    )

    if table_match:
        number = int(
            table_match.group(1)
        )

        return {
            "kind": "table",
            "number": number,
            "panels": [],
            "canonical": f"Table {number}",
            "original": original,
        }

    # ========================================================
    # EXTENDED DATA FIGURE
    # ========================================================

    extended_match = re.search(
        r"\bextended\s+data\s+"
        r"(?:fig(?:ure)?\.?\s*)?"
        r"(\d+)"
        r"\s*"
        r"([A-Za-z](?:\s*[-,]\s*[A-Za-z])*)?",
        text,
        flags=re.IGNORECASE,
    )

    if extended_match:
        number = int(
            extended_match.group(1)
        )
        panels = expand_panel_expression(
            extended_match.group(2)
        )
        canonical = (
            f"Extended Data Figure {number}"
        )

        return {
            "kind": "extended",
            "number": number,
            "panels": panels,
            "canonical": canonical,
            "original": original,
        }

    # ========================================================
    # SUPPLEMENTARY FIGURE
    # ========================================================

    supp_match = re.search(
        r"\b(?:supplementary|supplemental)\s+"
        r"fig(?:ure)?\.?\s*"
        r"(\d+)"
        r"\s*"
        r"([A-Za-z](?:\s*[-,]\s*[A-Za-z])*)?",
        text,
        flags=re.IGNORECASE,
    )

    if supp_match:
        number = int(
            supp_match.group(1)
        )
        panels = expand_panel_expression(
            supp_match.group(2)
        )
        canonical = (
            f"Supplementary Figure {number}"
        )

        return {
            "kind": "supplementary",
            "number": number,
            "panels": panels,
            "canonical": canonical,
            "original": original,
        }

    # ========================================================
    # MAIN FIGURE
    # ========================================================

    main_match = re.search(
        r"(?:\bfig(?:ure)?\.?\s*)?"
        r"(\d+)"
        r"\s*"
        r"([A-Za-z](?:\s*[-,]\s*[A-Za-z])*)?",
        text,
        flags=re.IGNORECASE,
    )

    if not main_match:
        return None

    number = int(
        main_match.group(1)
    )
    panels = expand_panel_expression(
        main_match.group(2)
    )
    canonical = (
        f"Figure {number}"
    )

    return {
        "kind": "main",
        "number": number,
        "panels": panels,
        "canonical": canonical,
        "original": original,
    }


# ============================================================
# REGISTRY / PAGE LOOKUP
# ============================================================

def normalize_registry_kind(entry):
    """Return the normalized figure kind for a registry entry."""

    kind = str(
        entry.get(
            "kind",
            "",
        )
    ).strip().lower()

    if kind in {
        "main",
        "extended",
        "supplementary",
    }:

        return kind

    parsed = parse_panel_reference(
        entry.get(
            "figure",
            "",
        )
    )

    return (
        parsed["kind"]
        if parsed
        else None
    )


def registry_entry_number(entry):
    """Return the numeric figure identifier for a registry entry."""

    number = entry.get(
        "number"
    )

    if number is not None:
        try:
            return int(number)
        except (TypeError, ValueError):
            pass

    figure_name = str(
        entry.get(
            "figure",
            "",
        )
    )
    match = re.search(
        r"(\d+)",
        figure_name,
    )

    if match:
        return int(
            match.group(1)
        )

    return None


def find_figure_registry_entry(
    registry,
    parsed_reference,
):
    """Match both figure type and number."""

    wanted_kind = parsed_reference[
        "kind"
    ]
    wanted_number = parsed_reference[
        "number"
    ]

    for entry in registry:
        entry_kind = normalize_registry_kind(
            entry
        )
        entry_number = registry_entry_number(
            entry
        )

        if (
            entry_kind == wanted_kind
            and
            entry_number == wanted_number
        ):

            return entry

    return None


def find_page_metadata(
    layout_metadata,
    page_number,
):

    for page in layout_metadata:

        if (
            page.get("page")
            ==
            page_number
        ):

            return page

    return None


# ============================================================
# GEOMETRY HELPERS
# ============================================================

def bbox_width(bbox):

    return max(
        0,
        bbox["x1"]
        -
        bbox["x0"],
    )


def bbox_height(bbox):

    return max(
        0,
        bbox["y1"]
        -
        bbox["y0"],
    )


def bbox_center(bbox):

    return (
        (
            bbox["x0"]
            +
            bbox["x1"]
        )
        /
        2,

        (
            bbox["y0"]
            +
            bbox["y1"]
        )
        /
        2,
    )


def clip_bbox(
    bbox,
    parent,
):

    return {
        "x0": max(
            parent["x0"],
            bbox["x0"],
        ),

        "y0": max(
            parent["y0"],
            bbox["y0"],
        ),

        "x1": min(
            parent["x1"],
            bbox["x1"],
        ),

        "y1": min(
            parent["y1"],
            bbox["y1"],
        ),
    }


def union_bboxes(
    boxes
):

    if not boxes:

        return None

    return {
        "x0": min(
            b["x0"]
            for b
            in boxes
        ),

        "y0": min(
            b["y0"]
            for b
            in boxes
        ),

        "x1": max(
            b["x1"]
            for b
            in boxes
        ),

        "y1": max(
            b["y1"]
            for b
            in boxes
        ),
    }


def expand_bbox(
    bbox,
    parent,
    pad_x,
    pad_y,
):

    expanded = {
        "x0": (
            bbox["x0"]
            -
            pad_x
        ),

        "y0": (
            bbox["y0"]
            -
            pad_y
        ),

        "x1": (
            bbox["x1"]
            +
            pad_x
        ),

        "y1": (
            bbox["y1"]
            +
            pad_y
        ),
    }

    return clip_bbox(
        expanded,
        parent,
    )


# ============================================================
# PANEL LABELS
# ============================================================

def point_inside(
    x,
    y,
    bbox,
    tolerance=5,
):

    return (
        x
        >=
        bbox["x0"]
        -
        tolerance

        and

        x
        <=
        bbox["x1"]
        +
        tolerance

        and

        y
        >=
        bbox["y0"]
        -
        tolerance

        and

        y
        <=
        bbox["y1"]
        +
        tolerance
    )


def get_figure_panel_labels(
    page_metadata,
    figure_bbox,
):
    """
    Retrieve panel letters already found by figure_extractor.py.

    We intentionally rely on PDF geometry rather than OCR.
    """

    labels = []

    for block in page_metadata.get(
        "panel_labels",
        []
    ):

        text = (
            str(
                block.get(
                    "text",
                    ""
                )
            )
            .strip()
            .lower()
        )

        if (
            len(text) != 1
            or
            not text.isalpha()
        ):

            continue

        cx, cy = bbox_center(
            block
        )

        if not point_inside(
            cx,
            cy,
            figure_bbox,
            tolerance=12,
        ):

            continue

        item = dict(
            block
        )

        item[
            "panel_letter"
        ] = text

        labels.append(
            item
        )

    # --------------------------------------------------------
    # Remove obvious duplicate detections.
    # Keep upper-left occurrence for duplicate letters.
    # --------------------------------------------------------

    labels = sorted(
        labels,
        key=lambda x: (
            x["y0"],
            x["x0"],
        ),
    )

    unique = {}

    for label in labels:

        letter = label[
            "panel_letter"
        ]

        if letter not in unique:

            unique[
                letter
            ] = label

    return list(
        unique.values()
    )


# ============================================================
# ROW GROUPING
# ============================================================

def group_panel_labels_into_rows(
    labels,
    figure_bbox,
):
    """
    Scientific figures frequently consist of rows of panels.

    Instead of midpoint-partitioning the entire figure, we infer
    approximate rows first.
    """

    if not labels:

        return []

    figure_height = bbox_height(
        figure_bbox
    )

    row_tolerance = max(
        10,
        figure_height
        *
        0.045,
    )

    labels = sorted(
        labels,
        key=lambda x: (
            x["y0"],
            x["x0"],
        ),
    )

    rows = []

    for label in labels:

        cy = bbox_center(
            label
        )[1]

        assigned = False

        for row in rows:

            row_y = sum(
                bbox_center(
                    item
                )[1]
                for item
                in row
            ) / len(row)

            if (
                abs(
                    cy
                    -
                    row_y
                )
                <=
                row_tolerance
            ):

                row.append(
                    label
                )

                assigned = True

                break

        if not assigned:

            rows.append(
                [
                    label
                ]
            )

    for row in rows:

        row.sort(
            key=lambda x: x["x0"]
        )

    rows.sort(
        key=lambda row: min(
            item["y0"]
            for item
            in row
        )
    )

    return rows


# ============================================================
# PANEL CELL
# ============================================================

def find_row_for_label(
    target,
    rows,
):

    for index, row in enumerate(
        rows
    ):

        for item in row:

            if (
                item["panel_letter"]
                ==
                target["panel_letter"]
            ):

                return (
                    index,
                    row,
                )

    return (
        None,
        None,
    )


def infer_panel_cell(
    target,
    rows,
    figure_bbox,
):
    """
    Infer a generous panel region.

    Important:
    The panel letter is treated as the approximate TOP-LEFT
    anchor of a panel, not its center.

    This is deliberately different from the earlier cropper.
    """

    figure_width = bbox_width(
        figure_bbox
    )

    figure_height = bbox_height(
        figure_bbox
    )

    row_index, row = (
        find_row_for_label(
            target,
            rows,
        )
    )

    if row is None:

        return figure_bbox.copy()

    tx, ty = bbox_center(
        target
    )

    target_index = row.index(
        target
    )

    # ========================================================
    # LEFT
    # ========================================================

    x0 = (
        target["x0"]
        -
        figure_width
        *
        0.020
    )

    x0 = max(
        figure_bbox["x0"],
        x0,
    )

    # ========================================================
    # RIGHT
    #
    # Use the next panel anchor as a boundary.
    # Since panel letters live near upper-left corners, this is
    # more generous than midpoint-based cropping.
    # ========================================================

    if (
        target_index
        <
        len(row)
        -
        1
    ):

        next_panel = row[
            target_index + 1
        ]

        x1 = (
            next_panel["x0"]
            -
            figure_width
            *
            0.012
        )

    else:

        x1 = figure_bbox[
            "x1"
        ]

    # ========================================================
    # TOP
    # ========================================================

    y0 = (
        target["y0"]
        -
        figure_height
        *
        0.018
    )

    y0 = max(
        figure_bbox["y0"],
        y0,
    )

    # ========================================================
    # BOTTOM
    #
    # Find the nearest lower panel whose x-position falls within
    # this panel's horizontal domain.
    # ========================================================

    lower_candidates = []

    for later_row in rows[
        row_index + 1:
    ]:

        for candidate in later_row:

            cx, cy = bbox_center(
                candidate
            )

            if (
                cx
                >=
                x0
                -
                figure_width
                *
                0.02

                and

                cx
                <=
                x1
                +
                figure_width
                *
                0.02

                and

                cy > ty
            ):

                lower_candidates.append(
                    candidate
                )

        if lower_candidates:

            break

    if lower_candidates:

        nearest_y = min(
            item["y0"]
            for item
            in lower_candidates
        )

        y1 = (
            nearest_y
            -
            figure_height
            *
            0.012
        )

    else:

        y1 = figure_bbox[
            "y1"
        ]

    cell = {
        "x0": x0,
        "y0": y0,
        "x1": x1,
        "y1": y1,
    }

    return clip_bbox(
        cell,
        figure_bbox,
    )


# ============================================================
# EVIDENCE REGION
# ============================================================

def infer_evidence_region(
    requested_panels,
    labels,
    figure_bbox,
):
    """
    Build ONE evidence region for a panel or panel range.

    Example
    -------
    E-G -> union of E, F and G panel regions.

    The crop is intentionally generous.
    """

    # --------------------------------------------------------
    # Entire figure
    # --------------------------------------------------------

    if not requested_panels:

        return (
            figure_bbox.copy(),
            [],
        )

    lookup = {
        label[
            "panel_letter"
        ]: label

        for label
        in labels
    }

    detected = [
        panel

        for panel
        in requested_panels

        if panel
        in lookup
    ]

    # --------------------------------------------------------
    # No useful panel anchors:
    # use the whole figure rather than return a bad tiny crop.
    # --------------------------------------------------------

    if not detected:

        return (
            figure_bbox.copy(),
            [],
        )

    # If fewer than half of a multi-panel request were detected,
    # whole-figure context is safer than pretending segmentation
    # succeeded.
    if (
        len(
            requested_panels
        )
        >=
        2

        and

        len(detected)
        <
        max(
            1,
            len(
                requested_panels
            )
            /
            2,
        )
    ):

        return (
            figure_bbox.copy(),
            detected,
        )

    rows = (
        group_panel_labels_into_rows(
            labels,
            figure_bbox,
        )
    )

    panel_cells = []

    for panel in detected:

        panel_cells.append(
            infer_panel_cell(
                target=lookup[
                    panel
                ],
                rows=rows,
                figure_bbox=figure_bbox,
            )
        )

    region = union_bboxes(
        panel_cells
    )

    if region is None:

        return (
            figure_bbox.copy(),
            detected,
        )

    # --------------------------------------------------------
    # Generous padding.
    #
    # For reports, extra context is preferable to losing an
    # axis label, scale bar, legend, or treatment label.
    # --------------------------------------------------------

    figure_width = bbox_width(
        figure_bbox
    )

    figure_height = bbox_height(
        figure_bbox
    )

    number_requested = len(
        requested_panels
    )

    if number_requested == 1:

        pad_x = (
            figure_width
            *
            0.035
        )

        pad_y = (
            figure_height
            *
            0.035
        )

    else:

        pad_x = (
            figure_width
            *
            0.025
        )

        pad_y = (
            figure_height
            *
            0.030
        )

    region = expand_bbox(
        region,
        figure_bbox,
        pad_x=pad_x,
        pad_y=pad_y,
    )

    return (
        region,
        detected,
    )


# ============================================================
# PDF -> PIXEL CONVERSION
# ============================================================

def pdf_bbox_to_pixels(
    bbox,
    dpi,
):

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
        ),
    )


# ============================================================
# ALIASES
# ============================================================

def make_reference_aliases(
    parsed,
):
    """
    Allows one grouped image to satisfy multiple references.

    Example
    -------
    Figure 1E-G maps to:

        figure1e-g
        figure1e
        figure1f
        figure1g
    """

    kind = parsed[
        "kind"
    ]

    number = parsed[
        "number"
    ]

    panels = parsed[
        "panels"
    ]

    if kind == "main":
        prefix = f"figure{number}"

    elif kind == "extended":
        prefix = f"extendeddatafigure{number}"

    elif kind == "supplementary":
        prefix = f"supplementaryfigure{number}"

    else:
        prefix = f"{kind}{number}"

    aliases = {
        prefix
    }

    for panel in panels:
        aliases.add(
            f"{prefix}"
            f"{panel.lower()}"
        )

    if len(panels) > 1:
        aliases.add(
            f"{prefix}"
            f"{panels[0].lower()}"
            f"-"
            f"{panels[-1].lower()}"
        )

    return sorted(
        aliases
    )


# ============================================================
# FILE NAME
# ============================================================

def evidence_filename(
    parsed,
):

    figure_number = parsed[
        "number"
    ]

    figure_prefix = {
        "main": "Figure",
        "extended": "Extended_Data_Figure",
        "supplementary": "Supplementary_Figure",
    }.get(
        parsed["kind"],
        "Figure",
    )

    panels = parsed[
        "panels"
    ]

    if not panels:

        return (
            f"{figure_prefix}_"
            f"{figure_number}"
            f"_evidence.png"
        )

    if len(panels) == 1:

        panel_text = (
            panels[
                0
            ].upper()
        )

    else:

        panel_text = (
            panels[
                0
            ].upper()
            +
            "-"
            +
            panels[
                -1
            ].upper()
        )

    return (
        f"{figure_prefix}_"
        f"{figure_number}"
        f"{panel_text}"
        f"_evidence.png"
    )


# ============================================================
# EXTRACT ONE EVIDENCE REGION
# ============================================================

def crop_evidence_region(
    reference,
    registry,
    layout_metadata,
    rendered_dir,
    output_dir,
    dpi=150,
):
    """
    Crop one evidence region.

    Returns
    -------
    dict or None
    """

    parsed = (
        parse_panel_reference(
            reference
        )
    )

    if parsed is None:

        print(
            f"WARNING: Could not parse "
            f"evidence reference: {reference}"
        )

        return None

    if parsed[
        "kind"
    ] in {
        "table",
        "extended_table",
    }:
        print(
            f"INFO: {parsed['canonical']} "
            f"is a table; keeping it as textual evidence "
            f"rather than creating a figure crop."
        )

        return None

    figure_number = (
        parsed[
            "number"
        ]
    )

    figure_kind = parsed[
        "kind"
    ]

    figure_entry = (
        find_figure_registry_entry(
            registry,
            parsed,
        )
    )

    if figure_entry is None:

        print(
            f"WARNING: {parsed['canonical']} "
            f"not found in figure registry."
        )

        return None

    page_number = (
        figure_entry.get(
            "visual_page"
        )
    )

    figure_bbox = (
        figure_entry.get(
            "visual_bbox"
        )
    )

    if (
        page_number is None
        or
        not figure_bbox
    ):

        print(
            f"WARNING: Figure "
            f"{figure_number} has no visual geometry."
        )

        return None

    page_metadata = (
        find_page_metadata(
            layout_metadata,
            page_number,
        )
    )

    if page_metadata is None:

        print(
            f"WARNING: No layout metadata "
            f"for page {page_number}."
        )

        return None

    # Some preprints encode a full-page figure as vectors while exposing only
    # the running-header raster as the registry's visual cluster. A very short
    # full-width bbox is therefore not credible figure geometry. Recover the
    # printable page region before panel-label inference rather than emitting
    # a thin, unreadable strip.
    page_width=float(page_metadata.get("page_width") or 0)
    page_height=float(page_metadata.get("page_height") or 0)
    registry_bbox=figure_bbox.copy()
    geometry_fallback=False
    if page_width and page_height and (
        bbox_height(figure_bbox) < page_height*.18
        or bbox_width(figure_bbox) < page_width*.30
    ):
        figure_bbox={"x0":page_width*.025,"y0":page_height*.035,"x1":page_width*.975,"y1":page_height*.94}
        geometry_fallback=True

    labels = (
        get_figure_panel_labels(
            page_metadata,
            figure_bbox,
        )
    )

    (
        evidence_bbox,
        detected_panels,
    ) = infer_evidence_region(
        requested_panels=parsed[
            "panels"
        ],
        labels=labels,
        figure_bbox=figure_bbox,
    )

    rendered_path = os.path.join(
        rendered_dir,
        f"page_{int(page_number):02d}.png",
    )

    if not os.path.exists(
        rendered_path
    ):

        print(
            f"WARNING: Rendered page missing: "
            f"{rendered_path}"
        )

        return None

    image = Image.open(
        rendered_path
    ).convert(
        "RGB"
    )

    (
        x0,
        y0,
        x1,
        y1,
    ) = pdf_bbox_to_pixels(
        evidence_bbox,
        dpi,
    )

    x0 = max(
        0,
        x0,
    )

    y0 = max(
        0,
        y0,
    )

    x1 = min(
        image.width,
        x1,
    )

    y1 = min(
        image.height,
        y1,
    )

    if (
        x1 <= x0
        or
        y1 <= y0
    ):

        return None

    crop = image.crop(
        (
            x0,
            y0,
            x1,
            y1,
        )
    )

    os.makedirs(
        output_dir,
        exist_ok=True,
    )

    filename = evidence_filename(
        parsed
    )

    output_path = os.path.join(
        output_dir,
        filename,
    )

    crop.save(
        output_path
    )

    return {
        "requested_reference": (
            reference
        ),

        "evidence_reference": (
            parsed[
                "canonical"
            ]
        ),

        "figure": (
            figure_number
        ),

        "figure_kind": (
            figure_kind
        ),

        "requested_panels": (
            [
                x.upper()
                for x
                in parsed[
                    "panels"
                ]
            ]
        ),

        "detected_panels": (
            [
                x.upper()
                for x
                in detected_panels
            ]
        ),

        "page": (
            page_number
        ),

        "image_path": (
            output_path
        ),

        "bbox": (
            evidence_bbox
        ),

        "registry_bbox": registry_bbox,

        "geometry_fallback": geometry_fallback,

        "geometry_fallback_reason": "implausibly_small_registry_bbox" if geometry_fallback else None,

        "aliases": (
            make_reference_aliases(
                parsed
            )
        ),

        "fallback_to_full_figure": (
            len(
                parsed[
                    "panels"
                ]
            )
            >
            0

            and

            len(
                detected_panels
            )
            ==
            0
        ),
    }


# ============================================================
# REFERENCE COVERAGE
# ============================================================

def parsed_reference_covers(
    candidate,
    other,
):
    """
    Does candidate cover the same figure/panel(s) as other?

    Example:
    1E-G covers 1E, 1F and 1G.
    """

    if (
        candidate[
            "kind"
        ]
        !=
        other[
            "kind"
        ]
        or
        candidate[
            "number"
        ]
        !=
        other[
            "number"
        ]
    ):

        return False

    candidate_panels = set(
        candidate[
            "panels"
        ]
    )

    other_panels = set(
        other[
            "panels"
        ]
    )

    if not candidate_panels:

        return True

    if not other_panels:

        return False

    return (
        other_panels
        <=
        candidate_panels
    )


# ============================================================
# COLLECT EVIDENCE REFERENCES
# ============================================================

def collect_evidence_references(
    evidence
):
    """
    Build a compact list of visual evidence regions.

    Priority:
      1. grouped key-panel references from figure analysis
      2. supporting figure references from major findings

    If Figure 1E-G already exists, individual 1E/1F/1G references
    are not extracted again.
    """

    references = []

    parsed_references = []

    # ========================================================
    # 1. FIGURE KEY PANELS
    # ========================================================

    for figure in evidence.get(
        "figures",
        []
    ):

        for panel in figure.get(
            "key_panels",
            []
        ):

            reference = (
                panel.get(
                    "panel"
                )
            )

            parsed = (
                parse_panel_reference(
                    reference
                )
            )

            if parsed is None:

                continue

            if any(
                parsed_reference_covers(
                    existing,
                    parsed,
                )

                for existing
                in parsed_references
            ):

                continue

            references.append(
                reference
            )

            parsed_references.append(
                parsed
            )

    # ========================================================
    # 2. MAJOR FINDING REFERENCES
    # ========================================================

    for finding in evidence.get(
        "major_findings",
        []
    ):

        for reference in finding.get(
            "supporting_figures",
            []
        ):

            parsed = (
                parse_panel_reference(
                    reference
                )
            )

            if parsed is None:

                continue

            if any(
                parsed_reference_covers(
                    existing,
                    parsed,
                )

                for existing
                in parsed_references
            ):

                continue

            references.append(
                reference
            )

            parsed_references.append(
                parsed
            )

    return references


# ============================================================
# BATCH EXTRACTION
# ============================================================

def extract_key_panels(
    evidence,
    registry_path,
    layout_metadata_path,
    rendered_dir,
    output_dir,
    dpi=150,
):
    """
    Compatibility function retained for report_generator.py.

    Despite the historical name, this now extracts grouped
    EVIDENCE REGIONS rather than fine individual panel crops.
    """

    registry = load_json(
        registry_path
    )

    layout_metadata = load_json(
        layout_metadata_path
    )

    references = (
        collect_evidence_references(
            evidence
        )
    )

    outputs = []

    print(
        "\nEvidence regions requested:"
    )

    for reference in references:

        print(
            f"  - {reference}"
        )

        result = crop_evidence_region(
            reference=reference,
            registry=registry,
            layout_metadata=layout_metadata,
            rendered_dir=rendered_dir,
            output_dir=output_dir,
            dpi=dpi,
        )

        if result is not None:

            outputs.append(
                result
            )

    manifest_path = os.path.join(
        output_dir,
        "evidence_regions.json",
    )

    save_json(
        outputs,
        manifest_path,
    )

    print(
        f"\nEvidence-region manifest:"
    )

    print(
        f"  {manifest_path}"
    )

    return outputs
