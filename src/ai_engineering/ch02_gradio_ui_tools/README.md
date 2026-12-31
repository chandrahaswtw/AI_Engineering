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

The LLM **does not execute your tools or code directly**. Instead, it acts as a decision engine:

1. **Tool Definition**: We provide the LLM with a list of available tools formatted as JSON Schemas (specifying function name, description, parameters, and required fields). This schema is used by LLM to send data to function in a prescribed format as mentioned in definition.

```python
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
                        "description": "The departure city (e.g. New York, London, Paris)",
                    },
                    "destination": {
                        "type": "string",
                        "description": "The arrival city (e.g. Tokyo, Sydney, Berlin)",
                    },
                },
                "required": ["origin", "destination"],
            },
        },
    }
]
```

2. **Tool Selection**: When the user query requires external data or action, the LLM stops text generation and returns a structured `tool_calls` request with extracted function arguments.
3. **Local Execution**: Our application code receives this request, calls the local Python function, and gets the return value.
4. **Tool Result Feedback**: Our application appends both the assistant's tool-call request and the tool's result (`role: "tool"`) into the conversation history and sends it back to the LLM.
5. **Final Answer Synthesis**: The LLM consumes the tool output and produces a natural-language response for the end user.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant App as Application / Backend
    participant LLM as OpenAI LLM
    participant Tool as Local Python Function

    User->>App: "What is the ticket price from New York to London?"
    App->>LLM: 1. chat.completions.create(messages, tools=tools)
    
    Note over LLM: Analyzes user query against tool descriptions.<br/>Decides to call get_ticket_price.
    LLM-->>App: 2. response.choices[0].message.tool_calls<br/>[{"name": "get_ticket_price", "args": {"origin": "New York", "destination": "London"}}]
    
    App->>Tool: 3. get_ticket_price(origin="New York", destination="London")
    Tool-->>App: Returns {"price": "$275 USD", "airline": "Global Air"}
    
    Note over App: Appends Assistant tool request + Tool result (role: "tool") to messages
    App->>LLM: 4. chat.completions.create(messages, stream=True)
    
    loop Token Streaming
        LLM-->>App: "The ticket price from New York to London is $275 USD..."
    end
    App-->>User: Displays final answer
```

### Message Roles in Tool Calling

| Role | Description | Visible to End User? |
| :--- | :--- | :--- |
| **`"system"`** | High-level instructions that define persona, rules, and constraints. | No |
| **`"user"`** | The question or input typed by the user. | Yes |
| **`"assistant"`** | The model's response or its structured request to call a tool (`tool_calls`). | Text is visible; raw tool call requests are internal. |
| **`"tool"`** | The raw output of your local Python tool returned to the model, matched by `tool_call_id`. | No (consumed internally by the LLM). |

### Example Schema & Tool Call Setup

```python
tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get current weather for a city",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "The city name"}
            },
            "required": ["city"],
        },
    },
}]

# 1. Inform the LLM about available tools
response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages,
    tools=tools,          # <-- Tell the LLM what tools you have
)
```

---

### Parallel / Multi-Tool Calling

When a user asks a complex question that requires multiple lookups (e.g., *"What is the cost between New Delhi and Paris? Compare it with New Delhi and Tokyo"*), OpenAI models support **Parallel Tool Calling**.

Instead of making separate round-trips to the LLM for each lookup, the model returns **multiple tool calls in a single response**:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant App as Application / Backend (s04_gradio_tools.py)
    participant LLM as OpenAI LLM
    participant Tool as get_ticket_price()

    User->>App: "What is the cost between New Delhi & Paris? Compare with New Delhi & Tokyo"
    App->>LLM: 1. chat.completions.create(prompt, tools)
    
    Note over LLM: Identifies TWO independent lookups.<br/>Returns BOTH tool calls at once!
    LLM-->>App: 2. response.choices[0].message.tool_calls = [<br/>  {id: "call_1", args: {"origin": "New Delhi", "destination": "Paris"}},<br/>  {id: "call_2", args: {"origin": "New Delhi", "destination": "Tokyo"}}<br/>]

    Note over App: Iterates over tool_calls list
    App->>Tool: get_ticket_price("New Delhi", "Paris")
    Tool-->>App: {"price": "$310 USD", ...}
    Note over App: Appends result with tool_call_id: "call_1"

    App->>Tool: get_ticket_price("New Delhi", "Tokyo")
    Tool-->>App: {"price": "$220 USD", ...}
    Note over App: Appends result with tool_call_id: "call_2"

    App->>LLM: 3. chat.completions.create(messages with BOTH tool results, stream=True)
    LLM-->>App: 4. Streams comparison: "New Delhi to Tokyo ($220) is cheaper than Paris ($310)..."
    App-->>User: Displays final comparative answer
```

