"""
Data Quality Engine.

Runs a set of Check objects against a DataFrame and returns a QualityReport.
Checks are composable, serialisable, and can be loaded from YAML config.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

import pandas as pd


# ── Result types ──────────────────────────────────────────────────────────────

@dataclass
class CheckResult:
    name:        str
    status:      str          # "passed" | "failed" | "warning" | "error"
    metric:      Any          # computed metric value
    threshold:   Any          # expected threshold
    message:     str
    severity:    str          # "critical" | "high" | "medium" | "low"
    duration_ms: float = 0.0
    metadata:    dict  = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.status == "passed"


@dataclass
class QualityReport:
    table:        str
    run_id:       str
    run_at:       str
    total_rows:   int
    results:      list[CheckResult] = field(default_factory=list)
    duration_ms:  float = 0.0

    @property
    def passed(self) -> bool:
        return all(r.status in ("passed", "warning") for r in self.results)

    @property
    def failed_critical(self) -> list[CheckResult]:
        return [r for r in self.results if r.status == "failed" and r.severity == "critical"]

    def summary(self) -> dict:
        by_status = {}
        for r in self.results:
            by_status[r.status] = by_status.get(r.status, 0) + 1
        return {
            "table":     self.table,
            "run_id":    self.run_id,
            "run_at":    self.run_at,
            "passed":    self.passed,
            "total":     len(self.results),
            "by_status": by_status,
        }


# ── Base check ────────────────────────────────────────────────────────────────

class Check:
    """Abstract base class for all data quality checks."""

    name:     str = "base_check"
    severity: str = "high"     # critical | high | medium | low

    def run(self, df: pd.DataFrame) -> CheckResult:
        raise NotImplementedError

    def _time(self, fn: Callable) -> tuple[Any, float]:
        t0 = time.perf_counter()
        result = fn()
        return result, (time.perf_counter() - t0) * 1000


# ── Built-in checks ───────────────────────────────────────────────────────────

class NotNullCheck(Check):
    """Fails if null rate in `column` exceeds `max_null_rate`."""

    def __init__(self, column: str, max_null_rate: float = 0.0, severity: str = "critical"):
        self.column       = column
        self.max_null_rate = max_null_rate
        self.severity     = severity
        self.name         = f"not_null:{column}"

    def run(self, df: pd.DataFrame) -> CheckResult:
        def compute():
            null_count = df[self.column].isna().sum()
            return null_count / len(df) if len(df) else 0.0

        null_rate, ms = self._time(compute)
        status = "passed" if null_rate <= self.max_null_rate else "failed"
        return CheckResult(
            name=self.name, status=status,
            metric=round(null_rate, 6), threshold=self.max_null_rate,
            message=f"Null rate {null_rate:.2%} {'≤' if status=='passed' else '>'} {self.max_null_rate:.2%}",
            severity=self.severity, duration_ms=ms,
        )


class UniquenessCheck(Check):
    """Fails if duplicate rate in `columns` exceeds `max_duplicate_rate`."""

    def __init__(self, columns: list[str], max_duplicate_rate: float = 0.0, severity: str = "critical"):
        self.columns           = columns
        self.max_duplicate_rate = max_duplicate_rate
        self.severity          = severity
        self.name              = f"unique:{','.join(columns)}"

    def run(self, df: pd.DataFrame) -> CheckResult:
        def compute():
            dupes = df.duplicated(subset=self.columns).sum()
            return dupes / len(df) if len(df) else 0.0

        dup_rate, ms = self._time(compute)
        status = "passed" if dup_rate <= self.max_duplicate_rate else "failed"
        return CheckResult(
            name=self.name, status=status,
            metric=round(dup_rate, 6), threshold=self.max_duplicate_rate,
            message=f"Duplicate rate {dup_rate:.2%}",
            severity=self.severity, duration_ms=ms,
        )


class ValueRangeCheck(Check):
    """Fails if any value in `column` falls outside [min_val, max_val]."""

    def __init__(self, column: str, min_val=None, max_val=None, severity: str = "high"):
        self.column   = column
        self.min_val  = min_val
        self.max_val  = max_val
        self.severity = severity
        self.name     = f"range:{column}[{min_val},{max_val}]"

    def run(self, df: pd.DataFrame) -> CheckResult:
        def compute():
            col = df[self.column].dropna()
            violations = 0
            if self.min_val is not None:
                violations += (col < self.min_val).sum()
            if self.max_val is not None:
                violations += (col > self.max_val).sum()
            return int(violations)

        violations, ms = self._time(compute)
        status = "passed" if violations == 0 else "failed"
        return CheckResult(
            name=self.name, status=status,
            metric=violations, threshold=0,
            message=f"{violations} value(s) outside [{self.min_val}, {self.max_val}]",
            severity=self.severity, duration_ms=ms,
        )


class AcceptedValuesCheck(Check):
    """Fails if column contains values not in the allowed set."""

    def __init__(self, column: str, values: list, severity: str = "high"):
        self.column   = column
        self.values   = set(values)
        self.severity = severity
        self.name     = f"accepted_values:{column}"

    def run(self, df: pd.DataFrame) -> CheckResult:
        def compute():
            invalid = df[self.column].dropna()[~df[self.column].dropna().isin(self.values)]
            return invalid.unique().tolist()

        invalid_values, ms = self._time(compute)
        status = "passed" if not invalid_values else "failed"
        return CheckResult(
            name=self.name, status=status,
            metric=invalid_values[:10], threshold=list(self.values),
            message=f"Found unexpected values: {invalid_values[:5]}" if invalid_values else "All values valid",
            severity=self.severity, duration_ms=ms,
        )


class FreshnessCheck(Check):
    """Warns/fails if max value in `timestamp_column` is older than `max_age_hours`."""

    def __init__(self, timestamp_column: str, max_age_hours: float = 24, severity: str = "critical"):
        self.column       = timestamp_column
        self.max_age_hours = max_age_hours
        self.severity     = severity
        self.name         = f"freshness:{timestamp_column}"

    def run(self, df: pd.DataFrame) -> CheckResult:
        def compute():
            latest = pd.to_datetime(df[self.column]).max()
            age_h = (datetime.now(timezone.utc) - latest.tz_localize("UTC", nonexistent="shift_forward")).total_seconds() / 3600
            return round(age_h, 2)

        age_hours, ms = self._time(compute)
        status = "passed" if age_hours <= self.max_age_hours else "failed"
        return CheckResult(
            name=self.name, status=status,
            metric=age_hours, threshold=self.max_age_hours,
            message=f"Data is {age_hours:.1f}h old (max allowed: {self.max_age_hours}h)",
            severity=self.severity, duration_ms=ms,
        )


# ── Engine ────────────────────────────────────────────────────────────────────

class QualityEngine:
    """Runs a list of checks against a DataFrame and returns a QualityReport."""

    def __init__(self, table: str, checks: list[Check]):
        self.table  = table
        self.checks = checks

    def run(self, df: pd.DataFrame, run_id: str | None = None) -> QualityReport:
        import uuid
        run_id = run_id or str(uuid.uuid4())[:8]
        t0 = time.perf_counter()

        results = []
        for check in self.checks:
            try:
                result = check.run(df)
            except Exception as exc:
                result = CheckResult(
                    name=check.name, status="error",
                    metric=None, threshold=None,
                    message=f"Check raised exception: {exc}",
                    severity=check.severity,
                )
            results.append(result)

        return QualityReport(
            table=self.table,
            run_id=run_id,
            run_at=datetime.now(timezone.utc).isoformat(),
            total_rows=len(df),
            results=results,
            duration_ms=(time.perf_counter() - t0) * 1000,
        )
