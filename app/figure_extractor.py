import os
import re
import json
import math
from collections import defaultdict

try:
    import pymupdf
except ModuleNotFoundError:
    import fitz as pymupdf

from PIL import Image, ImageDraw


# ============================================================
# CONFIGURATION
# ============================================================

# Figure identifiers supported:
#
# Figure 1
# Fig. 1
# Fig 1
#
# Figure S1
# Fig. S1
#
# Extended Data 1
# Extended Data Fig. 1
# Extended Data Figure 1
#
# Supplementary Figure 1
# Supplementary Fig. 1
# Supplemental Figure S1

FIGURE_LABEL_PATTERN = re.compile(
    r"^("
    r"(?:Figure|Fig\.?)\s*[A-Za-z]?\d+[A-Za-z]?"
    r"|"
    r"Extended\s+Data"
    r"(?:\s+(?:Figure|Fig\.?))?"
    r"\s*[A-Za-z]?\d+[A-Za-z]?"
    r"|"
    r"(?:Supplementary|Supplemental)"
    r"\s+(?:Figure|Fig\.?)"
    r"\s*[A-Za-z]?\d+[A-Za-z]?"
    r")",
    re.IGNORECASE
)

PANEL_LABEL_PATTERN = re.compile(
    r"^[A-Za-z]\s*$"
)


# ============================================================
# FIGURE LABEL NORMALIZATION
# ============================================================

def normalize_figure_label(text):
    """
    Normalize publisher-specific figure labels.

    Examples
    --------
    Figure 1
        -> kind = main
           number = 1

    Fig. S2
        -> kind = supplementary
           number = S2

    Extended Data 1
        -> kind = extended
           number = 1

    Supplementary Figure 3
        -> kind = supplementary
           number = 3
    """

    text = text.strip()

    # --------------------------------------------------------
    # Extended Data
    # --------------------------------------------------------

    match = re.match(
        r"^Extended\s+Data"
        r"(?:\s+(?:Figure|Fig\.?))?"
        r"\s*([A-Za-z]?\d+[A-Za-z]?)",
        text,
        re.IGNORECASE
    )

    if match:

        number = match.group(1)

        return {
            "kind": "extended",
            "number": number,
            "canonical": f"Extended Data {number}"
        }

    # --------------------------------------------------------
    # Supplementary / Supplemental
    # --------------------------------------------------------

    match = re.match(
        r"^(?:Supplementary|Supplemental)"
        r"\s+(?:Figure|Fig\.?)"
        r"\s*([A-Za-z]?\d+[A-Za-z]?)",
        text,
        re.IGNORECASE
    )

    if match:

        number = match.group(1)

        return {
            "kind": "supplementary",
            "number": number,
            "canonical": f"Supplementary Figure {number}"
        }

    # --------------------------------------------------------
    # Standard Figure
    # --------------------------------------------------------

    match = re.match(
        r"^(?:Figure|Fig\.?)"
        r"\s*([A-Za-z]?\d+[A-Za-z]?)",
        text,
        re.IGNORECASE
    )

    if match:

        number = match.group(1)

        if number.upper().startswith("S"):

            kind = "supplementary"
            canonical = (
                f"Supplementary Figure {number}"
            )

        else:

            kind = "main"
            canonical = (
                f"Figure {number}"
            )

        return {
            "kind": kind,
            "number": number,
            "canonical": canonical
        }

    return None


# ============================================================
# BASIC PDF TEXT EXTRACTION
# ============================================================

def extract_pages_from_pdf(pdf_path):
    """
    Extract plain text from each page.
    """

    document = pymupdf.open(
        pdf_path
    )

    pages = []

    try:

        for page_number, page in enumerate(
            document,
            start=1
        ):

            text = page.get_text(
                "text"
            ).strip()

            if not text:
                continue

            pages.append(
                {
                    "page": page_number,
                    "text": text
                }
            )

    finally:

        document.close()

    return pages


# ============================================================
# TEXT BLOCK EXTRACTION
# ============================================================

def get_text_blocks(page):
    """
    Extract text blocks and PDF-space geometry.
    """

    raw_blocks = page.get_text(
        "blocks"
    )

    blocks = []

    for index, block in enumerate(
        raw_blocks
    ):

        if len(block) < 5:
            continue

        x0, y0, x1, y1, text = block[:5]

        text = text.strip()

        if not text:
            continue

        blocks.append(
            {
                "id": index,
                "type": "text",

                "x0": float(x0),
                "y0": float(y0),
                "x1": float(x1),
                "y1": float(y1),

                "width": float(
                    x1 - x0
                ),

                "height": float(
                    y1 - y0
                ),

                "text": text
            }
        )

    return blocks


# ============================================================
# RASTER OBJECT EXTRACTION
# ============================================================

def get_image_objects(page):
    """
    Extract raster image objects.
    """

    images = []

    for image_index, image_info in enumerate(
        page.get_images(
            full=True
        )
    ):

        xref = image_info[0]

        try:

            rects = page.get_image_rects(
                xref
            )

            for rect in rects:

                if (
                    rect.width < 2
                    or
                    rect.height < 2
                ):
                    continue

                images.append(
                    {
                        "id": image_index,
                        "type": "raster",
                        "xref": int(xref),

                        "x0": float(rect.x0),
                        "y0": float(rect.y0),
                        "x1": float(rect.x1),
                        "y1": float(rect.y1),

                        "width": float(
                            rect.width
                        ),

                        "height": float(
                            rect.height
                        ),

                        "is_page_furniture": False
                    }
                )

        except Exception:

            continue

    return images


# ============================================================
# VECTOR OBJECT EXTRACTION
# ============================================================

def get_vector_objects(page):
    """
    Extract PDF vector drawing objects.

    Bar plots, line plots, axes and other scientific
    graphics are frequently represented as vectors.
    """

    vectors = []

    drawings = page.get_drawings()

    for index, drawing in enumerate(
        drawings
    ):

        rect = drawing.get(
            "rect"
        )

        if rect is None:
            continue

        if (
            rect.width < 1
            and
            rect.height < 1
        ):
            continue

        vectors.append(
            {
                "id": index,
                "type": "vector",

                "x0": float(rect.x0),
                "y0": float(rect.y0),
                "x1": float(rect.x1),
                "y1": float(rect.y1),

                "width": float(
                    rect.width
                ),

                "height": float(
                    rect.height
                ),

                "items": len(
                    drawing.get(
                        "items",
                        []
                    )
                ),

                "is_page_furniture": False
            }
        )

    return vectors


# ============================================================
# GEOMETRY HELPERS
# ============================================================

def rect_area(obj):

    return (
        max(
            0,
            obj["x1"] - obj["x0"]
        )
        *
        max(
            0,
            obj["y1"] - obj["y0"]
        )
    )