#### Execution: LLM Parallelism vs. Python Execution

> **Key Distinction:**
> * **From the LLM Perspective**: The tool calls are generated **in parallel** in a single API response turn (the LLM decides all necessary function calls at once).
> * **In Current Python Code**: We iterate through `tool_calls` sequentially using a standard `for` loop.
> * **Concurrent Optimization**: Because these tool calls are completely independent, if your tools perform slow network requests or database queries, you can run them concurrently using `asyncio.gather()` or `ThreadPoolExecutor`:

```python
import concurrent.futures
import json

tool_calls = response_message.tool_calls  # List of multiple tool calls

# 1. Append the assistant's multi-tool request
messages.append(response_message)

# 2. Option A: Sequential execution with a simple for-loop
for tool_call in tool_calls:
    function_name = tool_call.function.name
    function_args = json.loads(tool_call.function.arguments)

    tool_output = available_tools[function_name](**function_args)

    messages.append({
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(tool_output),
    })

# Option B: Concurrent execution (for slow I/O or multiple API calls)
# with concurrent.futures.ThreadPoolExecutor() as executor:
#     futures = {
#         executor.submit(available_tools[tc.function.name], **json.loads(tc.function.arguments)): tc
#         for tc in tool_calls
#     }
#     for future in concurrent.futures.as_completed(futures):
#         tc = futures[future]
#         messages.append({
#             "role": "tool",
#             "tool_call_id": tc.id,
#             "content": json.dumps(future.result()),
#         })

# 3. Send all results back to the LLM in one follow-up request
final_response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages,
    stream=True,
)
```

---

### Why Tool & Parameter Descriptions are Vital

The LLM cannot inspect your Python source code. It relies entirely on the **`description`** fields in your JSON Schema to perform semantic intent matching:

1. **Deciding Whether to Use a Tool**: The LLM compares the user's prompt against the tool's `description`. If the description is vague or missing, the model will likely hallucinate or skip the tool.
2. **Choosing Between Multiple Tools**: When multiple tools are registered, accurate descriptions guide the model to the exact function required.
3. **Correct Parameter Mapping**: Descriptions on individual properties (e.g. `origin` vs. `destination`) ensure the LLM extracts the correct entities from queries like *"Find flights to Tokyo from London"*.

| Description Quality | Schema Example | LLM Behavior & Result |
| :--- | :--- | :--- |
| ❌ **Vague / Missing** | `"description": "Helper function"` | Model ignores the tool or invents numbers out of memory. |
| ✅ **Clear & Specific** | `"description": "Calculates ticket prices for flights between an origin city and destination city."` | Model reliably invokes the tool whenever travel costs are requested. |

#### Best Practices for Tool Schemas:
* **State clear trigger scenarios**: Include keywords (e.g. *"Use when the user asks about ticket prices or flight costs"*).
* **Provide parameter examples**: Add concrete examples in property descriptions (e.g. `"The departure city (e.g. New York, London, Paris)"`).
* **Mark required fields**: Explicitly list all non-optional arguments in the `"required"` array.
