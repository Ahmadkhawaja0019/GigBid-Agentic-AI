from __future__ import annotations
import html
import re
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parents[1]/"outputs"/"GigBid_RnD_Report.pdf"
OUT.parent.mkdir(parents=True,exist_ok=True)
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleCustom",parent=styles["Title"],fontName="Helvetica-Bold",fontSize=21,leading=26,textColor=colors.HexColor("#0D5044"),spaceAfter=12))
styles.add(ParagraphStyle(name="MetaCustom",parent=styles["Normal"],fontSize=9,leading=13,textColor=colors.HexColor("#5D756D"),spaceAfter=18))
styles.add(ParagraphStyle(name="SectionCustom",parent=styles["Heading2"],fontName="Helvetica-Bold",fontSize=11.1,leading=14,textColor=colors.HexColor("#125C4F"),spaceBefore=7,spaceAfter=4,keepWithNext=True))
styles.add(ParagraphStyle(name="BodyCustom",parent=styles["BodyText"],fontName="Helvetica",fontSize=8.5,leading=11.8,spaceAfter=6,textColor=colors.HexColor("#20332E")))

def markup(text):
    text=html.escape(text)
    text=re.sub(r"`([^`]+)`",r'<font name="Courier" color="#126857">\1</font>',text)
    text=re.sub(r"\*\*([^*]+)\*\*",r"<b>\1</b>",text)
    text=re.sub(r"\[([^]]+)\]\((https?://[^)]+)\)",
                r'<link href="\2"><font color="#126857">\1</font></link>',text)
    return text

source=(ROOT/"docs/REPORT.md").read_text(encoding="utf8")
story=[]
for block in source.split("\n\n"):
    block=block.strip()
    if not block: continue
    if block.startswith("# "):
        story.append(Paragraph(markup(block[2:]),styles["TitleCustom"]))
    elif block.startswith("## "):
        story.append(Paragraph(markup(block[3:]),styles["SectionCustom"]))
    elif block.startswith("Hafiz "):
        story.append(Paragraph(markup(block),styles["MetaCustom"]))
    elif block.startswith("| "):
        rows=[]
        for line in block.splitlines():
            cells=[cell.strip() for cell in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{3,}:?",cell) for cell in cells): continue
            row_style=styles["BodyCustom"]
            rows.append([Paragraph(markup(("**"+cell+"**") if not rows else cell),row_style) for cell in cells])
        table=Table(rows,colWidths=[117,57,335],repeatRows=1,hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#DDEDE6")),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F4F8F5")]),
            ("LINEBELOW",(0,0),(-1,0),0.7,colors.HexColor("#B3D4C6")),
            ("VALIGN",(0,0),(-1,-1),"TOP"),
            ("LEFTPADDING",(0,0),(-1,-1),5),
            ("RIGHTPADDING",(0,0),(-1,-1),5),
            ("TOPPADDING",(0,0),(-1,-1),4),
            ("BOTTOMPADDING",(0,0),(-1,-1),4),
        ]))
        story.append(table)
    else:
        story.append(Paragraph(markup(block.replace("\n"," ")),styles["BodyCustom"]))

def footer(canvas,doc):
    canvas.saveState()
    w,h=A4
    canvas.setStrokeColor(colors.HexColor("#CDE2D9"))
    canvas.line(42,43,w-42,43)
    canvas.setFont("Helvetica",8)
    canvas.setFillColor(colors.HexColor("#688077"))
    canvas.drawString(42,29,"GigBid | AI-4016 | Synthetic local evaluation")
    canvas.drawRightString(w-42,29,str(doc.page))
    canvas.restoreState()

SimpleDocTemplate(str(OUT),pagesize=A4,rightMargin=43,leftMargin=43,topMargin=45,bottomMargin=58,
                  title="GigBid R&D Engineering Review",author="Hafiz Muhammad Ahmad").build(
                  story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
