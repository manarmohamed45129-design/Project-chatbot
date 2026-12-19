from lingo_buddy.memory import get_profile, save_fact
from lingo_buddy.state import append_unique


def test_append_unique_keeps_order_and_skips_duplicates():
    assert append_unique(["a", "b"], ["b", "c", "a", "d"]) == ["a", "b", "c", "d"]
    assert append_unique(None, ["x"]) == ["x"]
    assert append_unique(["x"], None) == ["x"]


def test_profile_is_isolated_per_user_and_deduplicated(fresh_store):
    save_fact("alice", "level", "Spanish A2", fresh_store)
    save_fact("alice", "level", "spanish a2", fresh_store)  # same fact -> update
    save_fact("alice", "goal", "pass DELE B1", fresh_store)
    assert len(get_profile("alice", fresh_store)) == 2
    assert get_profile("bob", fresh_store) == []
