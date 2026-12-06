"""Downloadable analysis report generators (PDF, Markdown, and JSON)."""

from __future__ import annotations

from io import BytesIO
from typing import List
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas import AnalysisOut


def build_markdown_report(analysis: AnalysisOut) -> str:
    """Render a structured Markdown analysis report."""
    lines: List[str] = [
        "# AI Resume Analysis Report",
        "",
        f"- **Analysis ID:** `{analysis.id}`",
        f"- **Resume File:** {analysis.resume_filename or analysis.resume_id}",
        f"- **Target Role:** {analysis.job_title or analysis.job_description_id}"
        + (f" ({analysis.job_company})" if analysis.job_company else ""),
        f"- **Generated At:** {analysis.created_at.isoformat()}",
        "",
        f"## Overall Match Score: {analysis.overall_score:.1f}%",
        "",
        analysis.summary_narrative,
        "",
        "### Score Breakdown",
        f"Formula: `{analysis.score_breakdown.formula_description}`",
        "",
        "| Component | Weight | Raw Score | Weighted Contribution |",
        "|---|---:|---:|---:|",
    ]
    for comp in analysis.score_breakdown.components:
        lines.append(
            f"| {comp.name} | {comp.weight * 100:.0f}% | {comp.raw_score:.1f}% | {comp.weighted_contribution:.1f} |"
        )

    lines.extend(["", "## Matched Skills (With Evidence)"])
    if analysis.matched_skills:
        for item in analysis.matched_skills:
            ev = f" — *{item.evidence_section} (p.{item.evidence_page})*: \"{item.evidence_text}\"" if item.evidence_text else ""
            lines.append(f"- **{item.skill_name}** [{item.requirement_level}, {item.match_method}]{ev}")
    else:
        lines.append("- None detected.")

    lines.extend(["", "## Partially Matched Skills"])
    if analysis.partial_skills:
        for item in analysis.partial_skills:
            lines.append(f"- **{item.skill_name}** [{item.requirement_level}] — {item.explanation}")
    else:
        lines.append("- None.")

    lines.extend(["", "## Missing Skills"])
    if analysis.missing_skills:
        for item in analysis.missing_skills:
            lines.append(f"- **{item.skill_name}** [{item.requirement_level}] — {item.explanation}")
    else:
        lines.append("- None.")

    lines.extend(["", "## Actionable Improvement Suggestions"])
    for idx, sug in enumerate(analysis.improvement_suggestions, start=1):
        lines.append(f"{idx}. **[{sug.priority.upper()}] {sug.title}**")
        lines.append(f"   - *Why:* {sug.rationale}")
        lines.append(f"   - *Next step:* {sug.action_step}")

    lines.extend([
        "",
        "---",
        f"> **Disclaimer:** {analysis.score_breakdown.disclaimer}",
    ])
    return "\n".join(lines)


def build_pdf_report(analysis: AnalysisOut) -> bytes:
    """Render a clean, professional PDF report using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title="AI Resume Analysis Report",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#0F172A"), spaceAfter=6
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle("BodyTextCustom", parent=styles["Normal"], fontSize=9.5, leading=13.5)
    muted_style = ParagraphStyle(
        "Muted", parent=styles["Normal"], fontSize=8.5, leading=12, textColor=colors.HexColor("#475569")
    )

    story = [
        Paragraph("AI-Powered Resume Analysis Report", title_style),
        Paragraph(
            escape(
                f"Resume: {analysis.resume_filename or analysis.resume_id}  |  "
                f"Role: {analysis.job_title or analysis.job_description_id}"
                + (f" ({analysis.job_company})" if analysis.job_company else "")
            ),
            muted_style,
        ),
        Spacer(1, 10),
        Paragraph(f"Overall Match Score: {analysis.overall_score:.1f}%", h2_style),
        Paragraph(escape(analysis.summary_narrative), body_style),
        Spacer(1, 10),
    ]

    table_data = [["Component", "Weight", "Raw Score", "Contribution"]]
    for comp in analysis.score_breakdown.components:
        table_data.append(
            [
                comp.name,
                f"{comp.weight * 100:.0f}%",
                f"{comp.raw_score:.1f}%",
                f"{comp.weighted_contribution:.1f}",
            ]
        )

    score_table = Table(table_data, colWidths=[2.9 * inch, 1.0 * inch, 1.3 * inch, 1.4 * inch])
    score_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(score_table)

    story.append(Paragraph("Matched Skills & Evidence", h2_style))
    if analysis.matched_skills:
        for item in analysis.matched_skills[:20]:
            snippet = f" — \"{item.evidence_text}\"" if item.evidence_text else ""
            loc = f" ({item.evidence_section}, p.{item.evidence_page})" if item.evidence_section else ""
            story.append(
                Paragraph(
                    f"<b>{escape(item.skill_name)}</b> [{escape(item.requirement_level)}]{escape(loc)}{escape(snippet)}",
                    body_style,
                )
            )
            story.append(Spacer(1, 3))
    else:
        story.append(Paragraph("No direct skill matches detected.", body_style))

    story.append(Paragraph("Partially Matched Skills", h2_style))
    if analysis.partial_skills:
        for item in analysis.partial_skills[:15]:
            story.append(
                Paragraph(
                    f"<b>{escape(item.skill_name)}</b> [{escape(item.requirement_level)}]: {escape(item.explanation)}",
                    body_style,
                )
            )
            story.append(Spacer(1, 3))
    else:
        story.append(Paragraph("No partial matches flagged.", body_style))

    story.append(Paragraph("Missing Skills", h2_style))
    if analysis.missing_skills:
        for item in analysis.missing_skills[:20]:
            story.append(
                Paragraph(
                    f"<b>{escape(item.skill_name)}</b> [{escape(item.requirement_level)}]: {escape(item.explanation)}",
                    body_style,
                )
            )
            story.append(Spacer(1, 3))
    else:
        story.append(Paragraph("No missing skills identified.", body_style))

    story.append(Paragraph("Actionable Improvement Suggestions", h2_style))
    for sug in analysis.improvement_suggestions:
        story.append(
            Paragraph(
                f"<b>[{escape(sug.priority.upper())}] {escape(sug.title)}</b>: "
                f"{escape(sug.rationale)} <i>Action:</i> {escape(sug.action_step)}",
                body_style,
            )
        )
        story.append(Spacer(1, 4))

    story.append(Spacer(1, 10))
    story.append(Paragraph(f"<b>Note:</b> {escape(analysis.score_breakdown.disclaimer)}", muted_style))

    doc.build(story)
    return buffer.getvalue()
