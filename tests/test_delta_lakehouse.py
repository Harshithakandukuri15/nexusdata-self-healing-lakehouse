import json
from pathlib import Path
from importlib.metadata import version

import pytest

from src.lakehouse.lakehouse_pipeline import (
    BRONZE,
    SILVER,
    QUARANTINE,
    GOLD,
    uri
)


def load_report(name):
    return json.loads(
        (Path("outputs") / name).read_text(
            encoding="utf-8"
        )
    )


def test_delta_dependency():
    assert version("delta-spark") == "4.0.0"


def test_spark_dependency():
    assert version("pyspark") == "4.0.1"


def test_layer_paths_are_distinct():
    assert len({
        str(BRONZE),
        str(SILVER),
        str(QUARANTINE),
        str(GOLD)
    }) == 4


def test_delta_path_uri(tmp_path):
    assert uri(tmp_path).startswith("file:")


@pytest.mark.integration
def test_bronze_record_count():
    report = load_report("delta_lakehouse_report.json")
    assert report["bronze_records"] == 10600


@pytest.mark.integration
def test_silver_record_count():
    report = load_report("delta_lakehouse_report.json")
    assert report["silver_records"] == 10000


@pytest.mark.integration
def test_quarantine_record_count():
    report = load_report("delta_lakehouse_report.json")
    assert report["quarantine_records"] == 600


@pytest.mark.integration
def test_invalid_and_duplicate_counts():
    report = load_report("delta_lakehouse_report.json")
    assert report["invalid_records"] == 500
    assert report["duplicate_records"] == 100


@pytest.mark.integration
def test_record_conservation():
    report = load_report("delta_lakehouse_report.json")
    assert report["bronze_records"] == (
        report["silver_records"]
        + report["quarantine_records"]
    )


@pytest.mark.integration
def test_payload_integrity():
    report = load_report("delta_lakehouse_report.json")
    assert report["missing_payloads"] == 0
    assert report["unexpected_payloads"] == 0


@pytest.mark.integration
def test_gold_tables():
    report = load_report("delta_lakehouse_report.json")
    assert len(report["gold_tables"]) == 7


@pytest.mark.integration
def test_silver_merge_idempotency():
    report = load_report("delta_lakehouse_report.json")
    assert report["merge_verification"]["passed"]


@pytest.mark.integration
def test_lakehouse_verification():
    report = load_report("delta_lakehouse_report.json")
    assert report["status"] == "PASS"
    assert all(report["checks"].values())


@pytest.mark.integration
def test_delta_features():
    report = load_report("delta_feature_report.json")
    assert report["status"] == "PASS"
    assert all(report["checks"].values())


@pytest.mark.integration
def test_delta_transaction_logs():
    assert (BRONZE / "_delta_log").is_dir()
    assert (SILVER / "_delta_log").is_dir()
    assert (QUARANTINE / "_delta_log").is_dir()
