"""
CONCEPT: Long-term memory
-------------------------
A store holds facts that outlive a single conversation and are shared ACROSS
threads (the checkpointer, by contrast, is per-thread short-term memory).

Data layout: namespace (tuple, like a folder) -> key -> value.
Here: (user_id, "profile") -> "<kind>:<value>" -> {"kind", "value"}.

kind is one of:
  level     - the user's current level      ("Spanish A2", "English B1")
  goal      - what they are working toward  ("IELTS 7 in 3 months", "travel to Italy")
  interest  - topics that keep them going   ("football", "anime", "cooking")
  weakness  - something they struggle with  ("listening", "verb tenses")

`InMemoryStore` resets when the process restarts. Swap it for a Postgres /
SQLite-backed store for real persistence — the .put/.search API is the same.
"""
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

KINDS = ("level", "goal", "interest", "weakness")

# One shared instance for the running app (graph + UI read the same dict).
store: BaseStore = InMemoryStore()


def get_profile(user_id: str, st: BaseStore | None = None) -> list[dict]:
    st = st or store
    return [item.value for item in st.search((user_id, "profile"))]


def save_fact(user_id: str, kind: str, value: str, st: BaseStore | None = None) -> None:
    """Write one profile fact; re-stating the same fact updates, not duplicates."""
    st = st or store
    value = value.strip()
    st.put((user_id, "profile"), f"{kind}:{value.lower()}", {"kind": kind, "value": value})
