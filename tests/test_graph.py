import pytest
from langchain_core.messages import AIMessage
from langgraph.types import Command

from lingo_buddy import tools
from lingo_buddy.graph import build_graph
from lingo_buddy.memory import get_profile
from tests.test_tools import FakeResp


def call(name, args, id_="call_1"):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": id_}])


def run(graph, text, user="alice", thread="t1"):
    cfg = {"configurable": {"thread_id": thread}}
    return graph.invoke(
        {"messages": [("user", text)], "user_id": user, "sources": []}, config=cfg
    ), cfg


def test_plain_reply(fake_llm, fresh_store):
    g = build_graph(fake_llm(AIMessage(content="Hello!")), store=fresh_store)
    result, _ = run(g, "hi")
    assert result["messages"][-1].content == "Hello!"


def test_search_tool_records_sources(monkeypatch, fake_llm, fresh_store):
    monkeypatch.setattr(tools.requests, "post", lambda *a, **k: FakeResp())
    llm = fake_llm(call("search_materials", {"query": "spanish listening"}), AIMessage(content="Found one."))
    g = build_graph(llm, store=fresh_store)
    result, _ = run(g, "find spanish listening practice")
    assert result["messages"][-1].content == "Found one."
    assert result["sources"] == ["https://example.com/lesson/1"]


@pytest.mark.parametrize("approved, expected", [(True, 1), (False, 0)])
def test_human_in_the_loop(fake_llm, fresh_store, approved, expected):
    llm = fake_llm(
        call("propose_profile_fact", {"kind": "level", "value": "Spanish A2"}),
        AIMessage(content="Noted."),
    )
    g = build_graph(llm, store=fresh_store)
    result, cfg = run(g, "I am around A2 in Spanish")
    assert "__interrupt__" in result  # graph paused, nothing saved yet
    assert result["__interrupt__"][0].value["value"] == "Spanish A2"
    assert get_profile("alice", fresh_store) == []

    result = g.invoke(Command(resume={"approved": approved}), config=cfg)
    assert result["messages"][-1].content == "Noted."
    assert len(get_profile("alice", fresh_store)) == expected


def test_long_term_memory_survives_new_thread(fake_llm, fresh_store):
    llm = fake_llm(
        call("propose_profile_fact", {"kind": "goal", "value": "pass DELE B1"}),
        AIMessage(content="ok"),
        AIMessage(content="second thread reply"),
    )
    g = build_graph(llm, store=fresh_store)
    _, cfg = run(g, "I want to pass DELE B1", thread="t1")
    g.invoke(Command(resume={"approved": True}), config=cfg)

    result, _ = run(g, "what is my goal?", thread="t2")  # brand-new thread
    assert result["messages"][-1].content == "second thread reply"
    assert get_profile("alice", fresh_store)[0]["value"] == "pass DELE B1"
    assert len(result["messages"]) == 2  # short-term memory did NOT carry over


def test_invalid_kind_is_rejected_without_interrupt(fake_llm, fresh_store):
    llm = fake_llm(
        call("propose_profile_fact", {"kind": "hobby", "value": "chess"}),
        AIMessage(content="ok"),
    )
    g = build_graph(llm, store=fresh_store)
    result, _ = run(g, "I like chess")
    assert "__interrupt__" not in result
    assert get_profile("alice", fresh_store) == []
