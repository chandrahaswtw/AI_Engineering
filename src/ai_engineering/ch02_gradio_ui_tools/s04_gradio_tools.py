import json
import os
from typing import Generator
from dotenv import load_dotenv
import gradio as gr
from openai import OpenAI

load_dotenv()


def get_ticket_price(origin: str, destination: str) -> dict:
    """Dummy function to calculate ticket price between two cities."""
    # Deterministic dummy pricing based on city names for demonstration
    base_price = 150 + (abs(hash(origin) ^ hash(destination)) % 300)
    return {
        "origin": origin,
        "destination": destination,
        "price": f"${base_price} USD",
        "airline": "Global Air",
        "status": "Available",
    }


# Define the tool schema for OpenAI function calling
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_ticket_price",
            "description": "Calculates and retrieves ticket prices for flights between an origin city and a destination city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {
                        "type": "string",
                        "description": "The departure city (e.g. New York, London, Paris, New Delhi)",
                    },
                    "destination": {
                        "type": "string",
                        "description": "The arrival city (e.g. Tokyo, Sydney, Berlin, Paris)",
                    },
                },
                "required": ["origin", "destination"],
            },
        },
    }
]

available_tools = {
    "get_ticket_price": get_ticket_price,
}


def stream_chat_response_with_tools(
    message: str,
    history: list,
    system_prompt: str = "You are a helpful travel assistant. When asked about ticket prices or flight comparisons, use the available tools to find the information.",
) -> Generator[str, None, None]:
    """Streams multi-turn chat responses with OpenAI tool calling and console logging."""
    if not message or not message.strip():
        yield "Please enter a message."
        return

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        yield "Error: OPENAI_API_KEY environment variable is not set."
        return

    # Build conversation message history for OpenAI
    messages: list[dict] = []

    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})

    # Convert Gradio history (dicts or tuples) into OpenAI message format
    for item in history:
        if isinstance(item, dict):
            messages.append(
                {
                    "role": item.get("role", "user"),
                    "content": item.get("content", ""),
                }
            )
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            user_msg, assistant_msg = item
            if user_msg:
                messages.append({"role": "user", "content": str(user_msg)})
            if assistant_msg:
                messages.append(
                    {"role": "assistant", "content": str(assistant_msg)}
                )

    # Append current user message
    messages.append({"role": "user", "content": message})

    try:
        client = OpenAI(api_key=api_key)

        # First call to OpenAI to determine if any tool call is needed
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,  # type: ignore[arg-type]
            tools=tools,  # type: ignore[arg-type]
        )

        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls

        # If model requested one or more tool calls
        if tool_calls:
            print(f"\n[Tool Execution] Model requested {len(tool_calls)} tool call(s):")
            # Append assistant's tool call request to messages
            messages.append(response_message)  # type: ignore[arg-type]

            for tool_call in tool_calls:
                func = getattr(tool_call, "function", None)
                if not func:
                    continue

                function_name = func.name
                function_args = json.loads(func.arguments)

                print(
                    f" -> Executing `{function_name}` with args: {function_args}"
                )

                if function_name in available_tools:
                    # Execute local tool function
                    tool_output = available_tools[function_name](
                        origin=function_args.get("origin", ""),
                        destination=function_args.get("destination", ""),
                    )
                    print(f" <- Tool output: {tool_output}")

                    # Append tool result to messages
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": json.dumps(tool_output),
                        }
                    )

            # Second call to OpenAI with tool outputs to stream the final response
            stream_response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,  # type: ignore[arg-type]
                stream=True,
            )

            partial_response = ""
            for chunk in stream_response:
                if chunk.choices and chunk.choices[0].delta.content:
                    partial_response += chunk.choices[0].delta.content
                    yield partial_response

        else:
            # No tool call needed, return text content directly
            yield response_message.content or "No response generated."

    except Exception as e:
        print(f"[Error] {e}")
        yield f"Error: {e}"


def create_tools_ui() -> gr.Blocks:
    """Creates a multi-turn chat UI with tool calling using Gradio ChatInterface."""
    demo = gr.ChatInterface(
        fn=stream_chat_response_with_tools,
        title="OpenAI Multi-turn Chat with Tool Calling",
        description="Ask for travel information or ticket price comparisons (e.g. 'What is the ticket price from New Delhi to Paris? Compare it with Tokyo.'). Tool calls are logged to the console.",
        textbox=gr.Textbox(
            placeholder="Type your message here...",
            container=False,
            scale=7,
        ),
    )
    return demo


if __name__ == "__main__":
    demo = create_tools_ui()
    demo.launch()
