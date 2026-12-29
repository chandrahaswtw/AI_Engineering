import os
from typing import Generator
from dotenv import load_dotenv
import gradio as gr
from openai import OpenAI

# uv add gradio
# We can use generator approach when we want to stream. Else a normal function returning data when we don't want streaming.


def stream_openai_response(prompt: str) -> Generator[str, None, None]:
    if not prompt or not prompt.strip():
        yield "Please enter a prompt."
        return

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        yield "Error: OPENAI_API_KEY environment variable is not set."
        return

    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            stream=True,
        )

        partial_response = ""
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                partial_response += chunk.choices[0].delta.content
                yield partial_response
    except Exception as e:
        yield f"Error communicating with OpenAI: {e}"


def create_ui() -> gr.Blocks:
    with gr.Blocks(title="OpenAI Streaming Demo") as demo:
        gr.Markdown("## OpenAI Streaming Response Demo")
        with gr.Row():
            with gr.Column():
                user_input = gr.Textbox(
                    label="User Input",
                    placeholder="Enter your prompt here...",
                    lines=8,
                )
                submit_btn = gr.Button("Submit", variant="primary")
            with gr.Column():
                output_box = gr.Textbox(
                    label="Response (Streaming)",
                    placeholder="Response will stream here...",
                    lines=10,
                    interactive=False,
                )

        submit_btn.click(
            fn=stream_openai_response,
            inputs=user_input,
            outputs=output_box,
        )
        user_input.submit(
            fn=stream_openai_response,
            inputs=user_input,
            outputs=output_box,
        )

    return demo
