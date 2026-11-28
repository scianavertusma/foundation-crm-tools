"""Write the foundation CRM pipeline report from the clean sample exports."""

from foundation_crm_analysis import (
    ROOT,
    SAMPLE_ENGAGEMENTS,
    SAMPLE_PEOPLE,
    analyze_exports,
    render_report,
)


def main():
    results = analyze_exports(SAMPLE_PEOPLE, SAMPLE_ENGAGEMENTS)
    (ROOT / "report.md").write_text(render_report(results), encoding="utf-8")


if __name__ == "__main__":
    main()
