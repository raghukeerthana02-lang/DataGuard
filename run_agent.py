from dq.agents.tool_agent import run_agent
from dq.data_loader import load_olist


if __name__ == "__main__":
    tables = load_olist()

    report = run_agent(
        tables,
        "Perform a complete data quality audit of the uploaded datasets. Summarise the most important findings."
    )

    print(report)
