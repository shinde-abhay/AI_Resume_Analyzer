"""
utils.py — PDF Text Extraction + Resume PDF Generation
"""

import re
import fitz  # PyMuPDF

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib import colors
from reportlab.lib.units import mm


# ── PDF Text Extraction ─────────────────────────────────────────

def extract_text_from_pdf(uploaded_file) -> str:
    pdf_bytes = uploaded_file.read()
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    all_text = []
    for page in doc:
        all_text.append(page.get_text())
    doc.close()
    return "\n".join(all_text).strip()


# ── Helpers ─────────────────────────────────────────────────────

KNOWN_SECTIONS = {
    "SUMMARY", "KEY SKILLS", "SKILLS", "EXPERIENCE", "PROJECTS",
    "EDUCATION", "CERTIFICATIONS", "CERTIFICATION",
    "EXTRA CURRICULAR ACTIVITY", "EXTRA-CURRICULAR ACTIVITY",
    "EXTRA CURRICULAR", "ACHIEVEMENTS", "ACTIVITIES",
}

HEADING_SECTIONS = {"EXPERIENCE", "PROJECTS", "EDUCATION", "CERTIFICATIONS", "CERTIFICATION"}

CERT_LINKS = {
    "udemy":     "https://www.udemy.com",
    "coursera":  "https://www.coursera.org",
    "google":    "https://grow.google/certificates/",
    "microsoft": "https://learn.microsoft.com/en-us/certifications/",
    "aws":       "https://aws.amazon.com/certification/",
    "ibm":       "https://www.ibm.com/certify",
    "nptel":     "https://nptel.ac.in",
    "linkedin learning": "https://www.linkedin.com/learning/",
}

# A4 usable width in points (595 - 40 - 40 margins)
PAGE_WIDTH = A4[0] - 80


def _is_section_heading(line: str) -> bool:
    clean = line.strip().rstrip(":")
    return clean.upper().rstrip(":") in KNOWN_SECTIONS


def _linkify_cert(text: str) -> str:
    for provider, url in CERT_LINKS.items():
        pattern = re.compile(re.escape(provider), re.IGNORECASE)
        if pattern.search(text):
            text = pattern.sub(
                f'<link href="{url}"><u>{provider.title()}</u></link>',
                text
            )
            break
    return text


def _escape_xml(text: str) -> str:
    """Escape bare & that aren't already part of an XML entity."""
    return re.sub(r'&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[\da-fA-F]+);)', '&amp;', text)


# ── Two-column row helper (title left, date right) ───────────────

def _make_two_col_row(left_para, right_para, col_widths=None):
    """
    Returns a Table with two cells: left-aligned title, right-aligned date.
    Both arguments should be Paragraph objects.
    """
    if col_widths is None:
        col_widths = [PAGE_WIDTH * 0.72, PAGE_WIDTH * 0.28]

    tbl = Table([[left_para, right_para]], colWidths=col_widths)
    tbl.setStyle(TableStyle([
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING",   (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 0),
    ]))
    return tbl


# ── Main generator ───────────────────────────────────────────────

