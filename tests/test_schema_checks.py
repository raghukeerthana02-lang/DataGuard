import pandas as pd

from dq.tools.schema_checks import check_schema_drift

def test_detects_missing_unexpected_and_wrong_type_columns():

    df = pd.DataFrame({
        "order_id": [101, 102],
        "customer_id": ["C1", "C2"],
        "order_status": ["delivered", "shipped"],
        "order_purchase_timestamp": [1, 2],
        "customer_email": ["a@test.com", "b@test.com"],
    })

    findings = check_schema_drift(df, "orders")

    issue_types = {
        finding.rule_id for finding in findings
    }

    assert "SCHEMA_MISSING_COLUMN" in issue_types
    assert "SCHEMA_UNEXPECTED_COLUMN" in issue_types
    assert "SCHEMA_TYPE_MISMATCH" in issue_types