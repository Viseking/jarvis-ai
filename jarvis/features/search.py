"""Google, YouTube, and Wikipedia search handlers."""

from __future__ import annotations

import re
import webbrowser
from urllib.parse import quote, quote_plus

import requests

from jarvis.config import REQUEST_HEADERS
from jarvis.io import speak


def _wiki_summary(topic: str) -> str | None:
    """Fetch a concise 2-sentence summary from Wikipedia's REST API."""
    if not topic:
        return None
    slug = quote(topic.strip().replace(" ", "_"))
    resp = requests.get(
        f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}",
        headers=REQUEST_HEADERS,
        timeout=6,
    )
    if resp.status_code != 200:
        return None
    extract = resp.json().get("extract", "")
    sentences = re.split(r"(?<=[.!?])\s+", extract.strip())
    return " ".join(sentences[:2]) if extract else None


def search_google(query: str) -> None:
    """Open Google search in the browser and speak a short summary if available."""
    q = query.strip()
    if not q:
        speak("What should I search on Google, sir?")
        return
    webbrowser.open(f"https://www.google.com/search?q={quote_plus(q)}")
    speak(f"Searching Google for {q}.")
    try:
        summary = _wiki_summary(q)
        if summary:
            speak(summary)
    except Exception:
        pass


def search_youtube(query: str) -> None:
    """Open YouTube search or play the top matching video."""
    q = query.strip()
    if not q:
        speak("What should I search on YouTube, sir?")
        return
    search_url = f"https://www.youtube.com/results?search_query={quote_plus(q)}"
    try:
        html = requests.get(search_url, headers=REQUEST_HEADERS, timeout=6).text
        match = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
        url = f"https://www.youtube.com/watch?v={match.group(1)}" if match else search_url
    except Exception:
        url = search_url
    webbrowser.open(url)
    speak(f"Playing {q} on YouTube.")


def search_wikipedia(query: str) -> None:
    """Search Wikipedia and speak a 2-sentence summary."""
    q = query.strip()
    if not q:
        speak("What topic should I look up on Wikipedia?")
        return
    speak("Searching Wikipedia...")
    try:
        summary = _wiki_summary(q)
        if summary:
            speak(f"According to Wikipedia: {summary}")
        else:
            speak(f"Sorry, I could not find a Wikipedia page for {q}.")
    except Exception:
        speak("Sorry, Wikipedia is unreachable right now.")

