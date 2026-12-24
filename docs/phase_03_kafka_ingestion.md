# Phase 3 - Real-Time Kafka Data Ingestion

## Overview

NexusData implements a reliable event ingestion pipeline
using Apache Kafka and Python.

The pipeline replays historical e-commerce transactions
and intentionally corrupted events to simulate real-world
data engineering challenges.

## Technology Stack

- Apache Kafka 4.1.1
- Kafka KRaft architecture
- Docker and Docker Compose
- Python 3.11
- Confluent Kafka Python Client 2.16.2
- JSONL event serialization
- SHA-256 payload hashing
- Pytest

## Architecture

```mermaid
flowchart TD
    A[UCI Online Retail II Dataset] --> B[Event Generator]
    B --> C[Fault Injection Engine]
    C --> D[Python Kafka Producer]
    D --> E[Apache Kafka]
    E --> F[Partition 0]
    E --> G[Partition 1]
    E --> H[Partition 2]
    F --> I[Python Kafka Consumer]
    G --> I
    H --> I
    I --> J[Raw Event Storage]
    C --> K[Reconciliation Engine]
    J --> K
    K --> L[Integrity Report]
    J --> M[Future PySpark Processing]
```

## Infrastructure

- Single Kafka broker using KRaft
- Three transaction topic partitions
- Persistent Docker volume
- Localhost-only external listener
- Idempotent producer configuration
- LZ4 message compression
- Manual consumer offset commits

## Verified Producer Benchmark

| Metric | Result |
|---|---:|
| Original events | 10,000 |
| Injected faulty events | 600 |
| Submitted events | 10,600 |
| Delivered events | 10,600 |
| Failed deliveries | 0 |
| Pending deliveries | 0 |
| Delivery success rate | 100% |
| Execution time | 5.222 seconds |
| Throughput | 2,029.68 events/second |

## Partition Distribution

| Partition | Events |
|---|---:|
| Partition 0 | 3,488 |
| Partition 1 | 3,653 |
| Partition 2 | 3,459 |
| Total | 10,600 |

## End-to-End Data Reconciliation

| Metric | Result |
|---|---:|
| Source events | 10,600 |
| Consumed events | 10,600 |
| Matched payloads | 10,600 |
| Unique event IDs | 10,500 |
| Intentional duplicate events | 100 |
| Missing payloads | 0 |
| Unexpected payloads | 0 |
| Missing Kafka offsets | 0 |
| Repeated Kafka offsets | 0 |
| Unexpected Kafka offsets | 0 |
| Payload accuracy | 100% |
| Integrity checks passed | 10/10 |
| Reconciliation time | 0.387 seconds |
| Overall status | PASS |

## Reliability Mechanisms

The producer uses delivery callbacks to track successful
and failed message deliveries.

The consumer persists messages before committing offsets.

The reconciliation engine compares canonical JSON hashes
and event frequencies to verify payload integrity while
preserving intentional duplicates.

## Automated Testing

- 27 CI-compatible tests passed.
- 5 local integration tests are excluded from standard CI.
- Dependency verification reported no broken requirements.

## Current Limitations

- Single-broker local development environment.
- No production-grade high availability.
- Historical transaction replay rather than live business data.
- Consumer processing is not exactly-once.
- Benchmark results represent one local execution.
- Reconciliation expectations are benchmark-specific.
- Fault detection, quarantine and automated recovery are
  planned for subsequent phases.
- CI does not currently execute a fresh live Kafka benchmark.

## Next Phase

Phase 4 introduces PySpark distributed processing,
structured schemas, transformations and scalable analytics.
