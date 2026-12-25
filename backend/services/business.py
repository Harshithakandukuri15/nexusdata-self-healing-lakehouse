import json
from collections import defaultdict, Counter
from decimal import Decimal
from functools import lru_cache

from backend.core.settings import DATA_DIR


SOURCE = DATA_DIR / "raw" / "transaction_events.jsonl"


@lru_cache(maxsize=2)
def aggregate_transactions(path, modified_ns):
    invoices = set()
    customers = set()
    products = set()
    countries = set()

    daily = defaultdict(Decimal)
    country_revenue = defaultdict(Decimal)
    product_revenue = defaultdict(Decimal)

    descriptions = {}
    event_types = Counter()

    gross = Decimal("0")
    adjustments = Decimal("0")
    total = 0

    with open(path, encoding="utf-8-sig") as file:
        for line in file:
            if not line.strip():
                continue

            event = json.loads(line)

            quantity = Decimal(str(event["quantity"]))
            price = Decimal(str(event["unit_price"]))

            if not quantity.is_finite() or not price.is_finite():
                raise ValueError("Non-finite transaction value")

            value = quantity * price

            event_type = event.get("event_type", "OTHER")
            country = event.get("country") or "Unknown"
            product = event.get("product_id")
            date = event["transaction_time"][:10]

            total += 1
            event_types[event_type] += 1

            if event.get("invoice_id"):
                invoices.add(event["invoice_id"])

            if event.get("customer_id"):
                customers.add(event["customer_id"])

            if product:
                products.add(product)

            countries.add(country)

            if event_type == "SALE":
                gross += value
                daily[date] += value
                country_revenue[country] += value

                if product:
                    product_revenue[product] += value
                    descriptions[product] = (
                        event.get("description") or product
                    )

            elif event_type in ("RETURN", "CANCELLATION"):
                adjustments += value

    def money(value):
        return float(round(value, 2))

    return {
        "available": True,
        "source": "transaction_events.jsonl",
        "currency": "GBP",
        "scope": "Historical trusted-source transaction replay",
        "overview": {
            "transactions": total,
            "invoices": len(invoices),
            "customers": len(customers),
            "products": len(products),
            "countries": len(countries),
            "gross_revenue": money(gross),
            "revenue_adjustments": money(adjustments),
            "net_revenue": money(gross + adjustments),
        },
        "daily_sales": [
            {
                "date": date,
                "revenue": money(value),
            }
            for date, value in sorted(daily.items())
        ],
        "country_performance": [
            {
                "country": country,
                "revenue": money(value),
            }
            for country, value in sorted(
                country_revenue.items(),
                key=lambda item: item[1],
                reverse=True,
            )
        ],
        "top_products": [
            {
                "product_id": product,
                "description": descriptions[product],
                "revenue": money(value),
            }
            for product, value in sorted(
                product_revenue.items(),
                key=lambda item: item[1],
                reverse=True,
            )[:20]
        ],
        "event_types": [
            {
                "event_type": name,
                "count": count,
            }
            for name, count in sorted(event_types.items())
        ],
    }


def get_business_metrics():
    if not SOURCE.is_file():
        return {
            "available": False,
            "message": "Trusted transaction source is unavailable.",
        }

    try:
        return aggregate_transactions(
            str(SOURCE),
            SOURCE.stat().st_mtime_ns,
        )
    except (OSError, ValueError, KeyError, ArithmeticError):
        return {
            "available": False,
            "message": "Transaction source could not be aggregated.",
        }
