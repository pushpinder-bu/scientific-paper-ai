# app/report_generator.py

import os
import json
import re
import html
import argparse
from pathlib import Path

from PIL import Image as PILImage

try:
    import pymupdf
except ModuleNotFoundError:
    try:
        import fitz as pymupdf
    except ModuleNotFoundError:
        pymupdf = None

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import (
        getSampleStyleSheet,
        ParagraphStyle,
    )
    from reportlab.lib.units import inch
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Image as ReportLabImage,
        Table,
        TableStyle,
        PageBreak,
        KeepTogether,
        ListFlowable,
        ListItem,
    )
except ModuleNotFoundError:
    colors = None

from .workflow_renderer import render_workflow

from .panel_extractor import (
    extract_key_panels,
    parse_panel_reference,
)

from .visual_quality import assess_visual_quality


# ============================================================
# IO
# ============================================================

def load_json(path):
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"JSON file not found: {path}"
        )

    with open(
        path,
        "r",
        encoding="utf-8",
    ) as f:
        return json.load(f)


def write_text(path, text):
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
        f.write(text.rstrip())
        f.write("\n")


def inline_markdown_to_html(text):
    """Convert the inline Markdown used by the reports to HTML."""

    escaped = html.escape(
        text,
        quote=True,
    )

    escaped = re.sub(
        r"\[([^]]+)\]\(([^)]+)\)",
        r'<a href="\2">\1</a>',
        escaped,
    )

    escaped = re.sub(
        r"\*\*(.+?)\*\*",
        r"<strong>\1</strong>",
        escaped,
    )

    escaped = re.sub(
        r"(?<!\*)\*([^*]+)\*(?!\*)",
        r"<em>\1</em>",
        escaped,
    )

    escaped = re.sub(
        r"`([^`]+)`",
        r"<code>\1</code>",
        escaped,
    )

    return escaped


def markdown_to_html(
    markdown,
    image_base_dir=None,
):
    """Convert report Markdown into HTML suitable for PyMuPDF."""

    lines = markdown.splitlines()
    output = []
    list_type = None
    in_table = False

    def close_blocks():
        nonlocal list_type, in_table

        if list_type:
            output.append(
                f"</{list_type}>"
            )
            list_type = None

        if in_table:
            output.append("</tbody></table>")
            in_table = False

    def image_html(source, alt):
        width = 504.0

        if image_base_dir:
            image_path = os.path.normpath(
                os.path.join(
                    image_base_dir,
                    source,
                )
            )

            if (
                os.path.exists(image_path)
                and
                pymupdf is not None
            ):
                pixmap = pymupdf.Pixmap(
                    image_path
                )
                width = min(
                    width,
                    560.0
                    * pixmap.width
                    / pixmap.height,
                )

        return (
            '<figure>'
            f'<img src="{html.escape(source, quote=True)}" '
            f'alt="{html.escape(alt, quote=True)}" '
            f'style="width: {width:.1f}pt;">'
            f'<figcaption>{html.escape(alt)}</figcaption>'
            '</figure>'
        )

    for index, raw_line in enumerate(lines):
        line = raw_line.strip()

        if not line:
            close_blocks()
            continue

        html_image_match = re.fullmatch(
            r'<p[^>]*>\s*<img\s+[^>]*src="([^"]+)"'
            r'[^>]*alt="([^"]*)"[^>]*>\s*</p>',
            line,
            flags=re.IGNORECASE,
        )

        if html_image_match:
            close_blocks()
            source, alt = html_image_match.groups()
            output.append(
                image_html(
                    source,
                    alt,
                )
            )
            continue

        image_match = re.fullmatch(
            r"!\[([^]]*)\]\(([^)]+)\)",
            line,
        )

        if image_match:
            close_blocks()
            alt, source = image_match.groups()
            output.append(
                image_html(
                    source,
                    alt,
                )
            )
            continue

        heading_match = re.match(
            r"^(#{1,6})\s+(.+)$",
            line,
        )

        if heading_match:
            close_blocks()
            level = len(
                heading_match.group(1)
            )
            output.append(
                f"<h{level}>"
                f"{inline_markdown_to_html(heading_match.group(2))}"
                f"</h{level}>"
            )
            continue

        if (
            line.startswith("|")
            and
            line.endswith("|")
        ):
            cells = [
                cell.strip()
                for cell in line[1:-1].split("|")
            ]

            if all(
                re.fullmatch(r":?-{3,}:?", cell)
                for cell in cells
            ):
                continue

            if list_type:
                output.append(
                    f"</{list_type}>"
                )
                list_type = None

            if not in_table:
                output.append("<table><thead>")
                output.append(
                    "<tr>"
                    + "".join(
                        f"<th>{inline_markdown_to_html(cell)}</th>"
                        for cell in cells
                    )
                    + "</tr></thead><tbody>"
                )
                in_table = True
            else:
                output.append(
                    "<tr>"
                    + "".join(
                        f"<td>{inline_markdown_to_html(cell)}</td>"
                        for cell in cells
                    )
                    + "</tr>"
                )
            continue

        if in_table:
            output.append("</tbody></table>")
            in_table = False

        bullet_match = re.match(
            r"^[-*]\s+(.+)$",
            line,
        )
        numbered_match = re.match(
            r"^\d+[.)]\s+(.+)$",
            line,
        )

        if bullet_match or numbered_match:
            desired_type = (
                "ul"
                if bullet_match
                else "ol"
            )

            if list_type != desired_type:
                if list_type:
                    output.append(
                        f"</{list_type}>"
                    )
                output.append(
                    f"<{desired_type}>"
                )
                list_type = desired_type

            content = (
                bullet_match.group(1)
                if bullet_match
                else numbered_match.group(1)
            )
            output.append(
                f"<li>{inline_markdown_to_html(content)}</li>"
            )
            continue

        if list_type:
            output.append(
                f"</{list_type}>"
            )
            list_type = None

        output.append(
            f"<p>{inline_markdown_to_html(line)}</p>"
        )

    close_blocks()

    return "\n".join(output)


