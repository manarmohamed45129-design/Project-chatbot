from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_shows_friendly_error_without_api_key(monkeypatch):
    # Empty value: load_dotenv() never overrides an existing env var, so a
    # developer's local .env can't make this test flaky.
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert any("GOOGLE_API_KEY" in e.value for e in at.error)
