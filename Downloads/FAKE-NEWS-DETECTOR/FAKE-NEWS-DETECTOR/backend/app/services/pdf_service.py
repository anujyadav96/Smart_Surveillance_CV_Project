import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

VERDICT_COLORS = {"Likely Real": "#059669", "Likely Fake": "#dc2626", "Inconclusive": "#d97706"}


def build_report(a: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="Fake News Detector - Analysis Report")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=20, textColor=colors.HexColor("#1e1b4b"))
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=13, textColor=colors.HexColor("#3730a3"), spaceBefore=10)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=10, leading=14)
    small = ParagraphStyle("s", parent=body, fontSize=8.5, textColor=colors.HexColor("#475569"))
    verdict = a["prediction"]
    vstyle = ParagraphStyle("v", parent=h1, fontSize=24, textColor=colors.HexColor(VERDICT_COLORS.get(verdict, "#334155")))

    s = [Paragraph("Fake News Detector", h1), Paragraph("AI Analysis Report", ss["Heading3"]), Spacer(1, 6),
         Paragraph(escape(verdict.upper()), vstyle),
         Paragraph(f"Model confidence: <b>{a['confidence']}%</b> (a model score, not the probability that the news is true)", body),
         Spacer(1, 8)]
    meta = [["Analysed on", a["created_at"][:19].replace("T", " ") + " UTC"],
            ["Model", f"{a['model_name']} ({a['model_version']})"],
            ["Input type", a.get("source_type", "text")],
            ["Source URL", a.get("source_url") or "-"],
            ["Sentiment", f"{a['sentiment']['label']} ({a['sentiment']['score']})"]]
    t = Table([[Paragraph(escape(str(k)), body), Paragraph(escape(str(v)), body)] for k, v in meta], colWidths=[40 * mm, 130 * mm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                           ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2ff"))]))
    s += [t, Paragraph("Analysed text", h2)]
    excerpt = (a.get("headline") + ". " if a.get("headline") else "") + a["input_text"]
    s.append(Paragraph(escape(excerpt[:1500] + ("..." if len(excerpt) > 1500 else "")), body))

    s.append(Paragraph("Words that influenced the model", h2))
    if a["keywords"]:
        rows = [["Word", "Pushes toward", "Weight"]] + [[k["word"], k["direction"].title(), str(k["weight"])] for k in a["keywords"]]
        kt = Table(rows, colWidths=[60 * mm, 50 * mm, 40 * mm])
        kt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2ff"))]))
        s.append(kt)
    s.append(Paragraph("Explanation", h2))
    s.append(Paragraph(escape(a["explanation"]), body))

    s.append(Paragraph("Language indicators (heuristic, not used by the model)", h2))
    if a["suspicious_patterns"]:
        for p in a["suspicious_patterns"]:
            s.append(Paragraph(f"&bull; <b>{escape(p['pattern'])}</b> ({p['count']}): {escape(p['description'])}", body))
    else:
        s.append(Paragraph("No suspicious language patterns were detected.", body))

    sv = a["source_verification"]
    s.append(Paragraph("Source verification", h2))
    s.append(Paragraph(f"<b>{escape(sv['status'])}.</b> {escape(sv['detail'])}", body))

    s.append(Paragraph("Independent fact-check", h2))
    fc = a.get("fact_check") or {}
    if fc.get("matches"):
        for m in fc["matches"]:
            s.append(Paragraph(f"&bull; <b>{escape(m['source'])}</b>: rated <b>{escape(m['rating'])}</b> - {escape(m['claim'][:200])}<br/>"
                               f"<font size=8>{escape(m['article_url'])}</font>", body))
    else:
        s.append(Paragraph(escape(fc.get("message") or "No matching fact-check found"), body))

    s += [Spacer(1, 10), Paragraph("Limitations", h2), Paragraph(escape(a["limitations"]), small)]
    doc.build(s)
    return buf.getvalue()
