import json
import streamlit as st
import pandas as pd


def number(value, decimals=0):
    if value is None:
        return "Unavailable"

    try:
        return f"{float(value):,.{decimals}f}"
    except (ValueError, TypeError):
        return str(value)


def metric_cards(items):
    columns = st.columns(len(items))

    for column, item in zip(columns, items):
        column.metric(item[0], item[1])


def download_report(report, filename):
    if report is not None:
        st.download_button(
            "Download JSON report",
            data=json.dumps(
                report, indent=2, default=str
            ),
            file_name=filename,
            mime="application/json",
            key=filename,
        )


def show_checks(checks):
    if isinstance(checks, dict):
        rows = [
            {"Check": name, "Result": str(result)}
            for name, result in checks.items()
        ]

        st.dataframe(
            pd.DataFrame(rows),
            width="stretch",
            hide_index=True,
        )

    elif isinstance(checks, list):
        st.dataframe(
            pd.DataFrame(checks),
            width="stretch",
        )

    else:
        st.info("Detailed check results unavailable.")


def report_table(report):
    if report is None:
        st.warning("Report unavailable.")
        return

    if isinstance(report, list):
        st.dataframe(
            pd.DataFrame(report),
            width="stretch",
        )
    else:
        st.json(report, expanded=False)
