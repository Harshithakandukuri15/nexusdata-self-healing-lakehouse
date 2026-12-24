import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
import pandas as pd
import plotly.express as px

from src.monitoring.report_loader import (
    load_all_reports,
    read_transactions,
    report_metadata,
)

from src.monitoring.business_metrics import (
    prepare_transactions,
    business_summary,
)

from dashboard.components.common import (
    number,
    metric_cards,
    show_checks,
)

from dashboard.views import (
    business,
    quality,
    anomalies,
    recovery,
    cloud,
    performance,
)

st.set_page_config(
    page_title="NexusData Control Center",
    page_icon="N",
    layout="wide",
    initial_sidebar_state="expanded",
)

css = ROOT / "dashboard/styles/dashboard.css"

if css.exists():
    st.markdown(
        f"<style>{css.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=30)
def load_data():
    return prepare_transactions(read_transactions())


st.markdown(
    """
    <div class="nexus-header">
        <h1>NEXUSDATA</h1>
        <p>Data Intelligence & Self-Healing Control Center</p>
    </div>
    """,
    unsafe_allow_html=True,
)

reports = load_all_reports()

try:
    transactions = load_data()
except (FileNotFoundError, ValueError) as error:
    transactions = None
    st.warning(f"Transaction data unavailable: {error}")

with st.sidebar:
    st.title("Control Center")

    page = st.radio(
        "Navigation",
        [
            "Platform Overview",
            "Business Intelligence",
            "Data Quality",
            "AI Anomaly Intelligence",
            "Self-Healing",
            "Cloud Operations",
            "Performance",
            "System Reports",
        ],
    )

    st.divider()

    if st.button("Refresh local data"):
        st.cache_data.clear()
        st.rerun()

    st.caption("NexusData | Phase 9")
    st.caption("Historical replay environment")
    st.caption("Local reports and cloud job snapshots")

if page == "Platform Overview":
    st.header("Platform Overview")

    quality_report = reports.get("quality") or {}
    recovery_report = reports.get("recovery") or {}
    lakehouse = reports.get("lakehouse") or {}

    quality_data = quality_report.get("quality", {})

    score = quality_data.get(
        "quality_score",
        quality_data.get("score"),
    )

    summary = (
        business_summary(transactions)
        if transactions is not None else {}
    )

    metric_cards([
        ("Source transactions", number(summary.get("transactions"))),
        ("Local quality score", number(score, 2)),
        ("Repaired records", number(
            recovery_report.get("repaired_records")
        )),
        ("Unresolved records", number(
            recovery_report.get("unresolved_records")
        )),
    ])

    st.subheader("Pipeline health")

    statuses = []

    for name in ["lakehouse", "quality", "recovery"]:
        report = reports.get(name)

        statuses.append({
            "component": name.title(),
            "status": (
                report.get("status", "Report available")
                if isinstance(report, dict)
                else "Unavailable"
            ),
        })

    st.dataframe(
        pd.DataFrame(statuses),
        width="stretch",
        hide_index=True,
    )

    failure = recovery_report.get("failure_simulation", {})

    stages = [
        ("Baseline", failure.get("records_before_failure")),
        ("Simulated failure", failure.get("records_after_failure")),
        ("Recovered", failure.get("records_after_recovery")),
    ]

    if all(value is not None for _, value in stages):
        st.subheader("Recovery demonstration")

        st.plotly_chart(
            px.line(
                pd.DataFrame(
                    stages,
                    columns=["stage", "records"],
                ),
                x="stage",
                y="records",
                markers=True,
                text="records",
                template="plotly_dark",
            ),
            width="stretch",
        )

    st.subheader("Lakehouse verification")

    show_checks(lakehouse.get("checks"))

    with st.expander("Complete lakehouse report"):
        st.json(lakehouse)

elif page == "Business Intelligence":
    if transactions is not None:
        business.render(transactions)
    else:
        st.warning("Business data unavailable.")

elif page == "Data Quality":
    quality.render(reports.get("quality"))

elif page == "AI Anomaly Intelligence":
    anomalies.render(
        reports.get("quality"),
        reports.get("anomalies"),
    )

elif page == "Self-Healing":
    recovery.render(
        reports.get("recovery"),
        reports.get("incidents"),
    )

elif page == "Cloud Operations":
    cloud.render(reports.get("cloud"))

elif page == "Performance":
    performance.render(reports.get("benchmark"))

elif page == "System Reports":
    st.header("System Reports and Data Provenance")

    rows = []

    for name in reports:
        rows.append({
            "report": name,
            **report_metadata(name),
        })

    st.dataframe(
        pd.DataFrame(rows),
        width="stretch",
        hide_index=True,
    )

    selected = st.selectbox(
        "Inspect report",
        list(reports),
    )

    report = reports[selected]

    if report is None:
        st.warning("Selected report is unavailable.")
    else:
        st.json(report, expanded=False)

st.divider()
st.caption(
    "NexusData | Kafka - PySpark - Delta Lake - "
    "Databricks - Machine Learning"
)
