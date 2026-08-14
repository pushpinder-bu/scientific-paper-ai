import os
import re
import json
import math

try:
    import pymupdf
except ModuleNotFoundError:
    import fitz as pymupdf
from PIL import Image, ImageDraw


# ============================================================
# Regular expressions
# ============================================================

FIGURE_LABEL_PATTERN = re.compile(
    r"^(Figure|Fig\.|"
    r"Extended Data Fig\.|"
    r"Supplementary Fig\.|"
    r"Supplementary Figure)"
    r"\s*[\dA-Za-z]+",
    re.IGNORECASE
)

PANEL_LABEL_PATTERN = re.compile(
    r"^[a-zA-Z]\s*$"
)


# ============================================================
# PAGE TEXT
# ============================================================

def extract_pages_from_pdf(pdf_path):
    """
    Extract plain text from each PDF page.
    """

    document = pymupdf.open(pdf_path)

    pages = []

    try:

        for page_number, page in enumerate(
            document,
            start=1
        ):

            text = page.get_text("text").strip()

            if not text:
                continue

            pages.append(
                {
                    "page": page_number,
                    "text": text,
                }
            )

    finally:

        document.close()

    return pages


def extract_text_from_pdf(pdf_path):
    """
    Extract all readable PDF text as one string.
    """

    pages = extract_pages_from_pdf(
        pdf_path
    )

    return "\n\n".join(
        page[
            "text"
        ]
        for page in pages
    )


# ============================================================
# TEXT OBJECTS
# ============================================================

def get_text_blocks(page):
    """
    Extract PDF text blocks with their spatial coordinates.
    """

    raw_blocks = page.get_text("blocks")

    blocks = []

    for index, block in enumerate(raw_blocks):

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
                "width": float(x1 - x0),
                "height": float(y1 - y0),
                "text": text,
            }
        )

    return blocks


# ============================================================
# RASTER IMAGE OBJECTS
# ============================================================

def get_image_objects(page):
    """
    Extract raster image objects embedded in the PDF.
    """

    images = []

    for image_index, image_info in enumerate(
        page.get_images(full=True)
    ):

        xref = image_info[0]

        try:

            rects = page.get_image_rects(xref)

            for rect in rects:

                if rect.width < 2 or rect.height < 2:
                    continue

                images.append(
                    {
                        "id": image_index,
                        "type": "raster",
                        "xref": xref,
                        "x0": float(rect.x0),
                        "y0": float(rect.y0),
                        "x1": float(rect.x1),
                        "y1": float(rect.y1),
                        "width": float(rect.width),
                        "height": float(rect.height),
                    }
                )

        except Exception:
            continue

    return images


# ============================================================
# VECTOR OBJECTS
# ============================================================

def get_vector_objects(page):
    """
    Extract vector drawing objects.

    Scientific plots are frequently represented as vector
    graphics rather than raster images.
    """

    drawings = page.get_drawings()

    vectors = []

    for index, drawing in enumerate(drawings):

        rect = drawing.get("rect")

        if rect is None:
            continue

        if rect.width < 1 and rect.height < 1:
            continue

        vectors.append(
            {
                "id": index,
                "type": "vector",
                "x0": float(rect.x0),
                "y0": float(rect.y0),
                "x1": float(rect.x1),
                "y1": float(rect.y1),
                "width": float(rect.width),
                "height": float(rect.height),
                "items": len(
                    drawing.get("items", [])
                ),
            }
        )

    return vectors


# ============================================================
# GEOMETRY
# ============================================================

def rect_area(obj):

    return (
        max(0, obj["x1"] - obj["x0"])
        *
        max(0, obj["y1"] - obj["y0"])
    )


def horizontal_gap(a, b):

    if a["x1"] < b["x0"]:
        return b["x0"] - a["x1"]

    if b["x1"] < a["x0"]:
        return a["x0"] - b["x1"]

    return 0.0


def vertical_gap(a, b):

    if a["y1"] < b["y0"]:
        return b["y0"] - a["y1"]

    if b["y1"] < a["y0"]:
        return a["y0"] - b["y1"]

    return 0.0


def horizontal_overlap(a, b):

    overlap = max(
        0,
        min(a["x1"], b["x1"])
        -
        max(a["x0"], b["x0"])
    )

    denominator = min(
        a["x1"] - a["x0"],
        b["x1"] - b["x0"]
    )

    if denominator <= 0:
        return 0.0

    return overlap / denominator


def vertical_overlap(a, b):

    overlap = max(
        0,
        min(a["y1"], b["y1"])
        -
        max(a["y0"], b["y0"])
    )

    denominator = min(
        a["y1"] - a["y0"],
        b["y1"] - b["y0"]
    )

    if denominator <= 0:
        return 0.0

    return overlap / denominator


