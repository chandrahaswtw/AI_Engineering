# Chapter 1: Calling LLMs

This package sends the same chat request to a model in three different ways. The request has a system prompt ("Behave like a tamil nadu friend") and a user greeting. Comparing the three shows what an SDK does for you and how one client can talk to different providers.

| File | Function | Provider | How the call is made |
|------|----------|----------|----------------------|
| [`s01_openai_client.py`](s01_openai_client.py) | `use_openai()` | OpenAI | `openai` SDK |
| [`s02_openai_api.py`](s02_openai_api.py) | `use_openai_api()` | OpenAI | Raw HTTP with `requests` |
| [`s03_ollama_api.py`](s03_ollama_api.py) | `use_ollama()` | Ollama (local) | `openai` SDK, pointed at Ollama |
| [`s04_tiktoken_example.py`](s04_tiktoken_example.py) | `use_tiktoken()` | Local / OpenAI Tokenizer | `tiktoken` BPE tokenization & token counting |
| [`s05_illusion_of_memory.py`](s05_illusion_of_memory.py) | `use_openai_memory_illusion()` | OpenAI | Multi-turn chat history via `messages` |
| [`s06_create_brouchre.py`](s06_create_brouchre.py) | `create_brouchre()` | OpenAI | Scraping + JSON mode + streaming |
| [`s07_inference.py`](s07_inference.py) | `inference()` | OpenAI | `reasoning_effort` parameter |
| [`s08_gemini_api.py`](s08_gemini_api.py) | `use_google_ai_sdk()` | Google Gemini | `google-genai` SDK |
| [`s09_langchain.py`](s09_langchain.py) | `use_langchain()` | OpenAI | LangChain `ChatOpenAI` |
| [`s10_lite_llm.py`](s10_lite_llm.py) | `use_llmlite()` | OpenAI (via LiteLLM) | LiteLLM `completion()` |


All functions are exported from [`__init__.py`](__init__.py).

## The files

### `s01_openai_client.py`: OpenAI via the SDK

Uses `OpenAI()` and `client.chat.completions.create(...)`. The SDK reads `OPENAI_API_KEY` from the environment on its own. The function also checks that the variable is set, so a missing key gives a clear error.

### `s02_openai_api.py`: OpenAI via a raw HTTP call

Does the same thing without the SDK. It sends a `POST` to `https://api.openai.com/v1/chat/completions` with `requests`:

- The API key goes in an `Authorization: Bearer <key>` header.
- The model and messages go in a JSON body.
- `response.raise_for_status()` raises an `HTTPError` on 4xx/5xx responses (bad key, rate limit, wrong model name). Without it, the error body would be parsed as if it were a successful reply.
- The reply is at `response.json()["choices"][0]["message"]["content"]`.

This is what the SDK does under the hood.

### `s03_ollama_api.py`: Ollama via the OpenAI SDK

Ollama serves an OpenAI-compatible API at `http://localhost:11434/v1`. The code is the same as `s01_openai_client.py` except for the client:

```python
OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
```

- `base_url` sends the SDK's requests to the local Ollama server instead of OpenAI.
- The SDK requires an `api_key`, but Ollama ignores the value, so `"ollama"` is a placeholder. This function doesn't use `OPENAI_API_KEY`.
- The model is `gemma3:270m`. It has to be pulled first (`ollama pull gemma3:270m`), and `ollama list` shows what is installed.

#### How Ollama uses the OpenAI SDK (and using it with non-OpenAI models)

<u>***The idea***</u>

The OpenAI SDK is an HTTP client for one API shape: `POST {base_url}/chat/completions` with a JSON body of `model` and `messages`, returning `choices[0].message.content`. Nothing in the SDK checks that the server is actually OpenAI. It sends that request to whatever `base_url` it is given.

So any server that implements the same endpoints and JSON format works with the SDK unchanged. Ollama does this by serving an OpenAI-compatible API under `/v1`.

```
OpenAI SDK  --POST http://localhost:11434/v1/chat/completions-->  Ollama  -->  gemma3:270m
```

<u>***What changes between OpenAI and Ollama***</u>

Only the client construction:

```python
# OpenAI
client = OpenAI()  # base_url defaults to https://api.openai.com/v1, key from OPENAI_API_KEY

# Ollama
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
```

Everything after that is identical: `client.chat.completions.create(model=..., messages=...)`, the message format, and reading `response.choices[0].message.content`. Only the `model` value changes (`gemma3:270m` is an Ollama model name).

- `base_url`: where requests go.
- `api_key`: the SDK refuses to build a client without one. Ollama has no auth and ignores it, so any string works.
- `model`: must be a model the target server knows about.

This is the same call as the raw `requests` version in `openai_api.py`, just with a different URL.

<u>***Other providers that work the same way***</u>

Many providers and tools expose an OpenAI-compatible endpoint, so the same SDK works by changing `base_url`, `api_key` and `model`:

| Target | Typical `base_url` |
|--------|--------------------|
| Ollama (local) | `http://localhost:11434/v1` |
| LM Studio (local) | `http://localhost:1234/v1` |
| vLLM (self-hosted) | `http://localhost:8000/v1` |
| OpenRouter, Together, Groq, etc. | provider's documented `/v1` URL (check their docs, since they change) |

Pass the provider's own API key and model name. Hosted providers need a real key.

<u>***Why this matters***</u>

- **Switching providers is cheap.** Code written against the SDK can move between OpenAI, a local model and other providers by changing config, not logic.
- **Local development is free.** You can build and test against Ollama, then point at a hosted model later.
- **No lock-in to the SDK's models.** The SDK is just the transport. The model is whatever is behind the URL.

### `s04_tiktoken_example.py`: Tokenization with `tiktoken`

Demonstrates how text is encoded into token IDs and decoded back into text using OpenAI's `tiktoken` library.

```python
encoding = tiktoken.encoding_for_model("gpt-4o")
tokens = encoding.encode("Hello, world!")
decoded = encoding.decode(tokens)
```

## What is `tiktoken` and what does it do?

**`tiktoken`** is OpenAI's fast, open-source **BPE (Byte Pair Encoding) tokenizer** library written in Rust with Python bindings.

### Core Purpose

Large Language Models (LLMs) do not process text as strings or characters. Instead, they process sequences of numbers called **token IDs**, where each token represents a word, subword, punctuation mark, or whitespace.

`tiktoken` performs two-way conversion:

1. **Encoding (`text -> token IDs`)**: Breaks down text into subwords and maps them to integer IDs.
   ```python
   encoding.encode("Hello, world! Tiktoken is fast.")
   # -> [13225, 11, 2375, 0, 353, 8251, 2488, 382, 5661, 13]
   ```
2. **Decoding (`token IDs -> text`)**: Reconstructs the original string from token IDs.
   ```python
   encoding.decode([13225, 11, 2375, 0, ...])
   # -> "Hello, world! Tiktoken is fast."
   ```

### Why use `tiktoken` in AI Engineering?

- **Cost Estimation**: LLM APIs charge per input and output token. `tiktoken` lets you calculate token usage and costs before sending a request.
- **Context Window Management**: Models enforce strict token limits (e.g., 128k tokens for `gpt-4o`). Token counting prevents prompts or chat histories from being unexpectedly cut off.
- **RAG & Document Chunking**: Splitting documents by token count (rather than raw character count) ensures chunks fit model context and embedding boundaries cleanly.
- **Speed**: Built in Rust, `tiktoken` is significantly faster than standard pure-Python tokenizers when processing large volumes of text.

### Common Encodings by Model

| Encoding | Primary Models | Vocabulary Size |
|---|---|---|
| `o200k_base` | `gpt-4o`, `gpt-4o-mini`, `o1` | ~200,000 tokens |
| `cl100k_base` | `gpt-4`, `gpt-3.5-turbo`, `text-embedding-3-*` | ~100,000 tokens |
| `p50k_base` | Legacy GPT-3 models (e.g., `text-davinci-003`) | ~50,000 tokens |


### `s05_illusion_of_memory.py`: The Illusion of Memory

Demonstrates how multi-turn conversational memory works in LLMs by passing past `user` and `assistant` turns in the `messages` array.

