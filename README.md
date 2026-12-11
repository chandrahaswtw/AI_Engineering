# AI Engineering

Personal notes and code while learning AI engineering. This page is a beginner-friendly intro to the kinds of language models (LLMs) you'll run into.

## What is an LLM?

A Large Language Model (LLM) is a program trained on huge amounts of text to predict what text should come next. That one skill lets it answer questions, write code, summarise documents and hold a conversation.

A model is mostly a big file of numbers called **weights** (also called parameters). Training adjusts the weights. Running the model ("inference") uses them to produce text. Inference is the live process of giving an AI a prompt and getting an answer back.

## GPT: Generative pre-trained transformer.

### The problem it solved
Earlier models for text (RNNs, LSTMs) read words one at a time, in order, and carried a running memory forward. That was slow to train, because it couldn't be parallelised well, and the memory faded over long text. Words far apart struggled to influence each other.

### The core idea: attention
Instead of reading word by word, a transformer looks at all the words at once. For each word, it works out which other words matter most for its meaning. This is called self-attention.

Example: in "The animal didn't cross the street because it was too tired", attention helps the model link "it" to "animal" and not "street".

## What are parameters? (Weights)

A parameter is a number that an AI model learns during training. Inside the neural network, parameters act like tiny adjustable knobs that shape the model's final answer.

During training, the model reads large amounts of data, makes predictions, checks how wrong they are, and adjusts its parameters to reduce the mistakes. This loop repeats over trillions of tokens of text. The model ends up with a massive collection of numerical settings. These settings are its parameters.

## What are tokens?

Tokens are the small units of text that an LLM processes and generates. A token can be:

- An entire word.
- Part of a word.
- A punctuation mark.
- A number or other character sequence.

Tokens are not necessarily the same as words. APIs usually bill by token.

The **context window** is the maximum number of tokens a model can process at once during a request-response cycle, including input and generated output. It is a hard limit, which matters for RAG later.

### Try it: OpenAI Tokenizer

[platform.openai.com/tokenizer](https://platform.openai.com/tokenizer) is a free tool from OpenAI. You paste in text and it shows how that text is split into tokens, with each token highlighted and the total token count displayed.

Different model families use different tokenizers, so counts from this tool are exact only for OpenAI models. For other models such as Llama or Gemma, treat them as a rough estimate.


## Closed-source vs open-source LLMs

### Closed-source (proprietary) models

The weights are kept private by the company. You can only use the model through their API or app, and you pay per use.

- **Examples:** OpenAI's GPT models, Anthropic's Claude, Google's Gemini.
- **Pros:** Usually the most capable models, no hardware to manage, easy to start with.
- **Cons:** Costs money, your data goes to a third party, you can't change the model, and the provider can change or retire it.

### Open models

The weights are published, so you can download and run them yourself, on your laptop or your own servers.

- **Examples:** Meta's Llama, Mistral models, Google's Gemma, Qwen, DeepSeek.
- **Pros:** Free to run (you pay for hardware), data stays with you, can be customised (fine-tuned), works offline.
- **Cons:** You need suitable hardware, bigger models are expensive to run, and the very best models are often still closed.

**Open source vs open weights.** Most "open source" LLMs are really **open weights**. You get the trained model but usually not the training data or full training code. Licences also differ: some allow any use, others limit commercial use. Check the licence before building a product on one.

### Open models without internet

A local model can answer questions without an internet connection because it learned patterns, relationships and information during training. It does not store facts like a database or a set of organised records. Knowledge is spread across the parameters as statistical patterns.

So what if you ask something the model has never encountered? It might:

- Tell you it doesn't have that information.
- Generate a plausible but incorrect answer. This is called a **hallucination**.
- Answer using information already present in your prompt.

By default, an LLM generates answers based on its pre-trained knowledge and the information provided in its context. It does not automatically have access to the internet. We can give a locally running model internet access through external tools such as web-search APIs. However, the accuracy of its final answers depends on both the model's capabilities (weights) and the quality and relevance of the retrieved information.

### Quick comparison

| | Closed | Open |
|---|---|---|
| Access | API / app | Download the weights |
| Cost | Pay per use | Hardware and electricity |
| Privacy | Data sent to provider | Can stay fully local |
| Customisation | Limited | Full control |
| Setup effort | Low | Higher |

## How you use them in this repo

Both kinds can be called with the same client code. See [`ch01_calling_llms`](src/ai_engineering/ch01_calling_llms/README.md):

- OpenAI (closed) is called through its API.
- Ollama runs open models locally, such as Gemma. It exposes an OpenAI-compatible endpoint, so the OpenAI SDK can talk to it.

## Model size

Models are often named with a size, like `gemma3:270m` or `llama-70b`. The number is the count of parameters (`m` = million, `b` = billion).

- More parameters usually means smarter but slower and more memory-hungry.
- Small models can run on a laptop. The biggest need data-centre GPUs.

## Frontier models

The **frontier models** are the most capable models available at a given time, such as the latest flagship models from OpenAI, Anthropic and Google. They cost the most to train and run, and today's frontier is usually mid-tier within a year or two.

Most frontier models are closed, so you can only use them through the provider's API. Some open-weight models (for example the larger Llama, DeepSeek and Qwen models) score close to them on many benchmarks, and you can download and run those yourself. The gap varies by task and over time: the best closed models often still lead on hard reasoning and coding, and the biggest open models need serious hardware, so being close in quality doesn't mean being easy to run on a laptop.

## Base, chat and reasoning models

Models are trained in stages, and the same family often ships several versions:

- **Base (pretrained):** Trained only to predict the next token. It continues text but doesn't reliably follow instructions. Mainly a starting point for fine-tuning. Often named `base` or `pt`.
- **Instruction-tuned / chat:** A base model trained further to follow instructions and hold a conversation. This is what you call with `chat/completions` and what this repo uses. Often named `instruct`, `it` or `chat`.
- **Reasoning:** A chat model trained to think step by step before answering. Better at maths, code and logic, but slower and costlier, so it is overkill for simple tasks.

A reasoning model is mostly a different training recipe, not a different architecture. Many newer models combine chat and reasoning, so check each model's description.

## Distillation

**Distillation** is a way to make a small model that imitates a big one.

1. A large, capable **teacher** model produces answers (and sometimes its confidence across possible answers).
2. A smaller **student** model is trained to reproduce those outputs.
3. The student ends up much cheaper and faster, and keeps a good part of the teacher's ability.

An analogy: a student learns from an expert's worked solutions instead of working it all out from raw textbooks.

- **Why it's used:** Smaller models cost less, respond faster and can run on devices like phones and laptops.
- **Trade-off:** The student is usually a bit worse than the teacher, especially on hard tasks.
- **Licensing:** Providers' terms may restrict using their model's outputs to train a competing model, so check them.

## Other terms you'll see

- **Fine-tuning:** Training an existing model a little more on your own data to specialise it, for example for a certain tone or domain.
- **Quantization:** Storing the weights with fewer bits, such as 4-bit instead of 16-bit. The model gets smaller and faster with a small drop in quality. Many models you download with Ollama are quantized.
- **Hallucination:** When a model states something false with confidence. Always verify important facts.

## Which should I use?

- Learning, prototyping, or needing top quality quickly: a closed API is the easiest start.
- Privacy, offline use, cost control or experimenting: try an open model locally with Ollama.
- It's common to prototype on one and switch to the other later, which is why the shared API format matters.