def horizontal_gap(a, b):

    if a["x1"] < b["x0"]:

        return (
            b["x0"]
            -
            a["x1"]
        )

    if b["x1"] < a["x0"]:

        return (
            a["x0"]
            -
            b["x1"]
        )

    return 0.0


def vertical_gap(a, b):

    if a["y1"] < b["y0"]:

        return (
            b["y0"]
            -
            a["y1"]
        )

    if b["y1"] < a["y0"]:

        return (
            a["y0"]
            -
            b["y1"]
        )

    return 0.0


def rect_distance(a, b):

    dx = horizontal_gap(
        a,
        b
    )

    dy = vertical_gap(
        a,
        b
    )

    return math.sqrt(
        dx ** 2
        +
        dy ** 2
    )


def horizontal_overlap(a, b):

    overlap = max(
        0,

        min(
            a["x1"],
            b["x1"]
        )
        -
        max(
            a["x0"],
            b["x0"]
        )
    )

    denominator = min(
        a["x1"] - a["x0"],
        b["x1"] - b["x0"]
    )

    if denominator <= 0:
        return 0.0

    return (
        overlap
        /
        denominator
    )


def vertical_overlap(a, b):

    overlap = max(
        0,

        min(
            a["y1"],
            b["y1"]
        )
        -
        max(
            a["y0"],
            b["y0"]
        )
    )

    denominator = min(
        a["y1"] - a["y0"],
        b["y1"] - b["y0"]
    )

    if denominator <= 0:
        return 0.0

    return (
        overlap
        /
        denominator
    )


def expand_box(box, obj):

    box["x0"] = min(
        box["x0"],
        obj["x0"]
    )

    box["y0"] = min(
        box["y0"],
        obj["y0"]
    )

    box["x1"] = max(
        box["x1"],
        obj["x1"]
    )

    box["y1"] = max(
        box["y1"],
        obj["y1"]
    )

    return box


def normalized_bbox(
    obj,
    page_width,
    page_height
):

    return {
        "x0": (
            obj["x0"]
            /
            max(
                page_width,
                1
            )
        ),

        "y0": (
            obj["y0"]
            /
            max(
                page_height,
                1
            )
        ),

        "x1": (
            obj["x1"]
            /
            max(
                page_width,
                1
            )
        ),

        "y1": (
            obj["y1"]
            /
            max(
                page_height,
                1
            )
        )
    }


def boxes_similar(
    a,
    b,
    tolerance=0.025
):

    return (
        abs(
            a["x0"] - b["x0"]
        )
        <=
        tolerance

        and

        abs(
            a["y0"] - b["y0"]
        )
        <=
        tolerance

        and

        abs(
            a["x1"] - b["x1"]
        )
        <=
        tolerance

        and

        abs(
            a["y1"] - b["y1"]
        )
        <=
        tolerance
    )


# ============================================================
# PRE-CLUSTERING PAGE FURNITURE DETECTION
# ============================================================

def detect_repeated_raster_furniture(
    raw_page_results,
    min_fraction=0.35
):
    """
    Detect repeated raster images BEFORE visual clustering.

    Particularly useful for:
        CellPress logo
        journal logos
        publisher marks
        repeated graphical headers
        repeated footer graphics

    Uses:
        repeated xref
        repeated geometry
        repeated page position
    """

    total_pages = len(
        raw_page_results
    )

    if total_pages == 0:
        return

    minimum_pages = max(
        3,

        math.ceil(
            total_pages
            *
            min_fraction
        )
    )

    # --------------------------------------------------------
    # First use xref repetition.
    # --------------------------------------------------------

    by_xref = defaultdict(
        list
    )

    for page_result in raw_page_results:

        for raster in page_result[
            "raster_objects"
        ]:

            by_xref[
                raster["xref"]
            ].append(
                (
                    page_result,
                    raster
                )
            )

    for xref, members in by_xref.items():

        pages = {
            page_result["page"]
            for page_result, raster
            in members
        }

        if (
            len(pages)
            <
            minimum_pages
        ):

            continue

        # Require it to appear at roughly similar
        # page-edge positions.
        normalized = []

        for page_result, raster in members:

            normalized.append(
                normalized_bbox(
                    raster,
                    page_result[
                        "page_width"
                    ],
                    page_result[
                        "page_height"
                    ]
                )
            )

        reference = normalized[0]

        similar_count = sum(
            boxes_similar(
                reference,
                candidate,
                tolerance=0.035
            )
            for candidate in normalized
        )

        if (
            similar_count
            <
            minimum_pages
        ):

            continue

        near_edge = (
            reference["y0"] < 0.20
            or
            reference["y1"] > 0.80
        )

        if not near_edge:
            continue

        for page_result, raster in members:

            raster[
                "is_page_furniture"
            ] = True


def detect_repeated_vector_furniture(
    raw_page_results,
    min_fraction=0.45
):
    """
    Detect repeated vector regions before figure clustering.

    More conservative than raster furniture detection.
    """

    total_pages = len(
        raw_page_results
    )

    if total_pages == 0:
        return

    minimum_pages = max(
        4,

        math.ceil(
            total_pages
            *
            min_fraction
        )
    )

    candidates = []

    for page_result in raw_page_results:

        for vector in page_result[
            "vector_objects"
        ]:

            norm = normalized_bbox(
                vector,
                page_result[
                    "page_width"
                ],
                page_result[
                    "page_height"
                ]
            )

            # Only inspect edge regions.
            if not (
                norm["y0"] < 0.15
                or
                norm["y1"] > 0.85
            ):

                continue

            candidates.append(
                {
                    "page_result": (
                        page_result
                    ),
                    "vector": vector,
                    "bbox": norm
                }
            )

    groups = []

    for candidate in candidates:

        matched = False

        for group in groups:

            if boxes_similar(
                candidate[
                    "bbox"
                ],
                group[
                    "reference"
                ],
                tolerance=0.020
            ):

                group[
                    "members"
                ].append(
                    candidate
                )

                matched = True

                break

        if not matched:

            groups.append(
                {
                    "reference": (
                        candidate[
                            "bbox"
                        ]
                    ),

                    "members": [
                        candidate
                    ]
                }
            )

    for group in groups:

        pages = {
            member[
                "page_result"
            ][
                "page"
            ]

            for member
            in group[
                "members"
            ]
        }

        if (
            len(pages)
            <
            minimum_pages
        ):

            continue

        for member in group[
            "members"
        ]:

            member[
                "vector"
            ][
                "is_page_furniture"
            ] = True


# ============================================================
# VISUAL CLUSTERING
# ============================================================

