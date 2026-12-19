"""
CONCEPT: Putting it all together — the graph
--------------------------------------------

        START
          |
          v
       [agent] <-----------------------------+
          |                                  |
   (route_after_agent)                       |
      /        \\            \\               |
     v          v            v              |
   END       [tools]    [human_review] ------+
               |                              ^
               v                              |
        [record_sources] ---------------------+  (-> agent)

- agent         : calls the LLM (tools bound + remembered profile in prompt).
- tools         : runs search_materials / read_page (prebuilt ToolNode).
- record_sources: copies result URLs into `state["sources"]` (custom reducer).
- human_review  : reached only when the model calls `propose_profile_fact`.
                  `interrupt()` pauses the graph until a human approves/rejects.

Short-term memory = checkpointer (per thread_id).
Long-term memory  = store (per user_id, shared across threads).

`build_graph()` takes the LLM / store / checkpointer as arguments so tests can
inject a fake model — no API key or network needed.
"""
import re
from functools import lru_cache

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.store.base import BaseStore
from langgraph.types import interrupt

from . import memory
from .state import State
from .tools import ALL_TOOLS, SEARCH_TOOLS

SYSTEM_PROMPT = """You are Lingo Buddy, a friendly language-learning coach. You help people \
find the right study materials and plan what to practise next.

- Use `search_materials` to find lessons, exercises or resources, then \
`read_page` on a promising URL to check the content before recommending it. \
Only mention resources and URLs that came from tool results — never invent them.
- Match difficulty to the learner's remembered level, and tie suggestions to \
their goals, interests and weaknesses. If you don't know their level or goal \
yet, ask one short question.
- If the user clearly states their level, a goal, an interest or a weakness, \
call `propose_profile_fact` (kind: 'level' | 'goal' | 'interest' | 'weakness'). \
Call it ALONE, not combined with other tool calls in the same turn.
- Keep answers short and practical: a few resources, why each fits, and a \
small next step.

What you already remember about this user:
{memories}
"""

VALID_KINDS = set(memory.KINDS)


def format_memories(profile: list[dict]) -> str:
    if not profile:
        return "(nothing yet)"
    return "\n".join(f"- [{p['kind']}] {p['value']}" for p in profile)


def build_graph(llm, store: BaseStore | None = None, checkpointer=None):
    store = store if store is not None else memory.store
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    def agent_node(state: State) -> dict:
        profile = memory.get_profile(state["user_id"], store)
        system = SystemMessage(content=SYSTEM_PROMPT.format(memories=format_memories(profile)))
        return {"messages": [llm_with_tools.invoke([system] + state["messages"])]}

    def route_after_agent(state: State) -> str:
        last = state["messages"][-1]
        if not isinstance(last, AIMessage) or not last.tool_calls:
            return END
        if any(c["name"] == "propose_profile_fact" for c in last.tool_calls):
            return "human_review"
        return "tools"

    def record_sources_node(state: State) -> dict:
        urls: list[str] = []
        for msg in reversed(state["messages"]):
            if not isinstance(msg, ToolMessage):
                break
            if msg.name == "search_materials" and isinstance(msg.content, str):
                urls = re.findall(r"https?://\S+", msg.content) + urls
        return {"sources": urls}

    def human_review_node(state: State) -> dict:
        last = state["messages"][-1]
        calls = last.tool_calls
        proposal = next(c for c in calls if c["name"] == "propose_profile_fact")
        kind = str(proposal["args"].get("kind", "")).strip().lower()
        value = str(proposal["args"].get("value", "")).strip()

        replies: dict[str, str] = {}
        for c in calls:  # every tool_call needs exactly one ToolMessage
            if c["id"] != proposal["id"]:
                replies[c["id"]] = "Skipped: propose_profile_fact must be called alone."

        if kind not in VALID_KINDS or not value:
            replies[proposal["id"]] = "Invalid proposal (kind must be level/goal/interest/weakness)."
        else:
            # --- HUMAN-IN-THE-LOOP: execution pauses here until resumed with
            # Command(resume=...). That value becomes interrupt()'s return value.
            decision = interrupt(
                {
                    "type": "profile_approval",
                    "kind": kind,
                    "value": value,
                    "message": f"Save to your learning profile — [{kind}] {value}?",
                }
            )
            if isinstance(decision, dict) and decision.get("approved"):
                final_kind = decision.get("kind", kind)
                final_value = decision.get("value", value)
                if final_kind in VALID_KINDS and str(final_value).strip():
                    memory.save_fact(state["user_id"], final_kind, final_value, store)
                    replies[proposal["id"]] = f"Saved: [{final_kind}] {final_value}."
                else:
                    replies[proposal["id"]] = "Invalid edit; nothing saved."
            else:
                replies[proposal["id"]] = "The user declined; nothing was saved."

        return {
            "messages": [
                ToolMessage(content=replies[c["id"]], tool_call_id=c["id"], name=c["name"])
                for c in calls
            ]
        }

    builder = StateGraph(State)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", ToolNode(SEARCH_TOOLS))
    builder.add_node("record_sources", record_sources_node)
    builder.add_node("human_review", human_review_node)

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent", route_after_agent, {"tools": "tools", "human_review": "human_review", END: END}
    )
    builder.add_edge("tools", "record_sources")
    builder.add_edge("record_sources", "agent")
    builder.add_edge("human_review", "agent")

    return builder.compile(checkpointer=checkpointer or MemorySaver(), store=store)


@lru_cache(maxsize=1)
def get_graph():
    """The real app graph (needs GOOGLE_API_KEY). Built once per process."""
    from .config import get_llm

    return build_graph(get_llm())
