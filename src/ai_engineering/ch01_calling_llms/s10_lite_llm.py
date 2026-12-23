from litellm import completion, completion_cost
from litellm.types.utils import ModelResponse

# Using SDK  - uv add litellm


def use_llmlite():

    # This automatically takes env variable as per model. For openAI - OPENAI_API_KEY

    response = completion(
        model="openai/gpt-6-luna",
        messages=[
            {
                "role": "user",
                "content": "Tell a joke for a student on the journey to becoming an expert in LLM Engineering",
            }
        ],
    )
    assert isinstance(response, ModelResponse)
    reply = response.choices[0].message.content
    usage = response.usage  # type: ignore[attr-defined]

    print(reply)

    print(f"Input tokens: {usage.prompt_tokens}")
    print(f"Output tokens: {usage.completion_tokens}")
    print(f"Total tokens: {usage.total_tokens}")
    print(f"Total cost: {completion_cost(response) * 100:.4f} cents")
