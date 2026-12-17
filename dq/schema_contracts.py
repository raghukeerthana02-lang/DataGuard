SCHEMA_CONTRACTS = {
    "orders": {
        "order_id": "object",
        "customer_id": "object",
        "order_status": "object",
        "order_purchase_timestamp": "object",
        "order_approved_at": "object",
        "order_delivered_carrier_date": "object",
        "order_delivered_customer_date": "object",
        "order_estimated_delivery_date": "object",
    },
    "order_items": {
        "order_id": "object",
        "order_item_id": "int64",
        "product_id": "object",
        "seller_id": "object",
        "price": "float64",
        "freight_value": "float64",
    },
    "payments": {
        "order_id": "object",
        "payment_sequential": "int64",
        "payment_type": "object",
        "payment_installments": "int64",
        "payment_value": "float64",
    },
    "customers": {
        "customer_id": "object",
        "customer_unique_id": "object",
        "customer_zip_code_prefix": "int64",
        "customer_city": "object",
        "customer_state": "object",
    },
}