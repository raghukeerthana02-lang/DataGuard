
from dq.engine import run_quality_checks, summarise_findings
from dq.profiler import profile_table
from dq.tools.schema_checks import check_schema_drift
from dq.tools.quality_checks import inspect_rows


def profile_table_handler(tables, table_name):
    if table_name not in tables:
        raise ValueError(f"Unknown table: {table_name}")

    return profile_table(tables[table_name], table_name)

def schema_check_handler(tables, table_name):
    if table_name not in tables:
        raise ValueError(f"Unknown table: {table_name}")

    findings = check_schema_drift(tables[table_name], table_name)
    return [finding.model_dump(mode="json") for finding in findings]

def full_audit_handler(tables):
    findings = run_quality_checks(tables)

    # Keep only a small sample for the LLM.
    sample_findings = findings[:15]

    return {
        "summary": summarise_findings(findings),
        "total_findings": len(findings),
        "returned_findings": len(sample_findings),
        "omitted_findings": len(findings) - len(sample_findings),
        "sample_findings": [
            finding.model_dump(mode="json")
            for finding in sample_findings
        ],
        "note": (
            "Only 15 sample findings are included. "
            "Use the summary for overall counts. "
            "Do not assume the sample represents every finding."
        )
    }

MAX_FINDINGS_LIMIT = 50
def inspect_rows_handler(tables, table_name, row_ids):
    return inspect_rows(tables, table_name, row_ids)

def get_findings_handler(
    tables,
    table_name=None,
    issue_type=None,
    severity=None,
    limit=10,
):
    findings = run_quality_checks(tables)

    if table_name is not None:
        findings = [f for f in findings if f.table == table_name]
    if issue_type is not None:
        findings = [f for f in findings if f.issue_type == issue_type]
    if severity is not None:
        findings = [f for f in findings if f.severity == severity]

    limit = max(1, min(int(limit), MAX_FINDINGS_LIMIT))
    returned = findings[:limit]

    return {
        "total_matching": len(findings),
        "returned_findings": len(returned),
        "findings": [f.model_dump(mode="json") for f in returned],
    }


TOOL_REGISTRY = {
    "profile_table": {
        "description": "Generate a data quality profile for a specified dataset table.",
        "parameters": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Name of the table to profile."
                }
            },
            "required": ["table_name"]
        },
        "handler": profile_table_handler
    },

    "check_schema_drift": {
        "description": "Check a specified table for missing columns, unexpected columns and data type changes.",
        "parameters": {
            "type": "object",
            "properties": {
                "table_name": {
                    "type": "string",
                    "description": "Name of the table to inspect."
                }
            },
            "required": ["table_name"]
        },
        "handler": schema_check_handler
    },

    "run_full_audit": {
        "description": "Run all configured deterministic data quality checks across the uploaded datasets.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        },
        "handler": full_audit_handler
    },

    
"get_findings": {
    "description": (
        "Retrieve detailed data quality findings. "
        "Filter by table name, issue type or severity."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "table_name": {
                "type": "string"
            },
            "issue_type": {
                "type": "string"
            },
            "severity": {
                "type": "string",
                "enum": ["low", "medium", "high", "critical"]
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 100
            }
        },
        "required": []
    },
    "handler": get_findings_handler
},
"inspect_rows": {
    "description": (
        "Retrieve complete records from a table using their "
        "physical row IDs. Use this to investigate findings "
        "and compare the underlying records."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "table_name": {
                "type": "string"
            },
            "row_ids": {
                "type": "array",
                "items": {"type": "string"}
            }
        },
        "required": ["table_name", "row_ids"]
    },
    "handler": inspect_rows_handler
}

}

def get_groq_tools():
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": spec["description"],
                "parameters": spec["parameters"]
            }
        }
        for name, spec in TOOL_REGISTRY.items()
    ]

def execute_tool(name, arguments, tables):
    if name not in TOOL_REGISTRY:
        raise ValueError(f"Tool not allowed: {name}")

    handler = TOOL_REGISTRY[name]["handler"]
    return handler(tables, **arguments)

