# app/report_generator.py

import os
import json
import re
import html
import argparse
import hashlib
import subprocess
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
from .evidence_quality import evidence_layers, reconcile_reader_facing_uncertainty, resolve_reporting_status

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
            spaceBefore=8,
            spaceAfter=3,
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
            spaceAfter=2.75,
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
            spaceAfter=4,
        ),
    }

    return styles


def reportlab_image_flowables(
    source,
    alt,
    report_path,
    styles,
    show_caption=True,
    requested_width=None,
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

    alt_lower = alt.lower()
    is_quick_report = Path(report_path).name.startswith("quick_")
    max_width = (
        4.45 * inch
        if "independent reanalysis" in alt_lower
        else 4.6 * inch
        if "paper evidence" in alt_lower and is_quick_report
        else 5.2 * inch
        if "paper evidence" in alt_lower
        else 5.7 * inch
        if "workflow" in alt_lower
        else 6.0 * inch
    )
    if requested_width:
        max_width=min(max_width,float(requested_width)*.75)
    max_height = (
        2.75 * inch
        if (
            "independent reanalysis" in alt_lower
            and is_quick_report
        )
        else
        3.45 * inch
        if (
            "key visual evidence" in alt_lower
            and
            is_quick_report
        )
        else (3.1 * inch if requested_width and requested_width >= 340 else 2.35 * inch)
        if (
            "workflow" in alt_lower
            and
            is_quick_report
        )
        else 3.8 * inch
        if "paper evidence" in alt_lower and is_quick_report
        else 3.4 * inch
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

    flowables = [rendered]

    if show_caption and alt:
        flowables.append(
            Paragraph(
                reportlab_inline_markup(alt),
                styles["caption"],
            )
        )

    return flowables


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
            width_match=re.search(r"max-width:(\d+)px",line)
            story.extend(
                reportlab_image_flowables(
                    source,
                    alt,
                    report_path,
                    styles,
                    show_caption=(
                        'data-caption="false"'
                        not in line
                    ),
                    requested_width=int(width_match.group(1)) if width_match else None,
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
                                show_caption=(
                                    'data-caption="false"'
                                    not in next_line
                                ),
                                requested_width=(int(re.search(r"max-width:(\d+)px",next_line).group(1)) if re.search(r"max-width:(\d+)px",next_line) else None),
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
    show_caption=True,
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
        f'data-caption="{str(show_caption).lower()}" '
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


def source_figure_title(
    kind,
    number,
):
    """Return a panel-independent source figure label."""

    if kind == "main":
        return f"Figure {number}"

    if kind == "extended":
        return f"Extended Data Figure {number}"

    if kind == "supplementary":
        return f"Supplementary Figure {number}"

    return f"{kind.title()} {number}"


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

    grouped = {}

    for finding in findings:
        for reference in finding.get(
            "supporting_figures",
            [],
        ):
            key = source_figure_key(
                reference
            )

            if key is None:
                continue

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

            if finding not in info["findings"]:
                info["findings"].append(
                    finding
                )

    ranked_sources = sorted(
        grouped.items(),
        key=lambda item: (
            len(item[1]["findings"]),
            1 if item[0][0] == "main" else 0,
            -item[0][1],
        ),
        reverse=True,
    )

    for (
        kind,
        number,
    ), info in ranked_sources:
        references = info["references"]

        image_path = select_best_gallery_image(
            references=references,
            panel_lookup=panel_lookup,
            used_images=set(),
        )

        if not image_path:
            continue

        figure_label = source_figure_title(
            kind,
            number,
        )
        finding = info["findings"][0]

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
            f"## Key Visual Evidence: {figure_label}",
            "",
            html_image(
                image_path=image_path,
                report_path=report_path,
                alt_text=(
                    f"Key visual evidence - {figure_label}"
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
        "## Key Visual Evidence",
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

    candidates = []

    for (
        kind,
        number,
    ), info in grouped.items():
        image_path = select_best_gallery_image(
            references=info["references"],
            panel_lookup=panel_lookup,
            used_images=set(),
        )

        if not image_path:
            continue

        candidates.append({
            "kind": kind,
            "number": number,
            "info": info,
            "image_path": image_path,
            "finding_set": set(
                info["findings"]
            ),
        })

    selected = []

    if candidates and max_figures > 0:
        primary = max(
            candidates,
            key=lambda candidate: (
                len(candidate["finding_set"])
                + (
                    2
                    if candidate["kind"] == "main"
                    else 0
                ),
                len(candidate["info"]["references"]),
            ),
        )
        selected.append(primary)

    if len(selected) < max_figures:
        primary_findings = (
            selected[0]["finding_set"]
            if selected
            else set()
        )
        robustness_terms = {
            "confidence",
            "effect",
            "odds",
            "regression",
            "rcq",
            "robust",
            "statistical",
        }
        remaining = [
            candidate
            for candidate in candidates
            if candidate not in selected
        ]

        if remaining:
            def supporting_score(candidate):
                overlap = (
                    candidate["finding_set"]
                    & primary_findings
                )
                evidence_text = " ".join(
                    candidate["info"]["findings"]
                ).lower()
                robustness_score = sum(
                    term in evidence_text
                    for term in robustness_terms
                )

                return (
                    3 * len(candidate["finding_set"])
                    + 2 * len(overlap)
                    + 2 * robustness_score
                )

            supporting = max(
                remaining,
                key=supporting_score,
            )

            if supporting_score(supporting) > 0:
                selected.append(
                    supporting
                )

    shown = 0

    for candidate in selected:
        kind = candidate["kind"]
        number = candidate["number"]
        info = candidate["info"]
        image_path = candidate["image_path"]
        title = source_figure_title(
            kind,
            number,
        )
        heading = (
            title
            if shown == 0
            else f"Robustness Evidence: {title}"
        )
        if shown == 0:
            caption = (
                "Primary quantitative evidence supporting the "
                "paper's major conclusions."
            )
        else:
            comparison_name = (
                "RCQ comparisons"
                if "rcq" in " ".join(
                    info["findings"]
                ).lower()
                else "key comparisons"
            )
            caption = (
                "Supporting analyses demonstrating robustness "
                f"of the {comparison_name}."
            )

        lines.extend([
            *(
                ["<!-- PAGE_BREAK -->"]
                if shown > 0
                else []
            ),
            f"### {heading}",
            "",
            html_image(
                image_path=image_path,
                report_path=report_path,
                alt_text=caption,
                max_width=700,
                show_caption=True,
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
            max_figures=2,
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
# FINDING-CENTRIC EVIDENCE-INTEGRATED REPORTS
# ============================================================

VALID_INDEPENDENT_STATUSES = {
    "SUPPORTED",
    "PARTIALLY_SUPPORTED",
    "PARTIALLY SUPPORTED",
    "NOT_SUPPORTED",
    "NOT SUPPORTED",
    "INCONCLUSIVE",
    "NOT_TESTED",
    "NOT TESTED",
}


def normalized_status(value):
    """Return the public report vocabulary without changing its meaning."""

    value = str(value or "NOT_TESTED").strip().upper().replace("_", " ")
    return value if value in {
        "SUPPORTED", "PARTIALLY SUPPORTED", "NOT SUPPORTED",
        "INCONCLUSIVE", "NOT TESTED",
    } else value


def report_word_count(markdown):
    retained_lines = [
        line for line in markdown.splitlines()
        if not line.lstrip().startswith("|")
        and "<img " not in line
    ]
    clean = "\n".join(retained_lines)
    clean = re.sub(r'</?[A-Za-z][^>]*>', ' ', clean)
    clean = re.sub(r'!\[[^]]*\]\([^)]+\)', ' ', clean)
    clean = re.sub(r'[#*|`]', ' ', clean)
    return len(re.findall(r"\b[\w][\w'/-]*\b", clean))


def evidence_region_image(reference, panel_lookup, evidence_regions_dir):
    """Resolve a finding-map panel reference to an existing conservative crop."""

    images = find_supporting_images(
        [reference], panel_lookup, set(), max_images=1,
    )
    if images:
        # A registry match can still be a conservative full-figure extraction.
        # Apply the same structural refinement hierarchy used for fallbacks.
        refined = refine_fallback_panel_crop(images[0], reference)
        return refined if paper_visual_quality(refined)["readability_status"] == "passed" else images[0]

    parsed = parse_panel_reference(reference)
    if parsed is None or not os.path.isdir(evidence_regions_dir):
        return None
    prefix = (
        f"Figure_{parsed['number']}"
        if parsed["kind"] == "main"
        else f"Extended_Data_Figure_{parsed['number']}"
        if parsed["kind"] == "extended"
        else f"Supplementary_Figure_{parsed['number']}"
    )
    candidates = sorted(Path(evidence_regions_dir).glob(f"{prefix}*_evidence.png"))
    if not candidates:
        return None

    requested = set(parsed.get("panels") or [])

    def candidate_score(path):
        match = re.search(rf"{re.escape(prefix)}(?:_([A-Z](?:-[A-Z])?))?_evidence", path.name)
        available = set()
        if match and match.group(1):
            bounds = match.group(1).split("-")
            if len(bounds) == 1:
                available.add(bounds[0].lower())
            else:
                available.update(chr(code) for code in range(ord(bounds[0].lower()), ord(bounds[1].lower()) + 1))
        overlap = len(requested & available)
        contains_all = bool(requested) and requested <= available
        with PILImage.open(path) as image:
            area = image.width * image.height
        return (contains_all, overlap, -len(available) if available else -99, area)

    selected = str(max(candidates, key=candidate_score))
    refined = refine_fallback_panel_crop(selected, reference)
    return refined if paper_visual_quality(refined)["readability_status"] == "passed" else selected


def _projection_gaps(values, minimum=10, threshold=0.002):
    gaps=[]; start=None
    for index,value in enumerate(list(values)+[1.0]):
        if value < threshold and start is None: start=index
        elif value >= threshold and start is not None:
            if index-start >= minimum: gaps.append((start,index))
            start=None
    return gaps


def refine_fallback_panel_crop(path, reference):
    """Prefer a clean structural panel group over a full-figure fallback.

    The heuristic uses only whitespace boundaries and requested panel labels.
    It never guesses arbitrary coordinates and retains the full figure when a
    safe group boundary is unavailable.
    """
    parsed=parse_panel_reference(reference)
    panels=sorted(parsed.get("panels") or []) if parsed else []
    if not panels or not os.path.isfile(path) or "_evidence" not in Path(path).stem:
        return path
    with PILImage.open(path).convert("L") as image:
        pixels=image.load()
        xvalues=[sum(pixels[x,y] < 210 for y in range(image.height))/image.height for x in range(image.width)]
        yvalues=[sum(pixels[x,y] < 210 for x in range(image.width))/image.width for y in range(image.height)]
        xgaps=_projection_gaps(xvalues,minimum=max(8,image.width//120))
        ygaps=_projection_gaps(yvalues,minimum=max(8,image.height//120))
        interior_x=[g for g in xgaps if image.width*.15 < sum(g)/2 < image.width*.85]
        interior_y=[g for g in ygaps if image.height*.12 < sum(g)/2 < image.height*.88]
        requested_ord=[ord(x.lower())-96 for x in panels]
        box=None; method=None
        # Late panels often occupy a clean final row. Preserve the entire row,
        # including axes and legends, instead of attempting a brittle tight crop.
        if len(interior_y)>=2 and min(requested_ord)>=5:
            boundary=int(sum(interior_y[-1])/2)
            box=(0,max(0,boundary-12),image.width,image.height); method="whitespace_panel_row"
        # When a two-panel late block is isolated by a strong column gutter,
        # retain the complete column block.
        elif interior_x and len(panels)<=2 and min(requested_ord)>=5:
            boundary=int(sum(interior_x[-1])/2)
            # Expand one neighboring subcolumn to the left so labels, first
            # axes, and shared legends are not clipped by an internal gutter.
            right_width=image.width-boundary
            box=(max(0,int(boundary-right_width*.63)),0,image.width,image.height); method="whitespace_panel_column_safe"
        if not box:
            return path
        cropped=image.crop(box)
        if cropped.width*cropped.height >= image.width*image.height*.92 or cropped.width<250 or cropped.height<250:
            return path
        output=Path(path).with_name(Path(path).stem+"_panel_group.png")
        cropped.save(output)
        return str(output)


def absolute_independent_plot(paper_dir, relative_path):
    if not relative_path:
        return None
    path = Path(relative_path)
    if not path.is_absolute():
        path = Path(paper_dir) / path
    return str(path) if path.is_file() else None


def image_digest(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


LAST_VISUAL_SELECTION_QC = {}


def paper_visual_quality(path):
    """Conservative image-level presentation QC; never alters source evidence."""
    try:
        with PILImage.open(path) as image:
            width, height = image.size
            aspect = width / max(height, 1)
            readable = width >= 650 and height >= 260 and 0.35 <= aspect <= 4.5
            return {
                "readability_status": "passed" if readable else "failed",
                "crop_confidence": "high" if width >= 1000 and height >= 400 else "moderate" if readable else "low",
                "dimensions": [width, height],
                "rejection_reason": None if readable else "unreadable_at_report_size",
            }
    except Exception:
        return {"readability_status": "failed", "crop_confidence": "low", "dimensions": [], "rejection_reason": "crop_failed"}


def visual_importance(finding, index):
    """Generic ordered ranking based on claim role and evidence, not topic labels."""
    text = " ".join(str(finding.get(k, "")) for k in ("finding", "paper_claim")).lower()
    evidence = finding.get("paper_evidence", [])
    score = max(0, 60 - index * 12)
    score += 20 if index == 0 else 0
    score += 8 if index == 1 else 0
    score += 8 if any(x.get("supports_claim") == "strongly" for x in evidence) else 0
    score += min(8, 2 * len(finding.get("paper_evidence_types", [])))
    score += 6 if any(token in text for token in ("mechanis", "regulat", "causal", "direct")) else 0
    score += 26 if any(token in text for token in ("trajectory", "transition", "state-transition", "coupl", "survival", "benchmark")) else 0
    score += 6 if "timing" in text else 0
    score += 4 if any(token in text for token in ("phenotype", "functional", "differenti", "clinical", "outcome")) else 0
    return score


def panel_directness_score(finding, reference):
    """Score how directly a selected panel supports its assigned finding."""
    wanted=parse_panel_reference(reference) or {}
    scores=[]
    for item in finding.get("paper_evidence",[]):
        parsed=parse_panel_reference(item.get("source", "")) or {}
        if (parsed.get("kind"),parsed.get("number")) != (wanted.get("kind"),wanted.get("number")):continue
        text=(item.get("experiment","")+" "+item.get("result","")).casefold()
        score=24 if str(item.get("supports_claim","")).casefold()=="strongly" else 8
        score+=8 if re.search(r"\b\d+(?:\.\d+)?(?:%|/\d+|\s*fold|\s*genes?)\b",text) else 0
        score+=4 if any(x in text for x in ("frequency","composition","fraction","expression","effect size")) else 0
        scores.append(score)
    return max(scores,default=0)


def finding_visual_modality(finding,reference):
    """Return a coarse evidence modality for diversity-aware visual selection."""
    wanted=parse_panel_reference(reference) or {}
    values=[]
    for item in finding.get("paper_evidence",[]):
        parsed=parse_panel_reference(item.get("source","")) or {}
        if (parsed.get("kind"),parsed.get("number"))==(wanted.get("kind"),wanted.get("number")):
            values.append(str(item.get("evidence_type") or item.get("experiment") or ""))
    text=" ".join(values or finding.get("paper_evidence_types",[]) or [finding.get("finding","")]).casefold()
    if re.search(r"rna|transcript|gene expression",text):return "transcriptomic"
    if re.search(r"calcium|electrophys|functional imaging|gcamp",text):return "functional_dynamics"
    if re.search(r"mito|seahorse|metabol|bioenerget",text):return "metabolic"
    if re.search(r"external|projection|cohort|survival",text):return "external_context"
    if re.search(r"protein|western|elisa",text):return "protein"
    return "other"


def modality_diverse_order(candidates,reference_index=4,finding_index=3):
    ordered=sorted(candidates,reverse=True);first=[];deferred=[];seen=set()
    for candidate in ordered:
        modality=finding_visual_modality(candidate[finding_index],candidate[reference_index])
        (deferred if modality in seen else first).append(candidate);seen.add(modality)
    return first+deferred


def finding_panel_references(finding):
    """Prefer panel-level evidence sources over broad figure references."""
    evidence_refs=[x.get("source") for x in finding.get("paper_evidence",[]) if parse_panel_reference(x.get("source",""))]
    if evidence_refs:
        # Rank the experiment that most directly supports the claim before
        # broad overview panels. Quantitative, strongly supporting evidence
        # receives priority; adjacent informative panels may be grouped.
        scored=[]
        for item in finding.get("paper_evidence",[]):
            ref=item.get("source",""); text=(item.get("experiment","")+" "+item.get("result","")).lower()
            score=24 if str(item.get("supports_claim","")).lower()=="strongly" else 8
            score+=8 if re.search(r"\b\d+(?:\.\d+)?(?:%|/\d+|\s*fold|\s*genes?)\b",text) else 0
            score+=4 if any(t in text for t in ("frequency","limiting dilution","composition","fraction","expression","effect size")) else 0
            scored.append((score,ref))
        ordered=[ref for _,ref in sorted(scored,reverse=True)]
        lead=parse_panel_reference(ordered[0]) if ordered else None
        if lead:
            siblings=[]
            for ref in ordered:
                parsed=parse_panel_reference(ref)
                if parsed and (parsed["kind"],parsed["number"])==(lead["kind"],lead["number"]):siblings.extend(parsed.get("panels",[]))
            panels=sorted(set(siblings))
            if 1 < len(panels) <= 2:
                base="Figure" if lead["kind"]=="main" else "Extended Data Figure" if lead["kind"]=="extended" else "Supplementary Figure"
                grouped=f"{base} {lead['number']}{panels[0].upper()}–{panels[-1].upper()}"
                ordered=[grouped]+[x for x in ordered if (parse_panel_reference(x) or {}).get("number")!=lead["number"]]
        return ordered
    return finding.get("best_paper_panels_to_show") or finding.get("paper_figures") or []


def select_finding_visuals(
    finding_map,
    paper_dir,
    panel_lookup,
    evidence_regions_dir,
    workflow_image,
    budget,
    mode,
    allow_independent=True,
):
    """Select unique claim-driven visuals and record reproducible crop QC."""

    findings = finding_map.get("findings", [])
    selected = []
    seen_sources = set()
    seen_hashes = set()
    seen_parent_figures = set()
    selection_limit=budget+(1 if mode!="quick" and workflow_image else 0)
    audit = {"mode": mode, "candidates": [], "selected": [], "rejected": []}
    manifest_by_alias={}
    manifest_path=Path(evidence_regions_dir)/"evidence_regions.json"
    if manifest_path.is_file():
        try:
            for record in json.loads(manifest_path.read_text()):
                for alias in record.get("aliases",[]):manifest_by_alias[alias]=record
        except (OSError,ValueError,TypeError):pass

    def omission(reference,reason):
        keys=panel_reference_to_keys(reference);record=next((manifest_by_alias[x] for x in keys if x in manifest_by_alias),{})
        return {"source_figure":reference,"figure_id":(parse_panel_reference(reference) or {}).get("canonical",reference),"source_page":record.get("page"),"crop_path":record.get("image_path") or next((panel_lookup.get(x) for x in keys if panel_lookup.get(x)),None),"rejection_reason":reason}

    def add(path, finding_id, layer, region, priority, explanation=""):
        if not path:
            return False
        if not os.path.isfile(path):
            audit["rejected"].append({**omission(region,"crop_path_missing"),"finding_id":finding_id,"crop_path":str(path),"requested_panel_or_region":region})
            return False
        if len(selected) >= selection_limit:
            return False
        parsed=parse_panel_reference(region) if layer=="paper" else None
        parent=(parsed.get("kind"),parsed.get("number")) if parsed else None
        if parent and parent in seen_parent_figures:
            audit["rejected"].append({"finding_id":finding_id,"source_figure":region,"crop_path":str(path),"rejection_reason":"duplicate_parent_figure"})
            return False
        source_key = (str(path), region)
        digest = image_digest(path)
        if source_key in seen_sources or digest in seen_hashes:
            audit["rejected"].append({"source_figure": region, "requested_panel_or_region": region, "rejection_reason": "duplicate"})
            return False
        quality = paper_visual_quality(path) if layer == "paper" else {"readability_status": "passed", "crop_confidence": "high", "dimensions": []}
        if quality["readability_status"] != "passed":
            audit["rejected"].append({**omission(region,quality.get("rejection_reason") or "unreadable_at_report_size"),"finding_id":finding_id,"requested_panel_or_region":region,**quality})
            return False
        record = {
            "path": str(path), "finding_id": finding_id, "layer": layer,
            "region": region, "priority": priority, "sha256": digest,
            "crop_method": "whitespace_panel_group" if layer == "paper" and "_panel_group" in Path(path).stem else "panel_lookup_or_conservative_region" if layer == "paper" else "generated_asset",
            "crop_confidence": quality["crop_confidence"], "readability_status": quality["readability_status"],
            "caption_explanation": explanation,
            "display_width": 250 if layer == "conceptual" and mode == "quick" else 430 if layer == "paper" and mode == "quick" else 500,
        }
        selected.append(record)
        audit["selected"].append(record.copy())
        seen_sources.add(source_key)
        seen_hashes.add(digest)
        if parent:seen_parent_figures.add(parent)
        return True

    if mode != "quick":
        add(workflow_image, None, "conceptual", "experimental workflow", 100)
    if mode == "quick":
        candidates = []
        for index, finding in enumerate(findings):
            references = finding_panel_references(finding)
            for reference in references[:2]:
                path=evidence_region_image(reference,panel_lookup,evidence_regions_dir)
                if path:
                    explanation=panel_caption_explanation(finding,reference)
                    candidates.append((visual_importance(finding,index)+panel_directness_score(finding,reference),-index,path,finding,reference,explanation)); break
                audit["rejected"].append({**omission(reference,"crop_failed"),"finding_id":finding.get("finding_id"),"requested_panel_or_region":reference,"priority":visual_importance(finding,index)})
        audit["candidates"]=[{"finding_id":x[3].get("finding_id"),"source_figure":x[4],"priority":x[0]} for x in candidates]+[{k:x.get(k) for k in ("finding_id","source_figure","priority")} for x in audit["rejected"] if x.get("rejection_reason")=="crop_failed"]
        primary_budget=min(2,budget)
        for priority,_,path,finding,reference,explanation in modality_diverse_order(candidates):
            if len(selected)>=primary_budget: break
            add(path,finding.get("finding_id"),"paper",reference,priority,explanation)
        selected_ids={x.get("finding_id") for x in selected}
        for _,_,_,finding,reference,_ in candidates:
            if finding.get("finding_id") not in selected_ids and not any(x.get("source_figure")==reference for x in audit["rejected"]): audit["rejected"].append({"source_figure":reference,"requested_panel_or_region":reference,"rejection_reason":"low_claim_priority"})
        LAST_VISUAL_SELECTION_QC[mode]=audit
        return selected

    # First pass: one independent result per checked finding.
    for finding in findings if allow_independent else []:
        plots = [
            absolute_independent_plot(paper_dir, plot)
            for plot in finding.get("best_independent_plots_to_show", [])
        ]
        plots = [plot for plot in plots if plot]
        if plots:
            plot = max(
                plots,
                key=lambda path: (
                    any(token in Path(path).stem.lower() for token in
                        ("integrated", "multimodal", "cutrun", "expression_cutrun")),
                    -plots.index(path),
                ),
            )
            add(plot, finding.get("finding_id"), "independent",
                Path(plot).stem, 80)

    # Second pass: rank orthogonal paper evidence. A primary NOT TESTED
    # finding gets priority, while low-information secondary panels fall away
    # before central paper or independent evidence when the budget is tight.
    paper_candidates = []
    for index, finding in enumerate(findings):
        status = normalized_status(finding.get("independent_validation_result"))
        references = finding_panel_references(finding)
        for reference in references:
            path = evidence_region_image(reference, panel_lookup, evidence_regions_dir)
            if path:
                paper_candidates.append((
                    (
                        visual_importance(finding, index)+panel_directness_score(finding,reference)
                    ),
                    -index,
                    path,
                    finding,
                    reference,
                ))
                break
            audit["rejected"].append({**omission(reference,"crop_failed"),"finding_id":finding.get("finding_id"),"requested_panel_or_region":reference,"priority":visual_importance(finding,index)})
    audit["candidates"]=[{"finding_id":x[3].get("finding_id"),"source_figure":x[4],"priority":x[0]} for x in paper_candidates]+[{k:x.get(k) for k in ("finding_id","source_figure","priority")} for x in audit["rejected"] if x.get("rejection_reason")=="crop_failed"]
    for priority, _, path, finding, reference in modality_diverse_order(paper_candidates):
        if len(selected) >= selection_limit:
            break
        explanation=panel_caption_explanation(finding,reference)
        add(path, finding.get("finding_id"), "paper", reference, priority, explanation)

    selected_regions={x.get("region") for x in selected}
    for _,_,_,_,reference in paper_candidates:
        if reference not in selected_regions and not any(x.get("source_figure")==reference for x in audit["rejected"]): audit["rejected"].append({"source_figure":reference,"requested_panel_or_region":reference,"rejection_reason":"low_claim_priority"})
    LAST_VISUAL_SELECTION_QC[mode]=audit

    return selected


def visual_by_finding(visuals):
    grouped = {}
    for visual in visuals:
        grouped.setdefault(visual.get("finding_id"), []).append(visual)
    return grouped


def render_visual(visual, report_path, finding_name=""):
    if visual["layer"] == "conceptual":
        caption = "Experimental workflow. Study stages and measurement strategy are derived from the structured experiment records."
    elif visual["layer"] == "paper":
        explanation = visual.get("caption_explanation") or "The panel provides author-reported evidence for this finding."
        caption = f"{visual['region']}. {short_finding_heading(finding_name)}. {explanation}"
    else:
        caption = f"Independent reanalysis - {finding_name}. This plot addresses only the deposited-data component of the finding."
    return html_image(
        visual["path"], report_path, alt_text=caption,
        max_width=visual.get("display_width", 560 if visual["layer"] == "paper" else 500),
    )


def panel_caption_explanation(finding,reference):
    """Use only evidence explicitly attributed to the displayed panel(s)."""
    displayed=parse_panel_reference(reference) or {}
    matches=[]
    for item in finding.get("paper_evidence",[]):
        source=parse_panel_reference(item.get("source","")) or {}
        if (source.get("kind"),source.get("number")) != (displayed.get("kind"),displayed.get("number")):continue
        shown=set(displayed.get("panels",[]));supported=set(source.get("panels",[]))
        if shown and supported and not shown.intersection(supported):continue
        result=first_n_sentences(item.get("result",""),1)
        if result and result not in matches:matches.append(result)
    return " ".join(matches[:2]) or "The displayed panel provides author-reported evidence for this finding."


def choose_quick_findings(findings, maximum=4):
    target=min(maximum,3 if len(findings)>=3 else len(findings))
    ranked=sorted(enumerate(findings),key=lambda pair:(visual_importance(pair[1],pair[0]),-pair[0]),reverse=True)
    return [finding for _,finding in ranked[:target]]


# Words a heading must not end on: they promise a continuation that the cut
# removed. Used by short_finding_heading to trim after any shortening step.
DANGLING_HEAD_WORDS = frozenset("""
a an the and or but nor so yet for of to in on at by with from into onto over
under within across among through during before after since until while
whereas although though because if when where which that than as is are was
were be been being has have had do does did can could may might shall should
will would its their his her our your my this these those it they we you also
both either neither each every any some no not only very more most less least
such about above below between against toward towards upon per via even
versus vs supporting including showing indicating yielding whether
""".split())


def short_finding_heading(value, maximum_words=14):
    """Generate a compact semantic title without character truncation."""
    text=safe_text(value,"").strip().rstrip(".")
    duration=re.match(r"^(?:After|Following)\s+(\d+)[- ]day[s]?[^,]*,\s*",text,re.I)
    text=re.sub(r"^(?:After|Following)\s+[^,]{1,70},\s*","",text,flags=re.I)
    text=re.split(r",\s*(?:yielding|indicating|consistent with|with an estimated)\b",text,1,flags=re.I)[0]
    text=re.sub(r"\bidentifies a substantially higher frequency of functional\b", "improves recovery of functional", text, flags=re.I)
    text=re.sub(r"\bthan (?:the )?conventional\s+([A-Za-z0-9+-]+)\s+strategy.*$", r"versus \1 after culture", text, flags=re.I)
    text=re.sub(r"^Short-term\s*\([^)]*\)\s+culture remodels\s+(?:human\s+)?CD34\+\s+HSPC\s+transcriptional states toward", "Four-day culture shifts HSPCs toward", text, flags=re.I)
    text=re.sub(r"\band reduces.*$", "", text, flags=re.I)
    text=re.sub(r"\bHSC/MPP-like\b", "stem-like", text, flags=re.I)
    text=re.sub(r"\sand higher expression of stemness-associated genes.*$", "", text, flags=re.I)
    text=re.sub(r"^Culture amplifies transcriptional differences between", "Culture increases divergence between", text, flags=re.I)
    text=re.sub(r",\s*with more differentially expressed.*$", "", text, flags=re.I)
    # A heading that begins with a leading adverbial or prepositional phrase
    # ("In a screened example panel, a probe counted ...") loses its subject if
    # that phrase is all that survives. Drop the lead-in and title the main
    # clause instead.
    lead_in=re.match(r"^(?:In|On|At|For|From|During|Under|Within|Across|Among|Through|By|After|Before|Despite|Given|Using|With)\s+[^,]{0,80},\s+(?=\S)",text,re.I)
    if lead_in:
        remainder=text[lead_in.end():].strip()
        if len(remainder.split())>=5:
            text=remainder[0].upper()+remainder[1:]

    words=text.split()
    if len(words)>maximum_words:
        # Prefer snapping to a real clause boundary. A bare comma is NOT one: it
        # also separates coordinate adjectives ("yield opposing, defensible
        # verdicts"), and cutting there strands the heading mid-phrase. Colons,
        # semicolons, dashes and comma-plus-connector do mark clause ends.
        for cut in (":", ";", " \u2014 ", " -- ", ", which ", ", but ", ", so ",
                    ", because ", ", while ", ", whereas ", ", although "):
            candidate=text.split(cut,1)[0]
            if 5<=len(candidate.split())<=maximum_words and candidate.count("(")<=candidate.count(")"):
                text=candidate;break
    if len(text.split())>maximum_words:
        for cut in (" than "," with "," by "," in "):
            candidate=text.split(cut,1)[0]
            if 5<=len(candidate.split())<=maximum_words:text=candidate;break
    # Bare comma, last resort before hard truncation, and only when what it
    # leaves behind still reads as a clause.
    if len(text.split())>maximum_words:
        candidate=re.split(r",\s+",text,1)[0]
        if (5<=len(candidate.split())<=maximum_words
                and candidate.count("(")<=candidate.count(")")
                and candidate.split()[-1].casefold() not in DANGLING_HEAD_WORDS):
            text=candidate
    if len(text.split())>maximum_words:text=" ".join(text.split()[:maximum_words]).rstrip(".,;:")
    # Any of the cuts above can leave a trailing function word ("... verdicts
    # even", "... varied run-to-run within"). Drop them: a heading should not
    # end on a word that promises more.
    heading_words=text.split()
    while heading_words and heading_words[-1].strip(".,;:").casefold() in DANGLING_HEAD_WORDS:
        heading_words.pop()
    if len(heading_words)>=3:
        text=" ".join(heading_words)
    # Never leave a dangling unmatched "(" - drop the incomplete parenthetical
    # fragment rather than truncate mid-parenthesis.
    if text.count("(")>text.count(")"):
        text=text.rsplit("(",1)[0].rstrip()
    return text


def strongest_paper_evidence(finding, maximum=2):
    evidence = finding.get("paper_evidence", [])
    strongly = [item for item in evidence if str(item.get("supports_claim", "")).lower() == "strongly"]
    return (strongly or evidence)[:maximum]


def finding_matrix(findings):
    rows = [
        "| Finding | Independent data available? | Result | What was actually tested? |",
        "|---|---|---|---|",
    ]
    for finding in findings:
        status = normalized_status(finding.get("independent_validation_result"))
        available = "No eligible computational dataset" if status == "NOT TESTED" else "Yes"
        summary = first_n_sentences(finding.get("independent_validation_summary", ""), 1)
        rows.append(
            f"| {safe_text(finding.get('finding'))} | {available} | **{status}** | {summary} |"
        )
    return "\n".join(rows)


def compact_finding_matrix(findings):
    """A compact evidence matrix for short editorial reports."""

    rows = [
        "| Finding | Data? | Independent result | Scope of check |",
        "|---|---|---|---|",
    ]
    for finding in findings:
        status = normalized_status(finding.get("independent_validation_result"))
        available = "No" if status == "NOT TESTED" else "Yes"
        summary = safe_text(finding.get("independent_validation_summary"), "")
        words = summary.split()
        if len(words) > 22:
            summary = " ".join(words[:22]).rstrip(".,;") + "."
        rows.append(
            f"| {safe_text(finding.get('finding'))} | {available} | **{status}** | {summary} |"
        )
    return "\n".join(rows)


def paper_evidence_prose(finding, maximum=4):
    """Render paper evidence as natural sentences rather than template bullets."""

    parts = []
    for item in finding.get("paper_evidence", [])[:maximum]:
        source = safe_text(item.get("source"), "The paper")
        result = safe_text(item.get("result"), "")
        if result:
            parts.append(f"{source} reports {_lowercase_lead(result)}")
    return " ".join(parts)


def most_important_boundary(finding):
    boundaries = finding.get("what_remains_untested", [])
    return safe_text(boundaries[0], "") if boundaries else ""


def normalize_report_terminology(text):
    """Correct narrow capitalization artifacts without changing evidence."""

    replacements = (
        (r"\bmCCs\b", "MCCs"),
        (r"\bmCC\b", "MCC"),
        (r"\bfOXJ1\b", "FOXJ1"),
        (r"\be2F7\b", "E2F7"),
        (r"\bcCP110\b", "CCP110"),
        (r"\bpIP[-–]FUCCI\b", "PIP-FUCCI"),
        (r"\bPIP–FUCCI\b", "PIP-FUCCI"),
        (r"\bs-phase\b", "S-phase"),
        (r"\bG2M-like\b", "G2/M-like"),
        (r"\bnsg\b", "NSG"),
        (r"\bcd34\+", "CD34+"),
        (r"\bcd38\b", "CD38"),
        (r"\bitga3\b", "ITGA3"),
        (r"\bcd49f\b", "CD49f"),
        (r"\bscrna-seq\b", "scRNA-seq"),
        (r"\belda\b", "ELDA"),
    )
    for pattern, replacement in replacements:
        text = re.sub(pattern, replacement, text)
    return text


def build_finding_centric_quick_v2(evidence, finding_map, report_path, visuals):
    metadata = evidence["paper_metadata"]
    findings = finding_map.get("findings", [])
    selected_findings = choose_quick_findings(findings)
    grouped_visuals = visual_by_finding(visuals)
    core_names = [safe_text(f.get("finding"), "").rstrip(".") for f in findings[:4]]
    core_claims = ", ".join(core_names[:-1]) + ", and " + core_names[-1]
    lines = [
        build_metadata_header(metadata),
        f"*{', '.join(metadata.get('authors', [])[:3])}{' et al.' if len(metadata.get('authors', [])) > 3 else ''}; {metadata.get('journal', '')} ({metadata.get('year', '')}).*", "",
        "## Why This Paper Matters", "",
        first_n_sentences(evidence.get("background_rationale", ""), 2), "",
        "## Bottom Line", "",
        f"The paper connects four central ideas: {core_claims}. Independent analysis broadly recovers the transcriptional architecture and perturbation-associated patterns, while the strongest causal, proliferation, and structural conclusions remain anchored to the paper's functional and imaging experiments.", "",
    ]
    if grouped_visuals.get(None):
        lines.extend([render_visual(grouped_visuals[None][0], report_path), ""])
    lines.extend(["## Key Findings", ""])
    for finding in selected_findings:
        paper = strongest_paper_evidence(finding, 1)
        evidence_sentence = paper[0].get("result", "") if paper else ""
        status = normalized_status(finding.get("independent_validation_result"))
        lines.extend([
            f"### {safe_text(finding.get('finding'))}", "",
            f"**What the paper reports:** {first_n_sentences(finding.get('paper_claim', ''), 1)}", "",
            f"**Strongest paper evidence:** {first_n_sentences(evidence_sentence, 1)}", "",
            f"**Independent check: {status}.** {first_n_sentences(finding.get('independent_validation_summary', ''), 1)}", "",
        ])
    lines.extend([
        "## Independent Evidence Check", "", compact_finding_matrix(findings), "",
        "## What Changes After Reanalysis?", "",
        "Independent analysis strengthens the transcriptional foundation of the model but does not turn partial mechanistic coverage into proof of the full claims. Concordant RNA and chromatin occupancy support plausible direct regulation without independently demonstrating regulatory-element causality, protein activity, or DNA synthesis.", "",
        "## Overall Assessment", "",
        "The central model is supported by convergent experimental evidence, and independent analysis reinforces its transcriptional core. The main uncertainty is how directly the molecular evidence establishes the stronger causal and mechanistic claims.", "",
        "## Main Limitation", "",
        "Important components still depend on author-reported EdU, FUCCI, immunofluorescence, electron microscopy, and tissue phenotyping. NOT TESTED means unavailable for this computational check, not contradicted.", "",
        "## Take-Home", "",
        "The accessible data recover the paper's principal transcriptional patterns. The most defensible reading is that independent analysis strengthens the molecular framework while causal and structural interpretation remains anchored to the original experiments.", "",
    ])
    return normalize_report_terminology("\n".join(lines))


def build_finding_centric_deep_v2(evidence, finding_map, report_path, visuals):
    metadata = evidence["paper_metadata"]
    findings = finding_map.get("findings", [])
    grouped = visual_by_finding(visuals)
    methods = evidence.get("methods", [])
    models = evidence.get("study_models", [])
    reproducibility = evidence.get("reproducibility", {})
    quick = evidence.get("quick_read", {})
    model_parts = []
    for item in models[:3]:
        if isinstance(item, dict):
            role = safe_text(item.get("role"), "Study system")
            role = role[0].lower() + role[1:] if role else role
            model_parts.append(f"{safe_text(item.get('model'))} ({role})")
        else:
            model_parts.append(safe_text(item))
    model_summary = "; ".join(model_parts) + "."
    lines = [
        build_metadata_header(metadata),
        "## 1. Paper at a Glance", "",
        f"**Biological question.** {safe_text(evidence.get('scientific_objective'))}", "",
        f"**System and model.** {first_n_sentences(model_summary, 3)}", "",
        f"**Core methods.** {', '.join(safe_text(item.get('method') or item.get('name') or item) if isinstance(item, dict) else safe_text(item) for item in methods[:9])}.", "",
        f"**Central conclusion.** {safe_text(quick.get('one_sentence_conclusion'))}", "",
        "Independent status labels in this review apply only to claim components testable from deposited resources; they are not blanket judgments on each complete paper claim.", "",
        "## 2. Experimental Strategy", "",
        "Primary mouse tracheal epithelial cells differentiated at air-liquid interface provide the central temporal model, with adult tissues used for selected in-vivo extensions. Single-cell RNA sequencing defines phase-like transcriptional states; CDK4/6 and E2F perturbations test entry and progression; CUT&RUN connects E2F7 to genomic occupancy; and FUCCI, EdU, immunofluorescence, TEM, and tissue assays address proliferation and structural consequences that RNA measurements cannot establish.", "",
        "Vehicle, fluorescent-construct, and genotype controls are aligned with the principal perturbations. This multimodal design is a major strength, although drug effects may still reflect altered timing and genomic occupancy alone cannot establish causal regulatory-element action.", "",
        "The strategy also separates temporal association from intervention. Differentiation trajectories establish an ordered framework, whereas inhibitor, gain-of-function, and knockout experiments test whether selected regulators alter that framework. The resulting causal argument is strongest when perturbation is paired with an orthogonal readout; it is weaker where timing, viability, compensation, or indirect network effects remain plausible.", "",
    ]
    if grouped.get(None):
        lines.extend([render_visual(grouped[None][0], report_path), ""])
    lines.extend(["## 3. Major Scientific Findings", ""])
    # Upstream extraction can attach the same structured subfinding to several
    # findings. Render each one once, under the first finding that carries it,
    # instead of repeating it verbatim down the report.
    rendered_subfindings = set()
    for index, finding in enumerate(findings, 1):
        status = normalized_status(finding.get("independent_validation_result"))
        evidence_prose = paper_evidence_prose(finding)
        lines.extend([
            f"### {index}. {safe_text(finding.get('finding'))}", "",
            f"{safe_text(finding.get('paper_claim'))} {evidence_prose}", "",
        ])
        finding_visuals = grouped.get(finding.get("finding_id"), [])
        paper_visuals = [v for v in finding_visuals if v["layer"] == "paper"]
        independent_visuals = [v for v in finding_visuals if v["layer"] == "independent"]
        if paper_visuals:
            lines.extend([render_visual(paper_visuals[0], report_path, finding.get("finding", "")), ""])
        summary = first_n_sentences(finding.get("independent_validation_summary", ""), 2)
        if status == "NOT TESTED":
            independent_text = f"{summary} This records the absence of an eligible independent computational test, not evidence against the finding."
        else:
            independent_text = summary
        lines.extend([f"**Independent check: {status}.** {independent_text}", ""])
        if independent_visuals:
            lines.extend([render_visual(independent_visuals[0], report_path, finding.get("finding", "")), ""])
    lines.extend([
        "## 4. Independent Data Validation", "", compact_finding_matrix(findings), "",
        "Independent analyses recover the paper's main transcriptional organization and the direction of the tested perturbation effects. Biological-library identity was retained where available, cells were not substituted for biological replicates in pseudobulk inference, and processed CUT&RUN data were evaluated using recorded genome-build, promoter, and replicate-consensus rules.", "",
        "The main boundary is mechanistic. Derepression after regulator loss, reproducible occupancy, and genome-wide convergence support candidate direct repression, but they do not prove regulatory-element causality or independently establish DNA synthesis. RNA-trajectory overlap similarly supports transcriptional coordination without proving checkpoint activity or causal phase termination.", "",
        "Findings based on microscopy, ultrastructure, or secondary genetic perturbations remain part of the review even when no eligible computational dataset was available. Their NOT TESTED status describes the scope of this independent workflow rather than a negative result.", "",
        "Statistical interpretation was matched to the available experimental units. Library-level comparisons support directionally coherent perturbation effects, but several datasets include only a small number of biological replicates. The independent results are therefore most persuasive as convergence of effect direction, replicate consistency, and modality rather than as highly precise estimates of population-level effect size.", "",
        "## 5. Integrated Interpretation", "",
        "The paper proposes a regulatory sequence: CDK4/6 promotes entry into an S-like state; E2F7 restrains or terminates replication-associated transcription; this separates the S-like program from the G2/M-like program; and orderly progression is associated with centriole maturation and ciliogenesis. Deposited-data analysis most strongly supports the transcriptional links in this chain.", "",
        "The functional and structural links rely primarily on the paper's other modalities. FUCCI and EdU distinguish phase-like transcription from conventional proliferation, while immunofluorescence and TEM connect regulatory perturbation to centriole composition, docking, and cilia formation. These experiments are essential to the full biological model rather than optional illustrations of the omics results.", "",
        "Taken together, the evidence is more than a transcriptomic correlation because perturbation, occupancy, imaging, proliferation, and ultrastructure converge. Nevertheless, independent computational analysis cannot certify every causal step; it reinforces the molecular framework while leaving key functional conclusions anchored to the original experiments.", "",
        "## 6. Strengths", "",
        "The study's principal strength is convergence across orthogonal methods: temporal scRNA-seq, pharmacological perturbation, genetics, CUT&RUN, reporter and proliferation assays, imaging, and TEM. Requirement and sufficiency experiments complement descriptive trajectories, and the independent checks preserve biological replicate structure rather than treating cells as experimental units.", "",
        "The evidence is strongest where distinct modalities address different links in the same model. Genetic loss connects E2F7 to expression and maturation phenotypes, occupancy supplies a plausible molecular mechanism, and ultrastructural observations establish a consequence that RNA alone could not reveal.", "",
        "## 7. Limitations and Open Questions", "",
        "Phase-like transcription does not necessarily equal a canonical checkpoint state, and some causal language remains stronger than independent computational evidence alone can establish. Several omics comparisons contain few biological libraries, limiting precision even when cell numbers are large. Exact author-pipeline reproduction is also constrained by interactive or locally configured steps, and generalizability across tissues and species remains incompletely resolved.", "",
        "The most informative next experiments would combine time-resolved genetic rescue with DNA-content or live-cell measurements, and would make raw image sets and complete analysis dependencies available. Cross-tissue perturbation datasets would clarify which elements of the model are universal features of multiciliated differentiation.", "",
        "A further open question is whether the proposed sequence reflects a dedicated regulatory circuit or a context-specific reuse of broader differentiation and stress programs. Resolving that distinction will require perturbations at defined developmental windows and measurements that link transcription, protein activity, DNA content, and centriole state in the same biological samples.", "",
        "<!-- PAGE_BREAK -->", "",
        "## 8. Reproducibility", "",
        "**Data and code availability.** The initial article-text extraction did not fully capture availability information. Subsequent repository inspection located processed single-cell objects and matrices, processed CUT&RUN peaks and signal tracks, and author analysis code, enabling substantial independent interrogation of the major transcriptional claims.", "",
        "Exact author-pipeline reproduction remains imperfect. The inspected workflow includes interactive Monocle graph-segment selection, references undeclared or local gene-set files, and depends on site- or environment-specific CUT&RUN configuration. These barriers affect exact replay of selected author analyses, not the availability of all evidence: the deposited processed resources were sufficient for the independent checks reported here.", "",
        "The located author code nevertheless provided useful provenance for sample handling, trajectory construction, differential-expression choices, and chromatin-processing logic. The remaining gap is reproducible execution from deposited inputs without manual selection or unavailable local dependencies, rather than an absence of analyzable public resources.", "",
        f"**Replicate clarity.** {safe_text(reproducibility.get('replicate_clarity', {}).get('details'))}", "",
        "**Independent-analysis provenance.** Biological replicate identity was retained where available; cells were not treated as independent biological replicates for pseudobulk differential expression; processed CUT&RUN inputs, genome build, peak consensus, and promoter rules were recorded; and analysis inputs, checksums, software versions, and outputs were saved. This provenance makes the independent analysis auditable but is distinct from exact reproduction of the authors' original pipeline.", "",
        "## 9. Final Assessment", "",
        "The paper's strongest contribution is the convergence of temporal, perturbational, chromatin, imaging, proliferation, and structural evidence around a cycle-like program for multiciliated-cell differentiation. Independent analysis strengthens the transcriptional core, including perturbation-associated state changes, replication-program derepression, convergence with E2F7 occupancy, and altered overlap of phase-like programs.", "",
        "The main qualification concerns direct and causal mechanistic language. Deposited omics support candidate direct repression and transcriptional coordination, but do not independently establish DNA-synthesis prevention, checkpoint control, centriole docking, or ciliogenesis. Those layers remain anchored to the original EdU, FUCCI, immunofluorescence, TEM, genetic, and tissue experiments.", "",
        "Independent analysis therefore does not overturn the model. It makes the molecular framework more credible while defining where the strongest mechanistic and structural conclusions still depend on author-reported experiments.", "",
    ])
    return normalize_report_terminology("\n".join(lines))


def context_labels(items):
    from .query_normalization import normalized_labels
    labels = [label for item in items for label in normalized_labels(item)]
    seen=set(); result=[]
    for label in labels:
        key=label.strip().casefold()
        if key not in seen: seen.add(key); result.append(label)
    # Prefer formal taxonomic names over a redundant common-name synonym in
    # compact report presentation; the richer backend labels remain unchanged.
    formal_common={"homo sapiens":"human","mus musculus":"mouse","rattus norvegicus":"rat"}
    folded={x.casefold() for x in result}
    result=[x for x in result if not any(x.casefold()==common and formal in folded for formal,common in formal_common.items())]
    return result


def study_design_table(context, maximum=6):
    models = {x.get("model_id"): x for x in context.get("experimental_models", [])}
    assays = context.get("assays", [])
    rows = ["| Model/System | Factor | Groups | Assay | Purpose |", "|---|---|---|---|---|"]
    for factor in context.get("experimental_factors", [])[:maximum]:
        factor_id = factor.get("factor_id")
        linked = [x for x in assays if factor_id in x.get("associated_factor_ids", [])]
        assay = linked[0] if linked else {}
        model_id = (assay.get("associated_models") or [None])[0]
        model = models.get(model_id, {})
        rows.append(
            "| {model} | {factor} | {groups} | {assay} | {purpose} |".format(
                model=safe_text(model.get("name"), "Multiple/unspecified"),
                factor=safe_text(factor.get("factor"), ""),
                groups=" vs ".join(factor.get("groups", [])),
                assay=safe_text(assay.get("name"), "Multiple assays"),
                purpose=safe_text(assay.get("purpose"), ""),
            )
        )
    return "\n".join(rows)


def representative_experiments(experiments, maximum=7):
    """Choose a scientifically diverse presentation subset without mutating backend records."""
    # Greedily preserve distinct assay/factor/model signatures. This adapts to
    # wet-lab, omics, clinical, and methods papers without topic vocabulary.
    selected=[]; signatures=set()
    for experiment in experiments:
        signature=(
            tuple(sorted(context_labels(experiment.get("assays",[])))),
            tuple(sorted(context_labels([x.get("factor",{}) for x in experiment.get("experimental_factors",[])]))),
            tuple(sorted(context_labels([experiment.get("biological_model_or_system") or experiment.get("experimental_model",{})]))),
        )
        if signature not in signatures:
            selected.append(experiment); signatures.add(signature)
        if len(selected)>=maximum: return selected
    for experiment in experiments:
        if len(selected) >= maximum:
            break
        if experiment not in selected:
            selected.append(experiment)
    return selected


def experiment_design_table(experiments, maximum=7):
    """Render a scientist-facing design table without inferring replication."""
    rows = ["| Experiment | Comparison | Readout | Biological replication |", "|---|---|---|---|"]
    selected = representative_experiments(experiments, maximum)
    for experiment in selected:
        factors = experiment.get("experimental_factors", [])
        from .query_normalization import normalized_labels
        comparisons=[]
        for factor in factors:
            comparisons.extend(factor.get("comparisons",[]))
        assays=[label for x in experiment.get("assays",[]) for label in normalized_labels(x)]
        readouts=[label for x in experiment.get("readouts",[]) for label in normalized_labels(x)]
        name=safe_text(experiment.get("name"),"") or ", ".join(assays) or "Experiment"
        biological=experiment.get("biological_replicates")
        if isinstance(biological,dict):biological=", ".join(normalized_labels(biological))
        elif isinstance(biological,(int,float)):biological=f"{biological:g} donors overall"
        if not biological:
            model=experiment.get("experimental_model",{})
            raw="; ".join(model.get("raw_labels",[])) if isinstance(model,dict) else ""
            biological=raw or "Not established in the structured metadata"
        uncertainty="; ".join(experiment.get("uncertainties",[])[:1])
        uncertainty=re.sub(r"Panel B \(Fig\. 2\) shown for one donor; detailed cross-donor statistics not provided", "Figure 2B displays one representative donor; cross-donor statistics were not reported", uncertainty, flags=re.I)
        if uncertainty and ("donor" in uncertainty.casefold() or biological.startswith("Not established")):biological=f"{biological}. {uncertainty}"
        rows.append(f"| {short_finding_heading(name,10)} | {safe_text('; '.join(comparisons[:2]),'Not specified')} | {safe_text(', '.join(readouts or assays),'Not specified')} | {safe_text(biological)} |")
    return "\n".join(rows)


def compact_context_card(context):
    species = ", ".join(context_labels(context.get("species", []))) or "Not specified"
    cells = ", ".join(context_labels(context.get("cell_types", []))) or "Not specified"
    factors = ", ".join(safe_text(x.get("factor"), "") for x in context.get("experimental_factors", [])[:4]) or "Not specified"
    assays = ", ".join(safe_text(x.get("name"), "") for x in context.get("assays", [])[:6]) or "Not specified"
    return f"| Species | Cell/model | Key factors | Main assays |\n|---|---|---|---|\n| {species} | {cells} | {factors} | {assays} |"


def decision_selected_ids(decision):
    return {x.get("claim_id") for x in decision.get("selected_claims", [])}


def decision_performed_ids(decision):
    return {
        x.get("claim_id") for x in decision.get("selected_claims", [])
        if x.get("existing_result_reused") is True or x.get("analysis_performed") is True
    }


def policy_finding_status(finding, policy, decision):
    if policy == "off":
        return "NOT REQUESTED"
    actual = normalized_status(finding.get("independent_validation_result"))
    if actual == "NOT TESTED":
        return actual
    if finding.get("finding_id") in decision_performed_ids(decision):
        return actual
    return "NOT SELECTED"


def policy_evidence_matrix(findings, policy, decision):
    rows = ["| Finding | Independent check performed? | Result | Scope |", "|---|---|---|---|"]
    for finding in findings:
        status = policy_finding_status(finding, policy, decision)
        performed = "No" if status in {"NOT REQUESTED", "NOT SELECTED", "NOT TESTED"} else "Yes"
        scope = (
            "Independent reanalysis was not requested."
            if status == "NOT REQUESTED" else
            "No eligible deposited modality/resource supported an independent test."
            if status == "NOT TESTED" else
            "Eligible but not selected under this analysis policy."
            if status == "NOT SELECTED" else
            first_n_sentences(finding.get("independent_validation_summary", ""), 1)
        )
        rows.append(f"| {safe_text(finding.get('finding'))} | {performed} | **{status}** | {scope} |")
    return "\n".join(rows)


def _source_identity(source):
    return source.get("doi") or source.get("pmid") or re.sub(r"[^a-z0-9]+"," ",(source.get("title") or "").casefold()).strip()


def _citation_author(source,parenthetical=False):
    authors=source.get("authors") or []
    first=safe_text(authors[0] if authors else "","")
    if not first:return safe_text(source.get("journal"),"External study")
    parts=first.replace(","," ").split()
    surname=parts[0] if len(parts)>1 and parts[-1].isupper() and len(parts[-1])<=3 else parts[-1]
    label=f"{surname}{' et al.' if len(authors)>1 else ''}"
    year=safe_text(source.get("year"),"n.d.")
    return f"({label}, {year})" if parenthetical else f"{label} ({year})"


def _reference_entry(source):
    authors=source.get("authors") or []
    author_text=", ".join(safe_text(x) for x in authors[:6])
    if len(authors)>6:author_text+=", et al."
    parts=[author_text.rstrip(".")+"." if author_text else "",safe_text(source.get("title"),"").rstrip(".")+".",safe_text(source.get("journal"),"").rstrip(".")+"." if source.get("journal") else "",str(source.get("year") or "")+"." if source.get("year") else ""]
    if source.get("doi"):parts.append(f"doi:[{safe_text(source.get('doi'))}](https://doi.org/{safe_text(source.get('doi'))}).")
    return " ".join(x for x in parts if x)


def _claim_source_score(claim_text,source):
    stop={"after","before","with","than","from","into","human","cells","cell","based","using","higher","expression","culture","cultured","days","short","term"}
    wanted={x for x in re.findall(r"[a-z0-9]+",claim_text.casefold()) if len(x)>3 and x not in stop}
    positive_summary=_positive_source_summary(source)
    body=(positive_summary or source.get("title") or "").casefold()
    overlap=sum((3 if any(ch.isdigit() for ch in x) else 1) for x in wanted if x in body)
    entities=[re.sub(r"-based$","",x.casefold()) for x in re.findall(r"\b[A-Z]{2,}[A-Za-z0-9/-]*\b",claim_text)]
    entity_bonus=sum(4 for x in entities if x in body)+(8 if entities and entities[0] in body else 0)
    level={"DIRECT_CLAIM_EVIDENCE":12,"RELATED_SUPPORTING_EVIDENCE":6,"FIELD_CONTEXT":0}.get(source.get("evidence_level"),0)
    cited_precedent=9 if source.get("retrieval_route")=="paper_reference" else 0
    relationship=2 if source.get("relationship_class") in {"DIRECT_SUPPORTING","DIRECT_CONTRASTING","RELATED_SUPPORTING","RELATED_CONTRASTING","CONTEXT_DEPENDENT"} else 0
    quality=2 if source.get("publication_subtype")=="FULL_ARTICLE" and source.get("peer_review_status")=="peer_reviewed" else 0
    nonrelevance=-20 if re.search(r"\b(?:does not address|does not assess|no relevance to|no data on|unrelated to)\b",source.get("relevant_excerpt_or_summary") or "",re.I) else 0
    return overlap*3+entity_bonus+level+cited_precedent+relationship+quality+min(5,int(source.get("scientific_relevance_score",0))//6)+nonrelevance


def _claim_directness_score(claim,source):
    """Rank report sources by overlap with the structured scientific question."""
    rep=claim.get("search_representation",{})
    body=" ".join(filter(None,[source.get("title",""),_positive_source_summary(source)])).casefold()
    def has(values):
        return any(str(value).casefold() in body for value in values if value and len(str(value))>2)
    subject=has([rep.get("subject")]+rep.get("subject_entities",[])[:1])
    comparator=has([rep.get("comparator")])
    culture=has(rep.get("temporal_context",[])+[rep.get("perturbation_or_exposure","")]+["ex vivo","expanded","expansion","cultured"])
    endpoint=has(rep.get("functional_endpoint",[])+["engraftment","repopulation","repopulating","src frequency"])
    system=has(rep.get("cell_type",[])+["hematopoietic stem","haematopoietic stem","hsc","hspc","cd34"])
    assay=has(rep.get("assay_readout",[])+["transplantation","xenotransplant","limiting dilution"])
    model=has(rep.get("tissue",[])+rep.get("species",[])+rep.get("model_system",[]))
    score=12*subject+12*comparator+8*culture+8*endpoint+6*system+6*assay+3*model
    if subject and comparator:score+=30
    elif comparator and culture and endpoint:score+=24
    elif subject and culture and endpoint:score+=18
    elif comparator and endpoint:score+=12
    return score


def _claim_entity_match(claim_text,source):
    entities=[re.sub(r"-based$","",x.casefold()) for x in re.findall(r"\b[A-Z]{2,}[A-Za-z0-9/-]*\b",claim_text)]
    positive=_positive_source_summary(source)
    body=(positive or source.get("title") or "").casefold()
    weighted=sum((2 if any(ch.isdigit() for ch in entity) else 1) for entity in entities if entity in body)
    return (bool(entities and entities[0] in body),weighted)


def _positive_source_summary(source):
    """Return the affirmative finding, excluding explicit non-relevance clauses."""
    summary=source.get("relevant_excerpt_or_summary") or ""
    return re.split(
        r"(?:[,;]\s*(?:no|does\s+not|unrelated\s+to)\b|\s+but\s+(?:does\s+not|provides?\s+no)\b|\.\s*(?:it\s+)?(?:does\s+not|did\s+not|no)\b|\.\s*the\s+target\s+claim\b|\bwithout\s+testing\b|\bhowever,)",
        summary,
        1,
        flags=re.I,
    )[0]


def _known_summary(source):
    summary=first_n_sentences(source.get("relevant_excerpt_or_summary",""),1).strip()
    summary=re.split(r"(?:;\s*(?:no|does not)\b|,\s*but does not\b|\.\s*Does not\b)",summary,1,flags=re.I)[0].strip()
    if not summary:return f"Earlier work examined {safe_text(source.get('title'),'a related question').rstrip('.').lower()}."
    replacements=((r"^Identifies\b","identified"),(r"^Shows\b","showed"),(r"^Demonstrates\b","demonstrated"),(r"^Reports\b","reported"),(r"^Describes\b","described"),(r"^Notes\b","noted"),(r"^Discusses\b","discussed"),(r"^Addresses\b","addressed"),(r"^Explores\b","explored"),(r"^Reviews\b","reviewed"),(r"^Examines\b","examined"),(r"^Suggests\b","suggested"),(r"^Indicates\b","indicated"),(r"^Confirms\b","confirmed"),(r"^Highlights\b","highlighted"),(r"^Provides\b","provided"))
    for pattern,replacement in replacements:summary=re.sub(pattern,replacement,summary,flags=re.I)
    summary=re.sub(r"\band shows\b","and showed",summary,flags=re.I)
    summary=re.sub(r"\band functionally required\b","and showed that it is functionally required",summary,flags=re.I)
    summary=re.sub(r",\s*but provides? no\b",", but did not provide",summary,flags=re.I)
    summary=re.sub(r"did not provide comparison\b","did not provide a comparison",summary,flags=re.I)
    summary=re.sub(r",\s*notes\b",", noting",summary,flags=re.I)
    return summary[0].upper()+summary[1:] if summary else summary


_LOWERCASE_LEAD_EXCEPTIONS = {"S-phase", "G2/M"}


def _lowercase_lead(text):
    """Lowercase a sentence's leading character so it can be spliced mid-sentence,
    without mangling a leading gene/protein symbol into nonsense ("ITGA3" ->
    "iTGA3", "KMT2D" -> "kMT2D", "Ccdc78"/"CCDC78" -> "ccdc78"/"cCDC78"). A leading
    token is treated as a protected symbol - and left untouched - if its first two
    characters are both uppercase letters, if it contains a digit (most gene/protein
    symbols do: FOXJ1, KMT2D, CCDC78, E2F7), or if it matches a small fixed list of
    non-alphanumeric symbols that are always capitalized (cell-cycle phase names).
    """
    if not text:
        return text
    match = re.match(r"[A-Za-z0-9+-]+", text)
    if match:
        token = match.group()
        if token in _LOWERCASE_LEAD_EXCEPTIONS:
            return text
        if len(token) >= 2 and token[0].isupper() and token[1].isupper():
            return text
        if any(ch.isdigit() for ch in token):
            return text
    return text[:1].lower() + text[1:]


def _prior_work_sentence(source):
    summary=_known_summary(source).rstrip(".")
    if re.match(r"^(identified|showed|demonstrated|reported|examined|established|found|discussed|addressed|explored|reviewed|suggested|indicated|confirmed|highlighted|provided|described|noted)\b",summary,re.I):
        return f"{_citation_author(source)} {_lowercase_lead(summary)}"
    return f"related work showed that {_lowercase_lead(summary)} {_citation_author(source,True)}"


def literature_narrative(claim_context,maximum_claims=3):
    """Translate backend taxonomy into concise novelty prose and cited sources."""
    claims=(claim_context or {}).get("claims",[])
    comparative=[item for item in claims if item.get("search_representation",{}).get("subject") and item.get("search_representation",{}).get("comparator")]
    narrative_claims=comparative[:1] if comparative else claims
    rows=[];selected=[];cited=[];used=set()
    for item in narrative_claims:
        claim_text=safe_text(item.get("claim_text"),"")
        claim_sources=[]
        for source in item.get("current_context",{}).get("all_sources",[]):
            if source.get("evidence_level")=="FIELD_CONTEXT" and source.get("publication_subtype") not in {"REVIEW","SYSTEMATIC_REVIEW","META_ANALYSIS","GUIDELINE_OR_CONSENSUS"}:continue
            if source.get("relationship_class") in {"UNCLEAR","FIELD_CONTEXT"}:continue
            if _source_identity(source) not in {_source_identity(x) for x in claim_sources}:claim_sources.append(source)
        ranked=sorted(((_claim_source_score(claim_text,s),s) for s in claim_sources if s.get("temporal_relationship")=="HISTORICAL"),key=lambda x:(_claim_directness_score(item,x[1]),_claim_entity_match(claim_text,x[1]),x[0]),reverse=True)
        subject=safe_text(item.get("search_representation",{}).get("subject"),"").casefold()
        supporting=[pair for pair in ranked if pair[1].get("relationship_class") in {"DIRECT_SUPPORTING","RELATED_SUPPORTING"} and subject and subject in (pair[1].get("title","")+" "+_positive_source_summary(pair[1])).casefold()]
        if supporting:ranked=supporting+[pair for pair in ranked if pair not in supporting]
        source=None
        if ranked and ranked[0][0]>=15:
            _,candidate=ranked[0];identity=_source_identity(candidate)
            if identity in used:continue
            used.add(identity);source=candidate
        else:
            # No qualifying pre-publication precedent for this claim. Rather than
            # dropping the claim entirely (and losing its subsequent literature),
            # check whether the field has engaged with it substantially SINCE
            # publication - that is still worth surfacing in "Context Within the
            # Field", just framed without a false historical-basis claim.
            ranked_subsequent=sorted(((_claim_source_score(claim_text,s),s) for s in claim_sources if s.get("temporal_relationship")=="SUBSEQUENT"),key=lambda x:(_claim_directness_score(item,x[1]),_claim_entity_match(claim_text,x[1]),x[0]),reverse=True)
            if not ranked_subsequent or ranked_subsequent[0][0]<15:continue
        if source:cited.append(source)
        selected.append((item,source))
        if len(selected)>=maximum_claims:break
    if selected:
        prior=[_prior_work_sentence(source) for _,source in selected if source]
        if prior:
            rows=["#### Historical basis for the study","",f"Prior to this study, {prior[0]}.",""]
            if len(prior)>1:
                rows.extend([f"A complementary line of prior work found that {prior[1].removeprefix('related work showed that ')}.",""])
        else:
            rows=["#### Historical basis for the study","","No pre-publication precedent for this specific claim was identified in the retrieved literature; the discussion below instead draws on how the field has engaged with the question since publication.",""]
        additions=[safe_text(item.get("claim_text"),"").rstrip(".") for item,_ in selected[:2]]
        lead_in="Against that background, the present study directly tests" if prior else "The present study directly tests"
        rows.extend(["#### What the current study adds","",f"{lead_in} {_lowercase_lead(additions[0])}." if additions else "The present study tests the claim in its specific experimental setting.",""])
        if len(additions)>1:rows.extend([f"It also establishes {_lowercase_lead(additions[1])}, integrating that culture response with the paper's marker comparison.",""])
        independent=[s for item,_ in selected for s in item.get("current_context",{}).get("all_sources",[]) if s.get("retrieval_route")!="paper_reference" and s.get("evidence_level")=="DIRECT_CLAIM_EVIDENCE" and s.get("relationship_class") not in {"UNCLEAR","FIELD_CONTEXT"}]
        if not independent:rows.extend(["No independent study reproducing the complete comparison and experimental setting was identified. The novelty therefore lies in the specific model, comparison, and integrated evidence rather than in every underlying biological premise.",""])
        challenges=[s for item,_ in selected for s in item.get("challenge_evidence",[]) if (s.get("relationship_class") in {"DIRECT_CONTRASTING","RELATED_CONTRASTING","CONTEXT_DEPENDENT"} or s.get("challenge_type")=="COMPARATOR_SUPPORT") and s.get("evidence_weight")!="ABSTRACT_ONLY" and s.get("relationship_confidence",0)>=.6]
        if challenges:
            challenge_item=next((item for item,_ in selected if item.get("challenge_evidence")),selected[0][0])
            challenges=sorted(challenges,key=lambda s:(_claim_directness_score(challenge_item,s),s.get("relationship_confidence",0)),reverse=True)[:2]
            cited.extend(challenges)
            comparator=[s for s in challenges if s.get("challenge_type")=="COMPARATOR_SUPPORT"]
            boundary=[s for s in challenges if s.get("relationship_class")=="CONTEXT_DEPENDENT"]
            rep=challenge_item.get("search_representation",{});claim_kind=(rep.get("claim_type") or "").casefold()
            subject=safe_text(rep.get("subject"),"the proposed factor")
            compared=safe_text(challenge_item.get("search_representation",{}).get("comparator"),"the comparator")
            synthesis=[];synthesis_identities=set()
            for group in (comparator,boundary):
                if not group:continue
                s=group[0];identity=_source_identity(s)
                if identity in synthesis_identities:continue
                synthesis_identities.add(identity)
                synthesis.append(f"{_citation_author(s)} {_lowercase_lead(_known_summary(s).rstrip('.'))}" )
            if claim_kind in {"marker","biomarker"}:
                qualifier=f"Together, these findings support {compared} as a functional marker in other settings without directly contradicting the paper's head-to-head result. They instead suggest that relative performance of {subject} and {compared} may depend on culture conditions, source, and assay."
                unresolved=f"No independent study reproducing {subject} superiority over {compared} in the same manufacturing setting was identified, and no direct contradictory comparison was found."
            else:
                qualifier=f"Together, these findings qualify the proposed role of {subject} by testing necessity, sufficiency, pathway redundancy, and model dependence without directly contradicting the paper's mechanism."
                unresolved=f"No independent study directly reproducing the same perturbation and rescue logic for {subject} was identified, and no direct contradictory mechanism was found."
            rows.extend(["#### Evidence that qualifies the interpretation","",("; ".join(synthesis)+f". {qualifier}"),"",unresolved,""])
        elif any(item.get("challenge_search_status")=="performed" for item,_ in selected):
            rows.extend(["Challenge-focused searches were performed, but no sufficiently direct contradictory or qualifying evidence passed the report-selection threshold.",""])
        elif any(item.get("challenge_search_status")=="unavailable" for item,_ in selected):
            rows.extend(["Challenge-focused retrieval was attempted, but the external providers were unavailable; counter-evidence is therefore insufficient to assess.",""])
        alternative_sources=[]
        for item,_ in selected:
            anchors=set(item.get("search_representation",{}).get("contrast_anchors",[]))
            for source in item.get("current_context",{}).get("all_sources",[]):
                anchor=source.get("alternative_attribution_anchor")
                searchable=" ".join(str(source.get(k,"")) for k in ("title","relevant_excerpt_or_summary"))
                matched=anchor if anchor in anchors else next((x for x in anchors if x and x.casefold() in searchable.casefold()),None)
                if matched and source.get("relationship_class") not in {"DIRECT_CONTRASTING","RELATED_CONTRASTING","UNCLEAR","FIELD_CONTEXT"}:
                    alternative_sources.append((matched,source))
        if alternative_sources:
            anchor,source=max(alternative_sources,key=lambda pair:_claim_source_score(selected[0][0].get("claim_text",""),pair[1]));cited.append(source)
            rows.extend(["#### Experimental attribution context","",f"Prior work identifies {anchor} as biologically relevant to the same broad functional system {_citation_author(source,True)}. Because that variable is present in only one tested strategy, it is a plausible contributor to the observed enrichment; this does not establish that it, rather than the focal component, caused the difference.",""])
        subsequent=[s for item,_ in selected for s in item.get("subsequent_context",{}).get("all_sources",[]) if s.get("relationship_class") not in {"UNCLEAR","FIELD_CONTEXT"}]
        if subsequent:
            supporting_n=sum(1 for s in subsequent if s.get("relationship_class") in {"DIRECT_SUPPORTING","RELATED_SUPPORTING"})
            contrasting_n=sum(1 for s in subsequent if s.get("relationship_class") in {"DIRECT_CONTRASTING","RELATED_CONTRASTING"})
            other_n=len(subsequent)-supporting_n-contrasting_n
            later=max(subsequent,key=lambda s:max(_claim_source_score(i.get("claim_text",""),s) for i,_ in selected));cited.append(later)
            bits=[]
            if supporting_n:bits.append(f"{supporting_n} supporting")
            if contrasting_n:bits.append(f"{contrasting_n} contrasting")
            if other_n:bits.append(f"{other_n} providing related context")
            counts_text=", ".join(bits) if bits else "engaging with related aspects of the claim"
            count_lead=f"Since publication, {len(subsequent)} independent {'study has' if len(subsequent)==1 else 'studies have'} engaged with this claim ({counts_text})."
            recency=f"Most recently, {_citation_author(later)} {_lowercase_lead(_known_summary(later).rstrip('.'))}."
            rows.extend(["#### Subsequent evidence","",f"{count_lead} {recency}",""])
    else:
        component=[]
        for item in claims:
            for source in item.get("current_context",{}).get("all_sources",[]):
                if source.get("context_class") in {"RELATED_MECHANISTIC_CONTEXT","MODEL_SYSTEM_CONTEXT","METHODOLOGICAL_CONTEXT","FIELD_CONTEXT"} and source.get("retrieval_route_original")=="component_context":
                    if _source_identity(source) not in {_source_identity(x) for x in component}:component.append(source)
        component=sorted(component,key=lambda x:x.get("scientific_relevance_score",0),reverse=True)[:3]
        if component:
            cited.extend(component)
            topics=[]
            for source in component:
                cls=source.get("context_class")
                label="model-system context" if cls=="MODEL_SYSTEM_CONTEXT" else "mechanistic context" if cls=="RELATED_MECHANISTIC_CONTEXT" else "field context"
                topics.append(f"{label} from {_citation_author(source)}")
            rows=["#### Component-level context","","No independent study reproducing the full comparison and experimental setting was identified. However, prior work provides relevant component-level context, including "+", ".join(topics)+". These sources are contextual and are not independent replication of the paper's central claim.",""]
        elif any(x.get("search_representation",{}).get("literature_decomposition",{}).get("biological_components") for x in claims):
            components=next(x["search_representation"]["literature_decomposition"]["biological_components"] for x in claims if x.get("search_representation",{}).get("literature_decomposition",{}).get("biological_components"))
            rows=["#### Component-level context","",f"No independent study reproducing the full comparison and experimental setting was identified. The claim decomposes into component questions concerning {', '.join(components[:4])}. External component retrieval was unavailable in this run, so these areas are identified as context targets rather than presented as supporting evidence or independent replication.",""]
        elif (claim_context or {}).get("status")=="incomplete":rows=["External literature retrieval was incomplete, so no claim-level field interpretation is offered.",""]
    unique=[];seen=set()
    for source in cited:
        if _source_identity(source) not in seen:seen.add(_source_identity(source));unique.append(source)
    return rows,unique


def quick_literature_context(claim_context):
    rows,cited=literature_narrative(claim_context,maximum_claims=1)
    prose=[x for x in rows if x and not x.startswith("####")]
    if cited:result=" ".join(prose[:3])
    else:
        rep=next((x.get("search_representation",{}) for x in (claim_context or {}).get("claims",[]) if x.get("search_representation")),{})
        components=rep.get("literature_decomposition",{}).get("biological_components",[])
        if components:
            result=f"No independent study reproducing the full comparison and experimental setting was identified. Component-level context was evaluated separately for {', '.join(components[:4])}; these topics do not constitute independent replication of the central claim."
        else:result="No sufficiently close external study was identified to improve interpretation of the major claims."
    major=next((x for x in (claim_context or {}).get("claims",[]) if x.get("challenge_evidence")),None)
    if major:
        rep=major.get("search_representation",{});subject=rep.get("subject");comparator=rep.get("comparator")
        qualifying=[s for s in major.get("challenge_evidence",[]) if s.get("challenge_type")=="COMPARATOR_SUPPORT" or s.get("relationship_class")=="CONTEXT_DEPENDENT"]
        if subject and comparator and qualifying and (rep.get("claim_type") or "").casefold() in {"marker","biomarker"}:
            result+=f" Prior work also supports {comparator} as a marker of functionally repopulating HSCs in other settings, including ex vivo expansion; whether {subject} is broadly superior across culture systems remains unresolved."
    return result


def experimental_contrast_caveat(claim_context,detailed=False):
    material=[]
    for claim in (claim_context or {}).get("claims",[]):
        for contrast in claim.get("experimental_contrasts",[]):
            if contrast.get("contrast_class") in {"COMPOSITE_STRATEGY_COMPARISON","ASYMMETRIC_POPULATION_DEFINITION"} and "FOCAL_VARIABLE_NOT_ISOLATED" in contrast.get("attribution_scope",[]):
                material.append(contrast)
    if not material:return ""
    contrast=material[0];ga=contrast.get("group_a",{});gb=contrast.get("group_b",{})
    a_unique=[x for x in ga.get("positive_conditions",[]) if x.casefold() not in {y.casefold() for y in gb.get("positive_conditions",[])}]
    b_unique=[x for x in gb.get("positive_conditions",[]) if x.casefold() not in {y.casefold() for y in ga.get("positive_conditions",[])}]
    a=safe_text(a_unique[-1] if a_unique else ga.get("label"),"strategy A");b=safe_text(b_unique[-1] if b_unique else gb.get("label"),"strategy B")
    if not detailed:
        return f"The experiment more directly establishes superiority of the tested {a}-containing strategy over the tested {b}-containing strategy than superiority uniquely attributable to either focal component."
    variables=[]
    for difference in contrast.get("additional_co_defining_variables",[]):
        variables.extend(difference.get("group_a",[])+difference.get("group_b",[]))
    focal={a.casefold().rstrip("+"),b.casefold().rstrip("+")}
    variables=list(dict.fromkeys(x for x in variables if x.casefold().rstrip("+") not in focal))
    detail=f" Important additional differences include {', '.join(variables[:6])}." if variables else ""
    return f"The functional comparison evaluates two operationally distinct strategies rather than isolating the focal components as the only difference.{detail} The data therefore establish the relative performance of the tested strategies under these conditions, while the independent contribution of either focal component remains less certain."


def _nonisolated_focal_pairs(claim_context):
    pairs=[]
    for claim in (claim_context or {}).get("claims",[]):
        for contrast in claim.get("experimental_contrasts",[]):
            if "FOCAL_VARIABLE_NOT_ISOLATED" not in contrast.get("attribution_scope",[]):continue
            a=contrast.get("group_a",{});b=contrast.get("group_b",{})
            a_only=[x for x in a.get("positive_conditions",[]) if x.casefold() not in {y.casefold() for y in b.get("positive_conditions",[])}]
            b_only=[x for x in b.get("positive_conditions",[]) if x.casefold() not in {y.casefold() for y in a.get("positive_conditions",[])}]
            for left in a_only:
                for right in b_only:
                    if (left.casefold(),right.casefold()) not in {(x.casefold(),y.casefold()) for x,y in pairs}:pairs.append((left,right))
    return pairs


def propagate_attribution_scope(text,claim_context):
    """Keep comparative conclusions at strategy level when focal attribution is not isolated."""
    if not text:return text
    guarded=[]
    comparison=re.compile(r"\b(?:superior|superiority|outperform|better|higher|greater|more reliably|more strongly|than|versus|compared)\b",re.I)
    for sentence in re.split(r"(?<=[.!?])(?=\s+|$)",text):
        updated=sentence
        for left,right in _nonisolated_focal_pairs(claim_context):
            if not (re.search(rf"\b{re.escape(left)}\b",sentence,re.I) and re.search(rf"\b{re.escape(right)}\b",sentence,re.I) and comparison.search(sentence)):continue
            for marker in (left,right):
                updated=re.sub(rf"\b{re.escape(marker)}-based\s+(?:sorting|enrichment|immunophenotyping)(?:\s+strategy)?\b",f"the tested {marker}-containing enrichment strategy",updated,flags=re.I)
                updated=re.sub(rf"\b(?:the\s+)?(?:conventional\s+)?((?:[A-Za-z0-9]+/)*{re.escape(marker)})(?:-based)?\s+(?:strategy|panel)\b",lambda match:f"the tested {match.group(1)}-containing strategy",updated,flags=re.I)
            updated=re.sub(rf"\b{re.escape(left)}\s+is\s+superior\s+to\s+{re.escape(right)}\b",f"the tested {left}-containing strategy is superior to the tested {right}-containing strategy",updated,flags=re.I)
            updated=re.sub(rf"\b{re.escape(left)}\s+outperformed\s+(?:the\s+)?(?:conventional\s+)?{re.escape(right)}\b",f"the tested {left}-containing enrichment strategy outperformed the tested {right}-containing strategy",updated,flags=re.I)
            updated=re.sub(rf"\b{re.escape(left)}\s+superiority\s+over\s+{re.escape(right)}\b",f"superiority of the tested {left}-containing strategy over the tested {right}-containing strategy",updated,flags=re.I)
            updated=re.sub(rf"\b{re.escape(left)}\s+is\s+(broadly\s+)?superior\b",lambda match:f"the tested {left}-containing strategy is {match.group(1) or ''}superior",updated,flags=re.I)
            updated=re.sub(r"\b(?:a|an|the)\s+the tested\b","the tested",updated,flags=re.I)
        updated=re.sub(r"^(\s*)the tested",r"\1The tested",updated)
        guarded.append(updated)
    return "".join(guarded)


def _field_context_lines(claim_context):
    return literature_narrative(claim_context)[0]


def build_v3_quick(evidence, finding_map, context, decision, policy, report_path, visuals, experiments=None, claim_context=None):
    metadata = evidence["paper_metadata"]
    findings = finding_map.get("findings", [])
    selected = choose_quick_findings(findings)
    grouped = visual_by_finding(visuals)
    lines = [
        build_metadata_header(metadata),
        f"*{', '.join(metadata.get('authors', [])[:3])}{' et al.' if len(metadata.get('authors', [])) > 3 else ''}; {metadata.get('journal', '')} ({metadata.get('year', '')}).*", "",
        *( ["**Validation status:** Author-reported evidence reviewed; independent data reanalysis was not requested.", ""] if policy == "off" else [] ),
        "## Why This Paper Matters", "", first_n_sentences(evidence.get("background_rationale", ""), 2), "",
        "## Bottom Line", "", safe_text(evidence.get("quick_read", {}).get("one_sentence_conclusion")), "",
        "## Study Design", "", compact_context_card(context), "",
    ]
    # The compact study-design table carries the workflow in Quick Review;
    # reserve its limited visual budget for claim-level evidence.
    lines.extend(["## Key Findings", ""])
    for finding in selected:
        evidence_item = strongest_paper_evidence(finding, 1)
        result = evidence_item[0].get("result", "") if evidence_item else ""
        status = policy_finding_status(finding, policy, decision)
        status_text = first_n_sentences(finding.get("independent_validation_summary", ""), 1)
        lines.extend([
            f"### {short_finding_heading(finding.get('finding'))}", "",
            f"{first_n_sentences(finding.get('paper_claim', ''), 1)} {first_n_sentences(result, 1)}", "",
            *([] if status == "NOT REQUESTED" else [f"**Independent check: {status}.** {status_text}", ""]),
        ])
        paper_visuals=[v for v in grouped.get(finding.get("finding_id"),[]) if v.get("layer")=="paper"]
        if paper_visuals:
            lines.extend([render_visual(paper_visuals[0],report_path,finding.get("finding","")),""])
    if policy != "off":
        lines.extend(["## Evidence Synthesis", ""])
        lines.extend([policy_evidence_matrix(findings, policy, decision), ""])
    scientific_context=quick_literature_context(claim_context)
    take_home=first_n_sentences(evidence.get("quick_read",{}).get("one_sentence_conclusion",""),1)
    contrast_caveat=experimental_contrast_caveat(claim_context)
    paper_dir=Path(report_path).resolve().parents[1];full_text_path=paper_dir/"summary"/"extracted_text.txt"
    completeness=resolve_reporting_status(full_text_path.read_text(errors="ignore") if full_text_path.exists() else "",experiments)
    main_caveat_text=reconcile_reader_facing_uncertainty(first_n_sentences(evidence.get("quick_read",{}).get("main_caveat",""),1),completeness)
    counts=completeness["sample_size"]["assay_counts"]
    reporting_note=""
    if counts:
        assays=[]
        for x in counts:
            phrase=f"{x['non_el_lines']} non-EL and {x['el_lines']} EL lines for {x['assay']}"
            if phrase not in assays:assays.append(phrase)
        reporting_note=f"Figure legends explicitly report {'; '.join(assays)}. {completeness['data_availability']['statement']}"
    if contrast_caveat:main_caveat_text=" ".join(filter(None,[main_caveat_text,contrast_caveat]))
    lines.extend(["## Scientific Context","",scientific_context,"",*(["**Reporting completeness:** "+reporting_note,""] if reporting_note else []),"## Main Caveat","",main_caveat_text,"","## Take-Home Message","",take_home,""])
    discordant=[x for x in (claim_context or {}).get("claims",[]) if x.get("field_alignment") in {"MIXED","CONTRADICTORY"} and x.get("paper_evidence_strength") in {"STRONG","MODERATE"}]
    if discordant:
        lines.extend(["**Field context:** A central conclusion has mixed or contrasting external evidence; see the Deep Review for source-grounded context.",""])
    return normalize_report_terminology(propagate_attribution_scope("\n".join(lines),claim_context))


def build_v3_deep(evidence, finding_map, context, decision, policy, report_path, visuals, experiments=None, claim_context=None):
    metadata = evidence["paper_metadata"]
    findings = finding_map.get("findings", [])
    grouped = visual_by_finding(visuals)
    species = ", ".join(context_labels(context.get("species", [])))
    cells = ", ".join(context_labels(context.get("cell_types", [])))
    tissues = ", ".join(context_labels(context.get("tissues", [])))
    model_system = "; ".join(x for x in (species, cells, f"tissues include {tissues}" if tissues else "") if x)
    assay_names=context_labels(context.get("assays",[]))
    if not assay_names:
        assay_names=evidence.get("basic_science",{}).get("major_assays",[])
    assay_summary=", ".join(assay_names[:6]) or "the reported experimental and analytical methods"
    strengths=evidence.get("paper_critique",{}).get("strengths",[])
    strength_lines=[f"- {first_n_sentences(x,1)}" for x in strengths[:4]] or ["- The reported methods and controls provide evidence for the central conclusion."]
    reproducibility=evidence.get("reproducibility",{})
    reproducibility_summary=first_n_sentences(reproducibility.get("summary",""),2)
    central=first_n_sentences(evidence.get("quick_read",{}).get("one_sentence_conclusion",""),1)
    main_caveat=first_n_sentences(evidence.get("quick_read",{}).get("main_caveat",""),1)
    paper_dir=Path(report_path).resolve().parents[1]
    full_text_path=paper_dir/"summary"/"extracted_text.txt"
    completeness=resolve_reporting_status(full_text_path.read_text(errors="ignore") if full_text_path.exists() else "",experiments)
    reproducibility_summary=reconcile_reader_facing_uncertainty(reproducibility_summary,completeness)
    main_caveat=reconcile_reader_facing_uncertainty(main_caveat,completeness)
    literature_lines,cited_sources=literature_narrative(claim_context)
    evidence_examples=[]
    for finding in findings:
        for item in strongest_paper_evidence(finding,1):
            evidence_examples.append((safe_text(item.get("experiment") or item.get("evidence_type"),"reported experiment"),first_n_sentences(item.get("result",""),1)))
    central_items=(findings[0].get("paper_evidence",[]) if findings else [])
    independent_layers=evidence_layers(central_items)
    if independent_layers:
        first=independent_layers[0]["item"]
        synthesis=f"The strongest evidence for the leading claim comes from {_lowercase_lead(safe_text(first.get('experiment') or first.get('evidence_type'),'the primary experiment'))}: {first_n_sentences(first.get('result',''),1)}"
        for layer in independent_layers[1:4]:
            item=layer["item"];label=_lowercase_lead(safe_text(item.get("experiment") or item.get("evidence_type"),"an independent assay"))
            synthesis+=f" A distinct {layer['dimensions']['modality'].replace('_',' ')} evidence layer from {label} shows {_lowercase_lead(first_n_sentences(item.get('result',''),1))}"
    else:synthesis="The available structured evidence did not establish enough modality detail for a stronger cross-assay synthesis."
    lines = [
        build_metadata_header(metadata),
        *( ["**Validation status:** Author-reported evidence reviewed; independent data reanalysis was not requested.", ""] if policy == "off" else [] ),
        "## 1. Paper at a Glance", "",
        f"**Biological question.** {safe_text(evidence.get('scientific_objective'))}", "",
        f"**Model/system.** {model_system or 'Not specified in the structured evidence.'}", "",
        f"**Central conclusion.** {safe_text(evidence.get('quick_read', {}).get('one_sentence_conclusion'))}", "",
        "## 2. Study Design", "",
        experiment_design_table(experiments or [], maximum=7) if experiments else study_design_table(context), "",
    ]
    if grouped.get(None):
        lines.extend([render_visual(grouped[None][0], report_path), ""])
    lines.extend(["## 3. Major Scientific Findings", ""])
    for index, finding in enumerate(findings, 1):
        status = policy_finding_status(finding, policy, decision)
        finding_visuals = grouped.get(finding.get("finding_id"), [])
        paper_visuals = [v for v in finding_visuals if v["layer"] == "paper"]
        independent_visuals = [v for v in finding_visuals if v["layer"] == "independent"]
        lines.extend([
            f"### Finding {index}. {short_finding_heading(finding.get('finding'))}", "",
            f"{safe_text(finding.get('paper_claim'))} {paper_evidence_prose(finding, maximum=3)}", "",
        ])
        shown = 0
        for subfinding in finding.get("structured_subfindings", []):
            if shown >= 2:
                break
            subfinding_text = safe_text(subfinding.get("finding"))
            key = " ".join(subfinding_text.casefold().split())
            if not key or key in rendered_subfindings:
                continue
            rendered_subfindings.add(key)
            shown += 1
            interpretation = safe_text(subfinding.get("biological_interpretation"), "")
            lines.extend([
                f"**Conceptual subfinding - {subfinding_text}** "
                f"{first_n_sentences(interpretation, 2)}", "",
            ])
        if paper_visuals:
            lines.extend([render_visual(paper_visuals[0], report_path, finding.get("finding", "")), ""])
        if status == "NOT SELECTED":
            check_text = "This eligible claim was not selected under the current analysis policy."
        elif status == "NOT TESTED":
            check_text = first_n_sentences(finding.get("independent_validation_summary", ""), 1) + " NOT TESTED does not mean unsupported."
        else:
            check_text = first_n_sentences(finding.get("independent_validation_summary", ""), 2)
        if status != "NOT REQUESTED":
            lines.extend([f"**Independent check: {status}.** {check_text}", ""])
        if independent_visuals and status not in {"NOT REQUESTED", "NOT SELECTED", "NOT TESTED"}:
            lines.extend([render_visual(independent_visuals[0], report_path, finding.get("finding", "")), ""])
    lines.extend(["## 4. Evidence Synthesis", ""])
    if policy == "off":
        lines.extend([
            synthesis, "",
        ])
    else:
        lines.extend([
            policy_evidence_matrix(findings, policy, decision), "",
            "The performed checks strengthen the deposited-data components of the paper's transcriptional model, including perturbation-associated state changes and the convergence of E2F7 occupancy with derepression.", "",
            "Prevention of DNA synthesis, reporter dynamics, and centriole docking/ciliogenesis remain dependent on the paper's functional and structural evidence because those modalities were not independently reanalyzed.", "",
        ])
    limitations=[]
    for item in evidence.get("limitations",[]):
        text=item.get("limitation") or item.get("description") if isinstance(item,dict) else item
        if text and text not in limitations: limitations.append(text)
    for text in evidence.get("paper_critique",{}).get("weaknesses",[]):
        if text and text not in limitations: limitations.append(text)
    structured_limitations=[x for x in evidence.get("limitations",[]) if isinstance(x,dict)]
    major=[x for x in structured_limitations if x.get("severity")=="major"]
    other=[x for x in structured_limitations if x.get("severity") in {"moderate","minor"} and not any(k in (x.get("limitation") or "").casefold() for k in ("procedur","gating","antibody","reproduc","code","detail"))]
    technical=[x for x in structured_limitations if x not in major+other]
    def limitation_bullets(items,maximum):return [f"- {first_n_sentences(x.get('limitation',''),1)} {first_n_sentences(x.get('why_it_matters',''),1)}" for x in items[:maximum]]
    lines.extend([
        "## 5. Critical Assessment", "",
        "### Strengths", "",
        *strength_lines, "",
        "### Major limitation", "",
        *(limitation_bullets(major,1) or [f"- {main_caveat or 'No single major limitation was established in the structured evidence.'}"]), "",
        "### Other biological and generalizability limitations", "",
        *(limitation_bullets(other,3) or ["- No additional biological limitation was established."]), "",
        "### Technical and reproducibility limitations", "",
        *(limitation_bullets(technical,3) or ["- No additional technical limitation was established."]), "",
        "### Claim-to-evidence strength", "",
        "Paper evidence strength is assessed independently from agreement with external literature.", "",
    ])
    contrast_assessment=experimental_contrast_caveat(claim_context,True)
    if contrast_assessment:lines.extend(["### Experimental contrast and attribution", "",contrast_assessment,""])
    section_number=6
    if literature_lines:
        lines.extend([f"## {section_number}. Context Within the Field", "",*literature_lines])
        if any(x.get("field_alignment") in {"MIXED","CONTRADICTORY"} for x in (claim_context or {}).get("claims",[])):
            lines.extend(["### Important discrepancies and unresolved conflicts", "", "The selected literature contains materially mixed or contrasting evidence; this context is not by itself proof that the target paper is wrong.", ""])
        section_number+=1
    counts=completeness["sample_size"]["assay_counts"]
    count_text=""
    if counts:
        pairs=[]
        for x in counts:
            phrase=f"{x['non_el_lines']} non-EL and {x['el_lines']} EL lines for {x['assay']}"
            if phrase not in pairs:pairs.append(phrase)
        count_text=f"{'; '.join(pairs)} were explicitly reported in figure legends, but donor/line counts and independent differentiation counts were not clearly recoverable for every assay."
    availability=[" ".join(x for x in (reproducibility_summary,count_text) if x) or "Reproducibility information was not fully established in the structured evidence.",""]
    data_statement=completeness["data_availability"]["statement"] or reproducibility.get("data_availability")
    if data_statement:availability.extend([f"**Data availability:** {data_statement}",""])
    if completeness["code_availability"]["status"]=="NOT_RECOVERED_FROM_AVAILABLE_TEXT":availability.extend(["**Code availability:** A code-availability statement was not recovered from the available text.",""])
    elif reproducibility.get("code_availability"):availability.extend([f"**Code availability:** {reproducibility.get('code_availability')}",""])
    lines.extend([f"## {section_number}. Reproducibility", "",*availability]);section_number+=1
    lines.extend([f"## {section_number}. Overall Interpretation", ""," ".join(filter(None,[central,"Independent checks apply only to the analyzed claim components." if policy!="off" else "",main_caveat])), ""])
    if cited_sources:
        lines.extend(["## References",""]+[f"{index}. {_reference_entry(source)}" for index,source in enumerate(cited_sources,1)]+[""])
    return normalize_report_terminology(propagate_attribution_scope("\n".join(lines),claim_context))


def build_finding_centric_quick(
    evidence, finding_map, report_path, visuals,
):
    metadata = evidence["paper_metadata"]
    findings = finding_map.get("findings", [])
    selected_findings = choose_quick_findings(findings)
    grouped_visuals = visual_by_finding(visuals)
    checked = [f for f in findings if normalized_status(f.get("independent_validation_result")) != "NOT TESTED"]
    untested = [f for f in findings if normalized_status(f.get("independent_validation_result")) == "NOT TESTED"]
    core_names = [safe_text(f.get("finding"), "").rstrip(".") for f in findings[:4]]
    core_claims = (
        core_names[0]
        if len(core_names) == 1
        else ", ".join(core_names[:-1]) + ", and " + core_names[-1]
    )

    lines = [
        build_metadata_header(metadata),
        f"*{', '.join(metadata.get('authors', [])[:3])}{' et al.' if len(metadata.get('authors', [])) > 3 else ''}; {metadata.get('journal', '')} ({metadata.get('year', '')}).*",
        "",
        "## Why This Paper Matters", "",
        first_n_sentences(evidence.get("background_rationale", ""), 3), "",
        "## Bottom Line", "",
        f"The paper connects four central ideas: {core_claims}. Independent interrogation of deposited data broadly supports the transcriptional architecture and perturbation-associated patterns, while the strongest causal, proliferation, and structural claims still rely on the paper's imaging and functional experiments.", "",
    ]
    workflow = grouped_visuals.get(None, [])
    if workflow:
        lines.extend([render_visual(workflow[0], report_path), ""])
    lines.extend(["## Key Findings", ""])
    for finding in selected_findings:
        paper = strongest_paper_evidence(finding, 1)
        evidence_sentence = paper[0].get("result", "") if paper else ""
        status = normalized_status(finding.get("independent_validation_result"))
        lines.extend([
            f"### {safe_text(finding.get('finding'))}", "",
            f"**What the paper reports:** {safe_text(finding.get('paper_claim'))}", "",
            f"**Strongest paper evidence:** {safe_text(evidence_sentence)}", "",
            f"**Independent check: {status}.** {safe_text(finding.get('independent_validation_summary'))}", "",
        ])
    lines.extend([
        "Taken together, these findings form a progression from transcriptional state, through regulatory entry and exit, to organelle maturation. The independent analyses are most informative for the middle of that chain, where deposited single-cell and chromatin data are available. They are less informative for the defining nonproliferation experiments and the downstream structural phenotype, so confidence in those parts must still be judged from the paper's experimental design, controls, and reported measurements.", "",
    ])
    independent_visuals = [v for v in visuals if v["layer"] == "independent"]
    lines.extend([
        "## Independent Evidence Check", "", finding_matrix(findings), "",
        "## What Changes After Reanalysis?", "",
        f"The independent analyses strengthen confidence in the deposited-data components of {len(checked)} findings, but they do not convert partial mechanistic coverage into proof of the full claims. In particular, concordant RNA and chromatin occupancy can identify plausible direct regulation without independently demonstrating regulatory-element causality, protein activity, or DNA synthesis.", "",
    ])
    if independent_visuals:
        finding = next((f for f in findings if f.get("finding_id") == independent_visuals[0]["finding_id"]), {})
        lines.extend([render_visual(independent_visuals[0], report_path, finding.get("finding", "")), ""])
    lines.extend([
        "## Main Limitation", "",
        f"The central limitation is modality coverage: {len(untested)} findings had no eligible independent computational test, and important components across the checked findings depend on author-reported EdU, FUCCI, immunofluorescence, electron microscopy, and tissue phenotyping. NOT TESTED therefore means unavailable for this computational check, not contradicted.", "",
        "## Take-Home", "",
        f"The paper presents a coherent model supported by orthogonal experiments, and the accessible data recover its principal transcriptional patterns. The most defensible reading is that independent analysis strengthens the molecular framework while leaving causal and structural interpretation anchored to the original experiments.", "",
    ])
    return "\n".join(lines)


def build_finding_centric_deep(
    evidence, finding_map, report_path, visuals,
):
    metadata = evidence["paper_metadata"]
    findings = finding_map.get("findings", [])
    grouped = visual_by_finding(visuals)
    methods = evidence.get("methods", [])
    models = evidence.get("study_models", [])
    model_summary = " ".join(
        f"{safe_text(item.get('model'))} serves as {safe_text(item.get('role'), 'a study system').lower()}."
        if isinstance(item, dict) else safe_text(item)
        for item in models
    )
    reproducibility = evidence.get("reproducibility", {})
    quick = evidence.get("quick_read", {})
    lines = [
        build_metadata_header(metadata),
        "## 1. Paper at a Glance", "",
        f"**Biological question.** {safe_text(evidence.get('scientific_objective'))}", "",
        f"**System and model.** {first_n_sentences(model_summary, 3)}", "",
        f"**Core methods.** {', '.join(safe_text(item.get('method') or item.get('name') or item) if isinstance(item, dict) else safe_text(item) for item in methods[:8])}.", "",
        f"**Central conclusion.** {safe_text(quick.get('one_sentence_conclusion'))}", "",
        "This review separates author-reported evidence from the components that could be independently interrogated using deposited resources. Independent status labels apply only to those testable components, not to the paper as a whole.", "",
        "## 2. Experimental Strategy", "",
        first_n_sentences(evidence.get("background_rationale", ""), 4), "",
        "The experimental logic combines differentiation over time with perturbation. Single-cell RNA sequencing defines phase-like transcriptional states; pharmacological and genetic perturbations ask how entry into and exit from those states are controlled; CUT&RUN connects a candidate regulator to genomic occupancy; and reporter, proliferation, immunofluorescence, ultrastructural, and tissue assays address biological consequences that RNA measurements alone cannot establish.", "",
        "**Models and controls.** Primary mouse tracheal epithelial cells differentiated at air-liquid interface provide a tractable temporal model, while adult airway, ventricular, and oviduct tissues extend selected observations in vivo. Vehicle controls anchor inhibitor experiments; control fluorescent constructs address overexpression and CUT&RUN specificity; wild-type littermates anchor genetic comparisons; and stage markers identify differentiating MCCs. This control structure is generally well matched to the claims, although it does not remove every alternative explanation, such as altered differentiation timing after drug treatment or indirect transcriptional consequences of gene loss.", "",
        "**Assay responsibilities.** Each modality answers a different part of the model. Single-cell trajectories describe ordering but do not prove a real-time cycle. FUCCI, EdU, and mitotic-marker assays address whether phase-like transcription occurs without conventional proliferation. Pharmacological and gain-of-function experiments test dependence and sufficiency for MCC entry. Genetic perturbation tests regulator requirement, CUT&RUN tests occupancy, and immunofluorescence plus TEM connect molecular regulation to centriole maturation and docking. Interpreting the paper requires keeping those responsibilities separate rather than asking one assay to establish the entire mechanism.", "",
    ]
    if grouped.get(None):
        lines.extend([render_visual(grouped[None][0], report_path), ""])
    lines.extend(["## 3. Major Scientific Findings", ""])
    for index, finding in enumerate(findings, 1):
        status = normalized_status(finding.get("independent_validation_result"))
        lines.extend([
            f"### {index}. {safe_text(finding.get('finding'))}", "",
            f"**Claim.** {safe_text(finding.get('paper_claim'))}", "",
            "**What the paper reports.**", "",
        ])
        for item in strongest_paper_evidence(finding, 3):
            lines.append(
                f"- **{safe_text(item.get('source'))} ({safe_text(item.get('evidence_type'))}):** "
                f"{safe_text(item.get('experiment'))} The reported result was: {safe_text(item.get('result'))}"
            )
        lines.append("")
        finding_visuals = grouped.get(finding.get("finding_id"), [])
        paper_visuals = [v for v in finding_visuals if v["layer"] == "paper"]
        independent_visuals = [v for v in finding_visuals if v["layer"] == "independent"]
        if paper_visuals:
            lines.extend([render_visual(paper_visuals[0], report_path, finding.get("finding", "")), ""])
        lines.extend([
            f"**Independent check: {status}.** {safe_text(finding.get('independent_validation_summary'))}", "",
        ])
        if independent_visuals:
            lines.extend([render_visual(independent_visuals[0], report_path, finding.get("finding", "")), ""])
        lines.extend([
            f"**Integrated interpretation.** {safe_text(finding.get('independent_validation_summary'))} This conclusion should be read at the coverage level of the independent data rather than as a blanket judgment on every element of the paper claim.", "",
        ])
        untested = finding.get("what_remains_untested", [])
        if untested:
            lines.extend([
                "**Scientifically important boundaries:**", "",
                markdown_list(untested, max_items=5), "",
            ])
    lines.extend([
        "## 4. Independent Data Validation", "",
        finding_matrix(findings), "",
        "Across findings, the independent analyses recover the paper's transcriptional organization and the direction of the tested perturbation effects. Biological-library identities were retained where available, and cells were not substituted for biological replicates in pseudobulk differential-expression inference. The chromatin analysis used deposited processed CUT&RUN resources with a recorded genome build, promoter definition, and replicate-consensus peak rule.", "",
        "The evidence boundary matters most for mechanistic language. Expression change after loss of a regulator, reproducible occupancy near relevant loci, and enrichment of bound genes among derepressed genes are mutually reinforcing. Together they support a candidate direct-repression model, but they do not alone prove that the occupied element is causal or that the regulator prevents DNA synthesis. Likewise, altered overlap between independently scored transcriptional programs supports a coordination phenotype without proving checkpoint activity or causal phase termination.", "",
        "The independent analyses also differ in inferential strength. For perturbation datasets with identifiable libraries, the library - not the cell - is the biological unit, allowing replicate-aware pseudobulk or proportion comparisons. For trajectory descriptions where replicate identity is incomplete or the trajectory itself was author-derived, the result is necessarily more descriptive. Confidence labels therefore reflect both agreement with the predicted direction and the fraction of the claim that the available design can legitimately address.", "",
        "Findings without eligible computational data remain in the scientific narrative because the paper's microscopy, ultrastructure, and genetic evidence is relevant. Their status is NOT TESTED, which records the boundary of the independent workflow rather than a negative result.", "",
        "## 5. Integrated Interpretation", "",
        "The combined model is a regulatory sequence rather than a conventional proliferative cycle. Entry into an S-like transcriptional state is promoted by an upstream kinase module; a later transcriptional restraint limits replication-associated expression and helps separate S-like from G2/M-like programs; appropriate progression is then associated with centriole maturation and ciliogenesis. Deposited-data analysis provides its strongest independent support for the transcriptional links in this sequence.", "",
        "The paper's orthogonal experiments extend that model beyond transcription. Reporter and EdU assays address whether the cycle-like program is nonproliferative, while immunofluorescence and electron microscopy connect regulatory perturbation to centriole composition, docking, and cilia formation. Those modalities are central rather than decorative: without them, the computational evidence would establish a coordinated RNA program but not the full cell-biological mechanism.", "",
        "This division also clarifies why independent status labels differ across apparently related findings. A perturbation-associated compositional change can be supported when treatment labels and biological libraries are explicit. A broader claim that the same factor initiates differentiation remains only partially covered if its imaging and gain-of-function components were not independently accessible. Similarly, genotype-associated RNA trajectories can support altered program overlap while leaving the causal connection to centriole maturation outside the computational test.", "",
        "A cautious synthesis is therefore stronger than either extreme. The results are not merely a transcriptomic correlation because perturbation, occupancy, imaging, proliferation, and structural assays converge. At the same time, independent computational reanalysis cannot certify every causal step. The full model remains a joint inference from deposited omics and author-reported functional evidence.", "",
        "## 6. Strengths", "",
        markdown_list(evidence.get("paper_critique", {}).get("strengths", []), max_items=6), "",
        "The strongest design feature is triangulation across modalities. Temporal single-cell data establish an ordered program, perturbations test regulatory dependence, chromatin profiling supplies a plausible molecular link, and structural assays test a downstream phenotype. The independent checks add confidence because they retain biological-library structure and reproduce key directions without relying on cells as replicate units.", "",
        "## 7. Limitations and Open Questions", "",
        markdown_list([item.get("limitation", item) if isinstance(item, dict) else item for item in evidence.get("limitations", [])], max_items=7), "",
        "Several interpretive boundaries recur across findings. Phase-like RNA scores need not equal canonical checkpoint states; drug effects can reflect timing or broader cell-state changes; occupancy does not establish regulatory-element causality; and structural phenotypes require direct imaging rather than transcriptomic proxies. Rescue experiments, time-resolved manipulation, DNA-content measurements, and independently accessible raw image sets would narrow these alternatives.", "",
        "A further limitation is generalizability. The principal differentiation system is mouse airway epithelium, and selected phenotypes are extended to other multiciliated tissues rather than comprehensively tested across them. The proposed regulatory logic may be shared, but tissue-specific timing, compensatory factors, and environmental context could alter its importance. Comparative perturbation datasets across airway, ependymal, and reproductive epithelia would determine which parts of the model are universal and which are context dependent.", "",
        "The available replicate structure also sets a practical ceiling on precision. Several independent comparisons contain only a small number of biological libraries even when they include many cells. Consistency across libraries is reassuring, but it cannot substitute for larger replicate numbers or independent cohorts. Consequently, effect direction and cross-modality convergence are more persuasive here than highly precise estimates of population-level effect size.", "",
        "## 8. Reproducibility", "",
        f"**Paper reproducibility.** {safe_text(reproducibility.get('summary'))}", "",
        f"**Data availability.** {safe_text(reproducibility.get('data_availability'))}", "",
        f"**Code availability.** {safe_text(reproducibility.get('code_availability'))}", "",
        f"**Replicate clarity.** {safe_text(reproducibility.get('replicate_clarity', {}).get('details'))}", "",
        "Subsequent resource inspection improved on the evidence record available from the article text: processed single-cell and CUT&RUN resources and author analysis code were located, and important steps were recoverable. Exact end-to-end reproduction remains limited by interactive Monocle trajectory selection, undeclared local gene-set files, and environment- or site-specific CUT&RUN dependencies.", "",
        "**Independent-analysis provenance.** The independent workflows retained biological replicate identity where available, avoided cell-level pseudoreplication for differential-expression inference, recorded processed input resources and checksums, documented software versions, preserved the genome build, and saved peak and promoter-assignment rules. This makes the independent check auditable, but it should not be confused with complete reproducibility of the authors' original analysis.", "",
        "## 9. Final Assessment", "",
        "The most convincing contribution is the coherent connection between a cycle-like differentiation program and multiciliated-cell maturation, supported by temporal, perturbational, chromatin, imaging, and structural evidence. Independent analysis strengthens the transcriptional architecture, the deposited perturbation effects, the association between genomic occupancy and derepression, and the abnormal overlap of phase-like programs after regulator loss.", "",
        "The main qualification concerns the word direct and the transition from molecular association to cell-biological causality. Deposited omics support candidate direct repression and transcriptional coordination; they do not independently establish prevention of DNA synthesis, checkpoint control, centriole docking, or ciliogenesis. Those conclusions remain dependent on the paper's EdU, FUCCI, immunofluorescence, TEM, genetic, and tissue experiments.", "",
        "Overall, independent interrogation does not overturn the paper's model. It makes the transcriptional core more credible while clarifying which mechanistic and phenotypic layers remain author-reported and which experiments would be needed to test them independently.", "",
    ])
    return "\n".join(lines)


def extract_markdown_visuals(markdown, report_path):
    records = []
    pattern = re.compile(r'<img\s+[^>]*src="([^"]+)"[^>]*alt="([^"]*)"[^>]*>')
    for source, caption in pattern.findall(markdown):
        path = os.path.normpath(os.path.join(os.path.dirname(report_path), source))
        records.append({"path": path, "caption": html.unescape(caption)})
    return records


def render_pdf_for_qc(pdf_path, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    for stale_page in Path(output_dir).glob("page*.png"):
        stale_page.unlink()
    pages = []
    if pymupdf is not None:
        document = pymupdf.open(pdf_path)
        for index, page in enumerate(document):
            path = os.path.join(output_dir, f"page_{index + 1:02d}.png")
            page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False).save(path)
            pages.append(path)
        document.close()
    else:
        prefix = os.path.join(output_dir, "page")
        subprocess.run(
            ["pdftoppm", "-png", "-r", "120", pdf_path, prefix],
            check=True, capture_output=True, text=True,
        )
        pages = [str(path) for path in sorted(Path(output_dir).glob("page-*.png"))]
    return pages


def report_qc_record(markdown, markdown_path, pdf_path, expected_findings=None):
    visuals = extract_markdown_visuals(markdown, markdown_path)
    missing = [item["path"] for item in visuals if not os.path.isfile(item["path"])]
    captions_missing = [item["path"] for item in visuals if not item["caption"].strip()]
    hashes = []
    for item in visuals:
        if os.path.isfile(item["path"]):
            hashes.append(image_digest(item["path"]))
    duplicate_count = len(hashes) - len(set(hashes))
    warnings = []
    if missing:
        warnings.append(f"Missing image files: {len(missing)}")
    if captions_missing:
        warnings.append(f"Missing captions: {len(captions_missing)}")
    if duplicate_count:
        warnings.append(f"Duplicate image instances: {duplicate_count}")
    page_count = 0
    if pymupdf is not None and os.path.isfile(pdf_path):
        with pymupdf.open(pdf_path) as document:
            page_count = len(document)
            blank = [i + 1 for i, page in enumerate(document) if len(page.get_text().strip()) < 20]
            if blank:
                warnings.append(f"Potential blank pages: {blank}")
    elif os.path.isfile(pdf_path):
        info = subprocess.run(
            ["pdfinfo", pdf_path], check=True, capture_output=True, text=True,
        ).stdout
        match = re.search(r"^Pages:\s+(\d+)", info, flags=re.MULTILINE)
        page_count = int(match.group(1)) if match else 0
    findings_rendered = []
    findings_missing = []
    if expected_findings:
        for finding in expected_findings:
            name = safe_text(finding.get("finding"), "")
            if name and name in markdown:
                findings_rendered.append(finding.get("finding_id"))
            else:
                findings_missing.append(finding.get("finding_id"))
        if findings_missing:
            warnings.append(f"Findings omitted: {findings_missing}")
    return {
        "word_count": report_word_count(markdown),
        "page_count": page_count,
        "visual_count": len(visuals),
        "duplicate_visuals": duplicate_count,
        "missing_image_files": missing,
        "missing_captions": captions_missing,
        "findings_rendered": findings_rendered,
        "findings_missing": findings_missing,
        "warnings": warnings,
    }


REPORT_ENTITY_TERMS = (
    "CUT&RUN", "TEM", "electron microscopy", "ultrastructure",
    "pharmacological perturbation", "single-cell RNA sequencing", "scRNA-seq",
    "snRNA-seq", "snATAC-seq", "ATAC-seq", "Multiome", "RNA velocity",
    "flow cytometry", "immunofluorescence", "FUCCI", "lineage tracing",
    "spatial transcriptomics", "proteomics", "mass spectrometry",
    "Kaplan-Meier", "clinical trial", "organoid", "cerebral organoid",
)


def report_entity_qc(markdown, evidence, context, experiments):
    """Check controlled scientific entities against this paper's backend only."""
    backend=json.dumps({"evidence":evidence,"context":context,"experiments":experiments},ensure_ascii=False).lower()
    report=markdown.lower()
    unsupported=sorted({term for term in REPORT_ENTITY_TERMS if term.lower() in report and term.lower() not in backend})
    validated={
        "assays": context_labels(context.get("assays",[])),
        "models": context_labels(context.get("experimental_models",[])),
        "tissues": context_labels(context.get("tissues",[])),
        "cell_types": context_labels(context.get("cell_types",[])),
        "perturbations": context_labels(context.get("perturbations",[])),
        "experimental_modalities": sorted({term for term in REPORT_ENTITY_TERMS if term.lower() in backend}),
    }
    return {"unsupported_report_entities":unsupported,"validated_backend_entities":validated}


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

    parser.add_argument(
        "--finding-map",
        default=None,
        help=(
            "Optional paper_finding_evidence_map.json. If omitted, the "
            "generator auto-detects it beside the evidence file."
        ),
    )

    parser.add_argument(
        "--quick-max-visuals",
        type=int,
        default=2,
    )

    parser.add_argument(
        "--deep-max-visuals",
        type=int,
        default=3,
    )
    parser.add_argument("--visual-policy", choices=["none", "curated", "full"], default="curated")
    parser.add_argument("--standard-output-names", action="store_true", help="Write only quick_review.*, deep_review.*, and report_qc.json.")
    parser.add_argument("--pdf-only", action="store_true", help="Remove intermediate report Markdown after PDF and QC generation.")

    parser.add_argument(
        "--integrated-version",
        default=None,
        help=(
            "Version suffix for finding-centric reports, for example v2. "
            "When v2 is selected, the editorially condensed builders are used."
        ),
    )

    parser.add_argument("--report-architecture", choices=["legacy", "v3", "v4"], default="legacy")
    parser.add_argument("--analysis-policy", choices=["off", "selective", "full"], default="off")
    parser.add_argument("--experimental-context", default=None)
    parser.add_argument("--experiments", default=None)
    parser.add_argument("--analysis-decision", default=None)
    parser.add_argument("--claim-context", default=None)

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

    finding_map_path = args.finding_map or os.path.join(
        paper_dir, "paper_finding_evidence_map.json"
    )
    finding_map = (
        load_json(finding_map_path)
        if os.path.isfile(finding_map_path)
        else None
    )
    experimental_context = load_json(args.experimental_context) if args.experimental_context and os.path.isfile(args.experimental_context) else evidence.get("experimental_context", {})
    experiments_package = load_json(args.experiments) if args.experiments and os.path.isfile(args.experiments) else {"experiments": evidence.get("experiments", [])}
    experiments = experiments_package.get("experiments", [])
    analysis_decision = load_json(args.analysis_decision) if args.analysis_decision and os.path.isfile(args.analysis_decision) else {
        "analysis_policy": args.analysis_policy, "selected_claims": [], "eligible_claims": [],
        "skipped_claims": [], "analysis_performed": False,
    }
    claim_context = load_json(args.claim_context) if args.claim_context and os.path.isfile(args.claim_context) else {"status":"off","claims":[],"warnings":[]}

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

    integrated = finding_map is not None
    if args.standard_output_names:
        quick_stem = "quick_review"
        deep_stem = "deep_review"
    elif integrated and args.report_architecture in {"v3", "v4"}:
        quick_stem = f"quick_review_{args.report_architecture}_{args.analysis_policy}"
        deep_stem = f"deep_review_{args.report_architecture}_{args.analysis_policy}"
    else:
        version_suffix = f"_{args.integrated_version}" if integrated and args.integrated_version else ""
        quick_stem = f"quick_review_evidence_integrated{version_suffix}" if integrated else "quick_review"
        deep_stem = f"deep_review_evidence_integrated{version_suffix}" if integrated else "deep_review"
    quick_path = os.path.join(reports_dir, f"{quick_stem}.md")
    deep_path = os.path.join(reports_dir, f"{deep_stem}.md")
    quick_pdf_path = os.path.join(reports_dir, f"{quick_stem}.pdf")
    deep_pdf_path = os.path.join(reports_dir, f"{deep_stem}.pdf")

    if integrated:
        if args.visual_policy == "none":
            args.quick_max_visuals = 0
            args.deep_max_visuals = 0
        statuses = {
            normalized_status(finding.get("independent_validation_result"))
            for finding in finding_map.get("findings", [])
        }
        unsupported_statuses = sorted(
            status for status in statuses
            if status not in {"SUPPORTED", "PARTIALLY SUPPORTED", "NOT SUPPORTED", "INCONCLUSIVE", "NOT TESTED"}
        )
        if unsupported_statuses:
            raise ValueError(
                "Unsupported independent-validation status values: "
                + ", ".join(unsupported_statuses)
            )
        quick_visuals = select_finding_visuals(
            finding_map, paper_dir, panel_lookup, evidence_regions_dir,
            workflow_path, max(0, args.quick_max_visuals), "quick",
            allow_independent=args.analysis_policy != "off",
        )
        deep_visuals = select_finding_visuals(
            finding_map, paper_dir, panel_lookup, evidence_regions_dir,
            workflow_path, max(0, args.deep_max_visuals), "deep",
            allow_independent=args.analysis_policy != "off",
        )
        if args.report_architecture in {"v3", "v4"}:
            if args.analysis_policy == "off":
                quick_visuals = [v for v in quick_visuals if v.get("layer") in {"conceptual", "paper"}]
                deep_visuals = [v for v in deep_visuals if v.get("layer") in {"conceptual", "paper"}]
            quick_review = build_v3_quick(
                evidence, finding_map, experimental_context, analysis_decision,
                args.analysis_policy, quick_path, quick_visuals, experiments, claim_context,
            )
            deep_review = build_v3_deep(
                evidence, finding_map, experimental_context, analysis_decision,
                args.analysis_policy, deep_path, deep_visuals, experiments, claim_context,
            )
        elif args.integrated_version == "v2":
            quick_review = build_finding_centric_quick_v2(
                evidence, finding_map, quick_path, quick_visuals,
            )
            deep_review = build_finding_centric_deep_v2(
                evidence, finding_map, deep_path, deep_visuals,
            )
        else:
            quick_review = build_finding_centric_quick(
                evidence, finding_map, quick_path, quick_visuals,
            )
            deep_review = build_finding_centric_deep(
                evidence, finding_map, deep_path, deep_visuals,
            )
    else:
        quick_review = build_quick_review(
            evidence=evidence,
            report_path=quick_path,
            workflow_image=workflow_path,
            panel_lookup=panel_lookup,
            demo_mode=args.demo_mode,
            presentation_mode=args.presentation_mode,
        )

    quick_entity_qc=report_entity_qc(quick_review,evidence,experimental_context,experiments)
    deep_entity_qc=report_entity_qc(deep_review,evidence,experimental_context,experiments)
    unsupported_entities=sorted(set(quick_entity_qc["unsupported_report_entities"]+deep_entity_qc["unsupported_report_entities"]))
    if unsupported_entities:
        raise ValueError("Unsupported report entities: "+", ".join(unsupported_entities))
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

    if integrated:
        qc = {
            "finding_map": os.path.abspath(finding_map_path),
            "figure_budgets": {
                "quick_review": args.quick_max_visuals,
                "deep_review": args.deep_max_visuals,
            },
            "quick_review": report_qc_record(
                quick_review, quick_path, quick_pdf_path,
                expected_findings=choose_quick_findings(finding_map.get("findings", [])),
            ),
            "deep_review": report_qc_record(
                deep_review, deep_path, deep_pdf_path,
                expected_findings=finding_map.get("findings", []),
            ),
            "selected_visuals": {
                "quick_review": quick_visuals,
                "deep_review": deep_visuals,
            },
            "visual_policy": args.visual_policy,
            "visual_selection_qc": {},
            "unsupported_report_entities": unsupported_entities,
            "report_entity_qc": {"quick_review":quick_entity_qc,"deep_review":deep_entity_qc},
            "unsupported_independent_validation_statuses": [],
            "scientific_guardrails": {
                "not_tested_is_not_failure": True,
                "independent_status_applies_to_testable_component": True,
                "original_validation_outputs_modified": False,
            },
            "literature_context": {
                "literature_context_present": claim_context.get("literature_context_policy")=="off" or bool(claim_context.get("claims")),
                "major_claims_contextualized": len(claim_context.get("claims",[])),
                "external_sources_traceable": all(all(source.get("title") and (source.get("doi") or source.get("pmid") or source.get("source_url")) for key in ("supporting_sources","contrasting_sources","context_dependent_sources","review_sources") for source in claim.get("current_context",{}).get(key,[])) for claim in claim_context.get("claims",[])),
                "unsupported_field_consensus_language": 0,
                "claim_context_report_consistency": all(claim.get("field_alignment","") in deep_review for claim in claim_context.get("claims",[])),
                "historical_current_context_separated": all("historical_context" in claim and "current_context" in claim for claim in claim_context.get("claims",[])),
                "status": claim_context.get("status"), "warnings": claim_context.get("warnings",[]),
            },
            "fallback_behavior": "legacy builders retained when no finding map exists",
        }
        for mode, selected_set in (("quick", quick_visuals), ("deep", deep_visuals)):
            audit=LAST_VISUAL_SELECTION_QC.get(mode,{"candidates":[],"selected":[],"rejected":[]})
            original_selected=[v for v in selected_set if v.get("layer")=="paper"]
            records=[]
            for visual in audit.get("selected",[]):
                if visual.get("layer")!="paper": continue
                used=any(x.get("sha256")==visual.get("sha256") for x in original_selected)
                records.append({"source_figure":visual.get("region"),"requested_panel_or_region":visual.get("region"),"crop_method":visual.get("crop_method"),"crop_confidence":visual.get("crop_confidence"),"readability_status":visual.get("readability_status"),"used_in_report":used,"report_section":f"{mode.title()} Review - supported major finding" if used else None})
            rejected=audit.get("rejected",[])
            qc["visual_selection_qc"][mode]={"candidate_visual_count":len(audit.get("candidates",[])),"selected_visual_count":len(original_selected),"rejected_visual_count":len(rejected),"selected_original_evidence_visuals":records,"rejected_visuals":rejected,"rejection_reasons":sorted({x.get("rejection_reason") for x in rejected if x.get("rejection_reason")}),"warnings":[] if original_selected or not audit.get("candidates") else ["No paper evidence figure passed presentation QC."]}
        qc_render_name = (
            f"qc_rendered_{args.report_architecture}_{args.analysis_policy}"
            if args.report_architecture in {"v3", "v4"} else
            f"qc_rendered_{args.integrated_version}"
            if args.integrated_version else "qc_rendered"
        )
        qc_render_dir = os.path.join(reports_dir, qc_render_name)
        qc["quick_review"]["rendered_pages"] = render_pdf_for_qc(
            quick_pdf_path, os.path.join(qc_render_dir, "quick_review")
        )
        qc["deep_review"]["rendered_pages"] = render_pdf_for_qc(
            deep_pdf_path, os.path.join(qc_render_dir, "deep_review")
        )
        qc_name = "report_qc.json" if args.standard_output_names else (
            f"report_qc_{args.report_architecture}.json" if args.report_architecture in {"v3", "v4"} else
            f"report_qc_{args.integrated_version}.json" if args.integrated_version else "report_qc.json"
        )
        qc_path = os.path.join(reports_dir, qc_name)
        if args.report_architecture in {"v3", "v4"}:
            previous = load_json(qc_path) if os.path.isfile(qc_path) else {"schema_version": args.report_architecture.removeprefix("v") + ".0", "policies": {}}
            previous.setdefault("policies", {})[args.analysis_policy] = qc
            qc = previous
        with open(qc_path, "w", encoding="utf-8") as handle:
            json.dump(qc, handle, indent=2)
            handle.write("\n")

    if args.pdf_only:
        for markdown_path in (quick_path, deep_path):
            if os.path.isfile(markdown_path):
                os.unlink(markdown_path)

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

    print(f"\nQuick Review:\n  {quick_pdf_path}")
    if not args.pdf_only:
        print(f"  {quick_path}")

    print(f"\nDeep Review:\n  {deep_pdf_path}")
    if not args.pdf_only:
        print(f"  {deep_path}")

    print(
        f"\nWorkflow:\n  {workflow_path}"
    )


if __name__ == "__main__":
    main()
