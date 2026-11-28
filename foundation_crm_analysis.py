"""Generate the foundation CRM pipeline report from the two CSV exports."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
ACTIVE_STAGES = ["Nominated", "Expression of Interest", "Applicant", "Awarded"]
STATUSES = [*ACTIVE_STAGES, "Inactive"]
SAMPLE_PEOPLE = ROOT / "People-Grid 2.csv"
SAMPLE_ENGAGEMENTS = ROOT / "Engagements-Grid view.csv"
MESSY_SAMPLE_NOTE = (
    "The fictional messy sample standardizes these labels before analysis: "
    "Applcant → Applicant, awarded → Awarded, Harbour Light Prize → Harbor Light Prize, "
    "and Catalyst Seedfund → Catalyst Seed Fund."
)


def markdown_table(frame):
    # Escape characters that could break a Markdown table.
    rows = [frame.columns, ["---"] * len(frame.columns), *frame.itertuples(index=False, name=None)]
    return [
        "| " + " | ".join(str(cell).replace("|", r"\|").replace("\n", " ") for cell in row) + " |"
        for row in rows
    ]


def rate(numerator, denominator):
    # Show the counts behind every rate, including groups with no eligible rows.
    if denominator == 0:
        return f"N/A ({numerator}/{denominator})"
    return f"{numerator / denominator:.1%} ({numerator}/{denominator})"


def read_export(source, columns):
    # Treat whitespace-only cells as blank and preserve all other values as text.
    data = pd.read_csv(source, usecols=columns, dtype="string", keep_default_na=False)
    return data.apply(lambda column: column.str.strip().replace("", pd.NA))


NOMINATOR_THRESHOLD_NOTE = (
    "Nominators with fewer than 2 engagements are hidden from the rankings "
    "because those groups are too small to compare."
)
NOMINATOR_DUPLICATE_NOTE = (
    "This check includes names from hidden groups and ignores trailing role labels "
    "in parentheses. Review possible matches before combining records."
)


def duplicate_name_pairs(labels, *, ignore_role=False):
    # Compare names after normalizing their spelling and punctuation.
    names = labels.rename("Name").to_frame().dropna().reset_index(names="Row")
    match_names = names["Name"]
    if ignore_role:
        match_names = match_names.str.replace(r"(?:\s*\([^()]*\))+$", "", regex=True)
    names["Normalized"] = (
        match_names.str.normalize("NFKD").str.casefold()
        .str.replace(r"[\u0300-\u036f]", "", regex=True)
        .str.replace(r"[^\w\s]", "", regex=True)
        .str.replace(r"\s+", " ", regex=True).str.strip()
    )
    names = names.loc[names["Normalized"].ne("")].copy()
    names["Surname"] = names["Normalized"].str.split().str[-1].where(names["Normalized"].str.contains(" "))
    names["Initial"] = names["Normalized"].str[0]
    pairs = names.merge(names, how="cross", suffixes=(" A", " B"))
    same_name = pairs["Normalized A"].eq(pairs["Normalized B"])
    same_surname_and_initial = (
        pairs["Surname A"].eq(pairs["Surname B"]) & pairs["Initial A"].eq(pairs["Initial B"])
    )
    candidates = pairs.loc[pairs["Row A"].lt(pairs["Row B"]) & (same_name | same_surname_and_initial)]
    return candidates[["Name A", "Name B"]]


def analyze_exports(people_csv, engagements_csv, *, messy_sample=False):
    # Read the fields used in the report from each export.
    people = read_export(
        people_csv, ["Name", "Email", "Nominator Name", "Nominator Email", "Nomination Source"]
    )
    engagements = read_export(
        engagements_csv, ["Person", "Program", "Status", "Nominated By"]
    )

    # Correct only the known spelling variants in the fictional messy sample.
    if messy_sample:
        engagements["Status"] = engagements["Status"].replace(
            {"Applcant": "Applicant", "awarded": "Awarded"}
        )
        engagements["Program"] = engagements["Program"].replace(
            {"Harbour Light Prize": "Harbor Light Prize", "Catalyst Seedfund": "Catalyst Seed Fund"}
        )

    # Combine the inactive reasons and flag any unexpected status before counting.
    engagements["Status"] = engagements["Status"].str.replace(r"^Inactive\s*-\s*.+$", "Inactive", regex=True)
    unexpected = engagements.loc[~engagements["Status"].isin(STATUSES), "Status"]
    if not unexpected.empty:
        raise ValueError(f"Unexpected engagement statuses: {unexpected.drop_duplicates().tolist()}")

    # Check missing contact fields and compare normalized names for possible duplicates.
    missing_email = people.loc[people["Email"].isna(), "Name"]
    missing_nominator = people.loc[
        people[["Nominator Name", "Nominator Email"]].isna().all(axis=1), "Name"
    ]
    candidates = duplicate_name_pairs(people["Name"])
    # Count the latest statuses by program, then infer which earlier active stages were reached.
    engagements["Program"] = engagements["Program"].fillna("Unknown program")
    funnel = (
        engagements.groupby(["Program", "Status"]).size().unstack(fill_value=0)
        .reindex(columns=STATUSES, fill_value=0)
    )
    reached_nominated = funnel[ACTIVE_STAGES].sum(axis=1)
    reached_applicant = funnel["Applicant"] + funnel["Awarded"]
    funnel["Nominated → Applicant"] = [
        rate(applicants, nominated) for applicants, nominated in zip(reached_applicant, reached_nominated)
    ]
    funnel["Applicant → Awarded"] = [
        rate(awards, applicants) for awards, applicants in zip(funnel["Awarded"], reached_applicant)
    ]
    # Match each engagement to one People record by name for the nominator and source.
    named_people = people.dropna(subset=["Name"])
    unique_people = named_people.loc[~named_people["Name"].duplicated(keep=False)]
    people_by_name = unique_people.set_index("Name")
    people_nominator = engagements["Person"].map(people_by_name["Nominator Name"])
    filled_nominators = engagements["Nominated By"].isna() & people_nominator.notna()
    engagements["Nominated By"] = engagements["Nominated By"].fillna(people_nominator)
    engagements["Nomination Source"] = engagements["Person"].map(people_by_name["Nomination Source"])
    engagements["Awarded"] = engagements["Status"].eq("Awarded")
    rankings = {}
    for column in ["Nominated By", "Nomination Source"]:
        # Include every engagement in each breakdown, even when its group is unknown.
        groups = (
            engagements.groupby(engagements[column].fillna("Unknown"))["Awarded"]
            .agg(Awarded="sum", Engagements="size")
            .reset_index()
            .sort_values(["Awarded", column], ascending=[False, True])
        )
        groups["Award rate"] = [
            rate(awards, total) for awards, total in zip(groups["Awarded"], groups["Engagements"])
        ]
        if column == "Nominated By":
            # Check every recorded name before hiding small groups from the table.
            nominator_candidates = duplicate_name_pairs(
                engagements[column].drop_duplicates(), ignore_role=True
            )
            groups = groups.loc[groups["Engagements"].ge(2)]
        rankings[column] = groups

    return {
        "engagement_count": len(engagements),
        "people_count": len(people),
        "missing_email": missing_email.fillna("Unnamed").sort_values(),
        "missing_nominator": missing_nominator.fillna("Unnamed").sort_values(),
        "candidates": candidates,
        "nominator_candidates": nominator_candidates,
        "funnel": funnel.reset_index(),
        "rankings": rankings,
        "filled_nominators": int(filled_nominators.sum()),
    }


def render_report(results, *, sample=True, messy_sample=False):
    # Use the same Markdown format for the command-line report and app downloads.
    missing_email = results["missing_email"]
    missing_nominator = results["missing_nominator"]
    candidates = results["candidates"]
    funnel = results["funnel"]
    people_count = results["people_count"]
    filled_nominators = results["filled_nominators"]
    count = results["engagement_count"]
    lines = [
        "# Foundation CRM pipeline report",
        "",
        (
            f"This small sample contains **{count} engagements**. Rates are illustrative rather than conclusive."
            if sample
            else f"The uploaded data contains **{count} engagements**. Rates from small groups are illustrative."
        ),
    ]
    if sample and count != 52:
        lines.append(f"**Count mismatch.** The expected sample has 52 engagements. The export contains {count}.")

    if messy_sample:
        lines.extend(["", MESSY_SAMPLE_NOTE])

    lines.extend([
        "",
        "## 1. Data health",
        "",
        f"People records reviewed: **{people_count}**.",
        "",
        f"- Missing email: **{len(missing_email)}** ({', '.join(missing_email) or 'none'}).",
        f"- No recorded nominator: **{len(missing_nominator)}** ({', '.join(missing_nominator) or 'none'}). Both People nominator fields must be blank.",
        f"- Possible duplicate name pairs: **{len(candidates)}**.",
        "",
        "The duplicate check ignores case, accents, punctuation, and extra spaces. It flags matching normalized names or matching last tokens and first initials. These are review candidates. The check can miss other spelling variants and does not merge records.",
    ])
    lines.extend(["", "### Suggested follow-ups", ""])
    lines.extend(f"- **{label}**. {message}" for label, message in health_followups(results))
    if not candidates.empty:
        lines.extend(["", *markdown_table(candidates)])

    lines.extend([
        "",
        "## 2. Funnel analysis",
        "",
        "Status columns count each engagement once, at its latest status. Both inactive reasons are grouped under Inactive. The conversion estimates assume each active status implies reaching every earlier active stage. Inactive engagements are excluded from the conversion calculations because their earlier stages are unknown. The export cannot establish whether every applicant was formally nominated.",
        "",
        "- **Nominated → Applicant** divides Applicant + Awarded by Nominated + Expression of Interest + Applicant + Awarded.",
        "- **Applicant → Awarded** divides Awarded by Applicant + Awarded.",
        "- **N/A** indicates a zero denominator.",
        "",
        *markdown_table(funnel),
    ])

    lines.extend([
        "",
        "## 3. Nominator analysis",
        "",
        "Award rate divides awarded engagements by all engagements in the group, including Inactive. One person can earn awards in multiple engagements. Groups are sorted by awarded engagements, with ties sorted alphabetically.",
        "",
        f"Nominator uses the engagement-level Nominated By field when present. For **{filled_nominators} engagements**, Nominated By was blank and was filled from Nominator Name in People. Any remaining blanks appear under Unknown.",
        "",
        "The fallback and nomination source both use an exact Person-to-Name match after trimming whitespace and require a unique People record. Blank sources and unmatched or ambiguous names fall under Unknown. People-level values may miss changes across programs or years.",
    ])
    lines.extend(["", NOMINATOR_THRESHOLD_NOTE])
    for column, groups in results["rankings"].items():
        lines.extend(["", f"### {column}", "", *markdown_table(groups)])

    duplicate_nominators = results["nominator_candidates"]
    lines.extend(["", "### Possible duplicate nominators", "", NOMINATOR_DUPLICATE_NOTE, ""])
    lines.extend(
        ["No possible duplicate nominators were found."]
        if duplicate_nominators.empty
        else markdown_table(duplicate_nominators)
    )
    return "\n".join(lines) + "\n"


def health_followups(results):
    # Use the same counts and wording in the app and both downloads.
    missing_email = len(results["missing_email"])
    missing_nominator = len(results["missing_nominator"])
    duplicates = len(results["candidates"])
    return [
        (
            "Missing email",
            (f"{missing_email} people are missing an email. " if missing_email != 1 else "1 person is missing an email. ")
            + "Ask their nominator for contact details, or check their application if no nominator is listed."
            if missing_email else "No people are missing an email.",
        ),
        (
            "No recorded nominator",
            (f"{missing_nominator} people have no recorded nominator. " if missing_nominator != 1 else "1 person has no recorded nominator. ")
            + "Check the original intake record and add the nominator if one was provided."
            if missing_nominator else "No people are missing nominator information.",
        ),
        (
            "Possible duplicate names",
            (f"{duplicates} possible duplicate name pairs were found. " if duplicates != 1 else "1 possible duplicate name pair was found. ")
            + "Compare each pair's organization and contact details before merging records."
            if duplicates else "No possible duplicate name pairs were found.",
        ),
    ]
