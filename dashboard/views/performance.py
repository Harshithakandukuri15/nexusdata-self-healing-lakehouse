import pandas as pd
import streamlit as st
import plotly.express as px

from dashboard.components.common import download_report


def render(report):
    st.header("Performance Benchmarking")

    if not report:
        st.warning("Benchmark report unavailable.")
        return

    st.caption(report.get("generated_at", ""))
    st.write(report.get("methodology", ""))

    df = pd.DataFrame(report.get("results", []))

    if not df.empty:
        st.subheader("Measured component throughput")

        st.plotly_chart(
            px.bar(
                df,
                x="operation",
                y="records_per_second",
                color=df["records"].astype(str),
                barmode="group",
                template="plotly_dark",
            ),
            width="stretch",
        )

        st.subheader("Measured execution latency")

        st.plotly_chart(
            px.bar(
                df,
                x="operation",
                y="median_seconds",
                color=df["records"].astype(str),
                barmode="group",
                template="plotly_dark",
            ),
            width="stretch",
        )

        st.dataframe(
            df.drop(
                columns=["individual_seconds"],
                errors="ignore",
            ),
            width="stretch",
            hide_index=True,
        )

    st.info(report.get("limitations", ""))

    download_report(report, "benchmark_report.json")