def rect_distance(a, b):

    dx = horizontal_gap(a, b)
    dy = vertical_gap(a, b)

    return math.sqrt(
        dx ** 2 + dy ** 2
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


# ============================================================
# INITIAL VISUAL CLUSTERING
# ============================================================

def cluster_objects(
    objects,
    distance_threshold=20
):
    """
    Build initial clusters from nearby raster/vector objects.

    This is intentionally conservative. A second stage will
    merge clusters that appear to be different panels of the
    same figure.
    """

    if not objects:
        return []

    clusters = []

    for obj in objects:

        assigned = False

        for cluster in clusters:

            if rect_distance(
                obj,
                cluster
            ) <= distance_threshold:

                expand_box(
                    cluster,
                    obj
                )

                cluster[
                    "objects"
                ].append(obj)

                assigned = True

                break

        if not assigned:

            clusters.append(
                {
                    "x0": obj["x0"],
                    "y0": obj["y0"],
                    "x1": obj["x1"],
                    "y1": obj["y1"],
                    "objects": [obj],
                }
            )

    return clusters


# ============================================================
# VISUAL CLUSTER MERGING
# ============================================================

def should_merge_visual_clusters(
    a,
    b,
    page_width,
    page_height
):
    """
    Determine whether two visual clusters are likely to
    represent neighboring panels belonging to the same figure.

    This uses relative geometry instead of journal-specific
    coordinates.
    """

    h_gap = horizontal_gap(a, b)
    v_gap = vertical_gap(a, b)

    h_overlap = horizontal_overlap(a, b)
    v_overlap = vertical_overlap(a, b)

    a_width = a["x1"] - a["x0"]
    b_width = b["x1"] - b["x0"]

    a_height = a["y1"] - a["y0"]
    b_height = b["y1"] - b["y0"]

    min_width = max(
        1.0,
        min(a_width, b_width)
    )

    min_height = max(
        1.0,
        min(a_height, b_height)
    )

    # --------------------------------------------------------
    # Side-by-side panels
    # --------------------------------------------------------

    if (
        v_overlap >= 0.20
        and
        h_gap <= min_width * 0.35
    ):
        return True

    # --------------------------------------------------------
    # Vertically stacked panels
    # --------------------------------------------------------

    if (
        h_overlap >= 0.20
        and
        v_gap <= min_height * 0.35
    ):
        return True

    # --------------------------------------------------------
    # Larger gaps
    #
    # Use page-relative distances plus similarity in size.
    # --------------------------------------------------------

    normalized_h_gap = (
        h_gap / max(page_width, 1)
    )

    normalized_v_gap = (
        v_gap / max(page_height, 1)
    )

    width_similarity = (
        min(a_width, b_width)
        /
        max(a_width, b_width)
    )

    height_similarity = (
        min(a_height, b_height)
        /
        max(a_height, b_height)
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
    """
    Iteratively merge spatially related clusters.
    """

    if len(clusters) <= 1:
        return clusters

    changed = True

    while changed:

        changed = False

        merged_clusters = []

        while clusters:

            current = clusters.pop(0)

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

                existing = merged_clusters[
                    merged_index
                ]

                expand_box(
                    existing,
                    current
                )

                existing[
                    "objects"
                ].extend(
                    current["objects"]
                )

                changed = True

        clusters = merged_clusters

    return clusters


# ============================================================
# PANEL LABELS
# ============================================================

def find_panel_labels(
    text_blocks
):

    panels = []

    for block in text_blocks:

        text = block[
            "text"
        ].strip()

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

def is_caption_start(
    text
):
    """
    Detect the beginning of a figure caption.
    """

    text = text.strip()

    return bool(
        FIGURE_LABEL_PATTERN.match(
            text
        )
    )


def vertically_related(
    a,
    b,
    tolerance=20
):
    """
    Determine whether two text blocks occupy a similar
    vertical band.
    """

    return (
        abs(
            a["y0"] - b["y0"]
        ) <= tolerance
        or
        abs(
            a["y1"] - b["y1"]
        ) <= tolerance
    )


def likely_caption_text(
    block
):
    """
    Remove obvious non-caption text.

    This is deliberately conservative.
    """

    text = block["text"].strip()

    if len(text) < 3:
        return False

    # Page numbers
    if re.fullmatch(
        r"\d+",
        text
    ):
        return False

    # Common article headers
    if text.lower() in {
        "article",
        "letter",
        "review",
        "methods",
        "results",
        "discussion",
        "introduction",
        "references",
    }:
        return False

    return True


def find_caption_regions(
    text_blocks,
    page_width,
    page_height
):
    """
    Find figure-caption regions.

    A caption may consist of multiple PDF text blocks,
    including blocks belonging to two newspaper-style columns.

    Important:
    This function does NOT assume that the caption is one
    PDF text object.
    """

    starts = []

    for block in text_blocks:

        if is_caption_start(
            block["text"]
        ):

            starts.append(
                block
            )

    captions = []

    for start in starts:

        caption_blocks = [
            start
        ]

        start_y = start["y0"]

        # ----------------------------------------------------
        # Search for neighboring blocks that belong to the
        # same caption.
        # ----------------------------------------------------

        for block in text_blocks:

            if block is start:
                continue

            if not likely_caption_text(
                block
            ):
                continue

            # Caption continuation normally begins at or
            # below the caption heading.
            if block["y0"] < start_y - 8:
                continue

            # Do not allow the caption region to swallow
            # a large fraction of the article.
            if (
                block["y0"]
                >
                start_y
                + page_height * 0.18
            ):
                continue

            # ------------------------------------------------
            # Strong condition:
            #
            # Same vertical text band.
            # ------------------------------------------------

            if vertically_related(
                start,
                block,
                tolerance=20
            ):

                caption_blocks.append(
                    block
                )

                continue

            # ------------------------------------------------
            # Secondary condition:
            #
            # A block immediately below the starting block
            # may be a continuation of the caption.
            # ------------------------------------------------

            vertical_gap_value = (
                block["y0"]
                -
                start["y1"]
            )

            if (
                0 <= vertical_gap_value <= 18
                and
                block["height"] <= start["height"] * 2.5
            ):

                caption_blocks.append(
                    block
                )

        # ----------------------------------------------------
        # Sort blocks spatially.
        #
        # For a two-column caption:
        #
        #   column 1 first
        #   column 2 second
        #
        # Within each column: top → bottom.
        # ----------------------------------------------------

        caption_blocks = sorted(
            caption_blocks,
            key=lambda x: (
                round(x["x0"], 1),
                round(x["y0"], 1)
            )
        )

        # ----------------------------------------------------
        # Remove duplicates
        # ----------------------------------------------------

        unique_blocks = []

        seen_ids = set()

        for block in caption_blocks:

            if block["id"] in seen_ids:
                continue

            seen_ids.add(
                block["id"]
            )

            unique_blocks.append(
                block
            )

        captions.append(
            {
                "start": start,
                "blocks": unique_blocks,
            }
        )

    return captions


def get_caption_bbox(
    caption
):
    """
    Return one bounding box surrounding all caption columns.
    """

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
        ),
    }