def cluster_objects(
    objects,
    distance_threshold=20
):
    """
    Conservative first-pass visual clustering.
    """

    if not objects:
        return []

    clusters = []

    for obj in objects:

        assigned = False

        for cluster in clusters:

            if (
                rect_distance(
                    obj,
                    cluster
                )
                <=
                distance_threshold
            ):

                expand_box(
                    cluster,
                    obj
                )

                cluster[
                    "objects"
                ].append(
                    obj
                )

                assigned = True

                break

        if not assigned:

            clusters.append(
                {
                    "x0": obj["x0"],
                    "y0": obj["y0"],
                    "x1": obj["x1"],
                    "y1": obj["y1"],

                    "objects": [
                        obj
                    ]
                }
            )

    return clusters


DEGENERATE_EXTENT_EPS = 1e-6


def should_merge_visual_clusters(
    a,
    b,
    page_width,
    page_height
):

    h_gap = horizontal_gap(
        a,
        b
    )

    v_gap = vertical_gap(
        a,
        b
    )

    h_overlap = horizontal_overlap(
        a,
        b
    )

    v_overlap = vertical_overlap(
        a,
        b
    )

    a_width = (
        a["x1"]
        -
        a["x0"]
    )

    b_width = (
        b["x1"]
        -
        b["x0"]
    )

    a_height = (
        a["y1"]
        -
        a["y0"]
    )

    b_height = (
        b["y1"]
        -
        b["y0"]
    )

    min_width = max(
        1.0,
        min(
            a_width,
            b_width
        )
    )

    min_height = max(
        1.0,
        min(
            a_height,
            b_height
        )
    )

    # --------------------------------------------------------
    # Side-by-side panels
    # --------------------------------------------------------

    if (
        v_overlap >= 0.20
        and
        h_gap
        <=
        min_width * 0.35
    ):

        return True

    # --------------------------------------------------------
    # Vertically stacked panels
    # --------------------------------------------------------

    if (
        h_overlap >= 0.20
        and
        v_gap
        <=
        min_height * 0.35
    ):

        return True

    # --------------------------------------------------------
    # Moderate whitespace
    # --------------------------------------------------------

    normalized_h_gap = (
        h_gap
        /
        max(
            page_width,
            1
        )
    )

    normalized_v_gap = (
        v_gap
        /
        max(
            page_height,
            1
        )
    )

    # A degenerate cluster (zero or negative extent) can reach here: a hairline
    # rule, a link rectangle, or a clipped image region. max(..., EPS) keeps the
    # ratio identical for real boxes and yields 0.0 similarity instead of
    # ZeroDivisionError when both extents are zero.
    width_similarity = (
        min(
            a_width,
            b_width
        )
        /
        max(
            a_width,
            b_width,
            DEGENERATE_EXTENT_EPS
        )
    )

    height_similarity = (
        min(
            a_height,
            b_height
        )
        /
        max(
            a_height,
            b_height,
            DEGENERATE_EXTENT_EPS
        )
    )

    if (
        normalized_h_gap < 0.08
        and
        normalized_v_gap < 0.08
        and
        (
            width_similarity > 0.45
            or
            height_similarity > 0.45
        )
    ):

        return True

    return False


def merge_visual_clusters(
    clusters,
    page_width,
    page_height
):

    if len(clusters) <= 1:
        return clusters

    changed = True

    while changed:

        changed = False

        merged_clusters = []

        while clusters:

            current = clusters.pop(
                0
            )

            merged_index = None

            for i, existing in enumerate(
                merged_clusters
            ):

                if should_merge_visual_clusters(
                    current,
                    existing,
                    page_width,
                    page_height
                ):

                    merged_index = i
                    break

            if merged_index is None:

                merged_clusters.append(
                    current
                )

            else:

                existing = (
                    merged_clusters[
                        merged_index
                    ]
                )

                expand_box(
                    existing,
                    current
                )

                existing[
                    "objects"
                ].extend(
                    current[
                        "objects"
                    ]
                )

                changed = True

        clusters = (
            merged_clusters
        )

    return clusters


# ============================================================
# PANEL LABELS
# ============================================================

def find_panel_labels(
    text_blocks
):

    panels = []

    for block in text_blocks:

        text = (
            block[
                "text"
            ].strip()
        )

        if PANEL_LABEL_PATTERN.match(
            text
        ):

            panels.append(
                block
            )

    return panels


# ============================================================
# CAPTION DETECTION
# ============================================================

def is_caption_start(text):

    return bool(
        FIGURE_LABEL_PATTERN.match(
            text.strip()
        )
    )


def likely_caption_text(block):

    text = (
        block[
            "text"
        ].strip()
    )

    if len(text) < 2:
        return False

    if re.fullmatch(
        r"\d+",
        text
    ):

        return False

    return True


def body_text_score(block):
    """
    Estimate whether block resembles ordinary prose.

    Used only to help stop captions.
    """

    text = (
        block[
            "text"
        ].strip()
    )

    words = (
        text.split()
    )

    score = 0

    if len(words) >= 25:
        score += 2

    if len(text) >= 180:
        score += 2

    if (
        text.endswith(".")
        or
        text.endswith(";")
    ):

        score += 1

    return score


def sort_blocks_reading_order(
    blocks,
    page_width
):
    """
    Sort blocks approximately in reading order.

    Handles one-column and two-column legends.
    """

    if not blocks:
        return []

    midpoint = (
        page_width
        /
        2
    )

    left = []
    right = []

    for block in blocks:

        block_center = (
            block["x0"]
            +
            block["x1"]
        ) / 2

        if block_center < midpoint:

            left.append(
                block
            )

        else:

            right.append(
                block
            )

    left.sort(
        key=lambda x: (
            x["y0"],
            x["x0"]
        )
    )

    right.sort(
        key=lambda x: (
            x["y0"],
            x["x0"]
        )
    )

    # If both sides contain material in similar
    # vertical regions, assume columns.
    if left and right:

        return (
            left
            +
            right
        )

    return sorted(
        blocks,
        key=lambda x: (
            x["y0"],
            x["x0"]
        )
    )


def find_next_caption_start_y(
    start,
    text_blocks
):
    """
    Find next figure label below current caption start.

    Important for bioRxiv legend pages containing
    Figure 3 followed by Figure 4.
    """

    candidates = []

    for block in text_blocks:

        if (
            block["id"]
            ==
            start["id"]
        ):

            continue

        if not is_caption_start(
            block["text"]
        ):

            continue

        if (
            block["y0"]
            <=
            start["y0"]
        ):

            continue

        candidates.append(
            block["y0"]
        )

    if not candidates:

        return None

    return min(
        candidates
    )


def get_caption_bbox(
    caption
):

    blocks = caption.get(
        "blocks",
        []
    )

    if not blocks:
        return None

    return {
        "x0": min(
            b["x0"]
            for b in blocks
        ),

        "y0": min(
            b["y0"]
            for b in blocks
        ),

        "x1": max(
            b["x1"]
            for b in blocks
        ),

        "y1": max(
            b["y1"]
            for b in blocks
        )
    }


def get_caption_text(
    caption
):

    return "\n".join(
        block[
            "text"
        ].strip()

        for block
        in caption.get(
            "blocks",
            []
        )
    )


