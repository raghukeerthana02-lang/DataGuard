
from typing import Any

import pandas as pd

from dq.schemas import Finding


def _make_finding(
    rule_id: str,
    issue_type: str,
    table: str,
    row_id: str,
    severity: str,
    message: str,
    column: str | None = None,
    evidence: dict[str, Any] | None = None,
    suggested_action: str | None = None,
) -> Finding:
    return Finding(
        finding_id=f"{rule_id}:{row_id}",
        rule_id=rule_id,
        issue_type=issue_type,
        table=table,
        row_id=str(row_id),
        column=column,
        severity=severity,
        message=message,
        evidence=evidence or {},
        suggested_action=suggested_action,
    )


def check_required_values(
    df: pd.DataFrame,
    table: str,
    required_columns: list[str],
) -> list[Finding]:
    """Find rows missing one or more explicitly required values."""

    findings = []

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(f"{table}: missing expected column {column}")

        for _, row in df[df[column].isna()].iterrows():
            findings.append(
                _make_finding(
                    rule_id="REQUIRED_VALUE_MISSING",
                    issue_type="missing_required_value",
                    table=table,
                    row_id=row["_row_id"],
                    column=column,
                    severity="high",
                    message=f"Required field '{column}' is missing.",
                    evidence={"column": column, "value": None},
                    suggested_action="Review the source record before filling this field.",
                )
            )

    return findings



def check_duplicate_keys(
    df: pd.DataFrame,
    table: str,
    key_columns: list[str],
) -> list[Finding]:
    """Detect duplicate business keys with group-level evidence."""

    missing_columns = set(key_columns) - set(df.columns)
    if missing_columns:
        raise ValueError(
            f"{table}: missing key columns {missing_columns}"
        )

    complete_keys = df[key_columns].notna().all(axis=1)

    duplicate_mask = complete_keys & df.duplicated(
        subset=key_columns,
        keep=False,
    )

    duplicate_rows = df[duplicate_mask]
    findings = []

    non_key_columns = [
        column for column in df.columns
        if column not in key_columns and column != "_row_id"
    ]

    grouped = duplicate_rows.groupby(
        key_columns,
        dropna=True,
        sort=False,
    )

    for _, group in grouped:

        key_values = {
            column: _json_value(group.iloc[0][column])
            for column in key_columns
        }

        differing_columns = [
            column
            for column in non_key_columns
            if group[column].nunique(dropna=False) > 1
        ]

        matching_row_ids = group["_row_id"].astype(str).tolist()

        for _, row in group.iterrows():

            findings.append(
                _make_finding(
                    rule_id="DUPLICATE_BUSINESS_KEY",
                    issue_type="duplicate_business_key",
                    table=table,
                    row_id=row["_row_id"],
                    severity="high",
                    message=(
                        f"Business key {key_values} appears "
                        f"{len(group)} times in {table}."
                    ),
                    evidence={
                        "key_columns": key_columns,
                        "key_values": key_values,
                        "group_size": len(group),
                        "matching_row_ids": matching_row_ids,
                        "differing_columns": differing_columns,
                    },
                    suggested_action=(
                        "Inspect all records sharing this key. "
                        "Determine whether this is an identifier "
                        "collision or a genuine duplicate before remediation."
                    ),
                )
            )

    return findings


def check_numeric_bounds(
    df: pd.DataFrame,
    table: str,
    rules: dict[str, dict],
) -> list[Finding]:
    """
    Validate numeric columns against explicitly configured bounds.

    Example:
    {"price": {"min": 0, "min_inclusive": False}}
    """

    findings = []

    for column, rule in rules.items():
        if column not in df.columns:
            raise ValueError(f"{table}: missing numeric column {column}")

        values = pd.to_numeric(df[column], errors="coerce")

        invalid = values.isna() & df[column].notna()

        if "min" in rule:
            if rule.get("min_inclusive", True):
                invalid |= values < rule["min"]
            else:
                invalid |= values <= rule["min"]

        if "max" in rule:
            if rule.get("max_inclusive", True):
                invalid |= values > rule["max"]
            else:
                invalid |= values >= rule["max"]

        for index in df.index[invalid]:
            row = df.loc[index]
            original_value = row[column]

            findings.append(
                _make_finding(
                    rule_id="NUMERIC_DOMAIN_VIOLATION",
                    issue_type="numeric_domain_violation",
                    table=table,
                    row_id=row["_row_id"],
                    column=column,
                    severity=rule.get("severity", "high"),
                    message=f"Value in '{column}' violates its configured numeric bounds.",
                    evidence={
                        "value": _json_value(original_value),
                        "rule": rule,
                    },
                    suggested_action="Investigate the source value and business context.",
                )
            )

    return findings


def check_date_order(
    df: pd.DataFrame,
    table: str,
    earlier_column: str,
    later_column: str,
) -> list[Finding]:
    """Detect records where a later event occurs before an earlier event."""

    for column in [earlier_column, later_column]:
        if column not in df.columns:
            raise ValueError(f"{table}: missing date column {column}")

    earlier = pd.to_datetime(df[earlier_column], errors="coerce")
    later = pd.to_datetime(df[later_column], errors="coerce")

    invalid = earlier.notna() & later.notna() & (later < earlier)

    findings = []

    for index in df.index[invalid]:
        row = df.loc[index]

        findings.append(
            _make_finding(
                rule_id="INVALID_DATE_SEQUENCE",
                issue_type="invalid_date_sequence",
                table=table,
                row_id=row["_row_id"],
                severity="high",
                message=f"'{later_column}' occurs before '{earlier_column}'.",
                column=later_column,
                evidence={
                    earlier_column: str(earlier.loc[index]),
                    later_column: str(later.loc[index]),
                },
                suggested_action="Review the event timestamps in the source system.",
            )
        )

    return findings


def check_foreign_keys(
    child_df: pd.DataFrame,
    parent_df: pd.DataFrame,
    child_table: str,
    child_column: str,
    parent_column: str,
) -> list[Finding]:
    """Find non-null child references that do not exist in the parent table."""

    if child_column not in child_df.columns:
        raise ValueError(f"{child_table}: missing column {child_column}")

    if parent_column not in parent_df.columns:
        raise ValueError(f"Parent table missing column {parent_column}")

    parent_values = set(parent_df[parent_column].dropna())
    invalid = (
        child_df[child_column].notna()
        & ~child_df[child_column].isin(parent_values)
    )

    findings = []

    for _, row in child_df[invalid].iterrows():
        value = row[child_column]

        findings.append(
            _make_finding(
                rule_id="BROKEN_FOREIGN_KEY",
                issue_type="referential_integrity_violation",
                table=child_table,
                row_id=row["_row_id"],
                column=child_column,
                severity="critical",
                message=f"Reference in '{child_column}' does not exist in the parent table.",
                evidence={
                    "referenced_value": _json_value(value),
                    "parent_column": parent_column,
                },
                suggested_action="Investigate the missing parent record or incorrect reference.",
            )
        )

    return findings


def _json_value(value):
    """Convert common pandas/numpy values into JSON-friendly Python values."""
    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value

def inspect_rows(
    tables: dict[str, pd.DataFrame],
    table_name: str,
    row_ids: list[str]
) -> list[dict]:
    """
    Retrieve complete records using their physical row IDs.
    """

    if table_name not in tables:
        raise ValueError(f"Unknown table: {table_name}")

    df = tables[table_name]

    rows = df[df["_row_id"].isin(row_ids)]

    return rows.to_dict(orient="records")

