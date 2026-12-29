from dotenv import load_dotenv

from ai_engineering.ch01_calling_llms import (
    use_openai,
    use_openai_api,
    use_ollama,
    use_tiktoken,
    use_openai_memory_illusion,
    create_brouchre,
    inference,
    use_google_ai_sdk,
    use_langchain,
    use_llmlite,
)
from ai_engineering.ch02_gradio_ui import create_ui
from ai_engineering.utils.scraping import get_subroutes, scrape_content

# Running load_dotenv() once at the entrypoint (main.py) is enough.
# os.environ is a single global dictionary shared across your entire running Python process. Any module imported or function called after load_dotenv() has access to those environment variables.

load_dotenv()


def main() -> None:

    # print(create_brouchre("Hugging face", "https://huggingface.co/tasks"))
    # print(inference())
    # print(use_google_ai_sdk())
    # print(use_langchain())
    # use_llmlite()
    demo = create_ui()
    demo.launch()


if __name__ == "__main__":
    main()
