import json

from pathlib import Path
from decimal import Decimal

import pytest

from pyspark.sql import SparkSession

from src.processing.spark_schema import (
    RAW_EVENT_SCHEMA,
    TRANSACTION_SCHEMA
)

from src.processing.spark_transformations import (
    transform_transactions
)

from src.processing.spark_analytics import (
    prepare_analytics_data,
    QUERIES
)


@pytest.fixture(scope="module")
def spark():

    session = (

        SparkSession.builder

        .appName("NexusData-Automated-Tests")

        .master("local[2]")

        .config("spark.driver.memory", "1g")

        .config("spark.sql.shuffle.partitions", "2")

        .config("spark.sql.session.timeZone", "UTC")

        .config("spark.ui.enabled", "false")

        .getOrCreate()

    )

    session.sparkContext.setLogLevel("ERROR")

    yield session

    session.stop()


def create_record(event_id="event-001", offset=0, **changes):

    event = {

        "event_id": event_id,

        "invoice_id": "INV001",

        "product_id": "P001",

        "description": "Sample product",

        "quantity": "5",

        "unit_price": "10.50",

        "customer_id": "C001",

        "country": "France",

        "transaction_time": "2010-01-01T10:00:00",

        "ingestion_time": "2026-12-24T10:00:00+00:00",

        "event_type": "SALE",

        "source": "test",

        "source_sheet": "test_sheet",

        "source_row": 2,

        "schema_version": "1.0.0"

    }

    event.update(changes)

    return {

        "event": event,

        "kafka_metadata": {

            "topic": "test.transactions",

            "partition": 0,

            "offset": offset,

            "consumed_at": "2026-12-24T10:00:01+00:00"

        }

    }


def create_dataframe(spark, records):

    return spark.createDataFrame(
        records,
        schema=RAW_EVENT_SCHEMA
    )


def test_transaction_schema():

    assert len(TRANSACTION_SCHEMA.fields) == 15

    assert "event_id" in TRANSACTION_SCHEMA.fieldNames()

    assert "quantity" in TRANSACTION_SCHEMA.fieldNames()


def test_raw_event_schema():

    assert RAW_EVENT_SCHEMA.fieldNames() == [
        "event",
        "kafka_metadata"
    ]


def test_valid_transaction(spark):

    df = create_dataframe(
        spark,
        [create_record()]
    )

    row = transform_transactions(df).first()

    assert row.quantity_typed == 5

    assert row.unit_price_typed == Decimal("10.5000")

    assert row.has_validation_error is False


def test_transaction_value(spark):

    df = create_dataframe(
        spark,
        [create_record()]
    )

    row = transform_transactions(df).first()

    assert row.transaction_value == Decimal("52.50")


@pytest.mark.parametrize(

    "changes,expected_flag",

    [

        (
            {"invoice_id": None},
            "missing_invoice_id"
        ),

        (
            {"invoice_id": ""},
            "missing_invoice_id"
        ),

        (
            {"quantity": "INVALID"},
            "invalid_quantity"
        ),

        (
            {"unit_price": "CORRUPTED"},
            "invalid_price"
        ),

        (
            {"transaction_time": "INVALID_DATE"},
            "invalid_timestamp"
        ),

        (
            {"schema_version": "99.0.0"},
            "invalid_schema_version"
        )

    ]

)
def test_invalid_transactions(
    spark,
    changes,
    expected_flag
):

    df = create_dataframe(
        spark,
        [create_record(**changes)]
    )

    row = transform_transactions(df).first()

    assert row[expected_flag] is True

    assert row.has_validation_error is True


def test_optional_customer_id(spark):

    df = create_dataframe(

        spark,

        [create_record(customer_id=None)]

    )

    row = transform_transactions(df).first()

    assert row.has_validation_error is False


