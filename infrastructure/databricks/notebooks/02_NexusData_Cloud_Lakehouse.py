# Databricks notebook source
from pyspark.sql import functions as F
from pyspark.sql.window import Window

BASE = "/Volumes/workspace/nexusdata_raw/source_files/"

BRONZE = "workspace.nexusdata_bronze.transactions"
SILVER = "workspace.nexusdata_silver.transactions"
QUARANTINE = "workspace.nexusdata_quarantine.transactions"
GOLD = "workspace.nexusdata_gold"

original = spark.read.text(BASE + "transaction_events.jsonl")
source = spark.read.text(BASE + "fault_injected_events.jsonl")

assert original.count() == 10000
assert source.count() == 10600

print("Spark version:", spark.version)
print("Original records:", original.count())
print("Source records:", source.count())
print("PASS: Cloud source data verified.")

# COMMAND ----------

bronze = source.withColumnRenamed("value", "raw_payload")

bronze = bronze.withColumn("payload_hash", F.sha2("raw_payload", 256))

bronze = bronze.withColumn("bronze_ingested_at", F.current_timestamp())

bronze = bronze.withColumn("source_file", F.lit("fault_injected_events.jsonl"))

bronze.write.format("delta").mode("overwrite").saveAsTable(BRONZE)

bronze = spark.table(BRONZE)

assert bronze.count() == 10600

print("Bronze records:", bronze.count())

display(bronze.limit(5))

print("PASS: Bronze Delta table deployed.")

# COMMAND ----------

from pyspark.sql import functions as F

bronze = spark.table("workspace.nexusdata_bronze.transactions")

schema = """
event_id STRING,
invoice_id STRING,
product_id STRING,
description STRING,
quantity STRING,
unit_price STRING,
customer_id STRING,
country STRING,
transaction_time STRING,
ingestion_time STRING,
event_type STRING,
source STRING,
source_sheet STRING,
source_row LONG,
schema_version STRING
"""

parsed = bronze.withColumn("event", F.from_json("raw_payload", schema))

parsed = parsed.select("*", "event.*").drop("event")

parsed = parsed.withColumn("quantity_typed", F.expr("try_cast(quantity AS INT)"))

parsed = parsed.withColumn("unit_price_typed", F.expr("try_cast(unit_price AS DECIMAL(18,4))"))

parsed = parsed.withColumn("transaction_time_typed", F.expr("try_cast(transaction_time AS TIMESTAMP_NTZ)"))

parsed = parsed.withColumn("ingestion_time_typed", F.expr("try_cast(ingestion_time AS TIMESTAMP)"))

parsed = parsed.withColumn("missing_invoice_id", F.expr("invoice_id IS NULL OR trim(invoice_id) = ''"))

parsed = parsed.withColumn("invalid_quantity", F.col("quantity_typed").isNull())

parsed = parsed.withColumn("invalid_price", F.col("unit_price_typed").isNull())

parsed = parsed.withColumn("invalid_timestamp", F.col("transaction_time_typed").isNull())

parsed = parsed.withColumn("invalid_schema_version", ~F.col("schema_version").eqNullSafe("1.0.0"))

parsed = parsed.withColumn("invalid_event_id", F.expr("event_id IS NULL OR trim(event_id) = ''"))

error1 = F.col("missing_invoice_id")

error2 = F.col("invalid_quantity")

error3 = F.col("invalid_price")

error4 = F.col("invalid_timestamp")

error5 = F.col("invalid_schema_version")

error6 = F.col("invalid_event_id")

validation = error1 | error2 | error3 | error4 | error5 | error6

parsed = parsed.withColumn("has_validation_error", validation)

value = F.col("quantity_typed") * F.col("unit_price_typed")

parsed = parsed.withColumn("transaction_value", value)

display(parsed.groupBy("has_validation_error").count())

# COMMAND ----------

valid = parsed.filter("has_validation_error = false")

invalid = parsed.filter("has_validation_error = true")

assert valid.count() == 10100

assert invalid.count() == 500

print("Valid records:", valid.count())

print("Invalid records:", invalid.count())

# COMMAND ----------

from pyspark.sql.window import Window

conflicts = valid.groupBy("event_id").agg(F.countDistinct("raw_payload").alias("versions"))

assert conflicts.filter("versions > 1").count() == 0

window = Window.partitionBy("event_id").orderBy("payload_hash")

ranked = valid.withColumn("row_number", F.row_number().over(window))

silver = ranked.filter("row_number = 1").drop("row_number")

duplicates = ranked.filter("row_number > 1").drop("row_number")

assert silver.count() == 10000

assert duplicates.count() == 100

print("Unique transactions:", silver.count())

print("Duplicate transactions:", duplicates.count())

# COMMAND ----------

invalid = invalid.withColumn("quarantine_reason", F.lit("VALIDATION_ERROR"))

duplicates = duplicates.withColumn("quarantine_reason", F.lit("DUPLICATE_EVENT"))

quarantine = invalid.unionByName(duplicates)

assert quarantine.count() == 600

display(quarantine.groupBy("quarantine_reason").count())

# COMMAND ----------

SILVER = "workspace.nexusdata_silver.transactions"

QUARANTINE = "workspace.nexusdata_quarantine.transactions"

silver = silver.withColumn("silver_processed_at", F.current_timestamp())

quarantine = quarantine.withColumn("quarantined_at", F.current_timestamp())

silver.write.format("delta").mode("overwrite").saveAsTable(SILVER)

quarantine.write.format("delta").mode("overwrite").saveAsTable(QUARANTINE)

print("Silver records:", spark.table(SILVER).count())

print("Quarantine records:", spark.table(QUARANTINE).count())

# COMMAND ----------

display(spark.sql("SHOW TABLES IN workspace.nexusdata_silver"))

display(spark.sql("SHOW TABLES IN workspace.nexusdata_quarantine"))

display(spark.table(SILVER).limit(5))

display(spark.table(QUARANTINE).groupBy("quarantine_reason").count())