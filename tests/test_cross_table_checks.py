import pandas as pd

from dq.tools.cross_table_checks import (
    check_delivered_orders_have_delivery_date,
    check_payment_reconciliation
)


def test_delivered_order_without_delivery_date():

    orders = pd.DataFrame([
        {
            "_row_id": "orders:00000001",
            "order_id": "A1",
            "order_status": "delivered",
            "order_delivered_customer_date": None,
        },
        {
            "_row_id": "orders:00000002",
            "order_id": "A2",
            "order_status": "shipped",
            "order_delivered_customer_date": None,
        },
    ])

    findings = check_delivered_orders_have_delivery_date(orders)

    assert len(findings) == 1
    assert findings[0].evidence["order_id"] == "A1"
    assert findings[0].rule_id == "DELIVERED_WITHOUT_DATE"

def test_payment_reconciliation_detects_mismatch():

    items = pd.DataFrame([
        {"order_id": "A1", "price": 500, "freight_value": 50},
        {"order_id": "A1", "price": 300, "freight_value": 30},
    ])

    payments = pd.DataFrame([
        {"order_id": "A1", "payment_value": 850},
    ])

    findings = check_payment_reconciliation(items, payments)

    assert len(findings) == 1
    assert findings[0].evidence["difference"] == -30