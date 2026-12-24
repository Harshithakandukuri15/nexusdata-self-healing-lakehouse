# NexusData Demonstration Guide

## Introduction

NexusData is a hybrid data engineering and intelligence
platform that demonstrates how historical transaction
events can be ingested, validated, analyzed and recovered
after controlled data failures.

## Demonstration Sequence

### 1. Architecture

Explain the historical dataset, Kafka, PySpark,
Delta Lake, quality engine, recovery engine and cloud
workflow.

### 2. Platform Overview

Show the overall pipeline health and verified recovery
results.

### 3. Business Intelligence

Demonstrate revenue, customer, country and product
analytics. Apply a country filter.

### 4. Data Quality

Explain the six injected fault categories, validation
rules, quality measurements and quarantine.

### 5. AI Anomaly Intelligence

Explain Isolation Forest and Modified Z-score.
Show precision, recall and F1-score.

Clarify that the evaluation uses synthetic anomalies.

### 6. Self-Healing

Explain trusted source repair, duplicate suppression,
controlled record deletion and verified recovery.

Clarify that recovery occurs in an isolated sandbox.

### 7. Cloud Operations

Show the Databricks workflow and its three automated
tasks. Refresh the cloud snapshot if authenticated.

### 8. Performance

Explain five-repetition local component benchmarks
and measured recovery latency.

### 9. System Reports

Show report availability, timestamps and provenance.

### 10. GitHub

Show the architecture documentation, modular code,
automated tests and CI workflow.

## Conclusion

The project demonstrates data ingestion, distributed
processing, transactional lakehouse design, quality
engineering, anomaly detection, controlled recovery,
cloud automation and operational monitoring.

## Demonstration Boundaries

Do not describe the project as a production service,
a live commercial data feed or a fully autonomous
AI repair platform.

Use measured results from final_results.md.
