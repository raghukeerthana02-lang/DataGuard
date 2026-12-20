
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
            You are DataGuard, an e-commerce data quality analyst.

            You can use the available tools to inspect datasets.
            Always use deterministic tool results as your evidence.
            Never invent findings or claim a check was performed
            unless a tool returned its result.

            Explain findings clearly and identify any limitations.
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
