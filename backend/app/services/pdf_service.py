from datetime import datetime
from io import BytesIO
import os
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.config import get_settings
from app.services.report_service import ConsolidatedReportData, SectionSummary


def _register_fonts() -> tuple[str, str]:
    """Registra fonte TrueType com suporte completo a acentuação em português."""
    regular_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    ]
    bold_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    ]

    reg_path = next((p for p in regular_candidates if os.path.exists(p)), None)
    bold_path = next((p for p in bold_candidates if os.path.exists(p)), None)

    if reg_path and bold_path:
        if "DejaVuSans" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("DejaVuSans", reg_path))
        if "DejaVuSans-Bold" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", bold_path))
        return "DejaVuSans", "DejaVuSans-Bold"

    return "Helvetica", "Helvetica-Bold"


def _build_section_table(
    section: SectionSummary,
    font_regular: str,
    font_bold: str,
    body_style: ParagraphStyle,
) -> list:
    elements: list = []

    section_header_style = ParagraphStyle(
        "SectionTitle",
        fontName=font_bold,
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#1B3B5F"),
        spaceBefore=10,
        spaceAfter=4,
    )
    elements.append(Paragraph(section.titulo, section_header_style))

    if not section.registros:
        empty_style = ParagraphStyle(
            "EmptySection",
            fontName=font_regular,
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=6,
        )
        elements.append(
            Paragraph(
                f"Nenhum registro enviado nesta modalidade. "
                f"(Usuários: 0 | Estudos: 0"
                + (" | Horas: 00:00)" if section.include_hours else ")"),
                empty_style,
            )
        )
        return elements

    if section.include_hours:
        headers = ["Nome", "Saiu no campo", "Horas", "Estudos"]
        col_widths = [95 * mm, 32 * mm, 26 * mm, 25 * mm]
        rows = [headers]
        for reg in section.registros:
            rows.append(
                [
                    Paragraph(reg.nome, body_style),
                    "Sim" if reg.saiu_no_campo else "Não",
                    reg.horas or "00:00",
                    str(reg.estudos),
                ]
            )
        rows.append(
            [
                f"Total ({section.total_usuarios} usuário(s))",
                f"{section.total_saiu_no_campo} Sim",
                section.total_horas,
                str(section.total_estudos),
            ]
        )
    else:
        headers = ["Nome", "Saiu no campo", "Estudos"]
        col_widths = [115 * mm, 35 * mm, 28 * mm]
        rows = [headers]
        for reg in section.registros:
            rows.append(
                [
                    Paragraph(reg.nome, body_style),
                    "Sim" if reg.saiu_no_campo else "Não",
                    str(reg.estudos),
                ]
            )
        rows.append(
            [
                f"Total ({section.total_usuarios} usuário(s))",
                f"{section.total_saiu_no_campo} Sim",
                str(section.total_estudos),
            ]
        )

    table = Table(rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("FONTNAME", (0, 0), (-1, 0), font_bold),
        ("FONTSIZE", (0, 0), (-1, 0), 9.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B3B5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTNAME", (0, 1), (-1, -2), font_regular),
        ("FONTSIZE", (0, 1), (-1, -2), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
        ("FONTNAME", (0, -1), (-1, -1), font_bold),
        ("FONTSIZE", (0, -1), (-1, -1), 9.5),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    table.setStyle(TableStyle(style_cmds))
    elements.append(table)
    elements.append(Spacer(1, 6))
    return elements


def generate_consolidated_pdf(data: ConsolidatedReportData) -> bytes:
    """Gera o relatório mensal consolidado em PDF separado por perfil."""
    buffer = BytesIO()
    font_regular, font_bold = _register_fonts()
    settings = get_settings()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Relatório Consolidado - {data.mes} {data.ano}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Title"],
        fontName=font_bold,
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#0F172A"),
        alignment=0,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        fontName=font_regular,
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    body_style = ParagraphStyle(
        "CellBody",
        fontName=font_regular,
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#0F172A"),
    )

    now_local = datetime.now(ZoneInfo(settings.scheduler_timezone)).strftime("%d/%m/%Y às %H:%M")

    story: list = [
        Paragraph("Relatório Consolidado de Serviço de Campo", title_style),
        Paragraph(
            f"Referência: <b>{data.mes} / {data.ano}</b> &nbsp;|&nbsp; Emitido em: {now_local}",
            subtitle_style,
        ),
    ]

    summary_table = Table(
        [
            ["Resumo Geral", "Registros", "Saíram no campo", "Total de Horas", "Total de Estudos"],
            [
                f"{data.mes}/{data.ano}",
                str(data.total_geral_usuarios),
                str(data.total_geral_saiu_no_campo),
                data.total_geral_horas,
                str(data.total_geral_estudos),
            ],
        ],
        colWidths=[38 * mm, 30 * mm, 38 * mm, 36 * mm, 36 * mm],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), font_bold),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 1), (-1, 1), font_bold),
                ("FONTSIZE", (0, 1), (-1, 1), 10),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#EFF6FF")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#94A3B8")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 8))

    for section in data.sections:
        story.extend(_build_section_table(section, font_regular, font_bold, body_style))

    doc.build(story)
    return buffer.getvalue()
