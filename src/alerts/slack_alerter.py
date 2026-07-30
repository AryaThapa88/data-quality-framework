"""
Slack alerter — posts quality report summaries to a Slack channel.
Uses the Slack Incoming Webhooks API (no OAuth token required).
"""
from __future__ import annotations
import json
import urllib.request
from src.checks.engine import QualityReport


def post_quality_alert(report: QualityReport, webhook_url: str) -> None:
    """
    Post a quality report summary to Slack.

    Args:
        report:      Completed QualityReport.
        webhook_url: Slack Incoming Webhook URL.
    """
    status_emoji = "✅" if report.passed else "🚨"
    color        = "#36a64f" if report.passed else "#FF0000"

    failed = [r for r in report.results if r.status == "failed"]
    failed_text = "\n".join(f"  • `{r.name}`: {r.message}" for r in failed[:5])
    if len(failed) > 5:
        failed_text += f"\n  … and {len(failed)-5} more"

    summary = report.summary()
    payload = {
        "attachments": [
            {
                "color": color,
                "title": f"{status_emoji} Data Quality Report — `{report.table}`",
                "fields": [
                    {"title": "Run ID",     "value": report.run_id,       "short": True},
                    {"title": "Run at",     "value": report.run_at[:19],  "short": True},
                    {"title": "Total rows", "value": f"{report.total_rows:,}", "short": True},
                    {"title": "Result",     "value": "PASSED" if report.passed else "FAILED", "short": True},
                    {"title": "Checks",     "value": str(summary["total"]), "short": True},
                    {"title": "Duration",   "value": f"{report.duration_ms:.0f} ms", "short": True},
                ],
                "text": (f"*Failed checks:*\n{failed_text}" if failed else "All checks passed."),
                "footer": "data-quality-framework",
            }
        ]
    }

    req = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        if resp.status != 200:
            raise RuntimeError(f"Slack webhook returned {resp.status}")
