"""Unit tests for the Quality Engine and built-in checks."""
from __future__ import annotations
import pandas as pd
import pytest
from src.checks.engine import (
    QualityEngine, NotNullCheck, UniquenessCheck,
    ValueRangeCheck, AcceptedValuesCheck,
)


@pytest.fixture
def clean_df():
    return pd.DataFrame({
        "order_id":  ["o1","o2","o3"],
        "status":    ["placed","shipped","delivered"],
        "amount":    [10.0, 25.5, 99.99],
    })


def test_not_null_passes_on_clean_data(clean_df):
    result = NotNullCheck(column="order_id").run(clean_df)
    assert result.passed

def test_not_null_fails_on_nulls():
    df = pd.DataFrame({"order_id": ["o1", None, "o3"]})
    result = NotNullCheck(column="order_id", max_null_rate=0.0).run(df)
    assert not result.passed
    assert result.metric > 0

def test_uniqueness_passes(clean_df):
    result = UniquenessCheck(columns=["order_id"]).run(clean_df)
    assert result.passed

def test_uniqueness_fails_on_dupes():
    df = pd.DataFrame({"order_id": ["o1","o1","o2"]})
    result = UniquenessCheck(columns=["order_id"]).run(df)
    assert not result.passed

def test_value_range_passes(clean_df):
    result = ValueRangeCheck(column="amount", min_val=0).run(clean_df)
    assert result.passed

def test_value_range_fails_on_negative():
    df = pd.DataFrame({"amount": [10.0, -5.0, 20.0]})
    result = ValueRangeCheck(column="amount", min_val=0).run(df)
    assert not result.passed
    assert result.metric == 1

def test_accepted_values_passes(clean_df):
    result = AcceptedValuesCheck(column="status", values=["placed","shipped","delivered"]).run(clean_df)
    assert result.passed

def test_accepted_values_fails_on_unknown():
    df = pd.DataFrame({"status": ["placed","unknown","delivered"]})
    result = AcceptedValuesCheck(column="status", values=["placed","delivered"]).run(df)
    assert not result.passed

def test_engine_summary(clean_df):
    engine = QualityEngine(table="orders", checks=[
        NotNullCheck("order_id"), UniquenessCheck(["order_id"]),
    ])
    report = engine.run(clean_df)
    assert report.passed
    assert len(report.results) == 2
    assert report.summary()["by_status"]["passed"] == 2
