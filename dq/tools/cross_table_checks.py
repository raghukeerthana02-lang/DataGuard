import pandas as pd

from dq.schemas import Finding
def check_payment_reconciliation(
    order_items: pd.DataFrame,
    payments: pd.DataFrame,
) -> list[Finding]:

    findings = []

    item_totals = (
        order_items
        .groupby("order_id")
        .agg(
            item_total=("price", "sum"),
            freight_total=("freight_value", "sum"),
        )
    )

    payment_totals = (
        payments
        .groupby("order_id")["payment_value"]
        .sum()
    )

    comparison = item_totals.join(
        payment_totals.rename("payment_total"),
        how="inner",
    )

    comparison["expected_total"] = (
        comparison["item_total"] + comparison["freight_total"]
    )

    comparison["difference"] = (
        comparison["payment_total"] - comparison["expected_total"]
    )

    suspicious = comparison[
        comparison["difference"].abs() > 0.01
    ]

    for order_id, row in suspicious.iterrows():
        findings.append(
            Finding(
                finding_id=f"payments:RECONCILIATION:{order_id}",
                rule_id="PAYMENT_RECONCILIATION_MISMATCH",
                issue_type="cross_table_consistency",
                table="payments",
                row_id="__table__",
                column="payment_value",
                severity="medium",
                message=f"Payment total differs from item and freight total for order {order_id}.",
                evidence={
                    "order_id": str(order_id),
                    "item_total": float(row["item_total"]),
                    "freight_total": float(row["freight_total"]),
                    "expected_total": float(row["expected_total"]),
                    "payment_total": float(row["payment_total"]),
                    "difference": float(row["difference"]),
                },
                suggested_action="Investigate discounts, vouchers, adjustments and payment records before making corrections.",
            )
        )

    return findings

def check_delivered_orders_have_delivery_date(
    orders: pd.DataFrame,
) -> list[Finding]:
    """Find orders marked 'delivered' that have no customer delivery date."""

    findings = []

    bad = orders[
        (orders["order_status"] == "delivered")
        & orders["order_delivered_customer_date"].isna()
    ]

    for _, row in bad.iterrows():
        findings.append(
            Finding(
                finding_id=f"DELIVERED_WITHOUT_DATE:{row['_row_id']}",
                rule_id="DELIVERED_WITHOUT_DATE",
                issue_type="cross_field_consistency",
                table="orders",
                row_id=str(row["_row_id"]),
                column="order_delivered_customer_date",
                severity="high",
                message=f"Order {row['order_id']} is marked delivered but has no delivery date.",
                evidence={
                    "order_id": str(row["order_id"]),
                    "order_status": row["order_status"],
                    "order_delivered_customer_date": None,
                },
                suggested_action="Check carrier and delivery records before changing the status or date.",
            )
        )

    return findings