def find_caption_regions(
    text_blocks,
    page_width,
    page_height,
    has_large_visual
):
    """
    Identify figure captions / legends.

    Important behaviors:

    1. Stops at next recognized Figure label.
    2. Supports two-column legends.
    3. Supports caption-only bioRxiv pages.
    4. Avoids swallowing full Results/Discussion pages.
    """

    starts = [
        block
        for block
        in text_blocks
        if is_caption_start(
            block["text"]
        )
    ]

    starts.sort(
        key=lambda x: (
            x["y0"],
            x["x0"]
        )
    )

    captions = []

    for start in starts:

        normalized = (
            normalize_figure_label(
                start["text"]
            )
        )

        next_caption_y = (
            find_next_caption_start_y(
                start,
                text_blocks
            )
        )

        # ----------------------------------------------------
        # Caption-only page?
        # ----------------------------------------------------

        caption_only_page = (
            not has_large_visual
            and
            start["y0"]
            <
            page_height * 0.35
        )

        candidate_blocks = []

        for block in text_blocks:

            if (
                block["y0"]
                <
                start["y0"] - 5
            ):

                continue

            # ------------------------------------------------
            # HARD STOP AT NEXT FIGURE LABEL
            # ------------------------------------------------

            if (
                next_caption_y
                is not None
                and
                block["y0"]
                >=
                next_caption_y
            ):

                continue

            if not likely_caption_text(
                block
            ):

                continue

            candidate_blocks.append(
                block
            )

        # ----------------------------------------------------
        # Restrict region based on page type.
        # ----------------------------------------------------

        selected = []

        previous_y1 = None

        for block in sorted(
            candidate_blocks,
            key=lambda x: (
                x["y0"],
                x["x0"]
            )
        ):

            if (
                block["id"]
                ==
                start["id"]
            ):

                selected.append(
                    block
                )

                previous_y1 = (
                    block["y1"]
                )

                continue

            # ------------------------------------------------
            # Same-page figure caption:
            # remain relatively close.
            # ------------------------------------------------

            if not caption_only_page:

                if (
                    block["y0"]
                    >
                    start["y0"]
                    +
                    page_height * 0.20
                ):

                    continue

            # ------------------------------------------------
            # Caption-only page:
            #
            # Allow long legends, but detect transition
            # into ordinary article prose.
            # ------------------------------------------------

            else:

                if previous_y1 is not None:

                    gap = (
                        block["y0"]
                        -
                        previous_y1
                    )

                    # Large gap + prose-like block strongly
                    # suggests caption has ended.
                    if (
                        gap
                        >
                        page_height * 0.025
                        and
                        body_text_score(
                            block
                        )
                        >=
                        3
                    ):

                        break

            selected.append(
                block
            )

            previous_y1 = max(
                previous_y1
                if previous_y1 is not None
                else block["y1"],
                block["y1"]
            )

        # ----------------------------------------------------
        # Remove duplicate blocks.
        # ----------------------------------------------------

        unique = []

        seen = set()

        for block in selected:

            if (
                block["id"]
                in
                seen
            ):

                continue

            seen.add(
                block[
                    "id"
                ]
            )

            unique.append(
                block
            )

        unique = (
            sort_blocks_reading_order(
                unique,
                page_width
            )
        )

        if not unique:
            continue

        captions.append(
            {
                "start": start,

                "label": normalized,

                "blocks": unique,

                "caption_only_page": (
                    caption_only_page
                ),

                "continued_from_previous_page": False,

                "continues_to_next_page": False
            }
        )

    return captions


# ============================================================
# CAPTION BLOCK IDS
# ============================================================

def get_caption_block_ids(
    captions
):

    ids = set()

    for caption in captions:

        for block in caption.get(
            "blocks",
            []
        ):

            ids.add(
                block[
                    "id"
                ]
            )

    return ids


# ============================================================
# FIGURE-ASSOCIATED TEXT
# ============================================================

def looks_like_body_text(
    text_block
):

    return (
        body_text_score(
            text_block
        )
        >=
        4
    )


def text_overlaps_figure_horizontally(
    text,
    cluster,
    minimum_overlap=0.05
):

    overlap = max(
        0,

        min(
            text["x1"],
            cluster["x1"]
        )
        -
        max(
            text["x0"],
            cluster["x0"]
        )
    )

    width = max(
        1,
        text["x1"]
        -
        text["x0"]
    )

    return (
        overlap
        /
        width
        >=
        minimum_overlap
    )


def text_overlaps_figure_vertically(
    text,
    cluster,
    minimum_overlap=0.05
):

    overlap = max(
        0,

        min(
            text["y1"],
            cluster["y1"]
        )
        -
        max(
            text["y0"],
            cluster["y0"]
        )
    )

    height = max(
        1,
        text["y1"]
        -
        text["y0"]
    )

    return (
        overlap
        /
        height
        >=
        minimum_overlap
    )


def attach_figure_text(
    clusters,
    text_blocks,
    captions,
    page_width,
    page_height
):

    caption_ids = (
        get_caption_block_ids(
            captions
        )
    )

    for cluster in clusters:

        cluster[
            "text_objects"
        ] = []

        for text in text_blocks:

            if (
                text["id"]
                in
                caption_ids
            ):

                continue

            if looks_like_body_text(
                text
            ):

                continue

            distance = rect_distance(
                text,
                cluster
            )

            h_gap = horizontal_gap(
                text,
                cluster
            )

            horizontal_match = (
                text_overlaps_figure_horizontally(
                    text,
                    cluster
                )
            )

            vertical_match = (
                text_overlaps_figure_vertically(
                    text,
                    cluster
                )
            )

            include = False

            # Nearby annotation
            if distance <= 40:

                include = True

            # x-axis / rotated category labels
            elif (
                text["y0"]
                >=
                cluster["y1"]

                and

                horizontal_match

                and

                (
                    text["y0"]
                    -
                    cluster["y1"]
                )
                <=
                page_height * 0.08
            ):

                include = True

            # text immediately above
            elif (
                text["y1"]
                <=
                cluster["y0"]

                and

                horizontal_match

                and

                (
                    cluster["y0"]
                    -
                    text["y1"]
                )
                <=
                page_height * 0.05
            ):

                include = True

            # y-axis labels
            elif (
                vertical_match

                and

                h_gap
                <=
                page_width * 0.06
            ):

                include = True

            if include:

                cluster[
                    "text_objects"
                ].append(
                    text
                )

    return clusters


# ============================================================
# CAPTION BOUNDARY
# ============================================================

