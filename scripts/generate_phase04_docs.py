import json
from pathlib import Path

def load_report(name):
    path = Path("outputs") / name
    return json.loads(path.read_text(encoding="utf-8-sig"))

ingestion = load_report("spark_ingestion_report.json")
transformation = load_report("spark_transformation_report.json")
profiling = load_report("spark_profiling_report.json")
analytics = load_report("spark_business_analytics.json")
benchmark = load_report("spark_benchmark_report.json")
streaming = load_report("streaming_before_restart.json")
recovery = load_report("streaming_recovery_report.json")

reports = [
    ingestion, transformation, profiling,
    analytics, benchmark, streaming
]

if not all(r.get("status") == "PASS" for r in reports):
    raise RuntimeError("One or more verification reports failed.")

if recovery.get("Recovery_Passed") is not True:
    raise RuntimeError("Checkpoint recovery has not passed.")

content = f"""# Phase 4 - PySpark Distributed Processing

## Objective

Implement scalable batch and streaming processing for NexusData
using Apache Spark.

## Technology Stack

- Python 3.11
- PySpark 4.0.1
- Apache Kafka 4.1.1
- Spark SQL
- Spark Structured Streaming
- Apache Parquet
- Pytest

## Implemented Components

1. Distributed batch ingestion
2. Explicit transaction schemas
3. Safe data type transformations
4. Distributed data profiling
5. Validation and deduplication
6. Business analytics using Spark SQL
7. Spark performance benchmarking
8. Kafka Structured Streaming
9. Parquet persistence
10. Checkpoint restart verification

## Verified Results

| Metric | Result |
|---|---:|
| Input events | {analytics['input_events']} |
| Invalid events excluded | {analytics['invalid_events_excluded']} |
| Duplicate events excluded | {analytics['duplicates_excluded']} |
| Analytics-ready events | {analytics['analytics_ready_events']} |
| SQL queries executed | {analytics['sql_queries_executed']} |
| Batch ingestion time | {ingestion['execution_seconds']} seconds |
| Streaming persisted events | {streaming['persisted_events']} |
| Streaming payload integrity | {streaming['payload_match_percentage']}% |
| Missing streaming payloads | {streaming['missing_payloads']} |
| Repeated Kafka offsets | {streaming['repeated_kafka_offsets']} |
| Checkpoint recovery | {recovery['Recovery_Passed']} |

## Performance Benchmark

"""

content += "| Configuration | Median seconds | Events/sec | Speedup |\n"
content += "|---|---:|---:|---:|\n"

for config in benchmark["benchmark_configurations"]:
    content += (
        f"| {config['name']} "
        f"| {config['median_seconds']} "
        f"| {config['throughput_events_per_second']} "
        f"| {config['speedup_vs_baseline']}x |\n"
    )

content += """

## Architecture

```mermaid
flowchart TD
    A[Historical Retail Dataset] --> B[Event Generation]
    B --> C[Fault Injection]
    C --> D[Apache Kafka]
    D --> E[Batch Consumer]
    E --> F[PySpark Transformations]
    F --> G[Validation and Deduplication]
    G --> H[Spark SQL Analytics]
    D --> I[Structured Streaming]
    I --> J[Parquet Storage]
    I <--> K[Checkpoint]
    J --> L[Streaming Reconciliation]
    H --> M[Automated Verification]
    L --> M
```

## Engineering Challenges

A Spark and Kafka connector binary compatibility issue was
identified through JVM exception logs. Runtime version alignment
was investigated before retrying the streaming workload.

## Limitations

- Local Spark execution, not a multi-node production cluster.
- Historical transaction replay, not live commercial traffic.
- Single Kafka broker without production high availability.
- Controlled checkpoint restart, not comprehensive crash recovery.
- Parquet storage is not yet a transactional Delta Lake.
- Benchmark results are specific to the local workload and hardware.

## Next Phase

Implement Delta Lake Bronze, Silver and Gold layers with
transactional storage, incremental processing and data lineage.
"""

path = Path("docs/phase_04_spark_processing.md")
path.write_text(content, encoding="utf-8")

print("SUCCESS: Phase 4 documentation generated.")
print(path)
