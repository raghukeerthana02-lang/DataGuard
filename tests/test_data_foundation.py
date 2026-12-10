
import pandas as pd

from dq.data_loader import load_table
from dq.profiler import profile_table
from dq.corrupt import inject_duplicate_rows, inject_negative_prices


def sample_items():
    return pd.DataFrame({
        "_row_id": ["order_items:00000000", "order_items:00000001",
                    "order_items:00000002"],
        "order_id": ["A", "B", "C"],
        "price": [100.0, 200.0, 300.0],
        "freight_value": [10.0, 20.0, 30.0],
    })


def test_duplicate_injection_creates_new_physical_row():
    df = sample_items()

    corrupted, truth = inject_duplicate_rows(
        df, table_name="order_items", n=1
    )

    assert len(corrupted) == len(df) + 1
    assert len(truth) == 1
    assert truth[0]["issue_type"] == "duplicate_record"
    assert truth[0]["affected_row_id"] not in df["_row_id"].values


def test_negative_price_injection():
    df = sample_items()

    corrupted, truth = inject_negative_prices(df, n=1)

    assert len(corrupted) == len(df)
    assert len(truth) == 1
    assert truth[0]["issue_type"] == "negative_price"
    assert corrupted.loc[
        corrupted["_row_id"] == truth[0]["affected_row_id"],
        "price"
    ].iloc[0] < 0


def test_corruption_does_not_modify_original():
    df = sample_items()
    original = df.copy(deep=True)

    inject_negative_prices(df, n=1)

    pd.testing.assert_frame_equal(df, original)


def test_corruption_is_reproducible():
    df = sample_items()

    first, first_truth = inject_negative_prices(df, n=2, seed=42)
    second, second_truth = inject_negative_prices(df, n=2, seed=42)

    pd.testing.assert_frame_equal(first, second)
    assert first_truth == second_truth


def test_profiler_detects_missing_values_and_duplicates():
    df = pd.DataFrame({
        "_row_id": ["a", "b", "c"],
        "order_id": ["A", "B", "B"],
        "price": [100.0, None, None],
    })

    profile = profile_table(df, "test")

    assert profile["row_count"] == 3
    assert profile["duplicate_row_count"] == 2
    assert profile["columns"]["price"]["missing_count"] == 2
