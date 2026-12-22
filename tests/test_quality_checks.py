
import pandas as pd
import pytest

from dq.tools.quality_checks import (
    check_duplicate_keys,
    check_numeric_bounds,
    check_date_order,
    check_foreign_keys,
    inspect_rows,
)

def test_duplicate_business_key():
    df = pd.DataFrame({
        "_row_id": ["a", "b", "c"],
        "order_id": ["A", "B", "B"],
    })

    findings = check_duplicate_keys(df, "orders", ["order_id"])

    assert len(findings) == 2
    assert all(f.issue_type == "duplicate_business_key" for f in findings)

def test_null_keys_are_not_duplicate_keys():
    df = pd.DataFrame({
        "_row_id": ["a", "b"],
        "order_id": [None, None],
    })

    findings = check_duplicate_keys(df, "orders", ["order_id"])

    assert len(findings) == 0

def test_numeric_bounds():
    df = pd.DataFrame({
        "_row_id": ["a", "b", "c"],
        "price": [100.0, -20.0, 0.0],
    })

    findings = check_numeric_bounds(
        df,
        "order_items",
        {"price": {"min": 0, "min_inclusive": False}},
    )

    assert len(findings) == 2
    assert all(f.issue_type == "numeric_domain_violation" for f in findings)

def test_date_order():
    df = pd.DataFrame({
        "_row_id": ["a", "b"],
        "purchased": ["2018-01-02", "2018-01-05"],
        "delivered": ["2018-01-03", "2018-01-04"],
    })

    findings = check_date_order(
        df, "orders", "purchased", "delivered"
    )

    assert len(findings) == 1
    assert findings[0].row_id == "b"

def test_foreign_key():
    child = pd.DataFrame({
        "_row_id": ["a", "b"],
        "order_id": ["ORDER-1", "ORDER-999"],
    })

    parent = pd.DataFrame({
        "order_id": ["ORDER-1", "ORDER-2"],
    })

    findings = check_foreign_keys(
        child_df=child,
        parent_df=parent,
        child_table="payments",
        child_column="order_id",
        parent_column="order_id",
    )

    assert len(findings) == 1
    assert findings[0].row_id == "b"
    assert findings[0].severity == "critical"

def sample_orders_table():
    return {
        "orders": pd.DataFrame({
            "_row_id": ["A", "B", "C"],
            "order_id": ["o1", "o2", "o3"],
            "price": [10.0, -5.0, 30.0],
        })
    }


def test_inspect_rows_returns_only_requested_row_ids():
    rows = inspect_rows(sample_orders_table(), "orders", ["A", "C"])

    assert [row["_row_id"] for row in rows] == ["A", "C"]


def test_inspect_rows_returns_complete_records():
    rows = inspect_rows(sample_orders_table(), "orders", ["B"])

    assert rows == [{"_row_id": "B", "order_id": "o2", "price": -5.0}]


def test_inspect_rows_ignores_unknown_row_ids():
    rows = inspect_rows(sample_orders_table(), "orders", ["Z"])

    assert rows == []


def test_inspect_rows_rejects_unknown_table():
    with pytest.raises(ValueError, match="Unknown table"):
        inspect_rows(sample_orders_table(), "payments", ["A"])

def test_inspect_rows_returns_empty_for_empty_row_ids():
    rows = inspect_rows(sample_orders_table(), "orders", [])

    assert rows == []
    