"""Construit le CV PDF (une page) à partir de data/cv.json.

    python3 tools/build_cv.py                 # cv/CV-Alexis-Emanuelli-EN.pdf et -FR.pdf
    python3 tools/build_cv.py --phone "+33 …" --out /tmp/cv   # version personnelle avec téléphone

Dépendances : reportlab, pypdf ; polices Carlito (fonts-crosextra-carlito) ; rsvg-convert pour les icônes.
"""
import argparse, json, os, subprocess, tempfile
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Table,
                                TableStyle)
from reportlab.platypus.flowables import HRFlowable

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = "/usr/share/fonts/truetype/crosextra/"
for n, f in [("C", "Regular"), ("CB", "Bold"), ("CI", "Italic"), ("CBI", "BoldItalic")]:
    pdfmetrics.registerFont(TTFont(n, F + f"Carlito-{f}.ttf"))
registerFontFamily("C", normal="C", bold="CB", italic="CI", boldItalic="CBI")

TEAL = colors.HexColor("#1f5f7a")
GREY = colors.HexColor("#555555")
ICONS = {  # tracés 24×24, remplis en teal
    "pin": '<path d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/>',
    "mail": '<path d="M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm1.2 2 7.8 5.6L19.8 7H4.2zM20 8.9l-8 5.7-8-5.7V17h16V8.9z"/>',
    "phone": '<path d="M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm0 3v13h10V5H7zm5 14.2a1 1 0 1 0 0 2 1 1 0 0 0 0-2z"/>',
    "github": '<path transform="scale(1.5)" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0 0 16 8c0-4.42-3.58-8-8-8z"/>',
    "globe": '<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm6.9 9h-3a15 15 0 0 0-1.3-5.6A8 8 0 0 1 18.9 11zM12 4.1c.9 1.2 1.8 3.5 2 6.9h-4c.2-3.4 1.1-5.7 2-6.9zM9.4 5.4A15 15 0 0 0 8.1 11h-3a8 8 0 0 1 4.3-5.6zM5.1 13h3a15 15 0 0 0 1.3 5.6A8 8 0 0 1 5.1 13zm6.9 6.9c-.9-1.2-1.8-3.5-2-6.9h4c-.2 3.4-1.1 5.7-2 6.9zm2.6-1.3a15 15 0 0 0 1.3-5.6h3a8 8 0 0 1-4.3 5.6z"/>',
    "camera": '<path d="M9 3 7.2 5H4a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3.2L15 3H9zm3 5a4.5 4.5 0 1 1 0 9 4.5 4.5 0 0 1 0-9zm0 2a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z"/>',
}


def make_icons(d):
    for n, p in ICONS.items():
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="96" height="96"><g fill="#1f5f7a">{p}</g></svg>'
        open(f"{d}/{n}.svg", "w").write(svg)
        subprocess.run(["rsvg-convert", "-w", "96", "-h", "96", f"{d}/{n}.svg", "-o", f"{d}/{n}.png"], check=True)


def build(data, lang, out, phone=None, photo=None):
    P, L = data["person"], data["labels"][lang]
    sec_title = {s["id"]: s[lang] for s in data["sections"]}
    items = {}
    for it in data["items"]:
        items.setdefault(it["sec"], []).append(it)

    icodir = tempfile.mkdtemp()
    make_icons(icodir)
    IMG = lambda n: f'<img src="{icodir}/{n}.png" width="8" height="8" valign="-1"/>'
    link = lambda url, t: f"<a href='{url}' color='#1f5f7a'>{t}</a>"

    name = ParagraphStyle("n", fontName="CB", fontSize=22, leading=26, textColor=TEAL)
    contact = ParagraphStyle("c", fontName="C", fontSize=9, leading=12.5, textColor=GREY)
    tag = ParagraphStyle("t", fontName="CI", fontSize=10, leading=13.5, spaceBefore=3)
    h = ParagraphStyle("h", fontName="CB", fontSize=11.5, leading=14, textColor=TEAL, spaceBefore=5, spaceAfter=1.5)
    body = ParagraphStyle("b", fontName="C", fontSize=9.4, leading=11.6)
    date = ParagraphStyle("d", fontName="C", fontSize=9.0, leading=11.6, textColor=GREY)
    bul = ParagraphStyle("bu", parent=body, leftIndent=9, bulletIndent=1)

    story = []

    def H(t):
        story.append(Paragraph(t.upper(), h))
        story.append(HRFlowable(width="100%", thickness=0.6, color=TEAL, spaceAfter=3))

    def entry(d, title, bullets=()):
        rows = [[Paragraph(d, date), [Paragraph(title, body)] + [Paragraph(b, bul, bulletText="•") for b in bullets]]]
        t = Table(rows, colWidths=[28 * mm, None])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (0, -1), 4), ("RIGHTPADDING", (1, 0), (1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.0)]))
        story.append(KeepTogether(t))

    sp = " &nbsp;&nbsp;"
    line = IMG("pin") + f" {P['city']}" + sp + IMG("mail") + f" {P['email']}"
    if phone:
        line += sp + IMG("phone") + f" {phone}"
    line += sp + IMG("github") + " " + link(P["github"], L["github"])
    line += sp + IMG("globe") + " " + link(P["site"], L["site"])
    line += sp + IMG("camera") + " " + link(P["portfolio"], L["portfolio"])
    left = [Paragraph(P["name"], name), Paragraph(line, contact), Paragraph(data["summaries"]["default"][lang], tag)]
    if photo:
        ph = Image(photo, width=20 * mm, height=25 * mm)
        ht = Table([[left, ph]], colWidths=[None, 22 * mm])
        ht.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        story.append(ht)
    else:
        story.extend(left)

    for sid in data["order"]["default"]:
        H(sec_title[sid])
        if sid == "comp":
            entry("Techniques" if lang == "fr" else "Technical", " · ".join(s[0] for s in data["skills"][lang]).replace("&", "&amp;"))
            entry(L["open"], data["openLine"][lang])
            entry("Langues" if lang == "fr" else "Languages", data["languages"][lang])
            continue
        for it in items.get(sid, []):
            if it.get("core"):
                entry(it["date"][lang], it[lang], it.get("bul", {}).get(lang, []))

    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=12 * mm,
                            bottomMargin=10 * mm, title=f"CV – {P['name']}", author=P["name"])
    doc.build(story)
    from pypdf import PdfReader
    return len(PdfReader(out).pages)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phone")
    ap.add_argument("--out", default=os.path.join(ROOT, "cv"))
    ap.add_argument("--photo", default=os.path.join(ROOT, "img", "portrait.jpg"))
    a = ap.parse_args()
    data = json.load(open(os.path.join(ROOT, "data", "cv.json"), encoding="utf-8"))
    os.makedirs(a.out, exist_ok=True)
    for lang in ("en", "fr"):
        out = os.path.join(a.out, f"CV-Alexis-Emanuelli-{lang.upper()}.pdf")
        n = build(data, lang, out, a.phone, a.photo)
        print(out, n, "page(s)")
