from lingo_buddy import tools
from lingo_buddy.tools import clean_ddg_url, is_safe_url, read_page, search_materials

DDG_HTML = """
<div class="result__body">
  <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Flesson%2F1&rut=abc">Spanish Listening Practice A2</a>
  <a class="result__snippet">Short dialogues for beginners</a>
</div>
"""


class FakeResp:
    text = DDG_HTML

    def raise_for_status(self):
        pass


def test_clean_ddg_url_unwraps_redirect():
    raw = "//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Flesson%2F1&rut=abc"
    assert clean_ddg_url(raw) == "https://example.com/lesson/1"
    assert clean_ddg_url("https://plain.example/x") == "https://plain.example/x"


def test_is_safe_url_blocks_internal_and_non_http():
    assert not is_safe_url("http://127.0.0.1:8000/admin")
    assert not is_safe_url("http://10.0.0.5/")
    assert not is_safe_url("http://169.254.169.254/latest/meta-data")
    assert not is_safe_url("file:///etc/passwd")
    assert not is_safe_url("ftp://example.com/x")
    assert is_safe_url("http://93.184.216.34/")


def test_search_materials_parses_results(monkeypatch):
    monkeypatch.setattr(tools.requests, "post", lambda *a, **k: FakeResp())
    out = search_materials.invoke({"query": "spanish listening a2"})
    assert "Spanish Listening Practice A2" in out
    assert "https://example.com/lesson/1" in out


def test_read_page_refuses_private_urls():
    assert "Refusing" in read_page.invoke({"url": "http://localhost:8501"})
