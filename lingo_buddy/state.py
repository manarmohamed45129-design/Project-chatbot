"""
CONCEPT: State & Reducers
-------------------------
LangGraph passes one State object between nodes. Each field can have a
"reducer": a function deciding HOW a node's returned value is merged into the
existing value instead of overwriting it.

- `messages` uses the built-in `add_messages` reducer (append / replace-by-id).
- `sources` uses a CUSTOM reducer (`append_unique`): reducers are just
  `(old, new) -> merged` functions you can write for any field.
"""
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


def append_unique(existing: list[str] | None, new: list[str] | None) -> list[str]:
    """Custom reducer: append new items, skipping ones we've already seen."""
    merged = list(existing or [])
    seen = set(merged)
    for item in new or []:
        if item not in seen:
            merged.append(item)
            seen.add(item)
    return merged


class State(TypedDict):
    # Short-term memory: the running chat transcript.
    messages: Annotated[list[AnyMessage], add_messages]
    # Whose long-term profile to use (see memory.py).
    user_id: str
    # URLs surfaced by search this conversation (custom reducer).
    sources: Annotated[list[str], append_unique]