def reportlab_inline_markup(text):
    """Translate the limited inline Markdown used in reports."""

    text = (
        str(text)
        .replace("\u2011", "-")
        .replace("\u2012", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2212", "-")
        .replace("\u00a0", " ")
    )
    value = html.escape(
        text,
        quote=True,
    )
    value = value.replace(
        "&lt;br&gt;",
        "<br/>",
    )
    value = re.sub(
        r"\[([^]]+)\]\(([^)]+)\)",
        r'<a href="\2" color="#1d5f91">\1</a>',
        value,
    )
    value = re.sub(
        r"\*\*(.+?)\*\*",
        r"<b>\1</b>",
        value,
    )
    value = re.sub(
        r"(?<!\*)\*([^*]+)\*(?!\*)",
        r"<i>\1</i>",
        value,
    )
    value = re.sub(
        r"`([^`]+)`",
        r'<font name="Courier">\1</font>',
        value,
    )

    return value


def reportlab_styles():
    """Return the restrained visual system used by both reports."""

    font_name = "Helvetica"
    bold_name = "Helvetica-Bold"
    italic_name = "Helvetica-Oblique"
    font_dir = "/System/Library/Fonts/Supplemental"
    font_paths = {
        "ScientificSans": "Arial.ttf",
        "ScientificSans-Bold": "Arial Bold.ttf",
        "ScientificSans-Italic": "Arial Italic.ttf",
        "ScientificSans-BoldItalic": "Arial Bold Italic.ttf",
    }

    if all(
        os.path.exists(
            os.path.join(font_dir, filename)
        )
        for filename in font_paths.values()
    ):
        for name, filename in font_paths.items():
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(
                    TTFont(
                        name,
                        os.path.join(
                            font_dir,
                            filename,
                        ),
                    )
                )

        pdfmetrics.registerFontFamily(
            "ScientificSans",
            normal="ScientificSans",
            bold="ScientificSans-Bold",
            italic="ScientificSans-Italic",
            boldItalic="ScientificSans-BoldItalic",
        )
        font_name = "ScientificSans"
        bold_name = "ScientificSans-Bold"
        italic_name = "ScientificSans-Italic"

    base = getSampleStyleSheet()
    navy = colors.HexColor("#17324d")
    blue = colors.HexColor("#1d5f73")
    body_color = colors.HexColor("#252b31")

    styles = {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=base["Title"],
            fontName=bold_name,
            fontSize=22,
            leading=25,
            textColor=navy,
            alignment=0,
            spaceAfter=14,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "ReportH2",
            parent=base["Heading2"],
            fontName=bold_name,
            fontSize=15,
            leading=18,
            textColor=blue,
            spaceBefore=10,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "ReportH3",
            parent=base["Heading3"],
            fontName=bold_name,
            fontSize=11.5,
            leading=14,
            textColor=blue,
            spaceBefore=7,
            spaceAfter=3,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "ReportBody",
            parent=base["BodyText"],
            fontName=font_name,
            fontSize=9.3,
            leading=12.2,
            textColor=body_color,
            spaceAfter=3.5,
        ),
        "small": ParagraphStyle(
            "ReportSmall",
            parent=base["BodyText"],
            fontName=font_name,
            fontSize=7.5,
            leading=9.2,
            textColor=colors.HexColor("#4c5963"),
            spaceAfter=3,
        ),
        "list": ParagraphStyle(
            "ReportList",
            parent=base["BodyText"],
            fontName=font_name,
            fontSize=9.1,
            leading=11.5,
            textColor=body_color,
            spaceAfter=1.5,
        ),
        "caption": ParagraphStyle(
            "ReportCaption",
            parent=base["BodyText"],
            fontName=italic_name,
            fontSize=7.5,
            leading=9,
            textColor=colors.HexColor("#5d6770"),
            alignment=TA_CENTER,
            spaceBefore=3,
            spaceAfter=6,
        ),
    }

    return styles


def reportlab_image_flowables(
    source,
    alt,
    report_path,
    styles,
):
    """Create a bounded, unsplittable image and caption block."""

    image_path = os.path.normpath(
        os.path.join(
            os.path.dirname(
                os.path.abspath(report_path)
            ),
            source,
        )
    )

    if not os.path.exists(image_path):
        return [
            Paragraph(
                f"Image unavailable: "
                f"{reportlab_inline_markup(alt)}",
                styles["small"],
            )
        ]

    with PILImage.open(image_path) as image:
        width_px, height_px = image.size

    max_width = 6.65 * inch
    is_quick_report = Path(
        report_path
    ).name.startswith(
        "quick_"
    )
    alt_lower = alt.lower()
    max_height = (
        3.45 * inch
        if (
            "key visual evidence" in alt_lower
            and
            is_quick_report
        )
        else 3.65 * inch
        if (
            "workflow" in alt_lower
            and
            is_quick_report
        )
        else 5.7 * inch
        if "workflow" in alt_lower
        else 5.9 * inch
    )
    scale = min(
        max_width / width_px,
        max_height / height_px,
    )
    rendered = ReportLabImage(
        image_path,
        width=width_px * scale,
        height=height_px * scale,
    )
    rendered.hAlign = "CENTER"

    return [
        rendered,
        Paragraph(
            reportlab_inline_markup(alt),
            styles["caption"],
        ),
    ]


