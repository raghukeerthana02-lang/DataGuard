from dq.data_loader import load_olist
tables = load_olist()
for table_name, df in tables.items():
    print(f"\n{'=' * 50}")
    print(f"TABLE: {table_name}")
    print(f"SHAPE: {df.shape}")

    for column, dtype in df.dtypes.items():
        if column != "_row_id":
            print(f"{column}: {dtype}")