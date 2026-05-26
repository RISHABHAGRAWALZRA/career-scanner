#!/usr/bin/env python3
"""
duckduckgo_search.py
--------------------

Very small, *free* search wrapper that queries the DuckDuckGo **HTML**
endpoint (no JavaScript).  It returns the first N result URLs that
match the supplied query.

Example
-------
    from duckduckgo_search import duckduckgo_search
    urls = duckduckgo_search('site:lever.co "Fuel Labs"', count=5)
"""
import time
from typing import List

import requests
from bs4 import BeautifulSoup

# DuckDuckGo HTML‑only endpoint (fast, no JS, no captcha for a few dozen queries)
DDG_ENDPOINT = "https://duckduckgo.com/html/"

# Optional delay between *search* requests – default 1 s (polite)
SEARCH_DELAY = float(__import__("os").environ.get("DDG_SEARCH_DELAY", "1.0"))
_last_search_ts = 0.0


def _respect_rate_limit():
    """Simple throttler – we don’t want to hammer DuckDuckGo."""
    global _last_search_ts
    now = time.time()
    elapsed = now - _last_search_ts
    if elapsed < SEARCH_DELAY:
        time.sleep(SEARCH_DELAY - elapsed)
    _last_search_ts = time.time()


def duckduckgo_search(query: str, count: int = 5) -> List[str]:
    """
    Perform a DuckDuckGo *site:* search and return up to ``count`` result URLs.

    Parameters
    ----------
    query : str
        The exact query you would type into duckduckgo.com (e.g.
        ``site:lever.co "Fuel Labs"``).

    count : int
        Maximum number of result URLs to return (DuckDuckGo caps this
        at 50, but 5‑10 is usually plenty for us).

    Returns
    -------
    List[str]
        A list of absolute URLs (strings) in order of relevance.
    """
    _respect_rate_limit()

    # The HTML endpoint expects the query as a GET parameter `q`.
    # Adding `kl=us-en` forces English results (optional but nice).
    params = {"q": query, "kl": "us-en"}

    # A realistic desktop User‑Agent is important – otherwise
    # DuckDuckGo may give us a “blocked” page.
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0 Safari/537.36"
        )
    }

    resp = requests.get(DDG_ENDPOINT, params=params, headers=headers, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Result links have the CSS class `result__a`.
    links = [
        a["href"]
        for a in soup.select("a.result__a")
        if a.has_attr("href")
    ]

    # DuckDuckGo often returns “/l/?uddg=…“ redirection URLs.
    # If the href starts with “/l/?uddg=”, the real target is URL‑decoded
    # after the `uddg=` parameter.  Normal absolute links pass through.
    cleaned = []
    for url in links:
        if url.startswith("/l/?uddg="):
            # Extract the value after `uddg=` and URL‑decode it.
            from urllib.parse import parse_qs, unquote

            qs = parse_qs(url.split("?", 1)[1])
            target = qs.get("uddg", [])
            if target:
                cleaned.append(unquote(target[0]))
        else:
            cleaned.append(url)

    return cleaned[:count]
