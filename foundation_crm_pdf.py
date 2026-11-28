"""Create a printable PDF from the same results shown in the app."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate

from foundation_crm_analysis import (
    MESSY_SAMPLE_NOTE,
    NOMINATOR_DUPLICATE_NOTE,
    NOMINATOR_THRESHOLD_NOTE,
    STATUSES,
    health_followups,
)


def build_pdf(results, sample_name=None):
    output = BytesIO()
    title = "Foundation CRM pipeline report"
    document = SimpleDocTemplate(
        output, pagesize=letter, leftMargin=42, rightMargin=42,
        topMargin=42, bottomMargin=42, title=title,
    )
    styles = getSampleStyleSheet()
    ink = colors.HexColor("#183144")
    styles["Title"].alignment = 0
    for name in ("Title", "Heading1", "Heading2"):
        styles[name].textColor = ink

    def paragraph(text, style="BodyText"):
        # Treat names and other values from uploaded files as plain text.
        return Paragraph(escape(str(text).replace(" → ", " to ")), styles[style])

    def table(headers, rows, fractions):
        # Wrap long labels and repeat the header on each printed page.
        cells = [[paragraph(value) for value in headers]]
        cells.extend([paragraph(value) for value in row] for row in rows)
        return LongTable(
            cells,
            colWidths=[document.width * fraction for fraction in fractions],
            repeatRows=1,
            splitInRow=1,
            style=[
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCEAF0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6F8")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ],
        )

    count = results["engagement_count"]
    if sample_name:
        source = f"{sample_name} (fictional). {count} engagements. Rates are illustrative."
    else:
        source = f"Uploaded data. {count} engagements. Rates from small groups are illustrative."
    story = [paragraph(title, "Title"), paragraph(source)]
    if sample_name and count != 52:
        story.append(paragraph(f"The sample was expected to contain 52 engagements. It contains {count}."))
    if sample_name == "Messy sample":
        story.append(paragraph(MESSY_SAMPLE_NOTE))

    missing_email = results["missing_email"]
    missing_nominator = results["missing_nominator"]
    candidates = results["candidates"]
    story.extend([
        paragraph("Data health", "Heading1"),
        paragraph(f"{results['people_count']} people records reviewed."),
        table(
            ["Check", "Count", "People to review"],
            [
                ["Missing email", len(missing_email), ", ".join(missing_email) or "None"],
                ["No recorded nominator", len(missing_nominator), ", ".join(missing_nominator) or "None"],
                ["Possible duplicate pairs", len(candidates), "See pairs below" if len(candidates) else "None"],
            ],
            [0.32, 0.12, 0.56],
        ),
        paragraph("Suggested follow-ups", "Heading2"),
        *[paragraph(f"{label}. {message}") for label, message in health_followups(results)],
        paragraph(
            "A nominator is missing if both their name and email are blank. The name check "
            "flags matching names after normalizing spelling details such as accents, "
            "or names that share a last name and first initial."
        ),
    ])
    if not candidates.empty:
        story.extend([
            paragraph("Possible duplicate pairs", "Heading2"),
            table(candidates.columns, candidates.itertuples(index=False, name=None), [0.5, 0.5]),
        ])

    # Give the status counts and conversion rates separate tables so both fit on a page.
    funnel = results["funnel"]
    story.extend([
        paragraph("Funnel analysis", "Heading1"),
        paragraph("Counts show each engagement's latest status. Both inactive reasons are grouped under Inactive."),
        table(
            ["Program", "Nominated", "Expression of Interest", "Applicant", "Awarded", "Inactive"],
            funnel[["Program", *STATUSES]].itertuples(index=False, name=None),
            [0.34, 0.13, 0.16, 0.13, 0.12, 0.12],
        ),
        paragraph("Conversion rates", "Heading2"),
        paragraph(
            "Nominated to Applicant divides Applicant plus Awarded by all active statuses. "
            "Applicant to Awarded divides Awarded by Applicant plus Awarded. "
            "Inactive rows have unknown prior stages and are excluded. N/A indicates a zero denominator."
        ),
        table(
            ["Program", "Nominated to Applicant", "Applicant to Awarded"],
            funnel[["Program", "Nominated → Applicant", "Applicant → Awarded"]]
            .itertuples(index=False, name=None),
            [0.44, 0.28, 0.28],
        ),
        paragraph("Nominator analysis", "Heading1"),
        paragraph(
            f"Filled {results['filled_nominators']} blank Nominated By fields using Nominator Name "
            "from the People export. Remaining blanks appear as Unknown."
        ),
        paragraph(
            "Award rates divide awarded engagements by all engagements in the group, including Inactive. "
            "People fields are matched by name when exactly one record matches. The same nomination "
            "source is used for all engagements for that person."
        ),
    ])
    story.append(paragraph(NOMINATOR_THRESHOLD_NOTE))
    for label, rankings in results["rankings"].items():
        story.extend([
            paragraph(label, "Heading2"),
            table(rankings.columns, rankings.itertuples(index=False, name=None), [0.46, 0.17, 0.17, 0.20]),
        ])

    duplicate_nominators = results["nominator_candidates"]
    story.extend([
        paragraph("Possible duplicate nominators", "Heading2"),
        paragraph(NOMINATOR_DUPLICATE_NOTE),
    ])
    if duplicate_nominators.empty:
        story.append(paragraph("No possible duplicate nominators were found."))
    else:
        story.append(table(
            duplicate_nominators.columns, duplicate_nominators.itertuples(index=False, name=None), [0.5, 0.5],
        ))

    def page_number(canvas, doc):
        canvas.setFont("Helvetica", 9)
        canvas.setFillColor(ink)
        canvas.drawRightString(letter[0] - 42, 25, f"Page {doc.page}")

    document.build(story, onFirstPage=page_number, onLaterPages=page_number)
    return output.getvalue()