def find_nearest_caption_boundary(
    cluster,
    captions
):

    candidates = []

    for caption in captions:

        bbox = get_caption_bbox(
            caption
        )

        if bbox is None:
            continue

        if (
            bbox["y0"]
            <=
            cluster["y0"]
        ):

            continue

        overlap = max(
            0,

            min(
                cluster["x1"],
                bbox["x1"]
            )
            -
            max(
                cluster["x0"],
                bbox["x0"]
            )
        )

        if overlap <= 0:
            continue

        candidates.append(
            bbox[
                "y0"
            ]
        )

    if not candidates:
        return None

    return min(
        candidates
    )


# ============================================================
# FINAL FIGURE BOX
# ============================================================

def calculate_figure_bbox(
    cluster,
    captions,
    page_width,
    page_height,
    padding=5
):

    bbox = {
        "x0": cluster["x0"],
        "y0": cluster["y0"],
        "x1": cluster["x1"],
        "y1": cluster["y1"]
    }

    for text in cluster.get(
        "text_objects",
        []
    ):

        bbox["x0"] = min(
            bbox["x0"],
            text["x0"]
        )

        bbox["y0"] = min(
            bbox["y0"],
            text["y0"]
        )

        bbox["x1"] = max(
            bbox["x1"],
            text["x1"]
        )

        bbox["y1"] = max(
            bbox["y1"],
            text["y1"]
        )

    bbox["x0"] = max(
        0,
        bbox["x0"] - padding
    )

    bbox["y0"] = max(
        0,
        bbox["y0"] - padding
    )

    bbox["x1"] = min(
        page_width,
        bbox["x1"] + padding
    )

    bbox["y1"] = min(
        page_height,
        bbox["y1"] + padding
    )

    caption_boundary = (
        find_nearest_caption_boundary(
            cluster,
            captions
        )
    )

    if (
        caption_boundary
        is not None
    ):

        bbox["y1"] = min(
            bbox["y1"],
            caption_boundary - 2
        )

    return bbox


# ============================================================
# FIGURE SCORE
# ============================================================

def calculate_cluster_score(
    cluster
):

    objects = (
        cluster[
            "objects"
        ]
    )

    area = rect_area(
        cluster
    )

    raster_count = sum(
        obj["type"] == "raster"
        for obj in objects
    )

    vector_count = sum(
        obj["type"] == "vector"
        for obj in objects
    )

    panel_count = 0

    for text in cluster.get(
        "text_objects",
        []
    ):

        if PANEL_LABEL_PATTERN.match(
            text[
                "text"
            ].strip()
        ):

            panel_count += 1

    return (
        area / 10000
        +
        vector_count * 0.5
        +
        raster_count * 5
        +
        panel_count * 3
    )


def is_large_visual_cluster(
    cluster,
    page_width,
    page_height
):

    area = rect_area(
        cluster
    )

    page_area = (
        page_width
        *
        page_height
    )

    return (
        area
        /
        max(
            page_area,
            1
        )
        >=
        0.10
    )


# ============================================================
# PAGE RENDERING
# ============================================================

def render_page(
    page,
    output_path,
    dpi=150
):

    zoom = (
        dpi / 72
    )

    pixmap = page.get_pixmap(
        matrix=pymupdf.Matrix(
            zoom,
            zoom
        ),
        alpha=False
    )

    pixmap.save(
        output_path
    )


# ============================================================
# RAW PAGE EXTRACTION
# ============================================================

def extract_raw_page(
    page,
    page_number
):
    """
    First pass.

    No figure clustering yet.

    Needed so repeated page furniture can be detected
    across the complete document before clustering.
    """

    return {
        "page": page_number,

        "page_width": float(
            page.rect.width
        ),

        "page_height": float(
            page.rect.height
        ),

        "text_blocks": (
            get_text_blocks(
                page
            )
        ),

        "raster_objects": (
            get_image_objects(
                page
            )
        ),

        "vector_objects": (
            get_vector_objects(
                page
            )
        )
    }


# ============================================================
# PAGE ANALYSIS AFTER FURNITURE REMOVAL
# ============================================================

def analyze_page(
    raw_page,
    rendered_path,
    debug_path
):

    page_width = raw_page[
        "page_width"
    ]

    page_height = raw_page[
        "page_height"
    ]

    text_blocks = raw_page[
        "text_blocks"
    ]

    raster_objects = [
        obj
        for obj
        in raw_page[
            "raster_objects"
        ]
        if not obj.get(
            "is_page_furniture",
            False
        )
    ]

    vector_objects = [
        obj
        for obj
        in raw_page[
            "vector_objects"
        ]
        if not obj.get(
            "is_page_furniture",
            False
        )
    ]

    visual_objects = (
        raster_objects
        +
        vector_objects
    )

    clusters = cluster_objects(
        visual_objects,
        distance_threshold=20
    )

    clusters = merge_visual_clusters(
        clusters,
        page_width=page_width,
        page_height=page_height
    )

    has_large_visual = any(
        is_large_visual_cluster(
            cluster,
            page_width,
            page_height
        )
        for cluster
        in clusters
    )

    captions = find_caption_regions(
        text_blocks=text_blocks,
        page_width=page_width,
        page_height=page_height,
        has_large_visual=has_large_visual
    )

    clusters = attach_figure_text(
        clusters=clusters,
        text_blocks=text_blocks,
        captions=captions,
        page_width=page_width,
        page_height=page_height
    )

    for index, cluster in enumerate(
        clusters,
        start=1
    ):

        cluster[
            "cluster_id"
        ] = index

        cluster[
            "figure_bbox"
        ] = calculate_figure_bbox(
            cluster=cluster,
            captions=captions,
            page_width=page_width,
            page_height=page_height,
            padding=5
        )

        cluster[
            "score"
        ] = calculate_cluster_score(
            cluster
        )

    clusters.sort(
        key=lambda x: x[
            "score"
        ],
        reverse=True
    )

    return {
        "page": raw_page[
            "page"
        ],

        "page_width": page_width,

        "page_height": page_height,

        "text_blocks": (
            text_blocks
        ),

        "raster_objects": (
            raster_objects
        ),

        "vector_objects": (
            vector_objects
        ),

        "panel_labels": (
            find_panel_labels(
                text_blocks
            )
        ),

        "captions": captions,

        # Compatibility
        "caption_blocks": (
            captions
        ),

        "visual_clusters": (
            clusters
        ),

        "rendered_image": (
            rendered_path
        ),

        "debug_image": (
            debug_path
        )
    }


# ============================================================
# CROSS-PAGE CAPTION CONTINUATION
# ============================================================

