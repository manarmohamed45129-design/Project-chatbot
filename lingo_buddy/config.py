"""
CONCEPT: nothing LangGraph-specific here — just wiring up an LLM *lazily*.

The model is created inside `get_llm()` (not at import time) so that:
  * tests / CI can import the whole project without any API key, and
  * the UI can show a friendly "missing key" message instead of a traceback.

Free key (no credit card): https://aistudio.google.com/apikey
Model names change often — override with GEMINI_MODEL in your .env.
"""
import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "gemini-3.8-flash"


class MissingAPIKeyError(RuntimeError):
    pass


def get_llm():
    if not os.getenv("GOOGLE_API_KEY"):
        raise MissingAPIKeyError(
            "GOOGLE_API_KEY is not set. Get a free key at "
            "https://aistudio.google.com/apikey and put it in .env "
            "(or in your GitHub Codespaces / Streamlit secrets)."
        )
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        temperature=0.4,
    )
