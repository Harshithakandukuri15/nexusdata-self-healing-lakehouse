# Phase 11 - FastAPI Backend Integration

## Objective

Provide a read-only REST API for the redesigned NexusData
React frontend while preserving the original data platform.

## Start the API

From the repository root with the virtual environment active:

    python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

## API documentation

- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json
- Health: http://127.0.0.1:8000/api/v1/health

## Dashboard endpoints

| Endpoint | Purpose |
| --- | --- |
| /api/v1/overview | Platform overview |
| /api/v1/business | Business analytics |
| /api/v1/quality | Data quality and incidents |
| /api/v1/anomalies | Anomaly evaluation |
| /api/v1/recovery | Recovery reports |
| /api/v1/cloud | Stored cloud execution snapshot |
| /api/v1/performance | Benchmark results |
| /api/v1/reports | Report inventory |
| /api/v1/reports/{name} | Individual approved report |

## Engineering decisions

- Preserve the original Streamlit application.
- Use existing historical transaction data and reports.
- Cache business aggregates using source modification time.
- Restrict report access to approved filenames.
- Return explicit unavailable states for missing reports.
- Restrict browser CORS to local React development origins.
- Keep recovery execution disabled in the API.

## Verification

    python -m pytest backend/tests/test_api.py -v

## Limitations

This API is intended for local development and portfolio
demonstration. It does not provide production authentication.

Cloud reports are stored snapshots, not continuous telemetry.
Business analytics are computed from the trusted historical
source, not queried directly from cloud Gold tables.

Sensitive-key filtering is basic and is not a comprehensive
privacy or security control.

Missing report filenames require explicit mapping.