def looks_like_caption_continuation_page(
    page_result
):
    """
    Determine whether top-of-page text may continue a
    caption from the previous page.

    Conservative:
      - no figure label near top
      - no major visual cluster
      - substantial prose starts near top
    """

    text_blocks = page_result[
        "text_blocks"
    ]

    if not text_blocks:
        return False

    # If another explicit caption begins near the top,
    # this is not an unlabeled continuation.
    for block in text_blocks:

        if (
            block["y0"]
            <
            page_result[
                "page_height"
            ] * 0.25

            and

            is_caption_start(
                block["text"]
            )
        ):

            return False

    large_visual = any(
        is_large_visual_cluster(
            cluster,
            page_result[
                "page_width"
            ],
            page_result[
                "page_height"
            ]
        )
        for cluster
        in page_result[
            "visual_clusters"
        ]
    )

    if large_visual:
        return False

    first_block = min(
        text_blocks,
        key=lambda x: x[
            "y0"
        ]
    )

    return (
        first_block[
            "y0"
        ]
        <
        page_result[
            "page_height"
        ] * 0.25
    )


def collect_caption_continuation(
    page_result
):
    """
    Collect top portion of a page as possible continuation
    of previous figure legend.

    Stops at next explicit Figure label or strong
    article-body transition.
    """

    blocks = sorted(
        page_result[
            "text_blocks"
        ],
        key=lambda x: (
            x["y0"],
            x["x0"]
        )
    )

    selected = []

    previous_y1 = None

    for block in blocks:

        if is_caption_start(
            block["text"]
        ):

            break

        if (
            block["y0"]
            >
            page_result[
                "page_height"
            ] * 0.65
        ):

            break

        if previous_y1 is not None:

            gap = (
                block["y0"]
                -
                previous_y1
            )

            if (
                gap
                >
                page_result[
                    "page_height"
                ] * 0.025
                and
                body_text_score(
                    block
                )
                >=
                3
            ):

                break

        selected.append(
            block
        )

        previous_y1 = max(
            previous_y1
            if previous_y1 is not None
            else block["y1"],
            block["y1"]
        )

    return selected


def extend_cross_page_captions(
    page_results
):
    """
    Extend figure legends onto the following page when
    appropriate.

    This supports bioRxiv/preprint formats where a legend
    can cross page boundaries.
    """

    by_page = {
        result["page"]: result
        for result
        in page_results
    }

    max_page = max(
        by_page.keys(),
        default=0
    )

    for page_number in range(
        1,
        max_page
    ):

        current = by_page.get(
            page_number
        )

        following = by_page.get(
            page_number + 1
        )

        if (
            current is None
            or
            following is None
        ):

            continue

        if not current[
            "captions"
        ]:

            continue

        # Consider only last caption on the page.
        caption = current[
            "captions"
        ][
            -1
        ]

        bbox = get_caption_bbox(
            caption
        )

        if bbox is None:
            continue

        # Caption must reach fairly close to page bottom
        # to be a likely continuation.
        if (
            bbox["y1"]
            <
            current[
                "page_height"
            ] * 0.72
        ):

            continue

        if not looks_like_caption_continuation_page(
            following
        ):

            continue

        continuation = (
            collect_caption_continuation(
                following
            )
        )

        if not continuation:
            continue

        caption[
            "continues_to_next_page"
        ] = True

        caption[
            "continuation_pages"
        ] = [
            following[
                "page"
            ]
        ]

        caption[
            "continuation_blocks"
        ] = (
            continuation
        )


# ============================================================
# VISUAL / CAPTION MATCHING
# ============================================================

def bbox_horizontal_overlap_amount(
    a,
    b
):

    return max(
        0,

        min(
            a["x1"],
            b["x1"]
        )
        -
        max(
            a["x0"],
            b["x0"]
        )
    )


def select_same_page_visual(
    page_result,
    caption,
    used_visuals
):

    caption_bbox = get_caption_bbox(
        caption
    )

    if caption_bbox is None:
        return None

    candidates = []

    for cluster in page_result[
        "visual_clusters"
    ]:

        key = (
            page_result[
                "page"
            ],
            cluster[
                "cluster_id"
            ]
        )

        if key in used_visuals:
            continue

        bbox = cluster[
            "figure_bbox"
        ]

        # Visual candidate should usually begin above
        # caption.
        if (
            bbox["y0"]
            >=
            caption_bbox[
                "y0"
            ]
        ):

            continue

        overlap = (
            bbox_horizontal_overlap_amount(
                bbox,
                caption_bbox
            )
        )

        vertical_distance = abs(
            caption_bbox[
                "y0"
            ]
            -
            bbox[
                "y1"
            ]
        )

        score = (
            cluster[
                "score"
            ]
            +
            overlap * 0.15
            -
            vertical_distance * 0.05
        )

        candidates.append(
            (
                score,
                cluster
            )
        )

    if not candidates:
        return None

    candidates.sort(
        key=lambda x: x[0],
        reverse=True
    )

    return candidates[
        0
    ][
        1
    ]


def select_previous_page_visual(
    page_results,
    caption_page,
    used_visuals,
    max_pages_back=2
):

    page_lookup = {
        result["page"]: result
        for result
        in page_results
    }

    for offset in range(
        1,
        max_pages_back + 1
    ):

        page_number = (
            caption_page
            -
            offset
        )

        if page_number < 1:
            break

        result = page_lookup.get(
            page_number
        )

        if result is None:
            continue

        candidates = []

        for cluster in result[
            "visual_clusters"
        ]:

            key = (
                page_number,
                cluster[
                    "cluster_id"
                ]
            )

            if key in used_visuals:
                continue

            candidates.append(
                cluster
            )

        if candidates:

            candidates.sort(
                key=lambda x: x[
                    "score"
                ],
                reverse=True
            )

            return (
                page_number,
                candidates[0]
            )

    return (
        None,
        None
    )