def generate_pdf(
    resume_text: str,
    filename: str = "improved_resume.pdf",
    linkedin: str = "",
    github: str = "",
) -> str:
    """
    Generate a clean, ATS-friendly single-column PDF resume from LLM output.
    """

    # ── Strip LLM markdown artefacts ────────────────────────────
    resume_text = re.sub(r'\*{2}(.+?)\*{2}', r'\1', resume_text)
    resume_text = re.sub(r'\*(.+?)\*',        r'\1', resume_text)
    resume_text = re.sub(r'-{3,}',            '',    resume_text)
    resume_text = re.sub(r'={3,}',            '',    resume_text)

    lines = [ln.rstrip() for ln in resume_text.split("\n")]

    # ── Document ─────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=36,
        bottomMargin=28,
        title="Resume",
    )

    # ── Styles ───────────────────────────────────────────────────
    base = getSampleStyleSheet()

    name_style = ParagraphStyle(
        "Name", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=16,
        leading=20, alignment=TA_CENTER, spaceAfter=3,
    )
    contact_style = ParagraphStyle(
        "Contact", parent=base["Normal"],
        fontName="Helvetica", fontSize=9,
        leading=13, alignment=TA_CENTER, spaceAfter=4,
        textColor=colors.HexColor("#333333"),
    )
    section_style = ParagraphStyle(
        "Section", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=10,
        leading=14, spaceBefore=8, spaceAfter=1,
    )
    entry_heading_style = ParagraphStyle(
        "EntryHeading", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=9.5,
        leading=13, spaceBefore=5, spaceAfter=0,
    )
    # Right-aligned date style (used in Table right cell)
    date_style = ParagraphStyle(
        "Date", parent=base["Normal"],
        fontName="Helvetica-Oblique", fontSize=9,
        leading=13, alignment=TA_RIGHT, spaceAfter=0,
        textColor=colors.HexColor("#555555"),
    )
    entry_meta_style = ParagraphStyle(
        "EntryMeta", parent=base["Normal"],
        fontName="Helvetica-Oblique", fontSize=9,
        leading=12, spaceAfter=1,
        textColor=colors.HexColor("#555555"),
    )
    bullet_style = ParagraphStyle(
        "Bullet", parent=base["Normal"],
        fontName="Helvetica", fontSize=9.5,
        leading=13, leftIndent=14, spaceAfter=1,
    )
    skill_style = ParagraphStyle(
        "Skill", parent=base["Normal"],
        fontName="Helvetica", fontSize=9.5,
        leading=13, leftIndent=14, spaceAfter=1,
    )
    normal_style = ParagraphStyle(
        "Body", parent=base["Normal"],
        fontName="Helvetica", fontSize=9.5,
        leading=13, spaceAfter=1,
    )
    cert_style = ParagraphStyle(
        "Cert", parent=base["Normal"],
        fontName="Helvetica", fontSize=9.5,
        leading=13, leftIndent=14, spaceAfter=1,
    )

    # ── Flowable helpers ─────────────────────────────────────────
    story = []

    def rule():
        story.append(HRFlowable(
            width="100%", thickness=0.6,
            color=colors.HexColor("#AAAAAA"),
            spaceBefore=1, spaceAfter=3,
        ))

    def add_bullet(text):
        story.append(Paragraph(f"\u2022 {_escape_xml(text)}", bullet_style))

    # ── Parse lines ──────────────────────────────────────────────
    idx = 0
    total = len(lines)
    current_section = None

    # -- Name: first non-empty line
    while idx < total and not lines[idx].strip():
        idx += 1
    if idx < total:
        story.append(Paragraph(lines[idx].strip(), name_style))
        idx += 1

    # -- Contact line: skip ALL consecutive non-empty lines that look like
    #    contact info (phone, email, location, linkedin, github) so we
    #    never accidentally duplicate them.  Then emit our own clean version.
    while idx < total and not lines[idx].strip():
        idx += 1

    # Skip every line until the first blank line (i.e. skip the whole
    # contact block that the LLM may have emitted, including duplicates).
    while idx < total and lines[idx].strip():
        idx += 1

    # Build a single, clean contact line ourselves
    contact_parts = []
    contact_parts.append("Phone: 9022918595")
    contact_parts.append("Email: abhayshinde600@gmail.com")
    if linkedin:
        contact_parts.append(f'<link href="{linkedin}"><u>LinkedIn</u></link>')
    else:
        contact_parts.append("<b>LinkedIn</b>")

    if github:
        contact_parts.append(f'<link href="{github}"><u>GitHub</u></link>')
    else:
        contact_parts.append("<b>GitHub</b>")
    contact_parts.append("Pune, IN")

    story.append(Paragraph(" | ".join(contact_parts), contact_style))
    rule()

    # -- Body
    while idx < total:
        line = lines[idx].strip()
        idx += 1

        if not line:
            story.append(Spacer(1, 2))
            continue

        # ── Section heading ──────────────────────────────────────
        if _is_section_heading(line):
            current_section = line.upper().rstrip(":")
            story.append(Paragraph(line, section_style))
            rule()
            continue

        is_bullet = line.startswith("-") or line.startswith("•")
        text = line.lstrip("-•").strip() if is_bullet else line

        # ── KEY SKILLS ───────────────────────────────────────────
        if current_section in ("KEY SKILLS", "SKILLS"):
            if is_bullet and ":" in text:
                colon = text.index(":")
                label = text[:colon].strip()
                value = text[colon+1:].strip()
                story.append(Paragraph(
                    f"\u2022 <b>{_escape_xml(label)}:</b> {_escape_xml(value)}",
                    skill_style
                ))
            elif is_bullet:
                add_bullet(text)
            else:
                story.append(Paragraph(_escape_xml(text), normal_style))
            continue

        # ── EXPERIENCE ───────────────────────────────────────────
        # Expected LLM format (each entry spans ~3 lines):
        #   - Role, Company, Location  ← entry heading bullet
        #   - Date range               ← date bullet (next bullet right after)
        #   - Bullet detail …
        #   - Bullet detail …
        if current_section == "EXPERIENCE":
            if is_bullet:
                is_entry = bool(re.search(
                    r"\b(Intern|Engineer|Developer|Analyst|Manager|Lead|Designer|Consultant)\b",
                    text, re.IGNORECASE
                ))
                # Detect a standalone date line: "Feb '25 - Mar '25" etc.
                is_date_line = bool(re.search(
                    r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Present|\d{4})",
                    text, re.IGNORECASE
                )) and len(text) < 40

                if is_entry:
                    # Peek ahead: if the very next non-empty bullet is a date, consume it
                    date_text = ""
                    peek = idx
                    while peek < total and not lines[peek].strip():
                        peek += 1
                    if peek < total:
                        peek_line = lines[peek].strip()
                        peek_is_bullet = peek_line.startswith("-") or peek_line.startswith("•")
                        peek_text = peek_line.lstrip("-•").strip()
                        if peek_is_bullet and bool(re.search(
                            r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Present|\d{4})",
                            peek_text, re.IGNORECASE
                        )) and len(peek_text) < 40:
                            date_text = peek_text
                            idx = peek + 1  # consume the date line

                    left_p  = Paragraph(f"<b>{_escape_xml(text)}</b>", entry_heading_style)
                    right_p = Paragraph(_escape_xml(date_text), date_style)
                    story.append(_make_two_col_row(left_p, right_p))

                elif is_date_line:
                    # Orphaned date line (LLM put it before role) — show right-aligned
                    story.append(Paragraph(_escape_xml(text), date_style))
                else:
                    add_bullet(text)
            else:
                story.append(Paragraph(_escape_xml(text), normal_style))
            continue

        # ── PROJECTS ─────────────────────────────────────────────
        # "Project Name (Tech, Stack)"  → bold heading (no date usually)
        if current_section == "PROJECTS":
            if is_bullet:
                if re.search(r'\(.+\)\s*$', text):
                    story.append(Paragraph(f"<b>{_escape_xml(text)}</b>", entry_heading_style))
                else:
                    add_bullet(text)
            else:
                story.append(Paragraph(_escape_xml(text), normal_style))
            continue

        # ── EDUCATION ────────────────────────────────────────────
        # "B.E. in …, University, Location" → heading | date (right)
        if current_section == "EDUCATION":
            if is_bullet:
                is_degree = bool(re.search(
                    r"\b(B\.?E|B\.?Tech|M\.?E|M\.?Tech|B\.?Sc|M\.?Sc|MBA|PhD|Bachelor|Master)\b",
                    text, re.IGNORECASE
                ))
                if is_degree:
                    # Peek for a date line
                    date_text = ""
                    peek = idx
                    while peek < total and not lines[peek].strip():
                        peek += 1
                    if peek < total:
                        peek_line = lines[peek].strip()
                        peek_is_bullet = peek_line.startswith("-") or peek_line.startswith("•")
                        peek_text = peek_line.lstrip("-•").strip()
                        if peek_is_bullet and bool(re.search(
                            r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Present|\d{4})",
                            peek_text, re.IGNORECASE
                        )) and len(peek_text) < 40:
                            date_text = peek_text
                            idx = peek + 1

                    # First comma split: degree | rest
                    parts = [p.strip() for p in text.split(",", 1)]
                    left_p  = Paragraph(f"<b>{_escape_xml(parts[0])}</b>", entry_heading_style)
                    right_p = Paragraph(_escape_xml(date_text), date_style)
                    story.append(_make_two_col_row(left_p, right_p))
                    if len(parts) > 1:
                        story.append(Paragraph(_escape_xml(parts[1]), entry_meta_style))
                else:
                    # CGPA or sub-detail
                    story.append(Paragraph(
                        f"\u00a0\u00a0\u00a0\u00a0{_escape_xml(text)}",
                        normal_style
                    ))
            else:
                story.append(Paragraph(_escape_xml(text), normal_style))
            continue

        # ── CERTIFICATIONS ───────────────────────────────────────
        if current_section in ("CERTIFICATIONS", "CERTIFICATION"):
            if is_bullet:
                linked = _linkify_cert(_escape_xml(text))
                story.append(Paragraph(f"\u2022 {linked}", cert_style))
            else:
                story.append(Paragraph(_escape_xml(text), normal_style))
            continue

        # ── All other sections (SUMMARY, EXTRA CURRICULAR, …) ────
        if is_bullet:
            add_bullet(text)
        else:
            story.append(Paragraph(_escape_xml(text), normal_style))

    # ── Build PDF ────────────────────────────────────────────────
    doc.build(story)
    return filename
