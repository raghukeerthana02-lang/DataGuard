from pathlib import Path
import pandas as pd
RAW_DATA_DIR = Path("data/raw")

OLIST_FILES = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

def load_table(table_name:str, data_dir: Path= RAW_DATA_DIR)->pd.DataFrame:
    if table_name not in OLIST_FILES:
        raise ValueError(f"Unknown Olist Table: {table_name}")
    file_path=data_dir/OLIST_FILES[table_name]
    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found {file_path}")
    df=pd.read_csv(file_path)
    if "_row_id" in df.columns:
        raise ValueError("Input data contains reserved column '_row_id'")
    df.insert(
        0,
        "_row_id",
        [f"{table_name}:{i:08d}" for i in range(len(df))]
    )
    return df

def load_olist(
    data_dir: Path = RAW_DATA_DIR,
    tables: list[str] | None = None,
) -> dict[str, pd.DataFrame]:
    """Load selected Olist tables. Loads all tables by default."""
    selected_tables = tables or list(OLIST_FILES)

    return {
        table_name: load_table(table_name, data_dir)
        for table_name in selected_tables
    }