import pandas as pd

from dq.tools.schema_checks import check_schema_drift
from dq.schema_contracts import SCHEMA_CONTRACTS
from dq.data_loader import load_olist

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
def test_schema_contracts_match_all_olist_tables():

    tables = load_olist()

    assert set(tables) == set(SCHEMA_CONTRACTS)

    for table_name, df in tables.items():

        expected_columns = set(SCHEMA_CONTRACTS[table_name])
        actual_columns = set(df.columns) - {"_row_id"}

        assert actual_columns == expected_columns, (
            f"Schema mismatch in {table_name}: "
            f"missing={expected_columns - actual_columns}, "
            f"unexpected={actual_columns - expected_columns}"
        )

        for column, expected_dtype in SCHEMA_CONTRACTS[table_name].items():
            assert str(df[column].dtype) == expected_dtype