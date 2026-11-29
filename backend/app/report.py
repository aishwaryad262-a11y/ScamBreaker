from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from io import BytesIO

def make_report(call, session_calls):
    b = BytesIO()
    doc = SimpleDocTemplate(b, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm)
    s = getSampleStyleSheet()
    r = call["result"]
    story = [Paragraph("ScamBreaker — Evidence Report", s["Title"]),
             Paragraph("Prototype risk assessment • Not proof of fraud and not caller identity verification.", s["Italic"]),
             Spacer(1, 10),
             Paragraph(f"<b>Call ID:</b> {call['call_id']}<br/><b>Session ID:</b> {call['session_id']}<br/><b>Created:</b> {call['created_at']}", s["BodyText"]),
             Spacer(1, 10),
             Paragraph(f"<b>Risk:</b> {r['final_risk']} ({r['final_score']}/100)", s["Heading2"]),
             Paragraph(f"<b>Language:</b> {r['analysis']['language']}", s["BodyText"]),
             Spacer(1, 8), Paragraph("Original transcript", s["Heading2"]),
             Paragraph(r["analysis"]["transcript"].replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"), s["BodyText"]),
             Spacer(1, 8), Paragraph("Matched evidence", s["Heading2"])]
    data = [["Phrase", "Category", "Risk contribution", "Why it matters"]]
    for f in r["analysis"]["flags"]:
        data.append([f["phrase"], f["label"], str(f["weight"]), f["reason"]])
    if len(data) == 1: data.append(["No phrase matches", "—", "0", "No listed manipulation phrase was matched."])
    table = Table(data, colWidths=[38*mm, 30*mm, 23*mm, 82*mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#171923")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white), ("GRID",(0,0),(-1,-1),0.4,colors.grey),
        ("VALIGN",(0,0),(-1,-1),"TOP"), ("FONTSIZE",(0,0),(-1,-1),7),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f3f4f6")]),
        ("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),
    ]))
    story += [table, Spacer(1, 10), Paragraph("Cross-call context", s["Heading2"])]
    story.append(Paragraph(f"{len(session_calls)} call(s) are linked to this session. Earlier evidence is included only because these calls share the same session ID.", s["BodyText"]))
    for item in session_calls:
        story.append(Paragraph(f"{item['call_id']} — {item['created_at']} — {item['result']['final_risk']}", s["BodyText"]))
    story += [Spacer(1, 10), Paragraph("Recommended safety action", s["Heading2"]),
              Paragraph("Pause the conversation. Do not transfer money or share OTPs, PINs or passwords. Independently contact the bank or agency using an official number or website. If pressured, end the call and speak to a trusted person.", s["BodyText"])]
    doc.build(story)
    b.seek(0); return b
