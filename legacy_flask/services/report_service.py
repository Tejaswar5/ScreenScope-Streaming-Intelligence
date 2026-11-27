"""PDF report generation for dataset analytics."""
from __future__ import annotations

from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_analytics_pdf(payload: dict[str, Any]) -> BytesIO:
    """Build a filter-aware PDF report from an AnalyticsService payload."""
    stats = payload["stats"]
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="Netflix Content Intelligence — Dataset Analytics",
        author="Netflix Content Intelligence Portfolio Project",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="SectionRed", parent=styles["Heading2"],
        textColor=colors.HexColor("#E50914"), spaceBefore=10, spaceAfter=7,
    ))
    story = [
        Paragraph("Netflix Content Intelligence", styles["Title"]),
        Paragraph("Dataset analytics report", styles["Heading2"]),
        Spacer(1, 6 * mm),
        Paragraph(
            "This report is calculated from the selected catalog filters. "
            "It describes the supplied CSV snapshot and is not live Netflix platform data.",
            styles["BodyText"],
        ),
        Spacer(1, 5 * mm),
    ]

    kpis = [
        ["Metric", "Value"],
        ["Total titles", f"{stats['total_titles']:,}"],
        ["Movies", f"{stats['movies']:,}"],
        ["TV shows", f"{stats['tv_shows']:,}"],
        ["Genres", f"{stats['total_genres']:,}"],
        ["Countries", f"{stats['total_countries']:,}"],
        ["Average IMDb score", str(stats["average_imdb_score"] if stats["average_imdb_score"] is not None else "N/A")],
        ["Rated titles", f"{stats['rated_titles']:,}"],
    ]
    _append_table(story, kpis, [90 * mm, 75 * mm], dark_header=True)

    sections = [
        ("Top genres", "top_genres", "Title appearances"),
        ("Top countries", "top_countries", "Title appearances"),
        ("IMDb score distribution", "rating_distribution", "Title count"),
        ("Content rating distribution", "content_rating_distribution", "Title count"),
        ("Netflix additions by year", "netflix_additions", "Title count"),
    ]
    for heading, key, count_heading in sections:
        data_payload = payload.get(key) or {"labels": [], "values": []}
        rows = [["Category", count_heading]] + [
            [str(label), str(value)]
            for label, value in zip(data_payload.get("labels", []), data_payload.get("values", []))
        ]
        if len(rows) == 1:
            continue
        story.append(Paragraph(heading, styles["SectionRed"]))
        _append_table(story, rows, [90 * mm, 75 * mm])

    document.build(story)
    buffer.seek(0)
    return buffer


def _append_table(story: list[Any], rows: list[list[str]], widths: list[float], dark_header: bool = False) -> None:
    table = Table(rows, colWidths=widths, repeatRows=1)
    header_color = colors.HexColor("#181818") if dark_header else colors.HexColor("#eeeeee")
    header_text = colors.white if dark_header else colors.HexColor("#222222")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_color),
        ("TEXTCOLOR", (0, 0), (-1, 0), header_text),
        ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#cccccc")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f3f3")]),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(table)
    story.append(Spacer(1, 3 * mm))
