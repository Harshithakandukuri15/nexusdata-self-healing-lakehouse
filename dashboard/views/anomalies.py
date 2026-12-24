import pandas as pd
import streamlit as st
import plotly.express as px

from dashboard.components.common import (
    metric_cards,
    number,
    download_report,
)


def render(report, anomaly_records):
    st.header("AI Anomaly Intelligence")

    if not report:
        st.warning("ML evaluation report unavailable.")
        return

    ml = report.get("machine_learning", {})

    metric_cards([
        ("Training records", number(ml.get("training_records"))),
        ("Holdout records", number(ml.get("holdout_records"))),
        ("ML flags", number(ml.get("holdout_ml_flags"))),
        ("Statistical flags", number(ml.get("holdout_statistical_flags"))),
    ])

    evaluation = ml.get("evaluation", {})
    rows = []

    def collect_metrics(obj, label="Evaluation"):
        if isinstance(obj, dict):
            if all(
                key in obj
                for key in ["precision", "recall", "f1"]
            ):
                for metric in ["precision", "recall", "f1"]:
                    rows.append({
                        "detector": label,
                        "metric": metric,
                        "score": obj[metric],
                    })

            for key, value in obj.items():
                if isinstance(value, (dict, list)):
                    collect_metrics(value, key)

        elif isinstance(obj, list):
            for item in obj:
                collect_metrics(item, label)

    collect_metrics(evaluation)

    if rows:
        st.plotly_chart(
            px.bar(
                pd.DataFrame(rows),
                x="metric",
                y="score",
                color="detector",
                barmode="group",
                range_y=[0, 1.05],
                template="plotly_dark",
            ),
            width="stretch",
        )

    if isinstance(anomaly_records, dict):
        anomaly_records = anomaly_records.get(
            "results",
            anomaly_records.get("records", []),
        )

    if isinstance(anomaly_records, list) and anomaly_records:
        df = pd.DataFrame(anomaly_records)

        if "isolation_score" in df.columns:
            st.subheader("Isolation Forest score distribution")

            st.plotly_chart(
                px.histogram(
                    df,
                    x="isolation_score",
                    nbins=50,
                    template="plotly_dark",
                ),
                width="stretch",
            )

        st.subheader("Scored holdout transactions")

        st.dataframe(
            df.head(1000),
            width="stretch",
        )

    st.info(
        "Evaluation uses synthetic anomalies and a holdout "
        "set assumed normal. These are not verified "
        "real-world fraud detection metrics."
    )

    with st.expander("Complete model evaluation"):
        st.json(evaluation)

    download_report(ml, "anomaly_evaluation.json")
