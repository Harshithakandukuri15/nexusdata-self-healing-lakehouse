import json
import uuid
from pathlib import Path

from delta.tables import DeltaTable
from pyspark.errors import AnalysisException

from src.lakehouse.delta_session import create_delta_session


def main():
    spark = create_delta_session(
        "NexusData-Delta-Feature-Verification"
    )

    path = (
        Path("data/lakehouse/verification")
        / uuid.uuid4().hex
    ).resolve().as_uri()

    try:
        print("\n========== DELTA FEATURE TESTS ==========")

        initial = spark.createDataFrame(
            [(1, "original"), (2, "original")],
            ["id", "status"]
        )

        initial.write.format("delta").mode(
            "errorifexists"
        ).save(path)

        table = DeltaTable.forPath(spark, path)

        # Transactional update.
        table.update(
            condition="id = 1",
            set={"status": "'updated'"}
        )

        current = table.toDF().filter(
            "id = 1"
        ).first()["status"]

        # Read original version using time travel.
        historical = (
            spark.read.format("delta")
            .option("versionAsOf", 0)
            .load(path)
            .filter("id = 1")
            .first()["status"]
        )

        # Incremental MERGE with one existing and one new ID.
        incoming = spark.createDataFrame(
            [(1, "updated"), (3, "new")],
            ["id", "status"]
        )

        def merge():
            (
                table.alias("target")
                .merge(
                    incoming.alias("source"),
                    "target.id = source.id"
                )
                .whenNotMatchedInsertAll()
                .execute()
            )

        merge()
        first_merge_count = table.toDF().count()

        merge()
        second_merge_count = table.toDF().count()

        # Verify incompatible schema is rejected.
        incompatible = spark.createDataFrame(
            [("invalid_integer", "bad")],
            ["id", "status"]
        )

        schema_rejected = False

        before_invalid_write = table.toDF().count()

        try:
            (
                incompatible.write
                .format("delta")
                .mode("append")
                .save(path)
            )
        except AnalysisException:
            schema_rejected = True

        after_invalid_write = table.toDF().count()

        history = [
            row.asDict(recursive=True)
            for row in table.history().collect()
        ]

        checks = {
            "transactional_update": current == "updated",
            "time_travel": historical == "original",
            "incremental_insert": first_merge_count == 3,
            "idempotent_replay": second_merge_count == 3,
            "schema_enforcement": schema_rejected,
            "failed_write_preserves_records": (
                before_invalid_write == after_invalid_write
            ),
            "version_history": len(history) >= 3
        }

        report = {
            "spark_version": spark.version,
            "verification_table": path,
            "checks": checks,
            "checks_passed": sum(checks.values()),
            "total_checks": len(checks),
            "history": history,
            "status": "PASS" if all(checks.values()) else "FAIL"
        }

        Path(
            "outputs/delta_feature_report.json"
        ).write_text(
            json.dumps(report, indent=4, default=str),
            encoding="utf-8"
        )

        for name, passed in checks.items():
            print(
                "PASS" if passed else "FAIL",
                "|",
                name
            )

        if not all(checks.values()):
            raise RuntimeError("Delta feature verification failed")

        print("SUCCESS: Delta Lake features verified.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
