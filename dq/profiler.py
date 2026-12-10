
import pandas as pd


def profile_table(df: pd.DataFrame, table_name: str) -> dict:
    """Generate a deterministic data-quality profile for one table."""

    data_columns = [c for c in df.columns if c != "_row_id"]

    missing = df[data_columns].isna().sum()
    missing_percent = (missing / max(len(df), 1) * 100).round(2)

    duplicate_mask = df.duplicated(subset=data_columns, keep=False)

    column_profiles = {}

    for column in data_columns:
        series = df[column]

        column_profiles[column] = {
            "dtype": str(series.dtype),
            "missing_count": int(series.isna().sum()),
            "missing_percent": float(missing_percent[column]),
            "unique_count": int(series.nunique(dropna=True)),
        }

        if pd.api.types.is_numeric_dtype(series):
            column_profiles[column]["numeric"] = {
                "min": _safe_number(series.min()),
                "max": _safe_number(series.max()),
                "mean": _safe_number(series.mean()),
                "median": _safe_number(series.median()),
                "std": _safe_number(series.std()),
            }

    return {
        "table_name": table_name,
        "row_count": len(df),
        "column_count": len(data_columns),
        "duplicate_row_count": int(duplicate_mask.sum()),
        "duplicate_group_count": int(
            df.loc[duplicate_mask, data_columns]
            .drop_duplicates()
            .shape[0]
        ),
        "columns": column_profiles,
    }


def _safe_number(value):
    if pd.isna(value):
        return None
    return float(value)
