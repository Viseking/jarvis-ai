"""Time, weather, news, cricket scores, and internet speed checks."""

from __future__ import annotations

import datetime
import time
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup

from jarvis.config import DEFAULT_CITY, NEWS_API_KEY, REQUEST_HEADERS
from jarvis.io import notify, speak

_RSS_TOPICS = {
    "business": "BUSINESS",
    "entertainment": "ENTERTAINMENT",
    "health": "HEALTH",
    "science": "SCIENCE",
    "sports": "SPORTS",
    "technology": "TECHNOLOGY",
}


def tell_time() -> None:
    """Speak the current local time."""
    speak(f"Sir, the time is {datetime.datetime.now().strftime('%I:%M %p')}.")


def get_weather(city: str | None = None) -> None:
    """Fetch current weather for a city using Open-Meteo (free, no API key)."""
    target = (city or DEFAULT_CITY).strip()
    try:
        geo = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": target, "count": 1},
            headers=REQUEST_HEADERS,
            timeout=6,
        ).json()
        if not geo.get("results"):
            speak(f"Sorry, I could not find weather data for {target}.")
            return
        place = geo["results"][0]
        wx = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,apparent_temperature,wind_speed_10m",
            },
            headers=REQUEST_HEADERS,
            timeout=6,
        ).json()["current"]
        speak(
            f"Weather in {place['name']}: {wx['temperature_2m']} degrees Celsius, "
            f"feels like {wx['apparent_temperature']} degrees, wind {wx['wind_speed_10m']} km/h."
        )
    except Exception:
        speak("Sorry sir, I could not fetch the weather right now.")


def _fetch_rss_headlines(category: str) -> list[tuple[str, str]]:
    topic = _RSS_TOPICS.get(category)
    url = (
        f"https://news.google.com/rss/headlines/section/topic/{topic}?hl=en-IN&gl=IN&ceid=IN:en"
        if topic
        else "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
    )
    resp = requests.get(url, headers=REQUEST_HEADERS, timeout=8)
    resp.raise_for_status()
    root = ET.fromstring(resp.text)
    items = root.findall("./channel/item")[:5]
    return [(item.findtext("title", ""), item.findtext("link", "")) for item in items]


def read_news(category: str | None = None) -> None:
    """Read top news headlines via NewsAPI (if configured) or Google News RSS."""
    cat = (category or "").strip().lower()
    if not cat:
        speak("Which news category: business, health, technology, sports, entertainment, or science?")
        cat = input("Category (blank for top headlines): ").strip().lower()

    articles: list[tuple[str, str]] = []
    try:
        if NEWS_API_KEY and cat in _RSS_TOPICS:
            r = requests.get(
                "https://newsapi.org/v2/top-headlines",
                params={"country": "us", "category": cat, "apiKey": NEWS_API_KEY},
                timeout=8,
            ).json()
            if r.get("status") == "ok":
                articles = [(a.get("title", ""), a.get("url", "")) for a in r.get("articles", [])[:5]]
        if not articles:
            articles = _fetch_rss_headlines(cat)
    except Exception:
        speak("Sorry sir, I could not fetch the news right now.")
        return

    if not articles:
        speak("No news articles were found.")
        return

    speak("Here are the latest headlines.")
    for title, link in articles:
        print(f"- {title}\n  {link}")
        speak(title)
        choice = input("[1] Next  [2] Stop: ").strip()
        if choice == "2":
            break
    speak("That's all for now.")


def ipl_score() -> None:
    """Fetch live cricket match scores from Cricbuzz with safe HTML parsing."""
    try:
        page = requests.get("https://www.cricbuzz.com/", headers=REQUEST_HEADERS, timeout=8)
        soup = BeautifulSoup(page.text, "html.parser")
        teams = [el.get_text(strip=True) for el in soup.select(".cb-ovr-flo.cb-hmscg-tm-nm")]
        scores = [el.get_text(strip=True) for el in soup.select(".cb-hmscg-bat-txt .cb-ovr-flo, .cb-hmscg-bwl-txt .cb-ovr-flo")]
        if len(teams) >= 2 and len(scores) >= 2:
            summary = f"{teams[0]}: {scores[0]} | {teams[1]}: {scores[1]}"
            notify("IPL / Cricket Score", summary)
            speak(summary)
        else:
            speak("No live match score is available right now.")
    except Exception:
        speak("Could not fetch the live score right now.")


def internet_speed() -> None:
    """Measure download speed in Mbps using a streaming HTTP test."""
    speak("Checking internet download speed, please wait...")
    try:
        t0 = time.perf_counter()
        resp = requests.get(
            "https://speed.cloudflare.com/__down?bytes=5000000",
            headers=REQUEST_HEADERS,
            stream=True,
            timeout=12,
        )
        total = sum(len(chunk) for chunk in resp.iter_content(chunk_size=65536))
        elapsed = max(time.perf_counter() - t0, 0.001)
        mbps = round((total * 8) / (elapsed * 1_000_000), 2)
        speak(f"Your download speed is {mbps} megabits per second.")
    except Exception:
        speak("Sorry sir, I could not measure the internet speed.")

