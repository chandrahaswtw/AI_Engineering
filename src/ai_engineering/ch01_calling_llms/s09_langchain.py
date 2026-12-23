from langchain_openai import ChatOpenAI

# Using SDK  - uv add langchain langchain-openai


def use_langchain():

    # This automatically takes env variable as per model. For openAI - OPENAI_API_KEY

    llm = ChatOpenAI(model="gpt-6-luna", reasoning_effort="none")
    response = llm.invoke(
        "Tell a joke for a student on the journey to becoming an expert in LLM Engineering"
    )

    return response.content
