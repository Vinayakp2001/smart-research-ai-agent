"""DuckDuckGo search tool (no API key required)."""

from typing import List, Dict, Any
from ddgs import DDGS


def web_search(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """Perform a web search using DuckDuckGo.

    Returns a list of results with title, snippet, and href (url).
    """
    results: List[Dict[str, Any]] = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=max_results):
            results.append({
                "title": r.get("title", ""),
                "snippet": r.get("body", ""),
                "url": r.get("href", "")
            })
    return results
