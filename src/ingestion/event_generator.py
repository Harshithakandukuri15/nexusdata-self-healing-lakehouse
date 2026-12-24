import json
import hashlib
import argparse
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from collections import Counter

import pandas as pd


DATASET = Path("data/raw/online_retail_II.xlsx")
OUTPUT = Path("data/raw/transaction_events.jsonl")
SOURCE = "uci_online_retail_ii"
SCHEMA_VERSION = "1.0.0"


def normalize_identifier(value):
    if pd.isna(value):
        return None

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    return str(value).strip()


def generate_event_id(sheet_name, row_number):
    identity = f"{SOURCE}|{sheet_name}|{row_number}"

    return hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()


def classify_event(invoice, quantity, price):
    if invoice.upper().startswith("C"):
        return "CANCELLATION"

    if quantity < 0:
        return "RETURN"

    if quantity > 0 and price > 0:
        return "SALE"

    return "OTHER"


def create_event(row, sheet_name, row_number):
    invoice = normalize_identifier(row["Invoice"])
    quantity = int(row["Quantity"])
    price = Decimal(str(row["Price"]))

    event = {
        "event_id": generate_event_id(
            sheet_name, row_number
        ),
        "invoice_id": invoice,
        "product_id": normalize_identifier(
            row["StockCode"]
        ),
        "description": (
            None if pd.isna(row["Description"])
            else str(row["Description"])
        ),
        "quantity": quantity,
        "unit_price": str(price),
        "customer_id": normalize_identifier(
            row["Customer ID"]
        ),
        "country": str(row["Country"]),
        "transaction_time": pd.Timestamp(
            row["InvoiceDate"]
        ).isoformat(),
        "ingestion_time": datetime.now(
            timezone.utc
        ).isoformat(),
        "event_type": classify_event(
            invoice, quantity, price
        ),
        "source": SOURCE,
        "source_sheet": sheet_name,
        "source_row": row_number,
        "schema_version": SCHEMA_VERSION
    }

    return event


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=10000
    )

    args = parser.parse_args()

    if args.limit <= 0:
        parser.error("--limit must be positive")

    start = time.perf_counter()

    total_events = 0
    event_counts = Counter()

    print("=" * 60)
    print("NEXUSDATA - TRANSACTION EVENT GENERATOR")
    print("=" * 60)

    print("Requested events:", args.limit)

    with pd.ExcelFile(
        DATASET, engine="openpyxl"
    ) as workbook:

        with OUTPUT.open(
            "w", encoding="utf-8"
        ) as output_file:

            for sheet in workbook.sheet_names:

                remaining = args.limit - total_events

                if remaining <= 0:
                    break

                print("\nReading worksheet:", sheet)

                df = pd.read_excel(
                    workbook,
                    sheet_name=sheet,
                    nrows=remaining
                )

                for index, row in df.iterrows():

                    event = create_event(
                        row,
                        sheet,
                        index + 2
                    )

                    output_file.write(
                        json.dumps(
                            event,
                            ensure_ascii=False,
                            allow_nan=False
                        ) + "\n"
                    )

                    event_counts[event["event_type"]] += 1
                    total_events += 1

                    if total_events % 1000 == 0:
                        print(
                            "Generated events:",
                            total_events
                        )

    elapsed = time.perf_counter() - start

    print("\n========== EVENT SUMMARY ==========")
    print("Total generated events:", total_events)

    for event_type, count in event_counts.items():
        print(event_type, ":", count)

    print("\nExecution time:", round(elapsed, 2), "seconds")

    print(
        "Generation rate:",
        round(total_events / elapsed, 2),
        "events/second"
    )

    print("Output file:", OUTPUT)
    print("Output size (MB):",
          round(OUTPUT.stat().st_size / 1024**2, 2))

    print("\nSUCCESS: Transaction generation completed.")


if __name__ == "__main__":
    main()
