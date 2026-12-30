"""Génération du rapport final au format PDF (ReportLab).

Convertit le rapport (texte markdown léger : **gras**, puces, séparateurs) en
un document PDF structuré et lisible.
"""

import html
import re
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from .config import DISCLAIMER
from .utils import patient_display_name


def _inline(text: str) -> str:
    """Échappe le XML puis convertit **gras** en balises ReportLab."""
    escaped = html.escape(text, quote=False)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)


def build_report_pdf(report_text: str, patient_info: dict | None = None) -> bytes:
    """Construit le PDF du rapport et retourne ses octets."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        title="Rapport d'orientation clinique préliminaire",
    )

    styles = getSampleStyleSheet()
    title = ParagraphStyle("t", parent=styles["Title"], fontSize=16)
    body = ParagraphStyle(
        "b", parent=styles["BodyText"], fontSize=10.5, leading=15, alignment=TA_JUSTIFY
    )
    heading = ParagraphStyle(
        "h",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=8,
        spaceAfter=4,
        textColor=colors.HexColor("#0b5394"),
    )
    bullet = ParagraphStyle("bul", parent=body, leftIndent=14, bulletIndent=4)
    disclaimer = ParagraphStyle(
        "d", parent=body, fontSize=9, textColor=colors.HexColor("#a00000")
    )

    flow = [Paragraph("Rapport d'orientation clinique préliminaire", title)]
    if patient_info:
        flow.append(Paragraph(_inline(f"**Patient :** {patient_display_name(patient_info)}"), body))
    flow.append(HRFlowable(width="100%", color=colors.grey, spaceBefore=6, spaceAfter=10))

    for raw in report_text.split("\n"):
        line = raw.strip()
        if not line:
            flow.append(Spacer(1, 4))
        elif line.startswith("###"):
            flow.append(Paragraph(_inline(line.lstrip("#").strip()), heading))
        elif re.fullmatch(r"\*\*.+\*\*", line):  # ligne entièrement en gras = titre
            flow.append(Paragraph(_inline(line), heading))
        elif line.startswith(("- ", "* ")):
            flow.append(Paragraph(_inline(line[2:]), bullet, bulletText="•"))
        elif set(line) <= {"-", "—"}:  # séparateur ---
            flow.append(HRFlowable(width="100%", color=colors.grey, spaceBefore=6, spaceAfter=6))
        elif DISCLAIMER in line:
            flow.append(Paragraph(_inline(line), disclaimer))
        else:
            flow.append(Paragraph(_inline(line), body))

    doc.build(flow)
    return buf.getvalue()
