# 🗣️ Lingo Buddy — a LangGraph learning project

[![CI](https://github.com/YOUR_USER/lingo-buddy/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USER/lingo-buddy/actions/workflows/ci.yml)

**The problem it solves:** learners waste time on materials that are too hard,
too easy, or boring. Lingo Buddy searches the web for lessons and practice,
reads the page to check it fits, and *remembers your level, goals, interests
and weak spots* (after you approve them) so every recommendation is
personalised — in any language you're learning.

It's built so every core LangGraph concept is used by one coherent app, with a
real UI to click through.

## Concepts → where to find them

| Concept | File | What to look at |
|---|---|---|
| **Messages** | `lingo_buddy/state.py` | `messages: Annotated[list[AnyMessage], add_messages]` |
| **Reducers** | `lingo_buddy/state.py` | built-in `add_messages` + custom `append_unique` for `sources` |
| **Short-term memory** | `lingo_buddy/graph.py` | `MemorySaver` checkpointer — per `thread_id` |
| **Long-term memory** | `lingo_buddy/memory.py` | store under `(user_id, "profile")` — survives new threads |
| **Human-in-the-loop** | `lingo_buddy/graph.py` | `interrupt()` in `human_review`, resumed with `Command(resume=...)` |
| **Tools** (no key) | `lingo_buddy/tools.py` | `search_materials` (DuckDuckGo scrape), `read_page`, `propose_profile_fact` |

Profile facts have 4 kinds: `level` (e.g. *Spanish A2*), `goal` (*IELTS 7 in 3
months*), `interest` (*football, cooking*), `weakness` (*listening*).

```
START -> agent -> (route) -> tools -> record_sources -> agent
                     |
                     +-> human_review -> agent
                     |
                     +-> END
```

## Run on GitHub Codespaces (zero setup)

1. Push this folder to a GitHub repo.
2. Repo → **Settings → Secrets and variables → Codespaces → New secret**:
   name `GOOGLE_API_KEY`, value = your free key from <https://aistudio.google.com/apikey>.
3. **Code → Codespaces → Create codespace on main**. Dependencies install and
   the Streamlit app starts automatically; open port **8501** when prompted.

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # then paste your GOOGLE_API_KEY
streamlit run app.py        # web UI
python cli.py               # or the terminal version
```

Try it: *"I want to learn Spanish, find me beginner listening practice"* →
*"I'm around A2 level"* (the graph pauses, you approve) → **New conversation** →
the profile is still remembered → switch **User id** to `bob` for a separate,
empty profile.

## Tests / CI

```bash
pip install -r requirements-dev.txt
pytest
```

Tests use a scripted fake LLM, so they need **no API key and no network**.
`.github/workflows/ci.yml` runs them on every push and pull request.

## Notes

- Model names change; if you get a "model not found" error, set `GEMINI_MODEL`
  in `.env` (default: `gemini-3.8-flash`).
- `InMemoryStore` resets when the app restarts. Swap in a Postgres/SQLite store
  for persistence — the `.put` / `.search` API is the same.
- `read_page` only fetches public `http(s)` URLs (blocks localhost / private IPs).

## بالعربي (ملخص سريع)

مساعد لتعلّم اللغات: بيدوّر على دروس وتمارين، يقرأ الصفحة عشان يتأكد إنها
مناسبة لمستواك، ويفتكر مستواك وأهدافك واهتماماتك ونقط ضعفك بعد ما توافق
عليها. للتشغيل على GitHub: ارفع الملفات، ضيف `GOOGLE_API_KEY` في Codespaces
secrets، وافتح Codespace — التطبيق بيشتغل لوحده على بورت 8501.
