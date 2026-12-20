"""
report_generator.py
-------------------
Creates the downloadable analysis report (PDF and plain text) from the WorkingMemory.
Only skills and rule explanations are written - the resume text itself is NOT included.
"""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from expert_system import fmt_pct

DISCLAIMER = ("SmartHire is an educational rule-based AI expert system made for a college mini project. "
              "The score is a predefined skill-alignment score, NOT a prediction of hiring success or professional "
              "competence. It must not be used as an automated hiring or rejection tool.")


def _safe(text):
    """Make text safe for the built-in PDF fonts (Latin-1) and for ReportLab markup."""
    return escape(str(text).encode("latin-1", "replace").decode("latin-1"))


# ---------------------------------------------------------------------------
# Plain text report
# ---------------------------------------------------------------------------
def generate_text_report(wm):
    lines = []
    add = lines.append
    add("=" * 64)
    add("SMARTHIRE - RESUME SKILL ANALYSIS REPORT")
    add("Smarter Screening. Better Opportunities.")
    add("=" * 64)
    add(f"Analysis date : {wm.analysis_date}")
    add(f"Selected role : {wm.job['name']}")
    add(f"Match score   : {fmt_pct(wm.score)} / 100  ({wm.band['label']})")
    add(f"Skills found  : {len(wm.resume_skills)}")
    add("")
    if wm.limitation:
        add("LIMITATION: " + wm.limitation)
        add("")
    add("REQUIRED SKILLS")
    add("  Matched : " + (", ".join(wm.matched_required) or "None"))
    add("  Missing : " + (", ".join(wm.missing_required) or "None"))
    add("PREFERRED SKILLS")
    add("  Matched : " + (", ".join(wm.matched_preferred) or "None"))
    add("  Missing : " + (", ".join(wm.missing_preferred) or "None"))
    add("")
    add("ALL SKILLS DETECTED IN RESUME")
    add("  " + (", ".join(sorted(wm.resume_skills)) or "None"))
    add("")
    add("STRENGTHS")
    for s in wm.strengths:
        add("  - " + s)
    add("IMPROVEMENT AREAS")
    for s in wm.improvements:
        add("  - " + s)
    add("")
    add("LEARNING RECOMMENDATIONS")
    if wm.recommendations:
        for r in wm.recommendations:
            add(f"  [{r['priority']}] {r['skill']}: " + "; ".join(r["topics"]))
    else:
        add("  None - no skill gaps found.")
    add("")
    add("EXPERT SYSTEM REASONING (rules)")
    for r in wm.fired_rules:
        status = "FIRED" if r["fired"] else "not triggered"
        add(f"  {r['id']} {r['name']} [{status}]")
        add(f"      IF   {r['if']}")
        add(f"      THEN {r['then']}")
        add(f"      -> {r['detail']}")
    add("")
    add("DISCLAIMER")
    add("  " + DISCLAIMER)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# PDF report
# ---------------------------------------------------------------------------
def generate_pdf_report(wm):
    """Return the PDF report as bytes."""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title="SmartHire Analysis Report", author="SmartHire")
    base = getSampleStyleSheet()
    navy = colors.HexColor("#0B1B3A")
    blue = colors.HexColor("#2F6BFF")
    title = ParagraphStyle("T", parent=base["Title"], textColor=navy, fontSize=22, spaceAfter=2)
    sub = ParagraphStyle("S", parent=base["Normal"], textColor=colors.HexColor("#5B6785"), alignment=TA_CENTER, fontSize=10)
    h = ParagraphStyle("H", parent=base["Heading2"], textColor=blue, fontSize=13, spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("B", parent=base["Normal"], fontSize=9.5, leading=13)
    small = ParagraphStyle("Sm", parent=body, fontSize=8.5, leading=11, textColor=colors.HexColor("#444444"))
    warn = ParagraphStyle("W", parent=body, backColor=colors.HexColor("#FFF4DB"), borderPadding=6, textColor=colors.HexColor("#7A5200"))

    story = [Paragraph("SmartHire", title), Paragraph("Resume Skill Analysis Report - Smarter Screening. Better Opportunities.", sub),
             Spacer(1, 10)]

    # Summary table
    summary = [["Selected role", _safe(wm.job["name"])],
               ["Match score", f"{fmt_pct(wm.score)} / 100"],
               ["Match category", _safe(wm.band["label"])],
               ["Skills detected", str(len(wm.resume_skills))],
               ["Required skills matched", f"{len(wm.matched_required)} of {len(wm.job['required'])}"],
               ["Preferred skills matched", f"{len(wm.matched_preferred)} of {len(wm.job['preferred'])}"],
               ["Analysis date", _safe(wm.analysis_date)]]
    t = Table(summary, colWidths=[55 * mm, 115 * mm])
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF3FF")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D3EA")),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    story += [t, Spacer(1, 6)]

    if wm.limitation:
        story += [Paragraph("<b>Limitation:</b> " + _safe(wm.limitation), warn), Spacer(1, 6)]

    def skill_para(label, items):
        return Paragraph(f"<b>{label}:</b> " + (_safe(", ".join(items)) if items else "None"), body)

    story.append(Paragraph("Skills Overview", h))
    story += [skill_para("Required - matched", wm.matched_required), skill_para("Required - missing", wm.missing_required),
              skill_para("Preferred - matched", wm.matched_preferred), skill_para("Preferred - missing", wm.missing_preferred),
              skill_para("All detected skills", sorted(wm.resume_skills))]

    story.append(Paragraph("Strengths", h))
    story += [Paragraph("- " + _safe(s), body) for s in wm.strengths]
    story.append(Paragraph("Improvement Areas", h))
    story += [Paragraph("- " + _safe(s), body) for s in wm.improvements]

    story.append(Paragraph("Learning Recommendations", h))
    if wm.recommendations:
        for r in wm.recommendations:
            story.append(Paragraph(f"<b>[{r['priority']}] {_safe(r['skill'])}</b>: " + _safe("; ".join(r["topics"])), body))
    else:
        story.append(Paragraph("No skill gaps found for this role.", body))

    story.append(Paragraph("Expert System Reasoning", h))
    story.append(Paragraph("Each rule below is an IF-THEN statement from the knowledge base. 'Fired' means the condition was true for this resume.", small))
    story.append(Spacer(1, 3))
    rows = [["Rule", "Status", "Explanation"]]
    for r in wm.fired_rules:
        rows.append([Paragraph(f"<b>{r['id']}</b> {_safe(r['name'])}", small),
                     "Fired" if r["fired"] else "Not triggered",
                     Paragraph(_safe(r["detail"]), small)])
    rt = Table(rows, colWidths=[45 * mm, 24 * mm, 101 * mm], repeatRows=1)
    rt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D3EA")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F8FD")])]))
    story += [rt, Spacer(1, 12)]

    story.append(Paragraph("Disclaimer", h))
    story.append(Paragraph(_safe(DISCLAIMER), small))

    doc.build(story)
    return buf.getvalue()
