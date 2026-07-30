"""
CLI runner: load a YAML check config, run checks, report, and alert.

Usage:
    python -m src.runner --config config/orders_checks.yaml --output reports/
"""
from __future__ import annotations
import argparse, os, sys
from pathlib import Path
import yaml
from src.checks.engine import (
    QualityEngine, NotNullCheck, UniquenessCheck,
    ValueRangeCheck, AcceptedValuesCheck, FreshnessCheck,
)
from src.reporters.html_reporter import generate_html_report

CHECK_MAP = {
    "not_null":        NotNullCheck,
    "unique":          UniquenessCheck,
    "value_range":     ValueRangeCheck,
    "accepted_values": AcceptedValuesCheck,
    "freshness":       FreshnessCheck,
}


def load_checks(check_configs: list[dict]):
    checks = []
    for cfg in check_configs:
        cls = CHECK_MAP.get(cfg["type"])
        if cls is None:
            raise ValueError(f"Unknown check type: {cfg['type']}")
        params = {k: v for k, v in cfg.items() if k != "type"}
        checks.append(cls(**params))
    return checks


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", default="reports/")
    parser.add_argument("--fail-on-error", action="store_true")
    args = parser.parse_args(argv or sys.argv[1:])

    with open(args.config) as f:
        cfg = yaml.safe_load(f)

    # Load connector
    conn_cfg = cfg["connector"]
    if conn_cfg["type"] == "postgres":
        from src.connectors.postgres_connector import PostgresConnector
        connector = PostgresConnector(conn_cfg["connection_string"])
    elif conn_cfg["type"] == "bigquery":
        from src.connectors.bigquery_connector import BigQueryConnector
        connector = BigQueryConnector(conn_cfg["project"], conn_cfg.get("credentials"))
    elif conn_cfg["type"] == "s3":
        from src.connectors.s3_connector import S3Connector
        connector = S3Connector(conn_cfg.get("region", "us-east-1"))
    else:
        raise ValueError(f"Unknown connector: {conn_cfg['type']}")

    df = connector.fetch(cfg["query"])
    checks = load_checks(cfg["checks"])
    engine = QualityEngine(table=cfg["table"], checks=checks)
    report = engine.run(df)

    # HTML report
    report_path = Path(args.output) / f"{cfg['table']}_{report.run_id}.html"
    generate_html_report(report, str(report_path))
    print(f"Report written to: {report_path}")
    print(f"Status: {'PASSED' if report.passed else 'FAILED'}")

    # Optional Slack alert
    webhook = os.getenv("SLACK_WEBHOOK_URL") or cfg.get("slack_webhook")
    if webhook:
        from src.alerts.slack_alerter import post_quality_alert
        post_quality_alert(report, webhook)

    if args.fail_on_error and not report.passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