def markdown_to_reportlab_story(
    markdown,
    report_path,
):
    """Convert generated Markdown into pagination-safe flowables."""

    styles = reportlab_styles()
    story = []
    lines = markdown.splitlines()
    index = 0

    while index < len(lines):
        raw = lines[index]
        line = raw.strip()

        if not line:
            index += 1
            continue

        if line == "<!-- PAGE_BREAK -->":
            story.append(PageBreak())
            index += 1
            continue

        image_match = re.fullmatch(
            r'<p[^>]*>\s*<img\s+[^>]*src="([^"]+)"'
            r'[^>]*alt="([^"]*)"[^>]*>\s*</p>',
            line,
            flags=re.IGNORECASE,
        )

        if image_match:
            source, alt = image_match.groups()
            story.extend(
                reportlab_image_flowables(
                    source,
                    alt,
                    report_path,
                    styles,
                )
            )
            index += 1
            continue

        heading_match = re.match(
            r"^(#{1,6})\s+(.+)$",
            line,
        )

        if heading_match:
            level = len(
                heading_match.group(1)
            )
            style = (
                styles["title"]
                if level == 1
                else styles["h2"]
                if level == 2
                else styles["h3"]
            )
            heading = Paragraph(
                reportlab_inline_markup(
                    heading_match.group(2)
                ),
                style,
            )

            next_index = index + 1
            while (
                next_index < len(lines)
                and
                not lines[next_index].strip()
            ):
                next_index += 1

            if next_index < len(lines):
                next_line = lines[next_index].strip()
                next_image = re.fullmatch(
                    r'<p[^>]*>\s*<img\s+[^>]*src="([^"]+)"'
                    r'[^>]*alt="([^"]*)"[^>]*>\s*</p>',
                    next_line,
                    flags=re.IGNORECASE,
                )

                if next_image:
                    source, alt = next_image.groups()
                    story.append(
                        KeepTogether([
                            heading,
                            *reportlab_image_flowables(
                                source,
                                alt,
                                report_path,
                                styles,
                            ),
                        ])
                    )
                    index = next_index + 1
                    continue

            story.append(heading)
            index += 1
            continue

        if line.startswith("|") and line.endswith("|"):
            table_lines = []

            while (
                index < len(lines)
                and
                lines[index].strip().startswith("|")
                and
                lines[index].strip().endswith("|")
            ):
                table_lines.append(
                    lines[index].strip()
                )
                index += 1

            rows = []

            for table_line in table_lines:
                cells = [
                    cell.strip()
                    for cell in table_line[1:-1].split("|")
                ]

                if all(
                    re.fullmatch(r":?-{3,}:?", cell)
                    for cell in cells
                ):
                    continue

                rows.append([
                    Paragraph(
                        reportlab_inline_markup(cell),
                        styles["small"],
                    )
                    for cell in cells
                ])

            if rows:
                column_count = max(
                    len(row)
                    for row in rows
                )
                table = Table(
                    rows,
                    colWidths=[
                        6.65 * inch / column_count
                    ] * column_count,
                    repeatRows=1,
                    hAlign="LEFT",
                )
                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e9f0f5")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#17324d")),
                    ("FONTNAME", (0, 0), (-1, 0), "ScientificSans-Bold" if "ScientificSans-Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#aab7c2")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]))
                story.extend([
                    table,
                    Spacer(1, 8),
                ])

            continue

        bullet_match = re.match(
            r"^[-*]\s+(.+)$",
            line,
        )

        if bullet_match:
            items = []

            while index < len(lines):
                candidate = lines[index].strip()
                match = re.match(
                    r"^[-*]\s+(.+)$",
                    candidate,
                )

                if not match:
                    break

                items.append(
                    ListItem(
                        Paragraph(
                            reportlab_inline_markup(match.group(1)),
                            styles["list"],
                        ),
                        leftIndent=10,
                    )
                )
                index += 1

            story.append(
                ListFlowable(
                    items,
                    bulletType="bullet",
                    leftIndent=16,
                    bulletFontSize=5,
                    spaceAfter=2,
                )
            )
            continue

        story.append(
            Paragraph(
                reportlab_inline_markup(line),
                styles["body"],
            )
        )
        index += 1

    return story


def draw_report_page(canvas, document):
    """Add restrained page furniture without competing with content."""

    canvas.saveState()
    canvas.setStrokeColor(
        colors.HexColor("#d8e1e8")
    )
    canvas.setLineWidth(0.5)
    canvas.line(
        document.leftMargin,
        34,
        letter[0] - document.rightMargin,
        34,
    )
    canvas.setFillColor(
        colors.HexColor("#6a7680")
    )
    canvas.setFont("Helvetica", 7)
    canvas.drawRightString(
        letter[0] - document.rightMargin,
        22,
        str(document.page),
    )
    canvas.restoreState()


def write_pdf(
    path,
    markdown,
    report_path,
):
    """Render report Markdown as a structured, reader-friendly PDF."""

    if colors is None:
        raise ModuleNotFoundError(
            "PDF generation requires ReportLab. Install project "
            "dependencies with: pip install -r requirements.txt"
        )

    directory = os.path.dirname(path)

    if directory:
        os.makedirs(
            directory,
            exist_ok=True,
        )

    document = SimpleDocTemplate(
        path,
        pagesize=letter,
        leftMargin=0.68 * inch,
        rightMargin=0.68 * inch,
        topMargin=0.62 * inch,
        bottomMargin=0.58 * inch,
        title=Path(path).stem.replace("_", " ").title(),
        author="Scientific Paper AI",
    )
    document.build(
        markdown_to_reportlab_story(
            markdown,
            report_path,
        ),
        onFirstPage=draw_report_page,
        onLaterPages=draw_report_page,
    )


# ============================================================
# TEXT HELPERS
# ============================================================

def safe_text(
    value,
    fallback="Not reported",
):
    if value is None:
        return fallback

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return fallback

    return str(value)


def first_n_sentences(
    text,
    n=2,
):
    """
    Keep reports concise without asking another LLM
    to rewrite the evidence.
    """

    if not text:
        return ""

    text = str(text).strip()

    sentences = re.split(
        r"(?<=[.!?])\s+",
        text,
    )

    sentences = [
        s.strip()
        for s in sentences
        if s.strip()
    ]

    return " ".join(
        sentences[:n]
    )


def markdown_list(
    items,
    max_items=None,
    empty_text="Not reported",
):
    if not items:
        return f"- {empty_text}"

    if max_items is not None:
        items = items[:max_items]

    return "\n".join(
        f"- {item}"
        for item in items
    )


def severity_label(severity):
    mapping = {
        "major": "Major",
        "moderate": "Moderate",
        "minor": "Minor",
    }

    return mapping.get(
        str(severity).lower(),
        str(severity),
    )


def evidence_assessment_label(value):
    mapping = {
        "strongly_supported": "Strongly supported",
        "supported": "Supported",
        "partially_supported": "Partially supported",
        "weakly_supported": "Weakly supported",
        "not_supported": "Not supported",
    }

    return mapping.get(
        value,
        value,
    )


# ============================================================
# IMAGE HELPERS
# ============================================================

def relative_image_path(
    image_path,
    report_path,
):
    return os.path.relpath(
        image_path,
        start=os.path.dirname(
            report_path
        ),
    )


def html_image(
    image_path,
    report_path,
    alt_text="Scientific evidence",
    max_width=700,
):
    """
    Markdown files permit inline HTML in most common
    renderers. This prevents figures from taking over
    the entire report.
    """

    relative = relative_image_path(
        image_path,
        report_path,
    )

    return (
        f'<p align="center">'
        f'<img src="{relative}" '
        f'alt="{alt_text}" '
        f'style="max-width:{max_width}px; '
        f'width:85%; height:auto;">'
        f'</p>'
    )


# ============================================================
# PANEL LOOKUP
# ============================================================

