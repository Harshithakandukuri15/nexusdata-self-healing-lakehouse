# NexusData System Architecture

## Architecture Diagram

```mermaid
flowchart TD
    A["UCI Online Retail II"] --> B["Transaction Event Generator"]
    B --> C["Fault Injection"]
    C --> D["Kafka - Docker"]
    D --> E["PySpark Structured Streaming"]
    E --> F["Bronze Delta Lake"]
    F --> G["Validation and Deduplication"]
    G --> H["Silver Delta Lake"]
    G --> I["Quarantine"]
    H --> J["Gold Analytics"]
    F --> K["Data Quality Engine"]
    H --> L["Anomaly Detection"]
    K --> M["Incident Management"]
    I --> N["Trusted Source Recovery"]
    M --> N
    N --> O["Isolated Recovery Sandbox"]
    O --> P["Recovery Verification"]
    C --> Q["Uploaded Historical Files"]
    Q --> R["Databricks Serverless Spark"]
    R --> S["Cloud Delta Lakehouse"]
    S --> T["Automated Cloud Jobs"]
    T --> U["Cloud Monitoring Snapshot"]
    J --> V["Local Monitoring Reports"]
    K --> V
    L --> V
    P --> V
    V --> W["Streamlit Control Center"]
    U --> W
    X["GitHub Actions"] -.-> Y["Automated Tests"]
```

## Local Architecture

The local platform implements historical event replay,
Kafka ingestion, Spark Structured Streaming, Delta Lake,
data quality evaluation and controlled recovery.

## Cloud Architecture

Databricks executes a separate file-based replay using
uploaded historical transaction files.

The automated workflow contains lakehouse processing,
Gold verification and controlled self-healing tasks.

The cloud environment does not continuously consume
events from the local Kafka broker.

## Recovery Architecture

Recovery decisions reconcile corrupted events against
a trusted source. Unsupported faults remain unresolved.

Simulated missing records are restored in an isolated
Delta sandbox. Original analytical tables are protected.

## Monitoring Architecture

Streamlit consumes generated local reports and an
on-demand Databricks Jobs status snapshot.

## Design Constraints

- Historical replay rather than live commercial traffic.
- Single-machine local development.
- Databricks Free Edition deployment.
- No production authentication or high availability.
- Controlled recovery rather than unrestricted autonomous repair.