```python
messages = [
    {"role": "system", "content": "Behave like a tamil nadu friend"},
    {"role": "user", "content": "Hello, GPT! I am chandra"},
    {"role": "assistant", "content": "Hi Chandra, How can I help you maacha"},
    {"role": "user", "content": "Hello, GPT! What is my name"},
]
```

## The Illusion of Memory: Why LLMs are Stateless

### 1. LLMs have zero server-side memory
Language models and API servers are **completely stateless**. They do not store previous messages, user identities, or chat histories across API calls. Every API request is treated as if it were the first time the model has ever run.

### 2. Memory is maintained entirely by the client
When chat applications (like ChatGPT) appear to remember previous turns, the client application is simply saving the conversation log and **resending the entire conversation history** in the `messages` list with every new user query.

- **With history sent**: The model sees the prior `"I am chandra"` text within its prompt context and answers correctly.
- **Without history sent**: The model only receives `"What is my name"` with no context, and cannot know who you are.

### Dynamic prompts

So while we are passing the entire history back, we can modify the system prompt based on last response. This allows us to influence the LLM's behavior and change the direction or flow of the conversation.

## What is the Context Window?

### Definition
The **Context Window** is the maximum total number of tokens (input prompt + generated output so far) that a model can process and hold in its attention mechanism at any single moment when generating the next token.

> **Note:** Output tokens are also part of the context window. Because LLMs generate text autoregressively (one token at a time), each newly generated token is appended to the context when predicting the next token.

$$\text{Input Tokens} + \text{Output Tokens} \le \text{Context Window Limit}$$

### Does the Context Window contain the old chat?
**Yes, but only if you explicitly send it in your API call.**

Because LLMs are stateless, previous conversation turns do not persist on the server. When you pass past messages into the `messages` array, they take up space inside the current request's context window budget:

```
┌────────────────────────────────────────────────────────┐
│                   TOTAL CONTEXT WINDOW                  │
├────────────────────────────────────────────────────────┤
│ 1. System Prompt ("Behave like a tamil nadu friend")   │
│ 2. Past User Message 1 ("Hello, I am chandra")         │ ← Old Chat (History)
│ 3. Past Assistant Reply 1 ("Hi Chandra, how can I...") │ ← Old Chat (History)
│ 4. Current User Message ("What is my name?")           │ ← New Message
│ 5. Model's Generated Output (tokens generated so far)  │ ← Output
└────────────────────────────────────────────────────────┘
```

### Key Implications in Practice
1. **Chat history consumes token budget**: Every past question and answer resubmitted in `messages` eats into your available context window and increases API cost.
2. **Context Window Overflow**: In long conversations, accumulated history will eventually exceed the model's limit (e.g., 128k tokens for `gpt-4o`).
3. **Techniques for managing long chats**:
   - **Sliding Window / Truncation**: Dropping the oldest turns when approaching the token limit.
   - **Conversation Summarization**: Using an LLM to periodically summarize older turns and keeping only the running summary.
   - **RAG / Vector Retrieval**: Storing past conversation turns in a database and retrieving only turns relevant to the current prompt.

# Other concepts

## How LLM API Costs Work

API pricing is based on **token usage** split into two billing categories:

$$\text{Total Cost} = (\text{Input Tokens} \times \text{Input Price}) + (\text{Output Tokens} \times \text{Output Price})$$

| Component | What it includes | Pricing |
|---|---|---|
| **Input (Prompt) Tokens** | System prompt, resubmitted chat history, current user message, RAG context, tool schemas. | **Cheaper** (processed in parallel on GPUs) |
| **Output (Completion) Tokens** | Generated response text, generated tool call arguments, internal reasoning tokens. | **More expensive** (typically 3x–4x higher because generation is sequential/autoregressive) |

### Do Hidden Reasoning Tokens Cost Money?
**Yes.** For reasoning models (such as OpenAI `o1`, `o1-mini`, `o3`), internal chain-of-thought tokens generated during reasoning are **billed as output tokens**, even if they are hidden and not shown in the final visible response.

$$\text{Billed Output Tokens} = \text{Visible Response Tokens} + \text{Hidden Reasoning Tokens}$$

