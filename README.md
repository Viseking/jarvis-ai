# Jarvis AI

A modular, Windows-oriented desktop voice and text assistant built in Python, powered by a lightweight built-in NLP engine that understands natural human speech commands without requiring heavy ML downloads.

---

## About the AI

**Jarvis AI** is a password-protected personal desktop assistant designed to automate everyday computer tasks, answer queries, and help you stay productive through voice or keyboard input.

Instead of relying on rigid exact-phrase matching, Jarvis uses a custom **lightweight NLP pipeline** ([`jarvis/nlp.py`](jarvis/nlp.py)) that:
- Normalizes casual speech, expands contractions (`what's`, `i'm`, `let's`), and strips wake/politeness filler (`hey jarvis`, `please`, `could you`).
- Classifies intents using **TF-IDF + character 3-gram cosine similarity**, making it resilient to phrasing variations and minor speech-to-text typos while rejecting unknown gibberish.
- Extracts command parameters (slots) such as city names, target languages, search topics, news categories, tab counts, math expressions, notes, and alarm times.
- Automatically falls back to **keyboard text mode** if a microphone or `PyAudio` is unavailable.

---

## What Can Jarvis Do?

- **System & App Control**: Launch websites (`.com`, `.org`, `.io`, etc.) or Windows apps (Chrome, VS Code, Word, Excel, PowerPoint, Paint, Notepad, Calculator, Command Prompt), close apps or `N` browser tabs, adjust system volume, pause/play/mute media, take screenshots, capture camera photos, and safely confirm system shutdown.
- **Information & Utilities**: Tell current local time, fetch live weather forecasts for any city (via Open-Meteo), read top news headlines by category (Google News RSS / optional NewsAPI), check live cricket/IPL scores, and run a real download speed test.
- **Search & Knowledge**: Search Google, play/search videos on YouTube, and read concise summaries from Wikipedia.
- **Tools**: Evaluate spoken or typed math safely (`AST` arithmetic + `math` functions, with optional WolframAlpha fallback), translate phrases into other languages, and open WhatsApp Web pre-filled with a contact and message.
- **Productivity & Focus**: Set background alarms, manage and display daily task schedules, save and recall memory notes, block distracting websites during timed Focus Mode sessions (with Admin UAC elevation), and plot focus history graphs.
- **Entertainment**: Startup GIF intro with audio, time-of-day greetings, curated music playback, and a voice/text Rock-Paper-Scissors game.

---

## What Kind of Commands Should Be Given?

Jarvis wakes up on command, stays active for follow-up requests, and can go to standby or exit anytime. You can speak naturally rather than memorizing exact phrases:

| Category | Example Commands |
| :--- | :--- |
| **Lifecycle** | `"Hey Jarvis, wake up"`, `"Go to sleep"` (standby), `"Finally sleep"` (exit) |
| **Apps & Browser** | `"Open Chrome"`, `"Launch VS Code"`, `"Open wikipedia.org"`, `"Close 3 tabs"`, `"Close Chrome"` |
| **System & Media** | `"Turn up the volume"`, `"Make it quieter"`, `"Pause the video"`, `"Mute audio"`, `"Take a screenshot"`, `"Click my photo"`, `"Shutdown system"` |
| **Time & Weather** | `"What time is it?"`, `"What is the weather in Mumbai?"`, `"Today's weather details"` |
| **News & Live Info** | `"Tell me latest tech news"`, `"Sports headlines"`, `"Check IPL score"`, `"Check internet speed"` |
| **Web & Wiki Search** | `"Search Python decorators on Google"`, `"Play Believer on YouTube"`, `"Tell me about Alan Turing on Wikipedia"` |
| **Math & Translate** | `"What is 25 plus 17?"`, `"Calculate square root of 144"`, `"25 percent of 200"`, `"Translate good morning to Hindi"`, `"How do you say hello in French?"` |
| **Productivity** | `"Set an alarm for 7:30 am"`, `"Schedule my day"`, `"Show my schedule"`, `"Remind me to buy milk"`, `"What do you remember?"`, `"Turn on focus mode"`, `"Show my focus"` |
| **Fun & Security** | `"Let's play a game"`, `"I am happy, play a song"`, `"Change password"`, `"Send WhatsApp message"` |

---

## Tech Stack

- **Language**: Python 3.12
- **Speech & Audio**: `pyttsx3` (offline SAPI5 TTS), `SpeechRecognition` (Google STT with keyboard fallback), `pygame` (sound & alarm playback)
- **NLP & Core Logic**: Custom Python stdlib NLP (`math`, `collections`, `re` TF-IDF + char n-grams), `ast` + `math` (safe expression evaluator), `threading` & `ctypes` (alarms & Windows UAC elevation)
- **Desktop & GUI Automation**: `PyAutoGUI` (window/media/volume/screenshot automation), `Tkinter` + `Pillow` (startup GIF animation), `plyer` (desktop notifications)
- **Web, Data & Visualization**: `requests`, `BeautifulSoup4`, `xml.etree.ElementTree`, `matplotlib` (focus graph)
- **External Services / APIs**:
  - Open-Meteo Geocoding & Forecast API (weather, no API key required)
  - Google News RSS & optional NewsAPI (`NEWS_API_KEY`)
  - Wikipedia REST API & Google Translate HTTP endpoint
  - Cloudflare Speed Test endpoint (download bandwidth)
  - Optional WolframAlpha Short Answers API (`WOLFRAM_APP_ID`)
- **Testing**: Python `unittest` (`tests/test_jarvis.py`)

---

## Project Structure

```text
jarvis ai/
├── main.py                     # CLI entry point (--text, --no-intro)
├── requirements.txt            # Python dependencies
├── assets/                     # Startup GIF and notification/alarm audio
├── data/                       # Password, tasks, notes, alarms, focus logs
├── jarvis/
│   ├── config.py               # Paths and environment config
│   ├── io.py                   # TTS, STT (with text fallback), audio, notifications
│   ├── nlp.py                  # Intent classifier & slot extractor
│   ├── router.py               # Intent-to-handler dispatcher
│   └── features/               # apps, info, search, tools, productivity, fun
└── tests/
    └── test_jarvis.py          # Unit & CLI smoke tests
```

## Quick Start

```powershell
# Install dependencies
pip install -r requirements.txt

# Run in voice mode (default password in data/password.txt is "boss")
python main.py

# Run in keyboard-only mode without the startup GIF
python main.py --text --no-intro

# Run tests
python -m unittest discover -s tests -v
```

