from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
    LongType
)


TRANSACTION_SCHEMA = StructType([

    StructField("event_id", StringType(), True),
    StructField("invoice_id", StringType(), True),
    StructField("product_id", StringType(), True),
    StructField("description", StringType(), True),
    StructField("quantity", StringType(), True),
    StructField("unit_price", StringType(), True),
    StructField("customer_id", StringType(), True),
    StructField("country", StringType(), True),
    StructField("transaction_time", StringType(), True),
    StructField("ingestion_time", StringType(), True),
    StructField("event_type", StringType(), True),
    StructField("source", StringType(), True),
    StructField("source_sheet", StringType(), True),
    StructField("source_row", LongType(), True),
    StructField("schema_version", StringType(), True)

])


KAFKA_METADATA_SCHEMA = StructType([

    StructField("topic", StringType(), True),
    StructField("partition", LongType(), True),
    StructField("offset", LongType(), True),
    StructField("consumed_at", StringType(), True)

])


RAW_EVENT_SCHEMA = StructType([

    StructField("event", TRANSACTION_SCHEMA, True),

    StructField(
        "kafka_metadata",
        KAFKA_METADATA_SCHEMA,
        True
    )

])