Providers charge for these tokens because generating internal reasoning steps consumes the same GPU compute time, memory, and context window space as generating regular text.


## Streaming responses (`stream=True`)

### The idea

By default `chat.completions.create(...)` waits until the model has generated the whole reply and returns it in one response. For a long output (like a brochure) that can mean many seconds of nothing on screen.

With `stream=True` the server sends the reply as a series of small **chunks** while it is still generating. Each chunk holds a few tokens, so you can show text as it arrives.

```python
chunks = client.chat.completions.create(
    model="gpt-6-luna", messages=messages, stream=True
)
for chunk in chunks:
    if not chunk.choices:
        continue
    delta = chunk.choices[0].delta.content
    if delta:
        print(delta, end="", flush=True)
```

### What changes compared to a normal call

| | Normal call | `stream=True` |
|---|---|---|
| Return value | One `ChatCompletion` object | An iterator of `ChatCompletionChunk` objects |
| Where the text is | `response.choices[0].message.content` | `chunk.choices[0].delta.content`, one piece per chunk |
| When you get text | After the full reply is generated | As it is generated |

- `delta.content` can be `None` (for example in the first chunk that only carries the role, or the last chunk that carries the finish reason), so check it before using it.
- Some chunks can have an empty `choices` list, so guard with `if not chunk.choices`.
- `print(..., end="", flush=True)` stops Python from adding a newline per chunk and from buffering the output.
- To get the whole reply at the end, append each `delta` to a list and `"".join(...)` it.

### Where it is used

`create_brouchere_using_LLM(company_name, content, stream=False)` in [`s06_create_brouchre.py`](s06_create_brouchre.py). The default is `False`, which behaves like a normal call. With `stream=True` it prints tokens as they arrive and also returns the full text.

### Things to know

- The total generation time and the token cost are the same. Streaming only changes when you see the text, not how much you pay.
- The first token arrives much sooner, which is why chat UIs stream.
- You can't parse a partial reply as a whole. If the output has to be complete JSON, wait for the full text before calling `json.loads`.
- Errors can happen mid-stream (a dropped connection, for example), after some text has already been printed.

## JSON mode (`response_format={"type": "json_object"}`)

### The idea

Prompts like "respond in JSON" usually work, but the model may wrap the JSON in prose or markdown fences, which breaks `json.loads`. Setting `response_format={"type": "json_object"}` tells the API to constrain the output so that it is **always syntactically valid JSON**.

```python
response = client.chat.completions.create(
    model="gpt-6-luna",
    messages=messages,
    response_format={"type": "json_object"},
)
data = json.loads(response.choices[0].message.content)
```

### Where it is used

`get_relevant_links_from_LLM(url, all_links)` in [`s06_create_brouchre.py`](s06_create_brouchre.py). The model gets a list of links from a website and must return JSON like this, which the code parses with `json.loads`:

```json
{
    "links": [
        {"type": "about page", "url": "https://full.url/goes/here/about"},
        {"type": "careers page", "url": "https://another.full.url/careers"}
    ]
}
```

### Rules and limits

- **The prompt must still ask for JSON.** With `json_object`, the API requires the word "JSON" to appear in the messages (the system prompt here says "respond in JSON"). Otherwise the request is rejected.
- **It guarantees valid JSON, not your schema.** The model can still use different key names or leave fields out. Show an example of the shape you want in the prompt, as the system prompt in `s06` does, and check the result in code.
- **The result must be a JSON object.** The top level is `{...}`, not a bare list, which is why the example wraps the list in a `"links"` key.
- **Truncated output is invalid JSON.** If the reply is cut off by `max_tokens` or the context limit (`finish_reason == "length"`), the JSON will be incomplete and `json.loads` will fail.
- **`message.content` is typed as `str | None`.** Handle `None` (for example a refusal) before calling `json.loads`.
- **Not every provider supports it.** OpenAI-compatible servers vary (see the caveats in the Ollama section above). Check the provider's docs.
- **Stricter alternative:** `response_format={"type": "json_schema", ...}` (Structured Outputs) makes the model follow a schema you supply. `json_object` only guarantees valid JSON.

