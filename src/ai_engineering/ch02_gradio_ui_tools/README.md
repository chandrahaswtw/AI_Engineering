# Chapter 2: Gradio UI and tools

| File | Function | Provider | How the call is made |
|------|----------|----------|----------------------|
| [`s01_gradio_ui.py`](s01_gradio_ui.py) | `use_openai()` | OpenAI | `openai` SDK |


All functions are exported from [`__init__.py`](__init__.py).

## The files

### `s01_gradio_ui.py`: Intro to GradioUI 

Uses gradio to develop a chat bot.

**Dynamic prompts**

So while we are passing the entire history back, we can modify the system prompt based on last response. This allows us to influence the LLM's behavior and change the direction or flow of the conversation.

## 

## Does LLM use tools behind the scenes?

The LLM doesn't run tools itself. We give it a list of available tools (name, description, parameters) with the request. When it needs one, it replies with a tool-call request instead of a final answer. Our application code runs the tool, sends the result back as a tool message, and the model continues, possibly calling more tools, until it produces a final answer. Some providers also host built-in tools and run them server-side.

A tool can make another call to LLM

```
tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get current weather for a city",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
    },
}]

response = client.chat.completions.create(
    model="gpt-4o",
    messages=messages,
    tools=tools,          # <-- tell the LLM what tools you have
)
```