# ============================================================
# ATTACH NEARBY TEXT TO VISUAL REGIONS
# ============================================================

def attach_nearby_text(
    clusters,
    text_blocks,
    distance_threshold=30
):
    """
    Attach nearby text objects to visual clusters.

    This allows us to associate:

        panel labels
        gene names
        axis labels
        plot annotations

    with their visual region.
    """

    for cluster in clusters:

        cluster[
            "text_objects"
        ] = []

        for text in text_blocks:

            if rect_distance(
                text,
                cluster
            ) <= distance_threshold:

                cluster[
                    "text_objects"
                ].append(
                    text
                )

    return clusters


# ============================================================
# VISUAL CLUSTER SCORING
# ============================================================

def calculate_cluster_score(
    cluster
):
    """
    Estimate how likely a cluster is to represent
    a scientific figure region.
    """

    objects = cluster[
        "objects"
    ]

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
            text["text"].strip()
        ):

            panel_count += 1

    score = (
        area / 10000
        +
        vector_count * 0.5
        +
        raster_count * 5
        +
        panel_count * 3
    )

    return score


# ============================================================
# PAGE RENDERING
# ============================================================

def render_page(
    page,
    output_path,
    dpi=150
):
    """
    Render a complete PDF page to PNG.

    This is important because rendering the complete page
    preserves both raster and vector graphics.
    """

    zoom = dpi / 72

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

    return {
        "width": pixmap.width,
        "height": pixmap.height,
        "dpi": dpi,
    }


# ============================================================
# DEBUG VISUALIZATION
# ============================================================