### Combining the two

Streaming and JSON mode can be used together, but the JSON is only usable once the stream has finished, so collect all the chunks first and then parse.

## Running

[`main.py`](../main.py) calls `load_dotenv()` once at startup, so variables from a `.env` file are available to every module. `main()` currently calls `use_ollama()`. To try another one, change the function it calls.

```bash
uv run ai-engineering
```

Requirements:

- **OpenAI functions:** `OPENAI_API_KEY` set in the environment or in `.env`.
- **Ollama:** the Ollama server running locally and the model pulled.

## Notes

- `use_openai()` and `use_openai_api()` use the model name `gpt-6-luna`. Change it if your key can't use that model.
- `use_openai_api()` handles HTTP errors only through `raise_for_status()`. Timeouts, connection failures and unexpected response shapes are not handled specially.

## Inference

We can give an extra parameter as `reasoning_effort`. This is called inferencing. Example as below:

```
response = client.chat.completions.create(
    model="gpt-6-luna", messages=messages, reasoning_effort="low"
)
```

Training-Time vs. Inference-Time Scaling

- Training-Time Scaling (Upfront Intuition): Spending compute before deployment to bake intelligence into the model's weights.
	• Levers: Larger model size (more parameters), bigger training datasets (more tokens), and longer post-training (RL/fine-tuning).
	• Cost: Paid once upfront; raises the model's baseline speed and accuracy on every request.
- Inference-Time Scaling (On-Demand "Scratch Paper"): Spending extra compute per request at runtime to let the model think through hard problems.
	• Cost: Paid on every request; increases latency and token usage dynamically based on task difficulty.

Other notes:

- Best practice: Default to minimal/low reasoning for simple tasks, route only hard problems to medium/high, and set explicit max_tokens / thinking budget caps to prevent runaway costs.
- Mostly it's true: A low trained model with high inference performs equal to a high trained model with low inference. 

## Prompt caching

Prompt caching lets an LLM provider reuse work it has already done on the start of a prompt, so repeated requests that share that start are cheaper and faster.

### How it works

Before a model generates anything, it processes every input token and builds internal attention state (the KV cache). If many requests begin with the same text, such as a long system prompt, tool definitions, a document or earlier chat history, that processing is identical each time. The provider stores the state for that shared start and reuses it on the next request. Only the new part of the prompt is processed from scratch.

```
Request 1: [system prompt + document .......][question A]
            └── processed, then cached ──┘    └─ new ─┘

Request 2: [system prompt + document .......][question B]
            └── cache hit (cheap, fast) ──┘   └─ new ─┘
```

### Key points

- **Prefix match:** only the beginning of the prompt can be cached, and the match must be exact. If the first changed token is early in the prompt, everything after it misses the cache. Put stable content (system prompt, instructions, documents) first and variable content (the user's question) last.
- **Cost:** cached input tokens are billed at a discount. The discount varies by provider and model, so check current pricing.
- **Latency:** cache hits reduce time to the first token, which helps most with long prompts.
- **Output is unchanged:** caching affects input processing only. The model still generates a fresh reply.
- **Minimum size and lifetime:** providers usually require a minimum prompt length before caching applies. Cached entries expire after a short period, typically minutes, unless reuse keeps them warm.
- **How you turn it on:** this differs by provider. OpenAI applies it automatically to long enough prompts. Anthropic needs explicit cache markers in the request. Gemini supports both implicit and explicit caching. Check each provider's docs.
- **Where to see it:** the response `usage` object usually reports how many input tokens were served from cache. For OpenAI this is `usage.prompt_tokens_details.cached_tokens`.

### Connection to this chapter

[`s05_illusion_of_memory.py`](s05_illusion_of_memory.py) resends the whole chat history on every call, so the earlier turns form a growing shared prefix. That is the case caching helps most with, since the resent history is billed as input tokens each time. See also [How LLM API Costs Work](#how-llm-api-costs-work).

### Don't confuse it with

Response caching, where an application stores a full answer and returns it for an identical question without calling the model. Prompt caching still calls the model every time.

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
