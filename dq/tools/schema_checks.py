import pandas as pd

from dq.schemas import Finding
from dq.schema_contracts import SCHEMA_CONTRACTS

def check_schema_drift(
    df: pd.DataFrame,
    table_name: str,
) -> list[Finding]:

    findings = []

    if table_name not in SCHEMA_CONTRACTS:
        return findings

    expected_schema = SCHEMA_CONTRACTS[table_name]

    actual_columns = set(df.columns) - {"_row_id"}
    expected_columns = set(expected_schema)

    # Missing columns
    for column in expected_columns - actual_columns:
        findings.append(
            Finding(
                finding_id=f"{table_name}:SCHEMA_MISSING_COLUMN:{column}",
                rule_id="SCHEMA_MISSING_COLUMN",
                issue_type="schema_drift",
                table=table_name,
                row_id="__table__",
                column=column,
                severity="critical",
                message=f"Expected column '{column}' is missing.",
                evidence={
                    "expected": expected_schema[column],
                    "actual": None,
                },
                suggested_action="Restore the missing column or verify the source schema.",
            )
        )

    # Unexpected columns
    for column in actual_columns - expected_columns:
        findings.append(
            Finding(
                finding_id=f"{table_name}:SCHEMA_UNEXPECTED_COLUMN:{column}",
                rule_id="SCHEMA_UNEXPECTED_COLUMN",
                issue_type="schema_drift",
                table=table_name,
                row_id="__table__",
                column=column,
                severity="medium",
                message=f"Unexpected column '{column}' detected.",
                evidence={
                    "expected": None,
                    "actual": str(df[column].dtype),
                },
                suggested_action="Verify whether this new column is intentional.",
            )
        )

    # Data type changes
    for column in expected_columns & actual_columns:
        expected_dtype = expected_schema[column]
        actual_dtype = str(df[column].dtype)

        if actual_dtype != expected_dtype:
            findings.append(
                Finding(
                    finding_id=f"{table_name}:SCHEMA_TYPE_MISMATCH:{column}",
                    rule_id="SCHEMA_TYPE_MISMATCH",
                    issue_type="schema_drift",
                    table=table_name,
                    row_id="__table__",
                    column=column,
                    severity="high",
                    message=f"Column '{column}' has an unexpected data type.",
                    evidence={
                        "expected": expected_dtype,
                        "actual": actual_dtype,
                    },
                    suggested_action="Verify the source data type and apply an approved conversion if appropriate.",
                )
            )

    return findings