
import pandas as pd
import numpy as np


def inject_duplicate_rows(
    df: pd.DataFrame,
    table_name: str,
    n: int = 1,
    seed: int = 42,
) -> tuple[pd.DataFrame, list[dict]]:
    """Append duplicate physical records with new row IDs."""

    if n < 1 or n > len(df):
        raise ValueError("n must be between 1 and the number of source rows")

    rng = np.random.default_rng(seed)
    selected_positions = rng.choice(len(df), size=n, replace=False)

    corrupted = df.copy()
    injected_rows = []
    ground_truth = []

    for sequence, position in enumerate(selected_positions, start=1):
        source = df.iloc[position].copy()
        original_row_id = source["_row_id"]

        duplicate_row_id = f"{table_name}:injected_duplicate:{sequence:05d}"
        source["_row_id"] = duplicate_row_id

        injected_rows.append(source)

        ground_truth.append({
            "issue_type": "duplicate_record",
            "table": table_name,
            "source_row_id": original_row_id,
            "affected_row_id": duplicate_row_id,
            "severity": "high",
        })

    additions = pd.DataFrame(injected_rows)
    corrupted = pd.concat([corrupted, additions], ignore_index=True)

    return corrupted, ground_truth


def inject_negative_prices(
    df: pd.DataFrame,
    n: int = 1,
    seed: int = 42,
    price_column: str = "price",
) -> tuple[pd.DataFrame, list[dict]]:
    """Change selected positive prices to negative values."""

    if price_column not in df.columns:
        raise ValueError(f"Column '{price_column}' not found")

    eligible = df.index[
        pd.to_numeric(df[price_column], errors="coerce") > 0
    ]

    if n < 1 or n > len(eligible):
        raise ValueError("Not enough positive prices to corrupt")

    rng = np.random.default_rng(seed)
    selected_indices = rng.choice(eligible.to_numpy(), size=n, replace=False)

    corrupted = df.copy()
    ground_truth = []

    for index in selected_indices:
        original_value = float(corrupted.at[index, price_column])
        row_id = corrupted.at[index, "_row_id"]

        corrupted.at[index, price_column] = -abs(original_value)

        ground_truth.append({
            "issue_type": "negative_price",
            "table": "order_items",
            "affected_row_id": row_id,
            "column": price_column,
            "original_value": original_value,
            "corrupted_value": -abs(original_value),
            "severity": "critical",
        })

    return corrupted, ground_truth
