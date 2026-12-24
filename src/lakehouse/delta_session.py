from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession


def create_delta_session(app_name="NexusData-DeltaLake"):
    builder = (
        SparkSession.builder
        .appName(app_name)
        .master("local[2]")
        .config("spark.driver.memory", "1g")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.session.timeZone", "UTC")
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
        .config(
            "spark.databricks.delta.snapshotPartitions",
            "2"
        )
    )

    spark = configure_spark_with_delta_pip(
        builder
    ).getOrCreate()

    spark.sparkContext.setLogLevel("WARN")

    if spark.version != "4.0.1":
        spark.stop()
        raise RuntimeError("Unexpected Spark JVM version")

    return spark