def test_negative_quantity_return(spark):

    df = create_dataframe(

        spark,

        [
            create_record(
                quantity="-2",
                event_type="RETURN"
            )
        ]

    )

    row = transform_transactions(df).first()

    assert row.quantity_typed == -2

    assert row.has_validation_error is False

    assert row.transaction_value == Decimal("-21.00")


def test_deduplication(spark):

    records = [

        create_record(
            event_id="event-001",
            offset=0
        ),

        create_record(
            event_id="event-001",
            offset=1
        ),

        create_record(
            event_id="event-002",
            offset=2
        )

    ]

    df = create_dataframe(spark, records)

    transformed = transform_transactions(df)

    result = prepare_analytics_data(transformed)

    assert result.count() == 2

    first = result.filter(
        "event_id = 'event-001'"
    ).first()

    assert first.kafka_offset == 0


def test_invalid_record_exclusion(spark):

    records = [

        create_record(event_id="valid-001"),

        create_record(
            event_id="invalid-001",
            offset=1,
            quantity="INVALID"
        )

    ]

    df = create_dataframe(spark, records)

    result = prepare_analytics_data(
        transform_transactions(df)
    )

    assert result.count() == 1

    assert result.first().event_id == "valid-001"


def test_null_event_id_exclusion(spark):

    df = create_dataframe(

        spark,

        [create_record(event_id=None)]

    )

    result = prepare_analytics_data(
        transform_transactions(df)
    )

    assert result.count() == 0


def test_spark_sql_revenue(spark):

    records = [

        create_record(
            event_id="sale-001",
            offset=0
        ),

        create_record(
            event_id="return-001",
            offset=1,
            quantity="-2",
            event_type="RETURN"
        )

    ]

    df = create_dataframe(spark, records)

    analytics = prepare_analytics_data(
        transform_transactions(df)
    )

    analytics.createOrReplaceTempView(
        "transactions"
    )

    result = spark.sql(
        QUERIES["revenue_summary"]
    ).first()

    assert result.gross_sales_value == Decimal("52.50")

    assert result.signed_adjustment_value == Decimal("-21.00")

    assert result.net_transaction_value == Decimal("31.50")


def read_report(filename):

    path = Path("outputs") / filename

    assert path.exists(), f"Missing report: {path}"

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


@pytest.mark.integration
def test_transformation_report():

    report = read_report(
        "spark_transformation_report.json"
    )

    assert report["status"] == "PASS"

    assert all(report["checks"].values())


@pytest.mark.integration
def test_profiling_report():

    report = read_report(
        "spark_profiling_report.json"
    )

    assert report["status"] == "PASS"

    assert report["total_events"] == 10600

    assert report["data_quality"]["duplicate_events"] == 100

    assert report["data_quality"]["has_validation_error"] == 500


@pytest.mark.integration
def test_business_analytics_report():

    report = read_report(
        "spark_business_analytics.json"
    )

    assert report["status"] == "PASS"

    assert report["analytics_ready_events"] == 10000

    assert report["invalid_events_excluded"] == 500

    assert report["duplicates_excluded"] == 100

    assert report["sql_queries_executed"] == 7


@pytest.mark.integration
def test_benchmark_report():

    report = read_report(
        "spark_benchmark_report.json"
    )

    assert report["status"] == "PASS"

    assert len(report["benchmark_configurations"]) == 4

    assert report["checks"]["results_consistent"] is True


@pytest.mark.integration
def test_streaming_integrity():

    report = read_report(
        "streaming_before_restart.json"
    )

    assert report["status"] == "PASS"

    assert report["persisted_events"] == 10600

    assert report["missing_payloads"] == 0

    assert report["repeated_kafka_offsets"] == 0


@pytest.mark.integration
def test_checkpoint_recovery():

    report = read_report(
        "streaming_recovery_report.json"
    )

    assert report["Recovery_Passed"] is True

    assert report["Before_Restart"] == 10600

    assert report["After_Restart"] == 10600

    assert report["Additional_Records"] == 0

    assert report["Missing_Payloads"] == 0

    assert report["Repeated_Offsets"] == 0