def build_panel_lookup(panel_outputs):
    lookup = {}

    for item in panel_outputs:
        image_path = item.get(
            "image_path"
        )

        if not image_path:
            continue

        for alias in item.get(
            "aliases",
            []
        ):
            lookup[alias] = image_path

    return lookup


def panel_reference_to_keys(reference):
    parsed = parse_panel_reference(
        reference
    )

    if parsed is None:
        return []

    figure_number = parsed[
        "number"
    ]

    prefix = {
        "main": "figure",
        "extended": "extendeddatafigure",
        "supplementary": "supplementaryfigure",
    }.get(
        parsed["kind"],
        "figure",
    )

    panels = parsed[
        "panels"
    ]

    if not panels:
        return [
            f"{prefix}{figure_number}"
        ]

    keys = [
        f"{prefix}{figure_number}{panel}".lower()
        for panel in panels
    ]

    # Also allow grouped key
    if len(panels) > 1:
        keys.insert(
            0,
            (
                f"{prefix}{figure_number}"
                f"{panels[0]}-{panels[-1]}"
            ).lower(),
        )

    return keys


def find_supporting_images(
    figure_references,
    panel_lookup,
    used_images=None,
    max_images=1,
):
    """
    Find unique visual evidence images.

    Quick Review defaults to one image per finding.
    """

    if used_images is None:
        used_images = set()

    results = []

    for reference in figure_references:

        for key in panel_reference_to_keys(
            reference
        ):
            image_path = panel_lookup.get(
                key
            )

            if not image_path:
                continue

            if image_path in used_images:
                continue

            if image_path in results:
                continue

            results.append(
                image_path
            )

            if len(results) >= max_images:
                return results

    return results


# ============================================================
# METADATA
# ============================================================

def build_metadata_header(metadata):
    title = safe_text(
        metadata.get("title")
    )

    journal = safe_text(
        metadata.get("journal"),
        "",
    )

    year = safe_text(
        metadata.get("year"),
        "",
    )

    doi = safe_text(
        metadata.get("doi"),
        "",
    )

    subtitle_parts = [
        x
        for x in [
            journal,
            year,
        ]
        if x
    ]

    lines = [
        f"# {title}",
        "",
    ]

    if subtitle_parts:
        lines.extend([
            f"**{' · '.join(subtitle_parts)}**",
            "",
        ])

    if doi:
        lines.extend([
            f"**DOI:** {doi}",
            "",
        ])

    return "\n".join(lines)


# ============================================================
# WORKFLOW
# ============================================================

def build_workflow_section(
    workflow_image,
    report_path,
    compact=False,
):
    lines = [
        "## Experimental Workflow",
        "",
    ]

    if (
        workflow_image
        and
        os.path.exists(
            workflow_image
        )
    ):
        lines.append(
            html_image(
                image_path=workflow_image,
                report_path=report_path,
                alt_text="Experimental workflow",
                max_width=(
                    650
                    if compact
                    else 850
                ),
            )
        )

        lines.append("")

    else:
        lines.extend([
            "Workflow image unavailable.",
            "",
        ])

    return "\n".join(lines)


# ============================================================
# QUICK FINDINGS
# ============================================================

def select_quick_findings(
    findings,
    n=3,
):
    """
    Prioritize high-confidence findings with figure evidence.
    """

    def score(item):
        confidence = item.get(
            "confidence",
            ""
        ).lower()

        confidence_score = {
            "high": 3,
            "moderate": 2,
            "low": 1,
        }.get(
            confidence,
            0,
        )

        figure_score = (
            2
            if item.get(
                "supporting_figures"
            )
            else 0
        )

        quantitative_score = (
            1
            if item.get(
                "quantitative_summary"
            )
            else 0
        )

        return (
            confidence_score
            +
            figure_score
            +
            quantitative_score
        )

    ranked = sorted(
        findings,
        key=score,
        reverse=True,
    )

    return ranked[:n]


def build_quick_findings(
    findings,
    panel_lookup,
    report_path,
    show_images=True,
    presentation_mode=False,
):
    lines = [
        "## Three Key Findings",
        "",
    ]

    selected = select_quick_findings(
        findings,
        n=3,
    )

    used_images = set()

    for index, item in enumerate(
        selected,
        start=1,
    ):
        finding = safe_text(
            item.get("finding"),
            "",
        )

        interpretation = first_n_sentences(
            item.get(
                "biological_interpretation",
                ""
            ),
            n=1,
        )

        quantitative = first_n_sentences(
            item.get(
                "quantitative_summary",
                ""
            ),
            n=1,
        )

        figures = item.get(
            "supporting_figures",
            []
        )

        lines.extend([
            f"### {index}. {finding}",
            "",
        ])

        if show_images:
            images = find_supporting_images(
                figure_references=figures,
                panel_lookup=panel_lookup,
                used_images=used_images,
                max_images=1,
            )

            if presentation_mode:
                approved_images = []

                for image_path in images:
                    qc = assess_visual_quality(
                        image_path
                    )

                    if qc["passed"]:
                        approved_images.append(
                            image_path
                        )

                    else:
                        print(
                            f"\nPresentation QC rejected:"
                            f"\n  {image_path}"
                            f"\n  Score: {qc['score']}"
                            f"\n  Reasons: "
                            + "; ".join(
                                qc["reasons"]
                            )
                        )

                images = approved_images

            for image_path in images:
                lines.append(
                    html_image(
                        image_path=image_path,
                        report_path=report_path,
                        max_width=500,
                    )
                )

                lines.append("")

                used_images.add(
                    image_path
                )

        if interpretation:
            lines.extend([
                interpretation,
                "",
            ])

        if quantitative:
            lines.extend([
                f"**Key evidence:** "
                f"{quantitative}",
                "",
            ])

        if figures:
            lines.extend([
                f"*Supporting panels: "
                f"{', '.join(figures)}*",
                "",
            ])

    return "\n".join(lines)


# ============================================================
# DEEP FINDINGS
# ============================================================

