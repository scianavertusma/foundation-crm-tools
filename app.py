"""Explore foundation CRM exports in Streamlit."""

import pandas as pd
import streamlit as st

from foundation_crm_analysis import (
    MESSY_SAMPLE_NOTE,
    NOMINATOR_DUPLICATE_NOTE,
    NOMINATOR_THRESHOLD_NOTE,
    ROOT,
    SAMPLE_ENGAGEMENTS,
    SAMPLE_PEOPLE,
    STATUSES,
    analyze_exports,
    render_report,
    health_followups,
)


def main():
    st.set_page_config(page_title="Foundation CRM pipeline", layout="wide")
    st.title("Foundation CRM pipeline")
    st.write(
        "Use this tool to check for missing contact information, see how people move "
        "through your programs, and compare where awardees come from. Upload your "
        "People and Engagements exports or try the sample data."
    )

    # Store the chosen data source so the sample stays visible when the page reruns.
    st.session_state.setdefault("use_sample", False)
    sample_choice = st.radio(
        "Fictional sample data", ["Clean sample", "Messy sample"], horizontal=True
    )
    if st.button("Use sample data"):
        st.session_state.use_sample = True

    people_column, engagements_column = st.columns(2)
    with people_column:
        people_upload = st.file_uploader(
            "People CSV", type="csv", on_change=use_uploads
        )
    with engagements_column:
        engagements_upload = st.file_uploader(
            "Engagements CSV", type="csv", on_change=use_uploads
        )

    # Wait until both uploads are present before starting the analysis.
    using_sample = st.session_state.use_sample
    using_messy = using_sample and sample_choice == "Messy sample"
    if using_messy:
        sample_folder = ROOT / "sample_messy"
        people_csv = sample_folder / SAMPLE_PEOPLE.name
        engagements_csv = sample_folder / SAMPLE_ENGAGEMENTS.name
    elif using_sample:
        people_csv, engagements_csv = SAMPLE_PEOPLE, SAMPLE_ENGAGEMENTS
    elif people_upload is not None and engagements_upload is not None:
        people_csv, engagements_csv = people_upload, engagements_upload
        people_csv.seek(0)
        engagements_csv.seek(0)
    else:
        st.info("Upload both CSV files or select Use sample data to see the report.")
        return

    try:
        results = analyze_exports(people_csv, engagements_csv, messy_sample=using_messy)
    except (ValueError, OSError) as error:
        st.error(f"Could not read or analyze the CSV files. {error}")
        return

    # Show the row count before readers interpret any of the rates.
    count = results["engagement_count"]
    if using_sample:
        st.info(f"{sample_choice} (fictional) · {count} engagements. Rates are illustrative rather than conclusive.")
        if count != 52:
            st.warning(f"The sample is expected to contain 52 engagements. It contains {count}.")
    else:
        st.info(f"Uploaded data · {count} engagements. Rates from small groups are illustrative.")

    if using_messy:
        st.caption(MESSY_SAMPLE_NOTE)
    # Keep reports available while a deployment is installing the PDF library.
    try:
        from foundation_crm_pdf import build_pdf
    except ModuleNotFoundError as error:
        if error.name != "reportlab":
            raise
        st.info("PDF download is temporarily unavailable. You can still download the Markdown report below.")
    else:
        st.download_button(
            "Download report (PDF)",
            data=build_pdf(results, sample_choice if using_sample else None),
            file_name="foundation-crm-report.pdf",
            mime="application/pdf",
            type="primary",
        )
    st.download_button(
        "Download Markdown",
        data=render_report(results, sample=using_sample, messy_sample=using_messy),
        file_name="report.md",
        mime="text/markdown",
    )

    st.header("Data health")
    st.caption(f"{results['people_count']} People records reviewed.")
    duplicate_pairs = results["candidates"]
    health = pd.DataFrame({
        "Check": ["Missing email", "No recorded nominator", "Possible duplicate name pairs"],
        "Count": [len(results["missing_email"]), len(results["missing_nominator"]), len(duplicate_pairs)],
        "People to review": [
            ", ".join(results["missing_email"]) or "None",
            ", ".join(results["missing_nominator"]) or "None",
            "See pairs below" if not duplicate_pairs.empty else "None",
        ],
    })
    st.dataframe(health, hide_index=True, width="stretch")

    for label, message in health_followups(results):
        st.markdown(f"**{label}**")
        st.write(message)

    if not duplicate_pairs.empty:
        st.dataframe(duplicate_pairs, hide_index=True, width="stretch")
    st.caption(
        "A nominator is missing when both the name and email are blank. Possible duplicate "
        "names match after removing accents, punctuation, case differences and extra spaces, "
        "or share a last name and first initial."
    )

    st.header("Funnel analysis")
    funnel = results["funnel"]
    st.dataframe(funnel, hide_index=True, width="stretch")
    st.caption(
        "Nominated → Applicant divides Applicant and Awarded by all active statuses. "
        "Applicant → Awarded divides Awarded by Applicant and Awarded. "
        "Inactive engagements have unknown prior stages and are excluded from both rates. "
        "N/A indicates a zero denominator."
    )
    # Chart the same latest-status counts shown in the funnel table.
    if not funnel.empty:
        st.subheader("Latest engagement status by program")
        st.bar_chart(funnel, x="Program", y=STATUSES, stack=False, y_label="Engagements")

    st.header("Nominator analysis")
    st.write(
        f"Filled **{results['filled_nominators']}** blank Nominated By fields using "
        "Nominator Name from the People export. Any remaining blanks appear as Unknown."
    )
    st.caption(
        "Award rate divides awarded engagements by all engagements in the group, including "
        "Inactive. People fields are matched by name when there is exactly one matching record. "
        "Each person's nomination source is used for all their engagements."
    )
    st.caption(NOMINATOR_THRESHOLD_NOTE)
    for column, rankings in results["rankings"].items():
        st.subheader(column)
        st.dataframe(rankings, hide_index=True, width="stretch")

    st.subheader("Possible duplicate nominators")
    st.caption(NOMINATOR_DUPLICATE_NOTE)
    duplicate_nominators = results["nominator_candidates"]
    if duplicate_nominators.empty:
        st.write("No possible duplicate nominators were found.")
    else:
        st.dataframe(duplicate_nominators, hide_index=True, width="stretch")


def use_uploads():
    # Changing either upload switches the app back to the uploaded files.
    st.session_state.use_sample = False


if __name__ == "__main__":
    main()
