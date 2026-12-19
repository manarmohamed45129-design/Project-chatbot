"""
Streamlit UI for Lingo Buddy.   Run:  streamlit run app.py

Try it:
 1. "I want to learn Spanish, find me beginner listening practice"
 2. "I'm around A2 level"             -> graph PAUSES; approve in the UI
 3. "New conversation"                -> chat clears, saved profile stays
 4. Change "User id" to bob           -> separate, empty profile
"""
import os
import uuid

import streamlit as st
from langgraph.types import Command

# Streamlit Cloud keeps secrets in st.secrets; mirror the key into the env.
try:
    for _k in ("GOOGLE_API_KEY", "GEMINI_MODEL"):
        if _k in st.secrets and not os.getenv(_k):
            os.environ[_k] = st.secrets[_k]
except Exception:
    pass  # no secrets file — fall back to .env / environment

from lingo_buddy.config import MissingAPIKeyError  # noqa: E402
from lingo_buddy.graph import get_graph  # noqa: E402
from lingo_buddy.memory import get_profile  # noqa: E402
from lingo_buddy.util import extract_text  # noqa: E402

st.set_page_config(page_title="Lingo Buddy", page_icon="🗣️")
st.title("🗣️ Lingo Buddy")
st.caption("LangGraph demo: messages · reducers · short/long-term memory · human-in-the-loop · tools")

try:
    graph = get_graph()
except MissingAPIKeyError as e:
    st.error(str(e))
    st.stop()

ICONS = {"level": "📶", "goal": "🎯", "interest": "⭐", "weakness": "🧩"}


def new_thread():
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.pending_interrupt = None


with st.sidebar:
    st.header("👤 User")
    user_id = st.text_input("User id", value=st.session_state.get("user_id", "alice"))
    if user_id != st.session_state.get("user_id"):
        st.session_state.user_id = user_id
        new_thread()
    if "thread_id" not in st.session_state:
        new_thread()

    if st.button("🔄 New conversation (same user)"):
        new_thread()
    st.caption(f"thread_id: `{st.session_state.thread_id[:8]}…`")
    st.caption("↳ short-term memory resets. Long-term profile below does not.")

    st.divider()
    st.subheader("🧠 Long-term memory")
    profile = get_profile(user_id)
    if profile:
        for p in profile:
            st.write(f"{ICONS.get(p['kind'], '•')} **{p['kind']}**: {p['value']}")
    else:
        st.caption("_Nothing saved yet — tell me your level or your goal!_")

config = {"configurable": {"thread_id": st.session_state.thread_id}}

with st.sidebar:
    sources = graph.get_state(config).values.get("sources", [])
    if sources:
        with st.expander(f"🔗 Sources seen in this chat ({len(sources)})"):
            for s in sources:
                st.markdown(f"- {s}")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


def show_ai_reply(result: dict):
    reply = extract_text(result["messages"][-1].content)
    st.session_state.messages.append({"role": "assistant", "content": reply})


def run_graph(payload):
    try:
        return graph.invoke(payload, config=config)
    except Exception as e:  # network / quota / model errors
        st.error(f"Something went wrong calling the model: {e}")
        st.stop()


if st.session_state.get("pending_interrupt"):
    payload = st.session_state.pending_interrupt
    with st.chat_message("assistant"):
        st.warning(f"🤔 **Approval needed:** {payload['message']}")
        value = st.text_input("Edit before saving (optional)", value=payload["value"])
        col1, col2 = st.columns(2)
        approve = col1.button("✅ Approve & remember", use_container_width=True)
        reject = col2.button("❌ Reject", use_container_width=True)

    if approve or reject:
        decision = {"approved": approve, "kind": payload["kind"], "value": value}
        with st.spinner("Thinking…"):
            result = run_graph(Command(resume=decision))
        st.session_state.pending_interrupt = None
        if "__interrupt__" in result:
            st.session_state.pending_interrupt = result["__interrupt__"][0].value
        else:
            show_ai_reply(result)
        st.rerun()
else:
    user_input = st.chat_input("Ask for study materials, or tell me your level / goal / interests…")
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.spinner("Thinking…"):
            result = run_graph(
                {"messages": [("user", user_input)], "user_id": user_id, "sources": []}
            )
        if "__interrupt__" in result:
            st.session_state.pending_interrupt = result["__interrupt__"][0].value
        else:
            show_ai_reply(result)
        st.rerun()
