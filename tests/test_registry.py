import pandas as pd
from dq.tools.registry import execute_tool
from dq.tools.registry import (
    get_groq_tools,
    execute_tool,
)

def test_registry_exposes_expected_tools():
    tools = get_groq_tools()

    names = {
        tool["function"]["name"]
        for tool in tools
    }

    assert names == {
        "profile_table",
        "check_schema_drift",
        "run_full_audit",
        "get_findings",
        "inspect_rows",
    }

def test_registry_rejects_unknown_tools():
    try:
        execute_tool("delete_everything", {}, {})
        assert False, "Unknown tool should be rejected"
    except ValueError:
        pass

def test_get_findings_filters_by_table():

    tables = {
        "orders": pd.DataFrame([
            {
                "_row_id": "orders:00000001",
                "order_id": "A1",
                "customer_id": None,
                "order_status": "delivered",
                "order_purchase_timestamp": "2018-01-01",
            }
        ])
    }

    result = execute_tool(
        "get_findings",
        {
            "table_name": "orders",
            "limit": 10
        },
        tables
    )

    assert result["total_matching"] >= 1

    assert all(
        finding["table"] == "orders"
        for finding in result["findings"]
    )
def test_registry_exposes_inspect_rows():
    tools = get_groq_tools()

    tool_names = [
        tool["function"]["name"]
        for tool in tools
    ]

    assert "inspect_rows" in tool_names