def associate_later_visual_pages_in_order(
    registry,
    page_results,
    used_visuals
):
    """
    Associate caption-only legend pages with later full-page figures.

    Some preprints place all figure legends before the figure image
    pages. Same-page and previous-page matching cannot handle that
    layout, so remaining entries are paired with remaining visual
    pages in document order.
    """

    visual_candidates = []

    for page_result in page_results:

        clusters = [
            cluster
            for cluster in page_result[
                "visual_clusters"
            ]
            if (
                page_result[
                    "page"
                ],
                cluster[
                    "cluster_id"
                ]
            )
            not in used_visuals
        ]

        if not clusters:
            continue

        clusters.sort(
            key=lambda cluster: cluster[
                "score"
            ],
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

    visual_index = 0

    for entry in registry:

        if entry.get(
            "visual_page"
        ) is not None:

            continue

        while (
            visual_index
            <
            len(
                visual_candidates
            )
            and
            visual_candidates[
                visual_index
            ][
                "page"
            ]
            <=
            entry.get(
                "caption_page",
                0
            )
        ):

            visual_index += 1

        if visual_index >= len(
            visual_candidates
        ):

            break

        candidate = visual_candidates[
            visual_index
        ]

        cluster = candidate[
            "cluster"
        ]

        entry[
            "visual_page"
        ] = candidate[
            "page"
        ]

        entry[
            "visual_cluster_id"
        ] = cluster[
            "cluster_id"
        ]

        entry[
            "visual_bbox"
        ] = cluster[
            "figure_bbox"
        ]

        entry[
            "association_method"
        ] = (
            "ordered_later_visual_page"
        )

        used_visuals.add(
            (
                candidate[
                    "page"
                ],
                cluster[
                    "cluster_id"
                ]
            )
        )

        visual_index += 1

    return registry


# ============================================================
# FIGURE REGISTRY
# ============================================================

def build_figure_registry(
    page_results
):
    """
    Build document-level figure registry.

    Handles:
      same-page legends
      legends on later pages
      multi-page legends
      main figures
      supplementary figures
      Extended Data figures
    """

    registry = []

    used_visuals = set()

    caption_records = []

    for page_result in page_results:

        for caption in page_result[
            "captions"
        ]:

            label = caption.get(
                "label"
            )

            if label is None:
                continue

            caption_records.append(
                {
                    "page": page_result[
                        "page"
                    ],

                    "caption": caption,

                    "label": label
                }
            )

    caption_records.sort(
        key=lambda x: (
            x["page"],
            x[
                "caption"
            ][
                "start"
            ][
                "y0"
            ]
        )
    )

    for record in caption_records:

        caption_page = record[
            "page"
        ]

        caption = record[
            "caption"
        ]

        label = record[
            "label"
        ]

        page_result = next(
            result
            for result
            in page_results
            if result["page"]
            ==
            caption_page
        )

        visual_page = None
        visual_cluster = None
        association = None

        # ----------------------------------------------------
        # Same-page figure
        # ----------------------------------------------------

        same_page = (
            select_same_page_visual(
                page_result,
                caption,
                used_visuals
            )
        )

        if same_page is not None:

            visual_page = (
                caption_page
            )

            visual_cluster = (
                same_page
            )

            association = (
                "same_page"
            )

        # ----------------------------------------------------
        # Previous page figure
        # ----------------------------------------------------

        if visual_cluster is None:

            (
                visual_page,
                visual_cluster
            ) = select_previous_page_visual(
                page_results,
                caption_page,
                used_visuals,
                max_pages_back=2
            )

            if (
                visual_cluster
                is not None
            ):

                association = (
                    "previous_page"
                )

        visual_cluster_id = None
        visual_bbox = None

        if visual_cluster is not None:

            visual_cluster_id = (
                visual_cluster[
                    "cluster_id"
                ]
            )

            visual_bbox = (
                visual_cluster[
                    "figure_bbox"
                ]
            )

            used_visuals.add(
                (
                    visual_page,
                    visual_cluster_id
                )
            )

        # ----------------------------------------------------
        # Caption text
        # ----------------------------------------------------

        caption_text_parts = [
            get_caption_text(
                caption
            )
        ]

        caption_pages = [
            caption_page
        ]

        if caption.get(
            "continues_to_next_page",
            False
        ):

            continuation = (
                caption.get(
                    "continuation_blocks",
                    []
                )
            )

            if continuation:

                caption_text_parts.append(
                    "\n".join(
                        block[
                            "text"
                        ].strip()

                        for block
                        in continuation
                    )
                )

            for page in caption.get(
                "continuation_pages",
                []
            ):

                if (
                    page
                    not in
                    caption_pages
                ):

                    caption_pages.append(
                        page
                    )

        registry.append(
            {
                "kind": label[
                    "kind"
                ],

                "number": label[
                    "number"
                ],

                "figure": label[
                    "canonical"
                ],

                "visual_page": (
                    visual_page
                ),

                "visual_cluster_id": (
                    visual_cluster_id
                ),

                "visual_bbox": (
                    visual_bbox
                ),

                "caption_page": (
                    caption_page
                ),

                "caption_pages": (
                    caption_pages
                ),

                "caption_bbox": (
                    get_caption_bbox(
                        caption
                    )
                ),

                "caption": (
                    "\n".join(
                        caption_text_parts
                    )
                ),

                "caption_only_page": (
                    caption.get(
                        "caption_only_page",
                        False
                    )
                ),

                "association_method": (
                    association
                )
            }
        )

    return associate_later_visual_pages_in_order(
        registry,
        page_results,
        used_visuals
    )


# ============================================================
# DEBUG DRAWING
# ============================================================

def draw_layout_debug(
    page_result,
    raw_page_result,
    output_path,
    dpi=150
):
    """
    RED
        scientific visual candidate

    BLUE
        figure caption / legend

    ORANGE
        repeated page furniture removed before clustering
    """

    image = Image.open(
        page_result[
            "rendered_image"
        ]
    ).convert(
        "RGB"
    )

    draw = ImageDraw.Draw(
        image
    )

    scale = (
        dpi
        /
        72
    )

    # --------------------------------------------------------
    # Page furniture primitives
    # --------------------------------------------------------

    furniture_objects = []

    furniture_objects.extend(
        [
            obj
            for obj
            in raw_page_result[
                "raster_objects"
            ]
            if obj.get(
                "is_page_furniture",
                False
            )
        ]
    )

    furniture_objects.extend(
        [
            obj
            for obj
            in raw_page_result[
                "vector_objects"
            ]
            if obj.get(
                "is_page_furniture",
                False
            )
        ]
    )

    for index, obj in enumerate(
        furniture_objects,
        start=1
    ):

        x0 = int(
            obj["x0"]
            *
            scale
        )

        y0 = int(
            obj["y0"]
            *
            scale
        )

        x1 = int(
            obj["x1"]
            *
            scale
        )

        y1 = int(
            obj["y1"]
            *
            scale
        )

        draw.rectangle(
            (
                x0,
                y0,
                x1,
                y1
            ),
            outline="orange",
            width=4
        )

        draw.text(
            (
                x0 + 3,
                y0 + 3
            ),
            f"PAGE FURNITURE {index}",
            fill="orange"
        )

    # --------------------------------------------------------
    # Scientific visual clusters
    # --------------------------------------------------------

    for index, cluster in enumerate(
        page_result[
            "visual_clusters"
        ],
        start=1
    ):

        bbox = cluster[
            "figure_bbox"
        ]

        x0 = int(
            bbox["x0"]
            *
            scale
        )

        y0 = int(
            bbox["y0"]
            *
            scale
        )

        x1 = int(
            bbox["x1"]
            *
            scale
        )

        y1 = int(
            bbox["y1"]
            *
            scale
        )

        draw.rectangle(
            (
                x0,
                y0,
                x1,
                y1
            ),
            outline="red",
            width=5
        )

        draw.text(
            (
                x0 + 4,
                y0 + 4
            ),
            (
                f"VISUAL {index} "
                f"score="
                f"{cluster['score']:.1f}"
            ),
            fill="red"
        )

    # --------------------------------------------------------
    # Captions
    # --------------------------------------------------------

    for index, caption in enumerate(
        page_result[
            "captions"
        ],
        start=1
    ):

        bbox = get_caption_bbox(
            caption
        )

        if bbox is None:
            continue

        x0 = int(
            bbox["x0"]
            *
            scale
        )

        y0 = int(
            bbox["y0"]
            *
            scale
        )

        x1 = int(
            bbox["x1"]
            *
            scale
        )

        y1 = int(
            bbox["y1"]
            *
            scale
        )

        label_info = caption.get(
            "label"
        )

        if label_info:

            label = (
                label_info[
                    "canonical"
                ]
            )

        else:

            label = (
                f"CAPTION {index}"
            )

        draw.rectangle(
            (
                x0,
                y0,
                x1,
                y1
            ),
            outline="blue",
            width=5
        )

        draw.text(
            (
                x0,
                max(
                    0,
                    y0 - 20
                )
            ),
            label,
            fill="blue"
        )

    image.save(
        output_path
    )


# ============================================================
# COMPLETE PDF ANALYSIS
# ============================================================

def analyze_pdf_layout(
    pdf_path,
    output_dir="outputs/layout_debug",
    dpi=150,
    geometry_pages=None
):
    """
    Complete document-level scientific figure analysis.

    Pipeline
    --------

    PASS 1
        extract raw page objects

    PASS 2
        identify repeated publisher/page furniture

    PASS 3
        remove furniture, cluster scientific visual regions

    PASS 4
        detect captions

    PASS 5
        detect cross-page caption continuations

    PASS 6
        build document-level figure registry

    PASS 7
        write debug overlays
    """

    if geometry_pages is None:

        geometry_pages = set()

    # ========================================================
    # DIRECTORIES
    # ========================================================

    os.makedirs(
        output_dir,
        exist_ok=True
    )

    rendered_dir = os.path.join(
        output_dir,
        "rendered"
    )

    debug_dir = os.path.join(
        output_dir,
        "debug"
    )

    os.makedirs(
        rendered_dir,
        exist_ok=True
    )

    os.makedirs(
        debug_dir,
        exist_ok=True
    )

    # ========================================================
    # OPEN PDF
    # ========================================================

    document = pymupdf.open(
        pdf_path
    )

    total_pages = len(
        document
    )

    raw_results = []
    page_results = []

    try:

        # ====================================================
        # PASS 1 — RAW EXTRACTION + RENDERING
        # ====================================================

        print(
            "\nPASS 1 — extracting PDF structure..."
        )

        for page_number, page in enumerate(
            document,
            start=1
        ):

            print(
                f"Reading page "
                f"{page_number}/"
                f"{total_pages}..."
            )

            rendered_path = os.path.join(
                rendered_dir,
                (
                    f"page_"
                    f"{page_number:02d}"
                    f".png"
                )
            )

            render_page(
                page,
                rendered_path,
                dpi=dpi
            )

            raw = extract_raw_page(
                page,
                page_number
            )

            raw[
                "rendered_image"
            ] = rendered_path

            raw_results.append(
                raw
            )

        # ====================================================
        # PASS 2 — REMOVE REPEATED PAGE FURNITURE
        # ====================================================

        print(
            "\nPASS 2 — detecting repeated "
            "page furniture..."
        )

        detect_repeated_raster_furniture(
            raw_results,
            min_fraction=0.35
        )

        detect_repeated_vector_furniture(
            raw_results,
            min_fraction=0.45
        )

        # ====================================================
        # PASS 3 — SCIENTIFIC PAGE ANALYSIS
        # ====================================================

        print(
            "\nPASS 3 — detecting scientific "
            "visual regions and legends..."
        )

        for raw in raw_results:

            page_number = raw[
                "page"
            ]

            debug_path = os.path.join(
                debug_dir,
                (
                    f"page_"
                    f"{page_number:02d}"
                    f"_debug.png"
                )
            )

            result = analyze_page(
                raw_page=raw,
                rendered_path=raw[
                    "rendered_image"
                ],
                debug_path=debug_path
            )

            page_results.append(
                result
            )

        # ====================================================
        # PASS 4 — CROSS-PAGE LEGEND CONTINUATION
        # ====================================================

        print(
            "\nPASS 4 — checking for "
            "cross-page legends..."
        )

        extend_cross_page_captions(
            page_results
        )

        # ====================================================
        # PASS 5 — BUILD DOCUMENT REGISTRY
        # ====================================================

        print(
            "\nPASS 5 — building "
            "document-level figure registry..."
        )

        registry = build_figure_registry(
            page_results
        )

        # ====================================================
        # PASS 6 — DRAW FINAL DEBUG OVERLAYS
        # ====================================================

        print(
            "\nPASS 6 — writing final "
            "debug overlays..."
        )

        raw_lookup = {
            raw["page"]: raw
            for raw
            in raw_results
        }

        for page_result in page_results:

            raw = raw_lookup[
                page_result[
                    "page"
                ]
            ]

            draw_layout_debug(
                page_result=page_result,
                raw_page_result=raw,
                output_path=page_result[
                    "debug_image"
                ],
                dpi=dpi
            )

    finally:

        document.close()

    # ========================================================
    # SAVE PAGE-LEVEL METADATA
    # ========================================================

    layout_path = os.path.join(
        output_dir,
        "layout_metadata.json"
    )

    with open(
        layout_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            page_results,
            f,
            indent=2,
            ensure_ascii=False
        )

    # ========================================================
    # SAVE DOCUMENT FIGURE REGISTRY
    # ========================================================

    registry_path = os.path.join(
        output_dir,
        "figure_registry.json"
    )

    with open(
        registry_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            registry,
            f,
            indent=2,
            ensure_ascii=False
        )

    # ========================================================
    # TERMINAL SUMMARY
    # ========================================================

    print(
        "\n"
        + "=" * 70
    )

    print(
        "DOCUMENT FIGURE REGISTRY"
    )

    print(
        "=" * 70
    )

    for item in registry:

        print(
            f"\n{item['figure']}"
        )

        print(
            f"  Visual page: "
            f"{item['visual_page']}"
        )

        print(
            f"  Caption pages: "
            f"{item['caption_pages']}"
        )

        print(
            f"  Association: "
            f"{item['association_method']}"
        )

        preview = (
            item[
                "caption"
            ][
                :180
            ]
            .replace(
                "\n",
                " "
            )
        )

        print(
            f"  Caption: "
            f"{preview}"
        )

    print(
        "\n"
        + "=" * 70
    )

    print(
        "OUTPUT FILES"
    )

    print(
        "=" * 70
    )

    print(
        "\nRendered pages:"
    )

    print(
        f"  {rendered_dir}"
    )

    print(
        "\nDebug overlays:"
    )

    print(
        f"  {debug_dir}"
    )

    print(
        "\nLayout metadata:"
    )

    print(
        f"  {layout_path}"
    )

    print(
        "\nFigure registry:"
    )

    print(
        f"  {registry_path}"
    )

    return page_results
