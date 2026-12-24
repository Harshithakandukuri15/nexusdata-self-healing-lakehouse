import streamlit as st
import plotly.express as px

from src.monitoring.business_metrics import (
    business_summary,
    country_sales,
    daily_sales,
    top_products,
)

from dashboard.components.common import (
    metric_cards,
    number,
)


def render(df):
    st.header("Executive Business Intelligence")

    st.caption(
        "Source: historical UCI Online Retail II "
        "transaction replay. Currency: GBP."
    )

    countries = sorted(
        df["country"].dropna().unique().tolist()
    )

    selected = st.multiselect(
        "Filter countries",
        countries,
        default=[],
    )

    filtered = (
        df[df["country"].isin(selected)]
        if selected else df
    )

    summary = business_summary(filtered)

    metric_cards([
        ("Transactions", number(summary["transactions"])),
        ("Gross revenue", f"GBP {summary['gross_revenue']:,.2f}"),
        ("Net revenue", f"GBP {summary['net_revenue']:,.2f}"),
    ])

    metric_cards([
        ("Customers", number(summary["customers"])),
        ("Products", number(summary["products"])),
        ("Countries", number(summary["countries"])),
        ("Invoices", number(summary["invoices"])),
    ])

    st.subheader("Daily sales revenue")

    st.plotly_chart(
        px.line(
            daily_sales(filtered),
            x="sales_date",
            y="revenue",
            markers=True,
            template="plotly_dark",
        ),
        width="stretch",
    )

    left, right = st.columns(2)

    with left:
        st.subheader("Revenue by country")

        st.plotly_chart(
            px.bar(
                country_sales(filtered).head(15),
                x="revenue",
                y="country",
                orientation="h",
                template="plotly_dark",
            ),
            width="stretch",
        )

    with right:
        st.subheader("Transaction categories")

        counts = (
            filtered["event_type"]
            .value_counts()
            .rename_axis("event_type")
            .reset_index(name="records")
        )

        st.plotly_chart(
            px.pie(
                counts,
                names="event_type",
                values="records",
                hole=0.55,
                template="plotly_dark",
            ),
            width="stretch",
        )

    st.subheader("Top-performing products")

    st.dataframe(
        top_products(filtered),
        width="stretch",
        hide_index=True,
    )

    st.download_button(
        "Download filtered transactions",
        filtered.to_csv(index=False),
        file_name="nexusdata_transactions.csv",
        mime="text/csv",
    )
