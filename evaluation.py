from datetime import date
import re
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from interview_agent import extract_score, is_ai_error
from profession_catalog import infer_profession_category

_NAVY = colors.HexColor("#0B1224")
_DEEP_BLUE = colors.HexColor("#1E3A8A")
_BRAND_BLUE = colors.HexColor("#2563EB")
_SKY = colors.HexColor("#0284C7")
_VIOLET = colors.HexColor("#6D28D9")
_EMERALD = colors.HexColor("#059669")
_AMBER = colors.HexColor("#D97706")
_SLATE_DARK = colors.HexColor("#0F172A")
_SLATE_BODY = colors.HexColor("#334155")
_SLATE_MUTED = colors.HexColor("#64748B")
_BORDER = colors.HexColor("#CBD5E1")
_BG_SOFT = colors.HexColor("#F8FAFC")
_BG_BLUE_TINT = colors.HexColor("#EFF6FF")
_BG_GREEN_TINT = colors.HexColor("#ECFDF5")
_BG_AMBER_TINT = colors.HexColor("#FFFBEB")
_BG_VIOLET_TINT = colors.HexColor("#F5F3FF")


def _format_pdf_text(text):
    """Escape XML special characters safely and preserve clean line breaks / bold styling."""
    raw = str(text or "").strip()
    if not raw:
        return "Not provided."
    escaped = escape(raw)
    escaped = re.sub(r"\*\*([^*\n]+?)\*\*", r"<b>\1</b>", escaped)
    lines = []
    for line in escaped.splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            lines.append(f"• {stripped[2:].strip()}")
        elif stripped.startswith("* "):
            lines.append(f"• {stripped[2:].strip()}")
        else:
            lines.append(line)
    return "<br/>".join(lines)


def _parse_overall_sections(overall_analysis):
    """Extract markdown sections from Gemini overall assessment into an ordered dict."""
    text = str(overall_analysis or "").strip()
    if not text or is_ai_error(text):
        return {}
    sections = {}
    current_key = None
    buf = []
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("## "):
            if current_key or buf:
                body = "\n".join(buf).strip()
                if body:
                    sections[current_key or "overall assessment"] = body
            current_key = stripped[3:].strip().casefold()
            buf = []
        else:
            buf.append(raw_line)
    if current_key or buf:
        body = "\n".join(buf).strip()
        if body:
            sections[current_key or "overall assessment"] = body
    return sections


def _normalize_results(results):
    """Accept either (q, a, eval) tuples or dict records and return normalized dicts."""
    normalized = []
    for idx, item in enumerate(results or [], start=1):
        if isinstance(item, dict):
            question = str(item.get("question") or f"Question {idx}").strip()
            answer = str(item.get("answer") or "").strip()
            evaluation = str(item.get("evaluation") or "").strip()
            raw_score = item.get("score")
        else:
            question, answer, evaluation = item
            question = str(question or f"Question {idx}").strip()
            answer = str(answer or "").strip()
            evaluation = str(evaluation or "").strip()
            raw_score = None

        is_skipped = (
            not answer
            or answer.startswith("[Unanswered")
            or "not answered by candidate" in evaluation.casefold()
        )
        score = None
        if not is_skipped and evaluation and not is_ai_error(evaluation):
            score = float(raw_score) if raw_score is not None else extract_score(evaluation)

        normalized.append({
            "index": idx,
            "question": question,
            "answer": answer if answer else "[Unanswered — skipped before completion]",
            "evaluation": evaluation if evaluation else "Evaluation not available.",
            "score": score,
            "answered": not is_skipped,
        })
    return normalized


