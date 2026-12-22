
import json
import os

from dotenv import load_dotenv
from groq import Groq

from dq.tools.registry import get_groq_tools, execute_tool

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "openai/gpt-oss-120b"


def run_agent(tables: dict, user_request: str, max_iterations: int = 5):

    messages = [
                {
            "role": "system",
            "content": """
            You are DataGuard, an e-commerce data quality investigation agent.

            You have access to deterministic data quality tools.

            RULES:
            1. Use run_full_audit for an overall audit.
            2. Use get_findings to investigate specific issues.
            3. Use profile_table to understand a table's structure.
            4. Use check_schema_drift to investigate schema changes.
            5. Never invent findings, counts or row IDs.
            6. Distinguish confirmed issues from possible explanations.
            7. Never recommend deleting or modifying records without
            investigating the evidence first.
            8. Explain limitations when evidence is incomplete.

            Your job is to investigate, not blindly recommend fixes.
            """
        },
        {
            "role": "user",
            "content": user_request
        }
    ]

    tools = get_groq_tools()

    for iteration in range(max_iterations):

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            temperature=0.2,
        )

        message = response.choices[0].message

        # No more tool calls: return the final answer.
        if not message.tool_calls:
            return message.content

        messages.append(
            message.model_dump(exclude_none=True)
        )

        for tool_call in message.tool_calls:

            function_name = tool_call.function.name
            arguments = json.loads(
                tool_call.function.arguments
            )

            try:
                result = execute_tool(
                    function_name,
                    arguments,
                    tables
                )

            except Exception as error:
                result = {
                    "error": str(error),
                    "tool": function_name
                }

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(
                    result,
                    default=str
                )
            })

    return "Maximum tool iterations reached."
