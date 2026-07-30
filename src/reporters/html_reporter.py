"""Generates a self-contained HTML quality report."""
from __future__ import annotations
from pathlib import Path
from src.checks.engine import QualityReport


def generate_html_report(report: QualityReport, output_path: str) -> str:
    """
    Render a styled HTML report and save it to `output_path`.
    Returns the path to the written file.
    """
    rows = ""
    for r in report.results:
        badge_color = {"passed":"#28a745","failed":"#dc3545","warning":"#ffc107","error":"#6c757d"}.get(r.status,"#6c757d")
        rows += f"""
        <tr>
          <td>{r.name}</td>
          <td><span class="badge" style="background:{badge_color}">{r.status.upper()}</span></td>
          <td>{r.severity}</td>
          <td><code>{r.metric}</code></td>
          <td><code>{r.threshold}</code></td>
          <td>{r.message}</td>
          <td>{r.duration_ms:.1f} ms</td>
        </tr>"""

    overall_color = "#28a745" if report.passed else "#dc3545"
    overall_label = "PASSED" if report.passed else "FAILED"
    summary = report.summary()

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>DQ Report — {report.table}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; margin: 2rem; color: #333; }}
  h1   {{ color: #222; }}
  .overall {{ display:inline-block; padding:.4rem 1.2rem; border-radius:4px; color:#fff;
              background:{overall_color}; font-size:1.4rem; font-weight:700; margin-bottom:1.5rem; }}
  .meta    {{ display:flex; gap:2rem; margin-bottom:1.5rem; }}
  .meta-item {{ background:#f8f9fa; border-radius:6px; padding:.8rem 1.2rem; }}
  .meta-item .label {{ font-size:.75rem; color:#666; text-transform:uppercase; }}
  .meta-item .value {{ font-size:1.1rem; font-weight:600; }}
  table  {{ border-collapse:collapse; width:100%; }}
  th,td  {{ text-align:left; padding:.6rem .8rem; border-bottom:1px solid #dee2e6; }}
  th     {{ background:#f8f9fa; font-size:.8rem; text-transform:uppercase; letter-spacing:.05em; }}
  tr:hover {{ background:#f8f9fa; }}
  .badge {{ display:inline-block; padding:.2rem .6rem; border-radius:12px; color:#fff; font-size:.75rem; font-weight:600; }}
  code   {{ background:#f0f0f0; padding:.1rem .3rem; border-radius:3px; font-size:.85rem; }}
</style>
</head>
<body>
<h1>Data Quality Report — <code>{report.table}</code></h1>
<div class="overall">{overall_label}</div>
<div class="meta">
  <div class="meta-item"><div class="label">Run ID</div><div class="value">{report.run_id}</div></div>
  <div class="meta-item"><div class="label">Run at</div><div class="value">{report.run_at[:19]} UTC</div></div>
  <div class="meta-item"><div class="label">Total rows</div><div class="value">{report.total_rows:,}</div></div>
  <div class="meta-item"><div class="label">Duration</div><div class="value">{report.duration_ms:.0f} ms</div></div>
  <div class="meta-item"><div class="label">Passed</div><div class="value" style="color:#28a745">{summary["by_status"].get("passed",0)}</div></div>
  <div class="meta-item"><div class="label">Failed</div><div class="value" style="color:#dc3545">{summary["by_status"].get("failed",0)}</div></div>
</div>
<table>
<thead><tr>
  <th>Check</th><th>Status</th><th>Severity</th><th>Metric</th><th>Threshold</th><th>Message</th><th>Time</th>
</tr></thead>
<tbody>{rows}</tbody>
</table>
</body></html>"""

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text(html)
    return output_path
