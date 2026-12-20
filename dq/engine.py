
from collections import Counter

import pandas as pd
from dq.tools.schema_checks import check_schema_drift

from dq.tools.cross_table_checks import (
    check_delivered_orders_have_delivery_date,
    check_payment_reconciliation,
)
from dq.schemas import Finding
from dq.tools.quality_checks import (
    check_required_values,
    check_duplicate_keys,
    check_numeric_bounds,
    check_date_order,
    check_foreign_keys,
)

def _has_columns(
    tables: dict[str, pd.DataFrame],
    table: str,
    columns: list[str],
) -> bool:
    """True if the table is loaded and has every column a rule needs.

    Missing columns are already reported by the schema drift check,
    so rules that depend on them are skipped instead of crashing.
    """
    return table in tables and all(
        column in tables[table].columns for column in columns
    )


def run_quality_checks(
    tables: dict[str, pd.DataFrame],
) -> list[Finding]:
    """Run the configured deterministic checks across Olist tables."""

    findings: list[Finding] = []
    # Schema validation
    for table_name, df in tables.items():
        findings.extend(
            check_schema_drift(df, table_name)
        )

    # Required fields: only fields that should always exist.
    required_rules = {
        "orders": [
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
        ],
        "order_items": [
            "order_id",
            "order_item_id",
            "product_id",
            "seller_id",
            "price",
        ],
        "payments": [
            "order_id",
            "payment_sequential",
            "payment_type",
            "payment_value",
        ],
        "reviews": [
            "review_id",
            "order_id",
            "review_score",
        ],
        "products": ["product_id"],
        "customers": ["customer_id"],
        "sellers": ["seller_id"],
    }

    for table, columns in required_rules.items():
        if table in tables:
            present = [c for c in columns if c in tables[table].columns]
            findings.extend(
                check_required_values(tables[table], table, present)
            )

    # Business key uniqueness.
    key_rules = {
        "orders": ["order_id"],
        "order_items": ["order_id", "order_item_id"],
        "payments": ["order_id", "payment_sequential"],
        "reviews": ["review_id"],
        "products": ["product_id"],
        "customers": ["customer_id"],
        "sellers": ["seller_id"],
    }

    for table, columns in key_rules.items():
        if _has_columns(tables, table, columns):
            findings.extend(
                check_duplicate_keys(tables[table], table, columns)
            )

    # Explicit numeric business constraints.
    numeric_rules = {
        "order_items": {
            "price": {"min": 0, "min_inclusive": False},
            "freight_value": {"min": 0},
        },
        "payments": {
            "payment_value": {"min": 0},
            "payment_installments": {"min": 0},
        },
        "reviews": {
            "review_score": {"min": 1, "max": 5},
        },
    }

    for table, rules in numeric_rules.items():
        if table in tables:
            present = {
                column: rule for column, rule in rules.items()
                if column in tables[table].columns
            }
            findings.extend(
                check_numeric_bounds(tables[table], table, present)
            )

    # Chronology: do not compare estimated delivery with actual delivery.
    date_rules = [
        ("orders", "order_purchase_timestamp", "order_approved_at"),
        ("orders", "order_purchase_timestamp", "order_delivered_carrier_date"),
        ("orders", "order_delivered_carrier_date", "order_delivered_customer_date"),
    ]

    for table, earlier, later in date_rules:
        if _has_columns(tables, table, [earlier, later]):
            findings.extend(
                check_date_order(tables[table], table, earlier, later)
            )

    # Referential integrity.
    foreign_key_rules = [
        ("order_items", "order_id", "orders", "order_id"),
        ("order_items", "product_id", "products", "product_id"),
        ("order_items", "seller_id", "sellers", "seller_id"),
        ("payments", "order_id", "orders", "order_id"),
        ("reviews", "order_id", "orders", "order_id"),
        ("orders", "customer_id", "customers", "customer_id"),
    ]

    for child, child_col, parent, parent_col in foreign_key_rules:
        if _has_columns(tables, child, [child_col]) and _has_columns(
            tables, parent, [parent_col]
        ):
            findings.extend(
                check_foreign_keys(
                    child_df=tables[child],
                    parent_df=tables[parent],
                    child_table=child,
                    child_column=child_col,
                    parent_column=parent_col,
    )
)
        # Cross-table business consistency
    if _has_columns(
        tables,
        "orders",
        ["_row_id", "order_id", "order_status", "order_delivered_customer_date"],
    ):
        findings.extend(
            check_delivered_orders_have_delivery_date(
                tables["orders"]
            )
        )

    if _has_columns(
        tables, "order_items", ["order_id", "price", "freight_value"]
    ) and _has_columns(tables, "payments", ["order_id", "payment_value"]):
        findings.extend(
            check_payment_reconciliation(
                tables["order_items"],
                tables["payments"],
            )
        )
    return findings

def summarise_findings(findings: list[Finding]) -> dict:
    return {
        "total_findings": len(findings),
        "by_severity": dict(
            Counter(f.severity for f in findings)
        ),
        "by_issue_type": dict(
            Counter(f.issue_type for f in findings)
        ),
    }