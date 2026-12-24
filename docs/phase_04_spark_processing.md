# Phase 4 - PySpark Distributed Processing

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
| Input events | 10600 |
| Invalid events excluded | 500 |
| Duplicate events excluded | 100 |
| Analytics-ready events | 10000 |
| SQL queries executed | 7 |
| Batch ingestion time | 8.905 seconds |
| Streaming persisted events | 10600 |
| Streaming payload integrity | 100.0% |
| Missing streaming payloads | 0 |
| Repeated Kafka offsets | 0 |
| Checkpoint recovery | True |

## Performance Benchmark

| Configuration | Median seconds | Events/sec | Speedup |
|---|---:|---:|---:|
| A_baseline | 1.359 | 7356.19 | 1.0x |
| B_parallel | 0.934 | 10707.6 | 1.455x |
| C_optimized | 0.966 | 10353.08 | 1.407x |
| D_high_partitions | 1.38 | 7245.47 | 0.985x |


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
