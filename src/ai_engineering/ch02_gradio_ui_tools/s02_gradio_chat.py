import os
from typing import Generator
from dotenv import load_dotenv
import gradio as gr
from openai import OpenAI

load_dotenv()


def stream_chat_response(
    message: str,
    history: list,
    system_prompt: str = "You are a helpful and friendly AI assistant.",
) -> Generator[str, None, None]:
    """Streams response from OpenAI with multi-turn conversation history."""
    if not message or not message.strip():
        yield "Please enter a message."
        return

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        yield "Error: OPENAI_API_KEY environment variable is not set."
        return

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
                messages.append({"role": "assistant", "content": str(assistant_msg)})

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


# When you provide a function to gr.ChatInterface(fn=...), Gradio automatically manages the conversation state and invokes your function on each turn with two positional arguments:
# message:	The latest input text the user just typed and submitted in this turn (str).
# history:	A list of all prior conversation turns up to (but not including) the current message.


def create_chat_ui() -> gr.Blocks:
    """Creates a multi-turn chat UI using Gradio ChatInterface."""
    demo = gr.ChatInterface(
        fn=stream_chat_response,
        title="OpenAI Multi-turn Chat",
        description="A back-and-forth conversational AI assistant with streaming response and memory of previous turns.",
        textbox=gr.Textbox(
            placeholder="Type your message here...",
            container=False,
            scale=7,
        ),
    )
    return demo


if __name__ == "__main__":
    demo = create_chat_ui()
    demo.launch()
