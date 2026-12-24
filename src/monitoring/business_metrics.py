import pandas as pd


def prepare_transactions(records):
    df = pd.DataFrame(records)

    required = {
        "event_id", "invoice_id", "customer_id",
        "product_id", "country", "quantity",
        "unit_price", "transaction_time", "event_type"
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if df["event_id"].isna().any():
        raise ValueError("Missing event identifiers")

    if df["event_id"].duplicated().any():
        raise ValueError("Duplicate event identifiers")

    df["quantity"] = pd.to_numeric(
        df["quantity"], errors="raise"
    )

    df["unit_price"] = pd.to_numeric(
        df["unit_price"], errors="raise"
    )

    df["transaction_time"] = pd.to_datetime(
        df["transaction_time"], errors="raise"
    )

    df["transaction_value"] = (
        df["quantity"] * df["unit_price"]
    )

    df["sales_date"] = df["transaction_time"].dt.date

    return df


def business_summary(df):
    sales = df[df["event_type"] == "SALE"]

    adjustments = df[df["event_type"].isin(
        ["RETURN", "CANCELLATION"]
    )]

    gross = float(sales["transaction_value"].sum())
    adjustment = float(
        adjustments["transaction_value"].sum()
    )

    return {
        "transactions": len(df),
        "invoices": int(df["invoice_id"].nunique()),
        "customers": int(df["customer_id"].nunique()),
        "products": int(df["product_id"].nunique()),
        "countries": int(df["country"].nunique()),
        "gross_revenue": round(gross, 2),
        "adjustments": round(adjustment, 2),
        "net_revenue": round(gross + adjustment, 2),
    }


def country_sales(df):
    sales = df[df["event_type"] == "SALE"]

    return (
        sales.groupby("country", as_index=False)
        .agg(
            revenue=("transaction_value", "sum"),
            transactions=("event_id", "count"),
        )
        .sort_values("revenue", ascending=False)
    )


def daily_sales(df):
    sales = df[df["event_type"] == "SALE"]

    return (
        sales.groupby("sales_date", as_index=False)
        .agg(
            revenue=("transaction_value", "sum"),
            transactions=("event_id", "count"),
        )
        .sort_values("sales_date")
    )


def top_products(df, limit=15):
    sales = df[df["event_type"] == "SALE"]

    return (
        sales.groupby("product_id", as_index=False)
        .agg(
            revenue=("transaction_value", "sum"),
            units=("quantity", "sum"),
        )
        .sort_values("revenue", ascending=False)
        .head(limit)
    )
