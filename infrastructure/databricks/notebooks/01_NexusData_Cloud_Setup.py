# Databricks notebook source
print("NexusData - Cloud Environment")

print("Spark version:", spark.version)

data = [(1, "SALE", 100.0), (2, "SALE", 250.0), (3, "RETURN", -50.0)]

columns = ["transaction_id", "event_type", "amount"]

df = spark.createDataFrame(data, columns)

display(df)

print("Total transactions:", df.count())

# COMMAND ----------

display(spark.sql("SHOW CATALOGS"))

# COMMAND ----------

print("Spark version:", spark.version)
print("Current catalog:", spark.catalog.currentCatalog())
print("Current schema:", spark.catalog.currentDatabase())

# COMMAND ----------

spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.nexusdata_raw")
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.nexusdata_bronze")
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.nexusdata_silver")
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.nexusdata_gold")
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.nexusdata_quarantine")
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.nexusdata_recovery")
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.nexusdata_monitoring")

display(spark.sql("SHOW SCHEMAS IN workspace"))

# COMMAND ----------

spark.sql("CREATE VOLUME IF NOT EXISTS workspace.nexusdata_raw.source_files")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.nexusdata_monitoring.reports")

display(spark.sql("SHOW VOLUMES IN workspace.nexusdata_raw"))

# COMMAND ----------

print("NexusData Cloud Infrastructure")

display(spark.sql("SHOW SCHEMAS IN workspace"))

display(spark.sql("SHOW VOLUMES IN workspace.nexusdata_raw"))

display(spark.sql("SHOW VOLUMES IN workspace.nexusdata_monitoring"))

# COMMAND ----------



# COMMAND ----------

path = "/Volumes/workspace/nexusdata_raw/source_files/"

display(dbutils.fs.ls(path))

# COMMAND ----------

base = "/Volumes/workspace/nexusdata_raw/source_files/"

original_df = spark.read.text(base + "transaction_events.jsonl")

fault_df = spark.read.text(base + "fault_injected_events.jsonl")

original_count = original_df.count()

fault_count = fault_df.count()

print("========== NEXUSDATA CLOUD VERIFICATION ==========")

print("Spark version:", spark.version)

print("Original transactions:", original_count)

print("Fault-injected transactions:", fault_count)

print("Additional records:", fault_count - original_count)

assert original_count == 10000

assert fault_count == 10600

print("PASS: Cloud dataset record counts verified.")