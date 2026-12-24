# NexusData - Phase 2: Dataset Engineering

## Implementation Status

Completed and tested.

## Dataset

- Name: Online Retail II
- Provider: UCI Machine Learning Repository
- Source: https://archive.ics.uci.edu/dataset/502/online+retail+ii
- License: CC BY 4.0
- Dataset size: 43.51 MiB
- Total transaction records: 1,067,371
- Original columns: 8
- Worksheets: 2
- Historical coverage: December 2009 to December 2011

## Dataset Profiling Results

| Metric | Result |
|---|---:|
| Total records | 1,067,371 |
| Unique invoices | 53,628 |
| Unique product codes | 5,305 |
| Unique customers | 5,942 |
| Countries | 43 |
| Profiling execution time | 81.15 seconds |

## Data Quality Findings

| Finding | Count |
|---|---:|
| Missing customer IDs | 243,007 |
| Missing descriptions | 4,382 |
| Repeated identical rows | 34,335 |
| Cancellation records | 19,494 |
| Negative quantities | 22,950 |
| Negative prices | 5 |
| Zero prices | 6,202 |
| Zero quantities | 0 |

These findings are not mutually exclusive.
Unusual records are not automatically considered invalid.

## Transaction Event Generator

The event generator converts historical retail records into
structured JSON Lines events for future streaming ingestion.

Implemented features:

- Deterministic SHA-256 event identifiers
- Transaction classification
- Decimal monetary representation
- UTC event generation timestamps
- Source-level traceability
- Schema versioning
- Configurable event generation limits

Schema version: 1.0.0
Schema fields: 15
Generated events: 10,000

Historical timestamps retain their original timezone-naive
representation. Event classifications are provisional business
rules. Event identifiers depend on stable source row positions.

## Controlled Fault Injection

| Fault category | Injected events |
|---|---:|
| Duplicate event | 100 |
| Missing invoice ID | 100 |
| Invalid quantity | 100 |
| Invalid price | 100 |
| Invalid timestamp | 100 |
| Unsupported schema version | 100 |

Original events: 10,000
Injected events: 600
Combined events: 10,600
Injection rate: 5.66%
Random seed: 42

The original events are preserved. A separate fault manifest
provides ground truth for future reliability evaluation.

## Automated Testing

- Unit tests: 18
- Integration tests: 2
- Total tests: 20
- Passed: 20
- Failed: 0
- Execution time: 2.59 seconds
- Dependency verification: Passed

## Reproduction Instructions

Run the following commands from the repository root
after creating a Python 3.11 virtual environment and
downloading the dataset into data/raw.

    python -m pip install -r requirements.txt
    python scripts/inspect_dataset.py
    python scripts/profile_dataset.py
    python src/ingestion/event_generator.py --limit 10000
    python src/ingestion/fault_injector.py
    python -m pytest -v

Unit tests without generated datasets:

    python -m pytest -m "not integration" -v

## Current Limitations

- Events are generated locally from historical data.
- Kafka ingestion has not yet been implemented.
- Automatic schema enforcement is pending.
- Fault detection and self-healing are pending.
- Distributed processing is pending.
- Execution times are measurements from one local run.

## Next Phase

Apache Kafka batch and real-time ingestion.
