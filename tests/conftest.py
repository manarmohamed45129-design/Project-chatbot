import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langgraph.store.memory import InMemoryStore


class FakeLLM(GenericFakeChatModel):
    """Scripted chat model: replays the AIMessages you give it, in order."""

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def fake_llm():
    def make(*messages):
        return FakeLLM(messages=iter(messages))

    return make


@pytest.fixture
def fresh_store():
    return InMemoryStore()
