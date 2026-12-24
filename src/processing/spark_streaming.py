import argparse

from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.processing.spark_schema import TRANSACTION_SCHEMA


TOPIC = "nexusdata.transactions.streaming"

CONNECTOR = (
    "org.apache.spark:"
    "spark-sql-kafka-0-10_2.13:4.0.1"
)

OUTPUT = Path("data/bronze/streaming_transactions")

CHECKPOINT = Path("checkpoints/kafka_streaming")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--available-now",
        action="store_true"
    )

    args = parser.parse_args()

    spark = (

        SparkSession.builder

        .appName("NexusData-Structured-Streaming")

        .master("local[2]")

        .config("spark.driver.memory", "1g")

        .config("spark.sql.shuffle.partitions", "4")

        .config("spark.sql.session.timeZone", "UTC")

        .config("spark.ui.enabled", "false")

        .config("spark.jars.packages", CONNECTOR)

        .getOrCreate()

    )

    query = None

    try:

        spark.sparkContext.setLogLevel("WARN")

        print("=" * 60)
        print("NEXUSDATA - STRUCTURED STREAMING")
        print("=" * 60)

        print("Spark version:", spark.version)

        print("Kafka topic:", TOPIC)

        print("Output:", OUTPUT)

        print("Checkpoint:", CHECKPOINT)

        kafka_stream = (

            spark.readStream

            .format("kafka")

            .option(
                "kafka.bootstrap.servers",
                "localhost:9092"
            )

            .option("subscribe", TOPIC)

            .option("startingOffsets", "earliest")

            .option("maxOffsetsPerTrigger", 2000)

            .option("failOnDataLoss", "true")

            .load()

        )

        parsed = (

            kafka_stream.select(

                F.col("key").cast("string")
                .alias("kafka_key"),

                F.col("value").cast("string")
                .alias("raw_payload"),

                F.col("topic").alias("kafka_topic"),

                F.col("partition")
                .alias("kafka_partition"),

                F.col("offset").alias("kafka_offset"),

                F.col("timestamp")
                .alias("kafka_timestamp")

            )

            .withColumn(

                "event",

                F.from_json(
                    F.col("raw_payload"),
                    TRANSACTION_SCHEMA
                )

            )

            .withColumn(

                "spark_processed_at",

                F.current_timestamp()

            )

        )

        transactions = parsed.select(

            "event.*",

            "raw_payload",

            "kafka_key",

            "kafka_topic",

            "kafka_partition",

            "kafka_offset",

            "kafka_timestamp",

            "spark_processed_at"

        )

        transactions.printSchema()

        writer = (

            transactions.writeStream

            .format("parquet")

            .outputMode("append")

            .option(
                "path",
                OUTPUT.resolve().as_uri()
            )

            .option(
                "checkpointLocation",
                CHECKPOINT.resolve().as_uri()
            )

        )

        if args.available_now:

            writer = writer.trigger(
                availableNow=True
            )

        else:

            writer = writer.trigger(
                processingTime="10 seconds"
            )

        query = writer.start()

        print("\nSUCCESS: Streaming query started.")

        print("Query ID:", query.id)

        query.awaitTermination()

    except KeyboardInterrupt:

        print("\nStopping streaming query...")

    finally:

        if query is not None and query.isActive:

            query.stop()

        spark.stop()

        print("Streaming application stopped.")


if __name__ == "__main__":

    main()
