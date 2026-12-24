# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
from pyspark.sql import functions as F

BASE = '/Volumes/workspace/nexusdata_raw/source_files/'
BRONZE = 'workspace.nexusdata_bronze.transactions'
SILVER = 'workspace.nexusdata_silver.transactions'
QUARANTINE = 'workspace.nexusdata_quarantine.transactions'
GOLD = 'workspace.nexusdata_gold'
b, s, q = [spark.table(t) for t in (BRONZE, SILVER, QUARANTINE)]
bc, sc, qc = b.count(), s.count(), q.count()
assert (bc, sc, qc) == (10600, 10000, 600), (bc, sc, qc)
print('Bronze, Silver, Quarantine:', bc, sc, qc)

bp, sp, qp = [d.select('raw_payload') for d in (b, s, q)]
combined = sp.unionByName(qp)
trusted = spark.read.text(BASE + 'transaction_events.jsonl').toDF('raw_payload')
source = spark.read.text(BASE + 'fault_injected_events.jsonl').toDF('raw_payload')
missing = bp.exceptAll(combined).count()
unexpected = combined.exceptAll(bp).count()
invalid = q.filter("quarantine_reason = 'VALIDATION_ERROR'").count()
duplicates = q.filter("quarantine_reason = 'DUPLICATE_EVENT'").count()
checks = {
    'Bronze count': bc == 10600,
    'Silver count': sc == 10000,
    'Quarantine count': qc == 600,
    'Record conservation': bc == sc + qc,
    'Unique Silver IDs': s.select('event_id').distinct().count() == 10000 and s.filter('event_id IS NULL').count() == 0,
    'Invalid records isolated': invalid == 500,
    'Duplicate records isolated': duplicates == 100,
    'No missing payloads': missing == 0,
    'No unexpected payloads': unexpected == 0,
    'Silver matches trusted source': trusted.exceptAll(sp).count() == 0 and sp.exceptAll(trusted).count() == 0,
    'Silver validation passed': s.filter('has_validation_error IS NULL OR has_validation_error = true').count() == 0,
    'Bronze matches uploaded source': source.exceptAll(bp).count() == 0 and bp.exceptAll(source).count() == 0,
}
for name, passed in checks.items():
    print(name, ':', 'PASS' if passed else 'FAIL')
assert all(checks.values()), 'Source integrity failed; Gold not replaced'

queries = {
    'business_overview': '''SELECT COUNT(*) AS total_transactions, COUNT(DISTINCT invoice_id) AS total_invoices, COUNT(DISTINCT customer_id) AS total_customers, COUNT(DISTINCT product_id) AS total_products, COUNT(DISTINCT country) AS total_countries FROM {silver}''',
    'revenue_summary': '''SELECT SUM(CASE WHEN event_type = 'SALE' THEN transaction_value ELSE 0 END) AS gross_revenue, SUM(CASE WHEN event_type IN ('RETURN','CANCELLATION') THEN transaction_value ELSE 0 END) AS revenue_adjustments, SUM(CASE WHEN event_type IN ('SALE','RETURN','CANCELLATION') THEN transaction_value ELSE 0 END) AS net_revenue FROM {silver}''',
    'country_performance': '''SELECT country, COUNT(*) AS total_transactions, SUM(CASE WHEN event_type = 'SALE' THEN transaction_value ELSE 0 END) AS sales_revenue FROM {silver} GROUP BY country''',
    'top_products': '''SELECT product_id, MAX(description) AS description, SUM(quantity_typed) AS units_sold, SUM(transaction_value) AS sales_revenue FROM {silver} WHERE event_type = 'SALE' GROUP BY product_id ORDER BY sales_revenue DESC, product_id LIMIT 20''',
    'customer_analytics': '''SELECT customer_id, COUNT(*) AS total_transactions, COUNT(DISTINCT invoice_id) AS total_invoices, SUM(CASE WHEN event_type = 'SALE' THEN transaction_value ELSE 0 END) AS total_spending FROM {silver} WHERE customer_id IS NOT NULL GROUP BY customer_id''',
    'daily_sales': '''SELECT DATE(transaction_time_typed) AS sales_date, COUNT(*) AS total_transactions, SUM(quantity_typed) AS units_sold, SUM(transaction_value) AS sales_revenue FROM {silver} WHERE event_type = 'SALE' GROUP BY DATE(transaction_time_typed)''',
    'event_type_analysis': '''SELECT event_type, COUNT(*) AS total_events, SUM(transaction_value) AS total_value FROM {silver} GROUP BY event_type''',
}
for name, query in queries.items():
    spark.sql(f'CREATE OR REPLACE TABLE {GOLD}.{name} USING DELTA AS ' + query.format(silver=SILVER))
    print('Created:', name)
verified = spark.sql('SHOW TABLES IN ' + GOLD).filter(F.col('tableName').isin(list(queries)))
gold_count = verified.count()
checks['Gold tables created'] = gold_count == 7
assert all(checks.values()), 'Cloud integrity verification failed'
for name in queries:
    print(name)
    display(spark.table(GOLD + '.' + name).limit(20))
for table in (BRONZE, SILVER, QUARANTINE):
    display(spark.sql('DESCRIBE DETAIL ' + table))
    display(spark.sql('DESCRIBE HISTORY ' + table))
display(verified)
print('========== NEXUSDATA CLOUD DEPLOYMENT SUMMARY ==========')
print('Spark version:', spark.version)
print('Bronze records:', bc)
print('Silver records:', sc)
print('Quarantine records:', qc)
print('Invalid transactions:', invalid)
print('Duplicate transactions:', duplicates)
print('Gold tables:', gold_count)
print('Missing payloads:', missing)
print('Unexpected payloads:', unexpected)
print('Integrity checks:', sum(checks.values()), '/', len(checks))
print('SUCCESS: NEXUSDATA CLOUD LAKEHOUSE VERIFIED')
