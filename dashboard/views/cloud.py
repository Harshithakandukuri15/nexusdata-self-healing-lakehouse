import pandas as pd
import streamlit as st
import plotly.express as px

from src.monitoring.cloud_monitor import collect_cloud_status
from dashboard.components.common import download_report


def render(report):
    st.header("Databricks Cloud Operations")

    st.caption(
        "Cloud status is a timestamped snapshot retrieved "
        "through the authenticated Databricks CLI."
    )

    if st.button("Refresh cloud status"):
        with st.spinner("Retrieving Databricks job status..."):
            try:
                report = collect_cloud_status()
                st.success("Cloud snapshot refreshed.")
            except Exception as error:
                st.error(
                    f"Cloud refresh failed: {type(error).__name__}"
                )

    if not report:
        st.warning("No cloud monitoring snapshot available.")
        return

    st.metric(
        "Latest workflow result",
        report.get("result") or report.get("lifecycle", "Unknown"),
    )

    st.caption(
        f"Collected at: {report.get('collected_at', 'Unknown')}"
    )

    tasks = pd.DataFrame(report.get("tasks", []))

    if not tasks.empty:
        st.subheader("Automated task execution")

        st.dataframe(
            tasks,
            width="stretch",
            hide_index=True,
        )

        if "execution_seconds" in tasks.columns:
            st.plotly_chart(
                px.bar(
                    tasks,
                    x="task",
                    y="execution_seconds",
                    color="result",
                    template="plotly_dark",
                ),
                width="stretch",
            )

    history = pd.DataFrame(report.get("history", []))

    if not history.empty:
        st.subheader("Recent workflow runs")

        st.dataframe(
            history,
            width="stretch",
            hide_index=True,
        )

    st.info(
        "Refreshing this page reads job status only. "
        "It does not launch a new cloud job."
    )

    download_report(report, "cloud_status.json")