def build_deep_findings(
    findings,
    panel_lookup,
    report_path,
    show_images=True,
    presentation_mode=False,
):
    """
    This is the main Results narrative.

    We deliberately do NOT repeat a second full
    figure-by-figure narrative later.
    """

    lines = [
        "## Major Results",
        "",
    ]

    used_images = set()

    for index, item in enumerate(
        findings,
        start=1,
    ):
        finding = safe_text(
            item.get("finding"),
            "",
        )

        interpretation = safe_text(
            item.get(
                "biological_interpretation"
            ),
            "",
        )

        quantitative = safe_text(
            item.get(
                "quantitative_summary"
            ),
            "",
        )

        figures = item.get(
            "supporting_figures",
            []
        )

        confidence = safe_text(
            item.get(
                "confidence"
            ),
            "",
        ).capitalize()

        lines.extend([
            f"### {index}. {finding}",
            "",
        ])

        if show_images:
            images = find_supporting_images(
                figure_references=figures,
                panel_lookup=panel_lookup,
                used_images=used_images,
                max_images=1,
            )

            if presentation_mode:
                approved_images = []

                for image_path in images:
                    qc = assess_visual_quality(
                        image_path
                    )

                    if qc["passed"]:
                        approved_images.append(
                            image_path
                        )

                    else:
                        print(
                            f"\nPresentation QC rejected:"
                            f"\n  {image_path}"
                            f"\n  Score: {qc['score']}"
                            f"\n  Reasons: "
                            + "; ".join(
                                qc["reasons"]
                            )
                        )

                images = approved_images

            for image_path in images:
                lines.append(
                    html_image(
                        image_path=image_path,
                        report_path=report_path,
                        max_width=700,
                    )
                )

                lines.append("")

                used_images.add(
                    image_path
                )

        if quantitative:
            lines.extend([
                f"**Quantitative evidence:** "
                f"{quantitative}",
                "",
            ])

        if interpretation:
            lines.extend([
                f"**Interpretation:** "
                f"{interpretation}",
                "",
            ])

        if figures:
            lines.extend([
                f"**Supporting evidence:** "
                f"{', '.join(figures)}",
                "",
            ])

        if confidence:
            lines.extend([
                f"**Evidence strength:** "
                f"{confidence}",
                "",
            ])

    return "\n".join(lines)


def source_figure_key(
    panel_reference,
):
    """Collapse a panel reference to its parent figure."""

    parsed = parse_panel_reference(
        panel_reference
    )

    if parsed is None:
        return None

    if parsed[
        "kind"
    ] in {
        "table",
        "extended_table",
    }:
        return None

    return (
        parsed["kind"],
        parsed["number"],
    )


def concise_panel_references(
    references,
    kind,
    number,
):
    """Collapse duplicate panel references into one readable label."""

    panels = set()
    whole_figure = False

    for reference in references:
        parsed = parse_panel_reference(
            reference
        )

        if (
            parsed is None
            or
            parsed["kind"] != kind
            or
            parsed["number"] != number
        ):
            continue

        if not parsed["panels"]:
            whole_figure = True

        panels.update(
            parsed["panels"]
        )

    if kind == "main":
        prefix = f"Figure {number}"
    elif kind == "extended":
        prefix = f"Extended Data Figure {number}"
    elif kind == "supplementary":
        prefix = f"Supplementary Figure {number}"
    else:
        prefix = f"{kind.title()} {number}"

    if whole_figure or not panels:
        return prefix

    ordered = sorted(
        panels
    )
    runs = []
    start = ordered[0]
    previous = ordered[0]

    for panel in ordered[1:]:
        if ord(panel) == ord(previous) + 1:
            previous = panel
            continue

        runs.append(
            start.upper()
            if start == previous
            else f"{start.upper()}-{previous.upper()}"
        )
        start = panel
        previous = panel

    runs.append(
        start.upper()
        if start == previous
        else f"{start.upper()}-{previous.upper()}"
    )

    return (
        prefix
        + ","
        .join(runs)
    )


def select_best_gallery_image(
    references,
    panel_lookup,
    used_images,
):
    """Select the highest-quality unique crop for a source figure."""

    candidates = find_supporting_images(
        figure_references=references,
        panel_lookup=panel_lookup,
        used_images=used_images,
        max_images=20,
    )
    ranked = []

    for image_path in candidates:
        qc = assess_visual_quality(
            image_path
        )

        if not qc["passed"]:
            continue

        ranked.append((
            qc["score"],
            qc.get("width", 0)
            * qc.get("height", 0),
            image_path,
        ))

    if not ranked:
        return None

    ranked.sort(
        reverse=True
    )

    return ranked[0][2]


def build_quick_visual_highlight(
    findings,
    panel_lookup,
    report_path,
):
    """Show one strong visual that supports the paper's main result."""

    for finding in select_quick_findings(
        findings,
        n=3,
    ):
        references = finding.get(
            "supporting_figures",
            [],
        )

        image_path = select_best_gallery_image(
            references=references,
            panel_lookup=panel_lookup,
            used_images=set(),
        )

        if not image_path:
            continue

        matching_references = []

        for reference in references:
            keys = panel_reference_to_keys(
                reference
            )

            if any(
                panel_lookup.get(key) == image_path
                for key in keys
            ):
                matching_references.append(
                    reference
                )

        label_references = (
            matching_references
            or references
        )
        source_key = (
            source_figure_key(
                label_references[0]
            )
            if label_references
            else None
        )

        if source_key:
            kind, number = source_key
            panel_label = concise_panel_references(
                references=label_references,
                kind=kind,
                number=number,
            )
        else:
            panel_label = "Key result"

        claim = first_n_sentences(
            finding.get(
                "finding",
                "",
            ),
            n=1,
        )
        interpretation = first_n_sentences(
            finding.get(
                "biological_interpretation",
                "",
            ),
            n=1,
        )

        lines = [
            f"## Key Visual Evidence: {panel_label}",
            "",
            html_image(
                image_path=image_path,
                report_path=report_path,
                alt_text=(
                    f"Key visual evidence - {panel_label}"
                ),
                max_width=700,
            ),
            "",
        ]

        if claim:
            lines.extend([
                f"**Main claim:** {claim}",
                "",
            ])

        if interpretation:
            lines.extend([
                f"**Why it matters:** {interpretation}",
                "",
            ])

        return "\n".join(lines)

    return ""