class _SkilloraNumberedCanvas(canvas.Canvas):
    """Canvas subclass adding branded headers and accurate 'Page X of Y' footers."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(total_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages):
        page_num = self._pageNumber
        width, height = letter
        self.saveState()

        if page_num > 1:
            self.setFont("Helvetica-Bold", 8.5)
            self.setFillColor(_DEEP_BLUE)
            self.drawString(0.65 * inch, height - 0.45 * inch, "SKILLORA AI  ·  INTERVIEW ASSESSMENT REPORT")
            self.setStrokeColor(_BRAND_BLUE)
            self.setLineWidth(0.8)
            self.line(0.65 * inch, height - 0.53 * inch, width - 0.65 * inch, height - 0.53 * inch)

        self.setStrokeColor(_BORDER)
        self.setLineWidth(0.6)
        self.line(0.65 * inch, 0.55 * inch, width - 0.65 * inch, 0.55 * inch)

        self.setFont("Helvetica", 8)
        self.setFillColor(_SLATE_MUTED)
        self.drawString(
            0.65 * inch,
            0.38 * inch,
            f"Skillora AI Assessment  |  Generated {date.today().isoformat()}",
        )
        self.drawRightString(
            width - 0.65 * inch,
            0.38 * inch,
            f"Page {page_num} of {total_pages}",
        )
        self.restoreState()


def _build_score_gauge_drawing(avg_score, answered_count, total_questions):
    """Create a clean horizontal score & completion vector visual from real metrics."""
    drawing = Drawing(468, 66)
    drawing.add(Rect(0, 0, 468, 66, rx=8, ry=8, fillColor=_BG_SOFT, strokeColor=_BORDER, strokeWidth=0.8))

    if avg_score is not None:
        score_label = f"Overall Average Score: {avg_score:.1f} / 10"
        pct = max(0.0, min(1.0, avg_score / 10.0))
        fill_col = _EMERALD if avg_score >= 7.5 else (_BRAND_BLUE if avg_score >= 5.5 else _AMBER)
    else:
        score_label = "Overall Score: Pending Evaluation"
        pct = 0.0
        fill_col = _SLATE_MUTED

    drawing.add(String(14, 46, score_label, fontName="Helvetica-Bold", fontSize=10.5, fillColor=_SLATE_DARK))
    drawing.add(Rect(14, 30, 210, 9, rx=4, ry=4, fillColor=colors.HexColor("#E2E8F0"), strokeWidth=0))
    if pct > 0:
        drawing.add(Rect(14, 30, max(8, 210 * pct), 9, rx=4, ry=4, fillColor=fill_col, strokeWidth=0))
    drawing.add(String(14, 12, f"Scale: 0 to 10 ({int(round(pct * 100))}% readiness)", fontName="Helvetica", fontSize=8.5, fillColor=_SLATE_MUTED))

    comp_pct = (answered_count / max(1, total_questions)) if total_questions else 0.0
    drawing.add(String(248, 46, f"Questions Answered: {answered_count} of {total_questions}", fontName="Helvetica-Bold", fontSize=10.5, fillColor=_SLATE_DARK))
    drawing.add(Rect(248, 30, 204, 9, rx=4, ry=4, fillColor=colors.HexColor("#E2E8F0"), strokeWidth=0))
    if comp_pct > 0:
        drawing.add(Rect(248, 30, max(8, 204 * comp_pct), 9, rx=4, ry=4, fillColor=_SKY, strokeWidth=0))
    drawing.add(String(248, 12, f"Completion rate: {int(round(comp_pct * 100))}%", fontName="Helvetica", fontSize=8.5, fillColor=_SLATE_MUTED))
    return drawing


def _build_question_bar_chart(scored_items):
    """Build a vector bar chart of real per-question scores (0-10)."""
    drawing = Drawing(468, 180)
    chart = VerticalBarChart()
    chart.x = 38
    chart.y = 30
    chart.height = 128
    chart.width = 412
    chart.data = [[item["score"] for item in scored_items]]
    chart.categoryAxis.categoryNames = [f"Q{item['index']}" for item in scored_items]
    chart.categoryAxis.labels.fontName = "Helvetica-Bold"
    chart.categoryAxis.labels.fontSize = 8.5
    chart.categoryAxis.labels.fillColor = _SLATE_DARK
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = 10
    chart.valueAxis.valueStep = 2
    chart.valueAxis.labels.fontName = "Helvetica"
    chart.valueAxis.labels.fontSize = 8
    chart.valueAxis.labels.fillColor = _SLATE_MUTED
    chart.valueAxis.visibleGrid = True
    chart.valueAxis.gridStrokeColor = colors.HexColor("#E2E8F0")
    chart.bars[0].fillColor = _BRAND_BLUE
    chart.bars[0].strokeColor = _DEEP_BLUE
    chart.barSpacing = 4
    drawing.add(String(38, 166, "Per-Question AI Evaluation Scores (0–10)", fontName="Helvetica-Bold", fontSize=10, fillColor=_DEEP_BLUE))
    drawing.add(chart)
    return drawing


def generate_pdf_report(
    candidate,
    results,
    output_path,
    overall_analysis=None,
    session_meta=None,
):
    """Generate a multi-page professional Skillora AI interview assessment PDF."""
    candidate = candidate or {}
    session_meta = session_meta or {}
    normalized = _normalize_results(results)
    sections = _parse_overall_sections(overall_analysis)

    role_name = str(candidate.get("role") or "General Interview").strip()
    category_name = str(
        session_meta.get("profession_category")
        or candidate.get("profession_category")
        or infer_profession_category(role_name)
    ).strip()
    experience_str = str(candidate.get("experience") or "0 years (Fresher)").strip()
    interview_mode = str(
        session_meta.get("interview_mode")
        or (
            "With Resume"
            if str(candidate.get("resume_text") or "").strip()
            and str(candidate.get("resume_name") or "").casefold() != "no resume provided"
            else "Without Resume"
        )
    )
    session_label = str(session_meta.get("session_id") or "Active Session")

    scored_items = [item for item in normalized if item["score"] is not None]
    answered_items = [item for item in normalized if item["answered"]]
    total_questions = int(session_meta.get("total_questions") or len(normalized))
    answered_count = int(session_meta.get("answered_count") or len(answered_items))
    avg_score = (
        round(sum(item["score"] for item in scored_items) / len(scored_items), 1)
        if scored_items
        else session_meta.get("average_score")
    )
    best_score = (
        round(max(item["score"] for item in scored_items), 1)
        if scored_items
        else session_meta.get("best_score")
    )

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.68 * inch,
        bottomMargin=0.72 * inch,
        title=f"Skillora AI Assessment - {role_name}",
        author="Skillora AI",
    )

    base = getSampleStyleSheet()
    banner_title = ParagraphStyle(
        "SkilloraBannerTitle",
        parent=base["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.white,
        spaceAfter=3,
    )
    banner_sub = ParagraphStyle(
        "SkilloraBannerSub",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#BFDBFE"),
    )
    section_h = ParagraphStyle(
        "SkilloraSectionH",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=_DEEP_BLUE,
        spaceBefore=8,
        spaceAfter=6,
    )
    sub_h = ParagraphStyle(
        "SkilloraSubH",
        parent=base["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=_SLATE_DARK,
        spaceBefore=6,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "SkilloraBody",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=9.8,
        leading=14.2,
        textColor=_SLATE_BODY,
        spaceAfter=6,
    )
    meta_label = ParagraphStyle(
        "SkilloraMetaLabel",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=_SLATE_MUTED,
    )
    meta_val = ParagraphStyle(
        "SkilloraMetaVal",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.8,
        leading=12.5,
        textColor=_SLATE_DARK,
    )

    story = []

    # ── PAGE 1: COVER & EXECUTIVE OVERVIEW ──────────────────────────────────
    banner_table = Table(
        [[
            Paragraph("SKILLORA AI", banner_title),
        ], [
            Paragraph(
                f"Interview Assessment Report  ·  {_format_pdf_text(role_name)}  ·  {date.today().isoformat()}",
                banner_sub,
            ),
        ]],
        colWidths=[6.9 * inch],
    )
    banner_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), _NAVY),
        ("LEFTPADDING", (0, 0), (-1, -1), 16),
        ("RIGHTPADDING", (0, 0), (-1, -1), 16),
        ("TOPPADDING", (0, 0), (0, 0), 14),
        ("BOTTOMPADDING", (0, 1), (0, 1), 14),
        ("LINEBELOW", (0, 1), (0, 1), 3, _BRAND_BLUE),
    ]))
    story.append(banner_table)
    story.append(Spacer(1, 14))

    # Candidate Metadata Grid
    meta_rows = [
        [
            Paragraph("CANDIDATE NAME", meta_label),
            Paragraph("ACCOUNT EMAIL", meta_label),
            Paragraph("PROFESSION CATEGORY", meta_label),
        ],
        [
            Paragraph(_format_pdf_text(candidate.get("name", "N/A")), meta_val),
            Paragraph(_format_pdf_text(candidate.get("email", "N/A")), meta_val),
            Paragraph(_format_pdf_text(category_name), meta_val),
        ],
        [
            Paragraph("TARGET ROLE", meta_label),
            Paragraph("EXPERIENCE LEVEL", meta_label),
            Paragraph("MODE & SESSION", meta_label),
        ],
        [
            Paragraph(_format_pdf_text(role_name), meta_val),
            Paragraph(_format_pdf_text(experience_str), meta_val),
            Paragraph(_format_pdf_text(f"{interview_mode} (#{session_label})"), meta_val),
        ],
    ]
    meta_table = Table(meta_rows, colWidths=[2.3 * inch, 2.3 * inch, 2.3 * inch])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), _BG_SOFT),
        ("BOX", (0, 0), (-1, -1), 0.8, _BORDER),
        ("LINEBELOW", (0, 1), (-1, 1), 0.5, _BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 12))

    # Real Score Visual Gauge
    story.append(_build_score_gauge_drawing(avg_score, answered_count, total_questions))
    story.append(Spacer(1, 10))

    # KPI Summary Table
    kpi_rows = [
        [
            Paragraph("ANSWERED", meta_label),
            Paragraph("AVERAGE SCORE", meta_label),
            Paragraph("HIGHEST SCORE", meta_label),
            Paragraph("SCORED RESPONSES", meta_label),
        ],
        [
            Paragraph(f"{answered_count} / {total_questions}", meta_val),
            Paragraph(f"{avg_score:.1f} / 10" if avg_score is not None else "Unscored", meta_val),
            Paragraph(f"{best_score:.1f} / 10" if best_score is not None else "—", meta_val),
            Paragraph(str(len(scored_items)), meta_val),
        ],
    ]
    kpi_table = Table(kpi_rows, colWidths=[1.725 * inch] * 4)
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), _BG_BLUE_TINT),
        ("BOX", (0, 0), (-1, -1), 0.8, _BRAND_BLUE),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFDBFE")),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 12))

    exec_summary = sections.get("overall assessment")
    if exec_summary:
        story.append(Paragraph("Overall AI Interview Review", section_h))
        story.append(Paragraph(_format_pdf_text(exec_summary), body_style))

    # ── PAGE 2: PERFORMANCE ANALYSIS ────────────────────────────────────────
    structure_text = sections.get("answer structure and clarity")
    role_prep_text = sections.get("role-focused preparation")
    if scored_items or structure_text or role_prep_text:
        story.append(PageBreak())
        story.append(Paragraph("Performance Analysis", section_h))

        if scored_items:
            story.append(_build_question_bar_chart(scored_items))
            story.append(Spacer(1, 10))
            low_score = min(item["score"] for item in scored_items)
            perf_rows = [
                [
                    Paragraph("Metric", meta_label),
                    Paragraph("Measured Result", meta_label),
                ],
                [
                    Paragraph("Average Score across Scored Questions", body_style),
                    Paragraph(f"<b>{avg_score:.1f} / 10</b>", body_style),
                ],
                [
                    Paragraph("Highest Individual Question Score", body_style),
                    Paragraph(f"<b>{best_score:.1f} / 10</b>", body_style),
                ],
                [
                    Paragraph("Lowest Individual Question Score", body_style),
                    Paragraph(f"<b>{low_score:.1f} / 10</b>", body_style),
                ],
            ]
            perf_table = Table(perf_rows, colWidths=[4.2 * inch, 2.7 * inch])
            perf_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), _BG_SOFT),
                ("BOX", (0, 0), (-1, -1), 0.7, _BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, _BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(perf_table)
            story.append(Spacer(1, 10))

        if structure_text:
            story.append(Paragraph("Answer Structure & Communication Clarity", sub_h))
            story.append(Paragraph(_format_pdf_text(structure_text), body_style))

        if role_prep_text:
            story.append(Paragraph("Role-Focused Technical & Domain Preparation", sub_h))
            story.append(Paragraph(_format_pdf_text(role_prep_text), body_style))

    # ── PAGE 3: STRENGTHS, IMPROVEMENTS & ACTION PLAN ───────────────────────
    strengths_text = sections.get("strengths to keep using")
    improve_text = sections.get("priority areas to improve")
    plan_text = sections.get("7-day practice plan")
    checklist_text = sections.get("next interview checklist")

    if any((strengths_text, improve_text, plan_text, checklist_text)):
        story.append(PageBreak())
        story.append(Paragraph("Strengths, Improvements & Action Plan", section_h))

        def _callout(title_text, body_text, bg_color, accent_color):
            tbl = Table(
                [[Paragraph(f"<b>{escape(title_text)}</b>", sub_h)], [Paragraph(_format_pdf_text(body_text), body_style)]],
                colWidths=[6.9 * inch],
            )
            tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), bg_color),
                ("LINEBEFORE", (0, 0), (0, -1), 3.5, accent_color),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (0, 0), 8),
                ("BOTTOMPADDING", (0, 1), (0, 1), 8),
            ]))
            return tbl

        if strengths_text:
            story.append(_callout("Key Strengths Observed", strengths_text, _BG_GREEN_TINT, _EMERALD))
            story.append(Spacer(1, 10))
        if improve_text:
            story.append(_callout("Priority Areas for Improvement", improve_text, _BG_AMBER_TINT, _AMBER))
            story.append(Spacer(1, 10))
        if plan_text:
            story.append(_callout("Recommended 7-Day Practice Plan", plan_text, _BG_VIOLET_TINT, _VIOLET))
            story.append(Spacer(1, 10))
        if checklist_text:
            story.append(_callout("Next Interview Checklist", checklist_text, _BG_BLUE_TINT, _BRAND_BLUE))

    # Handle non-standard/unsectioned analysis fallback cleanly
    if overall_analysis and not is_ai_error(overall_analysis) and not sections:
        story.append(PageBreak())
        story.append(Paragraph("Overall AI Interview Review", section_h))
        story.append(Paragraph(_format_pdf_text(overall_analysis), body_style))

    # ── ADDITIONAL PAGES: QUESTION-WISE ASSESSMENT ──────────────────────────
    if normalized:
        story.append(PageBreak())
        story.append(Paragraph("Question-by-Question Assessment", section_h))
        for item in normalized:
            badge_label = (
                f"Score: {item['score']:g}/10"
                if item["score"] is not None
                else ("Evaluated" if item["answered"] else "Skipped")
            )
            q_header = Table(
                [[
                    Paragraph(f"<b>Question {item['index']}</b>", meta_val),
                    Paragraph(f"<b>{escape(badge_label)}</b>", meta_val),
                ]],
                colWidths=[5.4 * inch, 1.5 * inch],
            )
            q_header.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), _BG_BLUE_TINT if item["answered"] else _BG_SOFT),
                ("BOX", (0, 0), (-1, -1), 0.7, _BRAND_BLUE if item["answered"] else _BORDER),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(
                KeepTogether([
                    q_header,
                    Spacer(1, 5),
                    Paragraph(f"<b>Prompt:</b> {_format_pdf_text(item['question'])}", body_style),
                ])
            )
            story.append(Paragraph(f"<b>Candidate Answer:</b><br/>{_format_pdf_text(item['answer'])}", body_style))
            if item["answered"]:
                story.append(Paragraph(f"<b>AI Feedback & Evaluation:</b><br/>{_format_pdf_text(item['evaluation'])}", body_style))
            story.append(Spacer(1, 8))

    doc.build(story, canvasmaker=_SkilloraNumberedCanvas)