def draw_layout_debug(
    rendered_path,
    clusters,
    captions,
    output_path,
    dpi=150
):
    """
    Draw visual clusters and caption regions on top of
    the rendered page.
    """

    image = Image.open(
        rendered_path
    ).convert("RGB")

    draw = ImageDraw.Draw(
        image
    )

    scale = dpi / 72

    # --------------------------------------------------------
    # Visual regions
    # --------------------------------------------------------

    sorted_clusters = sorted(
        clusters,
        key=lambda x: x.get(
            "score",
            0
        ),
        reverse=True
    )

    for index, cluster in enumerate(
        sorted_clusters
    ):

        x0 = int(
            cluster["x0"] * scale
        )

        y0 = int(
            cluster["y0"] * scale
        )

        x1 = int(
            cluster["x1"] * scale
        )

        y1 = int(
            cluster["y1"] * scale
        )

        width = (
            6
            if index < 5
            else 2
        )

        draw.rectangle(
            (
                x0,
                y0,
                x1,
                y1
            ),
            outline="red",
            width=width
        )

        draw.text(
            (
                x0 + 5,
                y0 + 5
            ),
            (
                f"VISUAL {index + 1} "
                f"score={cluster['score']:.1f}"
            ),
            fill="red"
        )

    # --------------------------------------------------------
    # Caption regions
    # --------------------------------------------------------

    for caption_index, caption in enumerate(
        captions
    ):

        bbox = get_caption_bbox(
            caption
        )

        if bbox is None:
            continue

        x0 = int(
            bbox["x0"] * scale
        )

        y0 = int(
            bbox["y0"] * scale
        )

        x1 = int(
            bbox["x1"] * scale
        )

        y1 = int(
            bbox["y1"] * scale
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
                    y0 - 22
                )
            ),
            (
                f"CAPTION "
                f"{caption_index + 1}"
            ),
            fill="blue"
        )

    os.makedirs(
        os.path.dirname(
            output_path
        ),
        exist_ok=True
    )

    image.save(
        output_path
    )


# ============================================================
# PAGE ANALYSIS
# ============================================================

def analyze_page(
    page,
    page_number,
    rendered_path,
    debug_path,
    dpi=150
):
    """
    Analyze one PDF page.
    """

    text_blocks = get_text_blocks(
        page
    )

    raster_objects = get_image_objects(
        page
    )

    vector_objects = get_vector_objects(
        page
    )

    panel_labels = find_panel_labels(
        text_blocks
    )

    captions = find_caption_regions(
        text_blocks,
        page_width=page.rect.width,
        page_height=page.rect.height
    )

    # --------------------------------------------------------
    # Initial visual objects
    #
    # IMPORTANT:
    # Text is NOT included here because article text can
    # otherwise dominate the clustering.
    # --------------------------------------------------------

    visual_objects = (
        raster_objects
        +
        vector_objects
    )

    clusters = cluster_objects(
        visual_objects,
        distance_threshold=20
    )

    # --------------------------------------------------------
    # Merge neighboring visual clusters into larger
    # figure-like regions.
    # --------------------------------------------------------

    clusters = merge_visual_clusters(
        clusters,
        page_width=page.rect.width,
        page_height=page.rect.height
    )

    # --------------------------------------------------------
    # Attach nearby text
    # --------------------------------------------------------

    clusters = attach_nearby_text(
        clusters,
        text_blocks,
        distance_threshold=30
    )

    # --------------------------------------------------------
    # Score clusters
    # --------------------------------------------------------

    for cluster in clusters:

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

    # --------------------------------------------------------
    # Debug image
    # --------------------------------------------------------

    draw_layout_debug(
        rendered_path,
        clusters,
        captions,
        debug_path,
        dpi=dpi
    )

    return {
        "page": page_number,
        "text_blocks": text_blocks,
        "raster_objects": raster_objects,
        "vector_objects": vector_objects,
        "panel_labels": panel_labels,
        "captions": captions,
        "caption_blocks": captions,
        "visual_clusters": clusters,
        "debug_image": debug_path,
    }


# ============================================================
# COMPLETE PDF ANALYSIS
# ============================================================

def analyze_pdf_layout(
    pdf_path,
    output_dir="outputs/layout_debug",
    dpi=150
):
    """
    Analyze visual layout of the complete PDF.
    """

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

    document = pymupdf.open(
        pdf_path
    )

    results = []

    total_pages = len(
        document
    )

    for page_number, page in enumerate(
        document,
        start=1
    ):

        print(
            f"Analyzing page "
            f"{page_number}/{total_pages}..."
        )

        rendered_path = os.path.join(
            rendered_dir,
            f"page_{page_number:02d}.png"
        )

        debug_path = os.path.join(
            debug_dir,
            f"page_{page_number:02d}_debug.png"
        )

        render_page(
            page,
            rendered_path,
            dpi=dpi
        )

        result = analyze_page(
            page=page,
            page_number=page_number,
            rendered_path=rendered_path,
            debug_path=debug_path,
            dpi=dpi
        )

        results.append(
            result
        )

    document.close()

    # --------------------------------------------------------
    # Save metadata
    # --------------------------------------------------------

    metadata_path = os.path.join(
        output_dir,
        "layout_metadata.json"
    )

    with open(
        metadata_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            results,
            f,
            indent=2,
            ensure_ascii=False
        )

    return results