def build_visual_evidence_gallery(
    figures,
    major_findings,
    panel_lookup,
    report_path,
    max_figures=3,
):
    lines = [
        "<!-- PAGE_BREAK -->",
        "## Visual Evidence Gallery",
        "",
        (
            "Selected non-redundant figure evidence used to "
            "support the major conclusions."
        ),
        "",
    ]

    grouped = {}

    def add_evidence(
        reference,
        finding,
    ):
        key = source_figure_key(
            reference
        )

        if key is None:
            return

        info = grouped.setdefault(
            key,
            {
                "references": [],
                "findings": [],
            },
        )

        if reference not in info["references"]:
            info["references"].append(
                reference
            )

        if finding and finding not in info["findings"]:
            info["findings"].append(
                finding
            )

    for finding in major_findings:
        finding_text = safe_text(
            finding.get(
                "finding"
            ),
            "",
        )

        for reference in finding.get(
            "supporting_figures",
            [],
        ):
            add_evidence(
                reference,
                finding_text,
            )

    for figure in figures:
        for panel in figure.get(
            "key_panels",
            [],
        ):
            add_evidence(
                panel.get(
                    "panel",
                    "",
                ),
                panel.get(
                    "finding",
                    "",
                ),
            )

    used_images = set()
    shown = 0

    for (
        kind,
        number,
    ), info in grouped.items():
        if shown >= max_figures:
            break

        image_path = select_best_gallery_image(
            references=info["references"],
            panel_lookup=panel_lookup,
            used_images=used_images,
        )

        if not image_path:
            continue

        if kind == "main":
            title = f"Figure {number}"

        elif kind == "extended":
            title = f"Extended Data Figure {number}"

        elif kind == "supplementary":
            title = f"Supplementary Figure {number}"

        else:
            title = (
                f"{kind.title()} "
                f"{number}"
            )

        lines.extend([
            *(
                ["<!-- PAGE_BREAK -->"]
                if shown > 0
                else []
            ),
            f"### {title}",
            "",
            html_image(
                image_path=image_path,
                report_path=report_path,
                alt_text=title,
                max_width=700,
            ),
            "",
            f"**Relevant panels:** "
            f"{concise_panel_references(info['references'], kind, number)}",
            "",
            "**Supports:**",
            "",
        ])

        for finding in info[
            "findings"
        ][:3]:
            lines.append(
                f"- {finding}"
            )

        lines.append("")
        used_images.add(
            image_path
        )
        shown += 1

    if shown == 0:
        lines.extend([
            "No suitable visual evidence was selected.",
            "",
        ])

    return "\n".join(lines)


# ============================================================
# FIGURE EVIDENCE INDEX
# ============================================================

def build_figure_evidence_index(figures):
    """
    Compact replacement for the old verbose
    Figure-by-Figure Evidence section.
    """

    lines = [
        "## Figure Evidence Index",
        "",
        "| Figure | Purpose | Most informative panels |",
        "|---|---|---|",
    ]

    if not figures:
        lines.append(
            "| Not available | | |"
        )
        return "\n".join(lines)

    for figure in figures:

        panel_refs = [
            safe_text(
                panel.get("panel"),
                ""
            )
            for panel in figure.get(
                "key_panels",
                []
            )
        ]

        lines.append(
            "| "
            +
            safe_text(
                figure.get(
                    "figure"
                ),
                "",
            )
            +
            " | "
            +
            first_n_sentences(
                figure.get(
                    "purpose",
                    ""
                ),
                n=1,
            )
            +
            " | "
            +
            ", ".join(
                panel_refs
            )
            +
            " |"
        )

    return "\n".join(lines)


# ============================================================
# TABLES
# ============================================================

def build_model_table(models):
    lines = [
        "## Study Models",
        "",
        "| Model | Species / Population | Role |",
        "|---|---|---|",
    ]

    for item in models:
        lines.append(
            "| "
            + safe_text(
                item.get("model"),
                "",
            )
            + " | "
            + safe_text(
                item.get(
                    "species_or_population"
                ),
                "",
            )
            + " | "
            + safe_text(
                item.get("role"),
                "",
            )
            + " |"
        )

    return "\n".join(lines)


def build_controls_table(controls):
    lines = [
        "## Experimental Controls",
        "",
        "| Control | Why it matters | Where used |",
        "|---|---|---|",
    ]

    for item in controls:
        lines.append(
            "| "
            + safe_text(
                item.get("control"),
                "",
            )
            + " | "
            + safe_text(
                item.get("purpose"),
                "",
            )
            + " | "
            + ", ".join(
                item.get(
                    "where_used",
                    []
                )
            )
            + " |"
        )

    return "\n".join(lines)


def build_methods_table(methods):
    lines = [
        "## Methods at a Glance",
        "",
        "| Method | Purpose |",
        "|---|---|",
    ]

    for item in methods:
        lines.append(
            "| "
            + safe_text(
                item.get("method"),
                "",
            )
            + " | "
            + safe_text(
                item.get("purpose"),
                "",
            )
            + " |"
        )

    return "\n".join(lines)


def build_statistics_table(stats):
    lines = [
        "## Replicates and Statistical Design",
        "",
        "| Source | N | Test | Error bars | Main interpretation |",
        "|---|---|---|---|---|",
    ]

    for item in stats:
        lines.append(
            "| "
            + safe_text(
                item.get("source"),
                "",
            )
            + " | "
            + safe_text(
                item.get("n"),
                "",
            )
            + " | "
            + safe_text(
                item.get(
                    "statistical_test"
                ),
                "",
            )
            + " | "
            + safe_text(
                item.get(
                    "error_bars"
                ),
                "",
            )
            + " | "
            + first_n_sentences(
                item.get(
                    "assessment",
                    ""
                ),
                n=1,
            )
            + " |"
        )

    return "\n".join(lines)


# ============================================================
# REPRODUCIBILITY
# ============================================================

def build_reproducibility_section(
    reproducibility,
):
    lines = [
        "## Reproducibility Assessment",
        "",
    ]

    if not reproducibility:
        lines.append(
            "Reproducibility could not be assessed."
        )
        return "\n".join(lines)

    lines.extend([
        f"**Overall rating:** "
        f"{safe_text(reproducibility.get('overall_rating')).capitalize()}",
        "",
        safe_text(
            reproducibility.get(
                "summary"
            )
        ),
        "",
    ])

    well_documented = reproducibility.get(
        "well_documented",
        []
    )

    if well_documented:
        lines.extend([
            "### What Is Well Documented",
            "",
            markdown_list(
                well_documented,
                max_items=6,
            ),
            "",
        ])

    missing = reproducibility.get(
        "missing_or_unclear",
        []
    )

    if missing:
        lines.extend([
            "### Important Missing or Unclear Information",
            "",
            markdown_list(
                missing,
                max_items=6,
            ),
            "",
        ])

    barriers = reproducibility.get(
        "major_barriers",
        []
    )

    if barriers:
        lines.extend([
            "### Major Barriers to Exact Reproduction",
            "",
            markdown_list(
                barriers,
                max_items=5,
            ),
            "",
        ])

    improvements = reproducibility.get(
        "what_would_improve_reproducibility",
        []
    )

    if improvements:
        lines.extend([
            "### What Would Improve Reproducibility",
            "",
            markdown_list(
                improvements,
                max_items=5,
            ),
            "",
        ])

    return "\n".join(lines)


