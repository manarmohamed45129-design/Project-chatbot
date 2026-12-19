"""
Terminal interface — shows the raw interrupt()/Command(resume=...) flow with
no UI framework in the way.   Run:  python cli.py
"""
import uuid

from langgraph.types import Command

from lingo_buddy.config import MissingAPIKeyError
from lingo_buddy.graph import get_graph
from lingo_buddy.memory import get_profile
from lingo_buddy.util import extract_text


def main() -> None:
    try:
        graph = get_graph()
    except MissingAPIKeyError as e:
        raise SystemExit(str(e))

    print("Lingo Buddy (CLI) — type 'quit' to exit\n")
    user_id = input("User id (e.g. alice): ").strip() or "alice"
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    print(f"\nRemembered about '{user_id}':")
    for p in get_profile(user_id):
        print(f"  - [{p['kind']}] {p['value']}")
    print()

    while True:
        text = input("You: ").strip()
        if text.lower() in {"quit", "exit"}:
            break
        result = graph.invoke(
            {"messages": [("user", text)], "user_id": user_id, "sources": []},
            config=config,
        )
        # A run can pause on an interrupt several times before it finishes.
        while "__interrupt__" in result:
            payload = result["__interrupt__"][0].value
            print(f"\n[HUMAN REVIEW NEEDED] {payload['message']}")
            ok = input("Approve? (y/n): ").strip().lower() == "y"
            result = graph.invoke(
                Command(resume={"approved": ok, "kind": payload["kind"], "value": payload["value"]}),
                config=config,
            )
        print(f"Bot: {extract_text(result['messages'][-1].content)}\n")


if __name__ == "__main__":
    main()
