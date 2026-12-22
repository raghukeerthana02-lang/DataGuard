from dq.agents.tool_agent import run_agent
from dq.data_loader import load_olist


if __name__ == "__main__":
    tables = load_olist()

    report = run_agent(
        tables,
        """
        Investigate duplicate business-key issues in the reviews table.

        1. Run a full audit.
        2. Retrieve five duplicate business-key findings from reviews.
        3. Use inspect_rows to retrieve the complete records for the
        physical row IDs in those findings.
        4. Compare the records and explain whether they are exact
        duplicates or business-key collisions.

        Only make claims supported by the retrieved evidence.
        Do not recommend deleting or modifying records.
        """
    )

    print(report)
