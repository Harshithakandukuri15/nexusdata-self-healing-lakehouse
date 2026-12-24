import pandas as pd
import streamlit as st
import plotly.express as px

from dashboard.components.common import (
    number,
    metric_cards,
    show_checks,
    download_report,
)


def render(report):
    st.header("Data Quality Intelligence")

    if not report:
        st.warning("Local quality report unavailable.")
        return

    quality = report.get("quality", {})

    score = quality.get("quality_score")
    if score is None:
        score = quality.get("score")

    metric_cards([
        ("Quality score", number(score, 2)),
        ("Status", quality.get("status", "Unavailable")),
        ("Incidents", number(report.get("incidents_generated"))),
    ])

    metrics = []

    for key in [
        "validity", "uniqueness",
        "completeness", "schema_conformity",
    ]:
        value = quality.get(key)

        if value is not None:
            metrics.append({
                "dimension": key.replace("_", " ").title(),
                "score": value,
            })

    if metrics:
        st.plotly_chart(
            px.bar(
                pd.DataFrame(metrics),
                x="dimension",
                y="score",
                color="dimension",
                range_y=[0, 100],
                template="plotly_dark",
            ),
            width="stretch",
        )

    issues = quality.get("issue_counts", {})

    if isinstance(issues, dict) and issues:
        faults = pd.DataFrame([
            {"fault": key, "records": value}
            for key, value in issues.items()
        ])

        st.subheader("Detected data quality faults")

        st.plotly_chart(
            px.bar(
                faults,
                x="records",
                y="fault",
                orientation="h",
                color="fault",
                template="plotly_dark",
            ),
            width="stretch",
        )

    st.subheader("Rule evaluation")
    st.json(report.get("rule_evaluation", {}))

    st.subheader("Integrity verification")
    show_checks(report.get("checks"))

    with st.expander("Complete quality measurements"):
        st.json(quality)

    download_report(report, "quality_report.json")
