
from dq.data_loader import load_olist

tables = load_olist()

key_rules = {
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "reviews": ["review_id"],
    "products": ["product_id"],
    "customers": ["customer_id"],
    "sellers": ["seller_id"],
}

for table_name, keys in key_rules.items():

    df = tables[table_name]

    duplicate_mask = df.duplicated(
        subset=keys,
        keep=False
    )

    duplicate_rows = df[duplicate_mask]

    print(f"\n{'=' * 50}")
    print(f"TABLE: {table_name}")
    print(f"KEYS: {keys}")
    print(f"DUPLICATE ROWS: {len(duplicate_rows)}")
    print(
        "DUPLICATE GROUPS:",
        duplicate_rows.drop_duplicates(subset=keys).shape[0]
    )

    if len(duplicate_rows):
        print(duplicate_rows[keys].head(10))
reviews = tables["reviews"]

duplicate_mask = reviews.duplicated(
    subset=["review_id"],
    keep=False
)

duplicate_reviews = reviews[duplicate_mask]

print("\nDUPLICATE REVIEW EXAMPLES:")
print(
    duplicate_reviews
    .sort_values("review_id")
    .head(12)
    .to_string(index=False)
)

print("\nEXACT DUPLICATE ROWS:")
print(
    duplicate_reviews.duplicated(keep=False).sum()
)
