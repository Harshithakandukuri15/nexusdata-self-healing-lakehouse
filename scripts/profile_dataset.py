import pandas as pd
from pathlib import Path
import json
import time

start_time = time.perf_counter()

file_path = Path("data/raw/online_retail_II.xlsx")

print("=" * 65)
print("NEXUSDATA - FULL DATASET PROFILING")
print("=" * 65)

print("\nLoading complete dataset. Please wait...")

sheets = pd.read_excel(
    file_path,
    sheet_name=None,
    engine="openpyxl",
    dtype={"Invoice": "string", "StockCode": "string"}
)

print("\nRecords per worksheet:")

for sheet_name, frame in sheets.items():
    print(sheet_name, ":", len(frame))

df = pd.concat(sheets.values(), ignore_index=True)

del sheets

total_rows = len(df)
total_columns = len(df.columns)

missing = df.isnull().sum()

duplicate_rows = int(df.duplicated().sum())

cancelled_rows = int(
    df["Invoice"].str.startswith("C", na=False).sum()
)

negative_quantity = int((df["Quantity"] < 0).sum())
zero_quantity = int((df["Quantity"] == 0).sum())

negative_price = int((df["Price"] < 0).sum())
zero_price = int((df["Price"] == 0).sum())

print("\n========== DATASET OVERVIEW ==========")

print("Total records:", total_rows)
print("Total columns:", total_columns)
print("Unique invoices:", df["Invoice"].nunique())
print("Unique products:", df["StockCode"].nunique())
print("Unique customers:", df["Customer ID"].nunique())
print("Unique countries:", df["Country"].nunique())

print("\n========== MISSING VALUES ==========")

for column, count in missing.items():
    percentage = (count / total_rows) * 100
    print(f"{column}: {count} ({percentage:.2f}%)")

print("\n========== DATA QUALITY ==========")

print("Repeated identical rows:", duplicate_rows)
print("Cancellation records:", cancelled_rows)
print("Negative quantities:", negative_quantity)
print("Zero quantities:", zero_quantity)
print("Negative prices:", negative_price)
print("Zero prices:", zero_price)

print("\n========== DATE COVERAGE ==========")

print("Earliest transaction:", df["InvoiceDate"].min())
print("Latest transaction:", df["InvoiceDate"].max())

print("\n========== TOP 10 COUNTRIES ==========")

print(df["Country"].value_counts().head(10))

elapsed = round(time.perf_counter() - start_time, 2)

report = {
    "total_records": total_rows,
    "total_columns": total_columns,
    "unique_invoices": int(df["Invoice"].nunique()),
    "unique_products": int(df["StockCode"].nunique()),
    "unique_customers": int(df["Customer ID"].nunique()),
    "unique_countries": int(df["Country"].nunique()),
    "missing_values": {
        column: int(count)
        for column, count in missing.items()
    },
    "repeated_identical_rows": duplicate_rows,
    "cancellation_records": cancelled_rows,
    "negative_quantities": negative_quantity,
    "zero_quantities": zero_quantity,
    "negative_prices": negative_price,
    "zero_prices": zero_price,
    "earliest_transaction": str(df["InvoiceDate"].min()),
    "latest_transaction": str(df["InvoiceDate"].max()),
    "execution_time_seconds": elapsed
}

output_path = Path("outputs/dataset_profile.json")

with output_path.open("w", encoding="utf-8") as file:
    json.dump(report, file, indent=4)

print("\n========== EXECUTION SUMMARY ==========")

print("Execution time:", elapsed, "seconds")
print("Report saved:", output_path)

print("\nSUCCESS: Full dataset profiling completed.")
