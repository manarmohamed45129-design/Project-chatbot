"""
CONCEPT: Tools
--------------
1. search_materials     - scrapes DuckDuckGo's HTML results (no API key).
2. read_page            - fetches a URL and extracts readable text
                          (e.g. a lesson page). Blocks private/internal
                          addresses so a hosted app can't be abused (SSRF).
3. propose_profile_fact - a deliberately INERT tool. Its *call* is the signal;
                          graph.py intercepts it and routes to a
                          human-in-the-loop node (see graph.py).
"""
import ipaddress
import socket
from urllib.parse import parse_qs, urlparse

import requests
from bs4 import BeautifulSoup
from langchain_core.tools import tool

HEADERS = {"User-Agent": "Mozilla/5.0 (Lingo Buddy learning project)"}


def clean_ddg_url(href: str) -> str:
    """DuckDuckGo wraps results as //duckduckgo.com/l/?uddg=<real-url>.
    Unwrap it so the model gets a URL that read_page can actually fetch."""
    if href.startswith("//"):
        href = "https:" + href
    parsed = urlparse(href)
    if parsed.netloc.endswith("duckduckgo.com") and parsed.path.startswith("/l/"):
        target = parse_qs(parsed.query).get("uddg")
        if target:
            return target[0]
    return href


def is_safe_url(url: str) -> bool:
    """Only public http(s) URLs."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            return False
    return True


@tool
def search_materials(query: str) -> str:
    """Search the web (DuckDuckGo) for language-learning materials: lessons,
    grammar explanations, vocabulary lists, podcasts, practice exercises,
    exam prep. Returns titles, snippets and URLs. Use this before read_page
    when you don't have a URL yet."""
    try:
        resp = requests.post(
            "https://html.duckduckgo.com/html/",
            data={"q": query},
            headers=HEADERS,
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        return f"Search failed: {e}"

    soup = BeautifulSoup(resp.text, "html.parser")
    results = []
    for block in soup.select(".result__body")[:5]:
        title_tag = block.select_one(".result__a")
        snippet_tag = block.select_one(".result__snippet")
        if not title_tag:
            continue
        title = title_tag.get_text(strip=True)
        url = clean_ddg_url(title_tag.get("href", ""))
        snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""
        results.append(f"- {title}\n  {snippet}\n  {url}")

    if not results:
        return f"No results found for '{query}'."
    return "\n\n".join(results)


@tool
def read_page(url: str) -> str:
    """Fetch a web page by URL and extract its main readable text (headings,
    paragraphs, list items). Use it to read a lesson or article that
    search_materials surfaced, so you can check it fits the learner's level."""
    if not is_safe_url(url):
        return "Refusing to fetch: only public http(s) URLs are allowed."
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        return f"Could not fetch {url}: {e}"

    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    chunks = [
        el.get_text(" ", strip=True)
        for el in soup.find_all(["h1", "h2", "h3", "li", "p"])
    ]
    text = "\n".join(c for c in chunks if len(c) > 20)
    return text[:3000] if text else "No readable content found on that page."


@tool
def propose_profile_fact(kind: str, value: str) -> str:
    """Call this when the user clearly states something about their learning
    profile worth remembering. kind must be exactly one of:
    'level' (current level, e.g. 'Spanish A2'), 'goal' (what they are working
    toward), 'interest' (topics they enjoy), 'weakness' (what they struggle
    with). value is a short phrase.
    Requires human approval. Call it ALONE, never with other tool calls."""
    # Never executed: graph.py routes this call to a human-review node.
    return "pending human review"


SEARCH_TOOLS = [search_materials, read_page]
ALL_TOOLS = [search_materials, read_page, propose_profile_fact]
