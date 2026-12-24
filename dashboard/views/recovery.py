import pandas as pd
import streamlit as st
import plotly.express as px

from dashboard.components.common import (
    number,
    metric_cards,
    show_checks,
    download_report,
    report_table,
)


def render(report, incidents):
    st.header("Self-Healing Control Center")

    if not report:
        st.warning("Recovery report unavailable.")
        return

    metric_cards([
        ("Repaired", number(report.get("repaired_records"))),
        ("Duplicates suppressed", number(report.get("duplicates_suppressed"))),
        ("Unresolved", number(report.get("unresolved_records"))),
    ])

    failure = report.get("failure_simulation", {})

    metric_cards([
        ("Recovery seconds", number(failure.get("recovery_seconds"), 3)),
        ("Records/second", number(
            failure.get("recovery_throughput_records_per_second"),
            2,
        )),
        ("Missing records detected", number(
            failure.get("records_detected_missing")
        )),
    ])

    stages = [
        ("Before failure", failure.get("records_before_failure")),
        ("After failure", failure.get("records_after_failure")),
        ("After recovery", failure.get("records_after_recovery")),
    ]

    if all(value is not None for _, value in stages):
        frame = pd.DataFrame(
            stages, columns=["stage", "records"]
        )

        st.plotly_chart(
            px.line(
                frame,
                x="stage",
                y="records",
                markers=True,
                text="records",
                template="plotly_dark",
            ),
            width="stretch",
        )

    st.subheader("Recovery integrity checks")
    show_checks(report.get("checks"))

    st.subheader("Incident monitoring")
    report_table(incidents)

    st.caption(
        "Recovery is performed in an isolated sandbox. "
        "ML anomaly flags do not automatically trigger repairs."
    )

    download_report(report, "recovery_report.json")
