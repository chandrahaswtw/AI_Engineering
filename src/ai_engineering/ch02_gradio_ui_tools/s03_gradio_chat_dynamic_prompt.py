import os
import re
from typing import Generator
from dotenv import load_dotenv
import gradio as gr
from openai import OpenAI

load_dotenv()


def get_dynamic_system_prompt(message: str) -> str:
    """Returns a tailored system prompt based on user message content."""
    # Check if user mentions belt or belts (case-insensitive)
    if re.search(r"\bbelts?\b", message, re.IGNORECASE):
        return (
            "You are a helpful shopping assistant. There are currently no belts in stock. "
            "Politely inform the user that there are no belts, and encourage them to ask about hats instead."
        )

    return "You are a helpful and friendly AI assistant."


def stream_chat_response(
    message: str,
    history: list,
) -> Generator[str, None, None]:
    """Streams response from OpenAI with multi-turn conversation history and dynamic system prompt."""
    if not message or not message.strip():
        yield "Please enter a message."
        return

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        yield "Error: OPENAI_API_KEY environment variable is not set."
        return

    # Dynamically adjust system prompt based on the user's input
    system_prompt = get_dynamic_system_prompt(message)

    # Build conversation message history for OpenAI
    messages: list[dict[str, str]] = []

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
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,  # type: ignore[arg-type]
            stream=True,
        )

        partial_response = ""
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                partial_response += chunk.choices[0].delta.content
                yield partial_response
    except Exception as e:
        yield f"Error communicating with OpenAI: {e}"


def create_dynamic_prompt_chat_ui() -> gr.Blocks:
    """Creates a multi-turn chat UI with dynamic system prompt using Gradio ChatInterface."""
    demo = gr.ChatInterface(
        fn=stream_chat_response,
        title="OpenAI Dynamic System Prompt Chat",
        description="Try asking about 'belts' to see the agent dynamically switch its instructions to redirect to hats!",
        textbox=gr.Textbox(
            placeholder="Type your message here (e.g. Do you sell leather belts?)...",
            container=False,
            scale=7,
        ),
    )
    return demo


if __name__ == "__main__":
    demo = create_dynamic_prompt_chat_ui()
    demo.launch()
