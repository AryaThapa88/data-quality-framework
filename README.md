# Data Quality Framework

A lightweight, extensible data quality framework with multi-source connectors (Postgres, BigQuery, S3), composable checks, HTML reports, and Slack alerting. Designed to run as a standalone CLI tool or embedded in Airflow/dbt pipelines.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![CI](https://github.com/yourusername/data-quality-framework/actions/workflows/ci.yml/badge.svg)

## Features

- **Composable checks**: `NotNull`, `Unique`, `ValueRange`, `AcceptedValues`, `Freshness` — all configurable via YAML
- **Multi-source connectors**: Postgres, BigQuery, S3 (Parquet/CSV/JSON)
- **HTML reports**: Self-contained, styled report per run saved to disk
- **Slack alerting**: Rich block-kit messages on failures via Incoming Webhooks
- **CI-friendly**: `--fail-on-error` flag returns exit code 1 for pipeline gating

## Quick Start

```bash
git clone https://github.com/yourusername/data-quality-framework.git
cd data-quality-framework
pip install -r requirements.txt

# Run checks from a YAML config
python -m src.runner \
  --config config/orders_checks.yaml \
  --output reports/ \
  --fail-on-error
```

## Check Config (YAML)

```yaml
table: public.orders
query: "SELECT * FROM public.orders WHERE order_date = current_date"

connector:
  type: postgres
  connection_string: "postgresql+psycopg2://user:pass@host:5432/db"

checks:
  - type: not_null
    column: order_id
    severity: critical

  - type: unique
    columns: [order_id]
    severity: critical

  - type: accepted_values
    column: status
    values: [placed, shipped, delivered, cancelled]
    severity: high

  - type: freshness
    timestamp_column: created_at
    max_age_hours: 25
    severity: critical
```

## Available Checks

| Check | Description |
|---|---|
| `not_null` | Null rate ≤ threshold |
| `unique` | Duplicate rate ≤ threshold (supports composite keys) |
| `value_range` | All values within [min, max] |
| `accepted_values` | No values outside the allowed set |
| `freshness` | Max timestamp age ≤ max_age_hours |

## License
MIT