# ============================================================
# LIMITATIONS
# ============================================================

def build_limitations_section(
    limitations,
    max_items=None,
):
    lines = [
        "## Limitations",
        "",
    ]

    selected = limitations

    if max_items is not None:
        selected = limitations[
            :max_items
        ]

    for item in selected:
        lines.extend([
            f"- **"
            f"{severity_label(item.get('severity'))}: "
            f"{safe_text(item.get('limitation'), '')}"
            f"**",
            f"  - "
            f"{safe_text(item.get('why_it_matters'), '')}",
        ])

    return "\n".join(lines)


# ============================================================
# CLAIM EVIDENCE
# ============================================================

def build_claim_evidence_table(claim_evidence):
    lines = [
        "## Claim–Evidence Assessment",
        "",
        "| Claim | Assessment | Supporting evidence |",
        "|---|---|---|",
    ]

    for item in claim_evidence:
        lines.append(
            "| "
            + safe_text(
                item.get("claim"),
                "",
            )
            + " | "
            + evidence_assessment_label(
                item.get(
                    "assessment"
                )
            )
            + " | "
            + "<br>".join(
                item.get(
                    "evidence",
                    []
                )
            )
            + " |"
        )

    return "\n".join(lines)


# ============================================================
# CRITIQUE
# ============================================================

def build_critique_section(critique):
    lines = [
        "## Critical Evaluation",
        "",
        "### Strengths",
        "",
        markdown_list(
            critique.get(
                "strengths",
                []
            ),
            max_items=5,
        ),
        "",
        "### Weaknesses",
        "",
        markdown_list(
            critique.get(
                "weaknesses",
                []
            ),
            max_items=5,
        ),
        "",
        "### Title and Abstract",
        "",
        f"**Title:** "
        f"{safe_text(critique.get('title_assessment'))}",
        "",
        f"**Abstract:** "
        f"{safe_text(critique.get('abstract_assessment'))}",
        "",
        "### Do the Figures Support the Conclusions?",
        "",
        safe_text(
            critique.get(
                "figures_support_conclusions"
            )
        ),
        "",
    ]

    overclaims = critique.get(
        "potential_overclaims",
        []
    )

    if overclaims:
        lines.extend([
            "### Potential Overclaims",
            "",
            markdown_list(
                overclaims,
                max_items=4,
            ),
            "",
        ])

    improvements = critique.get(
        "what_could_be_improved",
        []
    )

    if improvements:
        lines.extend([
            "### What Would Strengthen the Paper?",
            "",
            markdown_list(
                improvements,
                max_items=5,
            ),
            "",
        ])

    return "\n".join(lines)


# ============================================================
# QUICK REVIEW
# ============================================================

def build_quick_review(
    evidence,
    report_path,
    workflow_image,
    panel_lookup,
    demo_mode=False,
    presentation_mode=False,
):
    metadata = evidence[
        "paper_metadata"
    ]

    quick = evidence[
        "quick_read"
    ]

    reproducibility = evidence.get(
        "reproducibility",
        {}
    )

    return "\n".join([
        build_metadata_header(
            metadata
        ),

        "## Bottom Line",
        "",
        f"**"
        f"{safe_text(quick.get('one_sentence_conclusion'))}"
        f"**",
        "",

        first_n_sentences(
            quick.get(
                "why_it_matters",
                ""
            ),
            n=2,
        ),
        "",

        "## Scientific Question",
        "",
        f"**Hypothesis:** "
        f"{safe_text(evidence.get('hypothesis'))}",
        "",
        f"**Objective:** "
        f"{safe_text(evidence.get('scientific_objective'))}",
        "",

        build_quick_findings(
            findings=evidence.get(
                "major_findings",
                []
            ),
            panel_lookup=panel_lookup,
            report_path=report_path,
            show_images=False,
            presentation_mode=presentation_mode,
        ),

        build_quick_visual_highlight(
            findings=evidence.get(
                "major_findings",
                []
            ),
            panel_lookup=panel_lookup,
            report_path=report_path,
        ),

        build_limitations_section(
            evidence.get(
                "limitations",
                []
            ),
            max_items=2,
        ),

        "## Overall Assessment",
        "",
        f"**Overall Evidence Strength:** "
        f"{safe_text(quick.get('overall_confidence')).capitalize()}",
        "",
        f"**Reproducibility:** "
        f"{safe_text(reproducibility.get('overall_rating')).capitalize()}",
        "",
        first_n_sentences(
            reproducibility.get(
                "summary",
                ""
            ),
            n=1,
        ),
        "",
        f"**Main caveat:** "
        f"{safe_text(quick.get('main_caveat'))}",
        "",

        "## Take-Home Message",
        "",
        safe_text(
            evidence.get(
                "key_takeaway"
            )
        ),
        "",
    ])


# ============================================================
# DEEP REVIEW
# ============================================================

