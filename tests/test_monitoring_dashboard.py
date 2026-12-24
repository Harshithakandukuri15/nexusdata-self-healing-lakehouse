import json
import pytest

from src.monitoring.report_loader import (
    load_report,
    report_metadata,
)

from src.monitoring.business_metrics import (
    prepare_transactions,
    business_summary,
    country_sales,
    daily_sales,
    top_products,
)

from src.monitoring.cloud_monitor import normalize_items
from src.benchmarking.benchmark_pipeline import measure


def sample_records():
    base = {
        "invoice_id": "I1",
        "customer_id": "C1",
        "product_id": "P1",
        "country": "France",
        "transaction_time": "2009-12-01T10:00:00",
        "unit_price": "10",
    }

    return [
        {
            **base,
            "event_id": "E1",
            "quantity": "3",
            "event_type": "SALE",
        },
        {
            **base,
            "event_id": "E2",
            "quantity": "-1",
            "event_type": "RETURN",
        },
    ]


def test_missing_report(tmp_path):
    assert load_report("quality", tmp_path) is None


def test_unknown_report(tmp_path):
    with pytest.raises(ValueError):
        load_report("unknown", tmp_path)


def test_load_report(tmp_path):
    folder = tmp_path / "outputs"
    folder.mkdir()

    path = folder / "phase06_quality_report.json"

    path.write_text(
        json.dumps({"status": "PASS"}),
        encoding="utf-8",
    )

    assert load_report(
        "quality", tmp_path
    )["status"] == "PASS"


def test_report_metadata_missing(tmp_path):
    assert report_metadata(
        "quality", tmp_path
    )["available"] is False


def test_transaction_values():
    df = prepare_transactions(sample_records())

    assert df["transaction_value"].tolist() == [30, -10]


def test_business_summary():
    summary = business_summary(
        prepare_transactions(sample_records())
    )

    assert summary["transactions"] == 2
    assert summary["gross_revenue"] == 30
    assert summary["adjustments"] == -10
    assert summary["net_revenue"] == 20


def test_country_sales():
    result = country_sales(
        prepare_transactions(sample_records())
    )

    assert result.iloc[0]["country"] == "France"
    assert result.iloc[0]["revenue"] == 30


def test_daily_sales():
    result = daily_sales(
        prepare_transactions(sample_records())
    )

    assert len(result) == 1
    assert result.iloc[0]["revenue"] == 30


def test_top_products():
    result = top_products(
        prepare_transactions(sample_records())
    )

    assert result.iloc[0]["units"] == 3


def test_duplicate_event_rejected():
    records = sample_records()
    records.append(records[0].copy())

    with pytest.raises(ValueError):
        prepare_transactions(records)


def test_invalid_quantity_rejected():
    records = sample_records()
    records[0]["quantity"] = "INVALID"

    with pytest.raises(ValueError):
        prepare_transactions(records)


def test_cloud_response_list():
    assert normalize_items(
        [{"job_id": 1}], "jobs"
    ) == [{"job_id": 1}]


def test_cloud_response_dictionary():
    assert normalize_items(
        {"jobs": [{"job_id": 1}]}, "jobs"
    ) == [{"job_id": 1}]


def test_cloud_response_empty():
    assert normalize_items({}, "jobs") == []


def test_benchmark_measurement():
    result = measure(
        lambda: sum(range(100)),
        100,
        repetitions=3,
    )

    assert result["records"] == 100
    assert result["repetitions"] == 3
    assert result["median_seconds"] >= 0
    assert len(result["individual_seconds"]) == 3
