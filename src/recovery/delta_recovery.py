import json
from pathlib import Path
from uuid import uuid4

from delta.tables import DeltaTable

from pyspark.sql.types import (
    StructType,
    StructField,
    StringType
)

from src.recovery.trusted_source import (
    canonical_json,
    payload_hash,
    reconcile_payloads
)


SCHEMA = StructType([
    StructField("event_id", StringType(), False),
    StructField("raw_payload", StringType(), False),
    StructField("payload_hash", StringType(), False)
])


def events_dataframe(spark, records):
    rows = [
        (
            event["event_id"],
            canonical_json(event),
            payload_hash(event)
        )
        for event in records
    ]

    return spark.createDataFrame(rows, SCHEMA)


def create_sandbox(spark, records):
    path = (
        Path("data/recovery")
        / f"run-{uuid4().hex}"
        / "transactions"
    ).resolve()

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    events_dataframe(
        spark, records
    ).write.format("delta").mode(
        "errorifexists"
    ).save(path.as_uri())

    return path


def read_events(spark, path, version=None):
    reader = spark.read.format("delta")

    if version is not None:
        reader = reader.option(
            "versionAsOf", version
        )

    rows = reader.load(
        path.resolve().as_uri()
    ).collect()

    records = []

    for row in rows:
        event = json.loads(row.raw_payload)

        if (
            event["event_id"] != row.event_id
            or payload_hash(event) != row.payload_hash
        ):
            raise RuntimeError(
                "Stored payload integrity failure."
            )

        records.append(event)

    return records


def latest_version(spark, path):
    table = DeltaTable.forPath(
        spark, path.resolve().as_uri()
    )

    return int(
        table.history(1).select("version").first()[0]
    )


def merge_events(spark, path, records):
    if not records:
        return

    incoming = {}

    for event in records:
        event_id = event["event_id"]

        if event_id in incoming:
            if (
                canonical_json(incoming[event_id])
                != canonical_json(event)
            ):
                raise ValueError(
                    "Conflicting incoming event IDs."
                )

        incoming[event_id] = event

    current = {
        event["event_id"]: event
        for event in read_events(spark, path)
    }

    for event_id, event in incoming.items():
        if event_id in current:
            if (
                canonical_json(current[event_id])
                != canonical_json(event)
            ):
                raise ValueError(
                    "Replay conflicts with existing payload."
                )

    source = events_dataframe(
        spark, list(incoming.values())
    )

    table = DeltaTable.forPath(
        spark, path.resolve().as_uri()
    )

    (
        table.alias("target")
        .merge(
            source.alias("source"),
            "target.event_id = source.event_id"
        )
        .whenNotMatchedInsertAll()
        .execute()
    )


def restore_version(spark, path, version):
    table = DeltaTable.forPath(
        spark, path.resolve().as_uri()
    )

    table.restoreToVersion(int(version))


def verify_sandbox(spark, path, expected):
    return reconcile_payloads(
        expected,
        read_events(spark, path)
    )