def build_deep_review(
    evidence,
    report_path,
    workflow_image,
    panel_lookup,
    demo_mode=False,
    presentation_mode=False,
):
    metadata = evidence[
        "paper_metadata"
    ]

    quick = evidence[
        "quick_read"
    ]

    return "\n".join([
        build_metadata_header(
            metadata
        ),

        "## Executive Summary",
        "",
        safe_text(
            quick.get(
                "executive_summary"
            )
        ),
        "",

        "## Scientific Objective and Hypothesis",
        "",
        f"**Objective:** "
        f"{safe_text(evidence.get('scientific_objective'))}",
        "",
        f"**Hypothesis:** "
        f"{safe_text(evidence.get('hypothesis'))}",
        "",

        "## Background and Rationale",
        "",
        safe_text(
            evidence.get(
                "background_rationale"
            )
        ),
        "",

        build_workflow_section(
            workflow_image=workflow_image,
            report_path=report_path,
            compact=False,
        ),

        build_model_table(
            evidence.get(
                "study_models",
                []
            )
        ),
        "",

        build_controls_table(
            evidence.get(
                "controls",
                []
            )
        ),
        "",

        build_methods_table(
            evidence.get(
                "methods",
                []
            )
        ),
        "",

        build_deep_findings(
            findings=evidence.get(
                "major_findings",
                []
            ),
            panel_lookup=panel_lookup,
            report_path=report_path,
            show_images=(
                False
                if demo_mode
                else True
            ),
            presentation_mode=presentation_mode,
        ),

        build_visual_evidence_gallery(
            figures=evidence.get(
                "figures",
                [],
            ),
            major_findings=evidence.get(
                "major_findings",
                [],
            ),
            panel_lookup=panel_lookup,
            report_path=report_path,
            max_figures=3,
        ),

        (
            ""
            if demo_mode
            else build_figure_evidence_index(
                evidence.get(
                    "figures",
                    []
                )
            )
        ),
        "",

        build_statistics_table(
            evidence.get(
                "replicates_and_statistics",
                []
            )
        ),
        "",

        build_reproducibility_section(
            evidence.get(
                "reproducibility",
                {}
            )
        ),
        "",

        build_claim_evidence_table(
            evidence.get(
                "claim_evidence",
                []
            )
        ),
        "",

        build_limitations_section(
            evidence.get(
                "limitations",
                []
            )
        ),
        "",

        build_critique_section(
            evidence.get(
                "paper_critique",
                {}
            )
        ),

        "## Open Questions",
        "",
        markdown_list(
            evidence.get(
                "open_questions",
                []
            ),
            max_items=6,
        ),
        "",

        "### Questions I Would Ask the Authors",
        "",
        markdown_list(
            evidence.get(
                "questions_for_authors",
                []
            ),
            max_items=6,
        ),
        "",

        "## Final Takeaway",
        "",
        safe_text(
            evidence.get(
                "key_takeaway"
            )
        ),
        "",
    ])


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Generate concise Quick Review and "
            "comprehensive Deep Review."
        )
    )

    parser.add_argument(
        "--evidence",
        required=True,
    )

    parser.add_argument(
        "--output-dir",
        default=None,
    )

    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
    )

    parser.add_argument(
        "--presentation-mode",
        action="store_true",
        help=(
            "Generate a conservative presentation-quality report. "
            "Only visual evidence that passes QC is displayed."
        ),
    )

    parser.add_argument(
        "--demo-mode",
        action="store_true",
        help=(
            "Conservative report mode: avoid repeated figure "
            "crops and keep visuals minimal."
        ),
    )

    args = parser.parse_args()

    raw = load_json(
        args.evidence
    )

    evidence = raw.get(
        "evidence",
        raw,
    )

    paper_dir = (
        args.output_dir
        if args.output_dir
        else str(
            Path(
                args.evidence
            ).parent
        )
    )

    reports_dir = os.path.join(
        paper_dir,
        "reports",
    )

    assets_dir = os.path.join(
        reports_dir,
        "assets",
    )

    evidence_regions_dir = os.path.join(
        assets_dir,
        "evidence_regions",
    )

    os.makedirs(
        evidence_regions_dir,
        exist_ok=True,
    )

    # ========================================================
    # EXISTING LAYOUT FILES
    # ========================================================

    layout_dir = os.path.join(
        paper_dir,
        "layout_debug",
    )

    registry_path = os.path.join(
        layout_dir,
        "figure_registry.json",
    )

    layout_metadata_path = os.path.join(
        layout_dir,
        "layout_metadata.json",
    )

    rendered_dir = os.path.join(
        layout_dir,
        "rendered",
    )

    # ========================================================
    # WORKFLOW
    # ========================================================

    workflow_path = os.path.join(
        assets_dir,
        "workflow.png",
    )

    render_workflow(
        workflow_steps=evidence.get(
            "workflow_steps",
            []
        ),
        output_path=workflow_path,
        title="Experimental Workflow",
    )

    # ========================================================
    # VISUAL EVIDENCE
    # ========================================================

    panel_outputs = []

    if (
        os.path.exists(
            registry_path
        )
        and
        os.path.exists(
            layout_metadata_path
        )
        and
        os.path.isdir(
            rendered_dir
        )
    ):
        print(
            "\nExtracting visual evidence regions..."
        )

        panel_outputs = extract_key_panels(
            evidence=evidence,
            registry_path=registry_path,
            layout_metadata_path=layout_metadata_path,
            rendered_dir=rendered_dir,
            output_dir=evidence_regions_dir,
            dpi=args.dpi,
        )

    else:
        print(
            "\nWARNING: Figure layout files not found. "
            "Reports will be generated without images."
        )

    panel_lookup = build_panel_lookup(
        panel_outputs
    )

    # ========================================================
    # REPORTS
    # ========================================================

    quick_path = os.path.join(
        reports_dir,
        "quick_review.md",
    )

    deep_path = os.path.join(
        reports_dir,
        "deep_review.md",
    )

    quick_pdf_path = os.path.join(
        reports_dir,
        "quick_review.pdf",
    )

    deep_pdf_path = os.path.join(
        reports_dir,
        "deep_review.pdf",
    )

    quick_review = build_quick_review(
        evidence=evidence,
        report_path=quick_path,
        workflow_image=workflow_path,
        panel_lookup=panel_lookup,
        demo_mode=args.demo_mode,
        presentation_mode=args.presentation_mode,
    )

    deep_review = build_deep_review(
        evidence=evidence,
        report_path=deep_path,
        workflow_image=workflow_path,
        panel_lookup=panel_lookup,
        demo_mode=args.demo_mode,
        presentation_mode=args.presentation_mode,
    )

    write_text(
        quick_path,
        quick_review,
    )

    write_text(
        deep_path,
        deep_review,
    )

    write_pdf(
        path=quick_pdf_path,
        markdown=quick_review,
        report_path=quick_path,
    )

    write_pdf(
        path=deep_pdf_path,
        markdown=deep_review,
        report_path=deep_path,
    )

    print(
        "\n"
        + "=" * 70
    )

    print(
        "REPORTS GENERATED"
    )

    print(
        "=" * 70
    )

    print(
        f"\nEvidence regions: "
        f"{len(panel_outputs)}"
    )

    print(
        f"\nQuick Review:\n  {quick_path}"
    )

    print(
        f"  {quick_pdf_path}"
    )

    print(
        f"\nDeep Review:\n  {deep_path}"
    )

    print(
        f"  {deep_pdf_path}"
    )

    print(
        f"\nWorkflow:\n  {workflow_path}"
    )


if __name__ == "__main__":
    main()
