"""Lightweight NLP engine for human speech command understanding.

Combines text normalization, TF-IDF + character n-gram cosine similarity
intent classification, and rule-based slot extraction with zero external ML deps.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

_CONTRACTIONS = {
    "what's": "what is", "whats": "what is", "who's": "who is", "how's": "how is",
    "i'm": "i am", "im": "i am", "let's": "let us", "lets": "let us",
    "don't": "do not", "can't": "cannot", "won't": "will not", "it's": "it is",
    "you're": "you are", "i'll": "i will", "todays": "today", "today's": "today",
    "wi-fi": "wifi", "you tube": "youtube", "whats app": "whatsapp",
}
_FILLER_RE = re.compile(
    r"^(?:hey\s+|hi\s+|ok\s+|okay\s+)?(?:jarvis|please|kindly|could you|can you|would you|tell me)\s+"
)
_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}

# Intent -> representative natural-language training phrases
INTENT_EXAMPLES: dict[str, tuple[str, ...]] = {
    "wake": ("wake up jarvis", "wake up", "jarvis wake up", "get up jarvis", "boot up"),
    "sleep": ("go to sleep", "sleep now", "standby mode", "take a rest", "pause listening"),
    "exit": ("finally sleep", "exit jarvis", "quit program", "goodbye jarvis", "stop running"),
    "greeting": ("hello jarvis", "hi jarvis", "hey there", "good morning"),
    "how_are_you": ("how are you", "how are you doing", "are you okay", "how is it going"),
    "user_fine": ("i am fine", "i am doing good", "all good here", "feeling great"),
    "thanks": ("thank you", "thanks a lot", "appreciate it", "thanks jarvis"),
    "time": ("what is the time now", "tell me the time", "current time", "what time is it"),
    "weather": (
        "weather", "what is the temperature now", "today weather details", "weather forecast",
        "how hot is it outside", "weather in city", "temperature in delhi",
    ),
    "news": (
        "read the news", "latest news headlines", "tell me technology news",
        "sports news today", "business news update", "world headlines",
    ),
    "ipl_score": ("check ipl score", "cricket match score", "live ipl update", "who is winning the match"),
    "internet_speed": ("check internet speed", "test my wifi speed", "download and upload speed", "network speed test"),
    "google_search": ("search on google", "google python tutorials", "look up on google", "find on google"),
    "youtube_search": ("search on youtube", "play music on youtube", "youtube video search", "watch on youtube"),
    "wikipedia": ("search wikipedia", "who is albert einstein on wikipedia", "tell me about python wikipedia", "wiki summary"),
    "open_app": ("open chrome", "launch vs code", "start notepad", "open youtube.com", "open command prompt"),
    "close_app": ("close chrome", "close 2 tabs", "close one tab", "kill notepad", "shut this tab"),
    "translate": ("translate hello to hindi", "how do you say good morning in french", "translate this into spanish"),
    "calculate": ("calculate 25 plus 17", "what is 12 times 8", "compute square root of 144", "solve math 50 divided by 5"),
    "whatsapp": ("send whatsapp message", "message someone on whatsapp", "whatsapp text"),
    "alarm": ("set an alarm", "wake me up at 7 am", "alarm for 10 30"),
    "schedule_add": ("schedule my day", "add tasks for today", "plan my daily schedule"),
    "schedule_show": ("show my schedule", "what are my tasks today", "read my to do list"),
    "remember_set": ("remember that i have a meeting", "remind me that my keys are on table", "save a note"),
    "remember_get": ("what do you remember", "read my notes", "what did i ask you to remember"),
    "focus_mode": ("on focus mode", "turn on focus mode", "block distracting websites", "start focus session"),
    "focus_graph": ("show my focus", "display focus graph", "how long did i focus"),
    "screenshot": ("take a screenshot", "capture my screen", "screenshot this"),
    "photo": ("click my photo", "take a selfie", "open camera and snap photo"),
    "volume_up": ("volume up", "increase the volume", "turn up the sound", "make it louder"),
    "volume_down": ("volume down", "decrease the volume", "turn down the sound", "make it quieter"),
    "media_pause": ("pause the video", "pause playback", "stop playing"),
    "media_play": ("play the video", "resume playback", "continue playing"),
    "media_mute": ("mute audio", "mute the video", "silence sound"),
    "music": ("i am happy play a song", "play my favourite music", "feeling bored play songs"),
    "game": ("let us play a game", "play rock paper scissors", "start a game"),
    "change_password": ("change password", "update my password", "set new password"),
    "shutdown": ("shutdown system", "turn off my computer", "power off pc"),
}

_DIRECT_HINTS: dict[str, tuple[str, ...]] = {
    "wake": ("wake up",),
    "exit": ("finally sleep",),
    "sleep": ("go to sleep",),
    "shutdown": ("shutdown", "shut down", "power off"),
    "change_password": ("change password",),
    "focus_graph": ("focus graph", "show my focus"),
    "focus_mode": ("focus mode", "block websites"),
    "schedule_show": ("show my schedule", "my tasks"),
    "schedule_add": ("schedule my day",),
    "remember_get": ("what do you remember", "my notes"),
    "remember_set": ("remember that", "remind me"),
    "ipl_score": ("ipl score", "cricket score"),
    "internet_speed": ("internet speed", "wifi speed", "speed test"),
    "volume_up": ("volume up", "louder", "increase volume"),
    "volume_down": ("volume down", "quieter", "decrease volume"),
    "screenshot": ("screenshot", "capture screen"),
    "photo": ("click my photo", "selfie", "take photo"),
    "translate": ("translate",),
    "calculate": ("calculate", "plus", "minus", "multiply", "divide", "square root"),
    "whatsapp": ("whatsapp",),
    "alarm": ("alarm",),
    "wikipedia": ("wikipedia", "wiki"),
    "youtube_search": ("youtube",),
    "google_search": ("google",),
    "news": ("news", "headlines"),
    "weather": ("weather", "temperature"),
    "time": ("time now", "what time", "the time"),
    "game": ("rock paper scissors", "play a game"),
    "music": ("favourite song", "happy"),
    "media_mute": ("mute",),
    "media_pause": ("pause",),
    "media_play": ("play",),
    "close_app": ("close",),
    "open_app": ("open", "launch"),
}


@dataclass(slots=True)
class IntentResult:
    intent: str
    confidence: float
    raw: str
    text: str
    slots: dict[str, Any] = field(default_factory=dict)


def normalize(raw: str) -> str:
    """Lowercase, expand contractions, strip punctuation and polite filler."""
    text = raw.lower().strip()
    for k, v in _CONTRACTIONS.items():
        text = re.sub(rf"\b{re.escape(k)}\b", v, text)
    text = re.sub(r"[^\w\s.:/\-+*]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    for _ in range(3):
        updated = _FILLER_RE.sub("", text).strip()
        if updated == text:
            break
        text = updated
    return text


_STOPWORDS = frozenset({"what", "is", "the", "a", "an", "in", "at", "on", "for", "of", "to", "my", "me", "it", "do", "are", "how"})


def _features(text: str) -> dict[str, float]:
    """Extract weighted word unigrams/bigrams and character 3-grams."""
    words = [w for w in text.split() if w not in _STOPWORDS] or text.split()
    feats: Counter[str] = Counter()
    for w in words:
        feats[w] += 2.0
    for a, b in zip(words, words[1:]):
        feats[f"{a}_{b}"] += 2.0
    for w in words:
        if len(w) >= 4:
            padded = f" {w} "
            for i in range(len(padded) - 2):
                feats[f"c:{padded[i:i+3]}"] += 0.65
    return dict(feats)


def _build_index() -> tuple[dict[str, float], dict[str, list[dict[str, float]]]]:
    docs = [(intent, _features(normalize(ex))) for intent, exs in INTENT_EXAMPLES.items() for ex in exs]
    df: Counter[str] = Counter()
    for _, feats in docs:
        df.update(feats.keys())
    n_docs = len(docs)
    idf = {term: math.log((n_docs + 1) / (freq + 1)) + 1.0 for term, freq in df.items()}

    vectors: dict[str, list[dict[str, float]]] = {intent: [] for intent in INTENT_EXAMPLES}
    for intent, feats in docs:
        vec = {t: c * idf[t] for t, c in feats.items()}
        norm = math.hypot(*vec.values()) or 1.0
        vectors[intent].append({t: w / norm for t, w in vec.items()})
    return idf, vectors


_IDF, _INDEX = _build_index()


def _extract_slots(intent: str, clean: str, raw: str) -> dict[str, Any]:
    """Extract parameters like city, language, search query, math expression, or tab count."""
    slots: dict[str, Any] = {}
    if intent == "weather":
        m = re.search(r"\b(?:in|at|for|of)\s+([a-zA-Z\s]+)$", clean)
        if m:
            slots["city"] = m.group(1).strip()
    elif intent == "translate":
        m = re.search(r"(?:translate|how do you say|say)\s+(.+?)\s+(?:to|into|in)\s+([a-zA-Z]+)$", clean)
        if m:
            slots["query"], slots["lang"] = m.group(1).strip(), m.group(2).strip()
        else:
            slots["query"] = re.sub(r"\btranslate\b", "", clean).strip()
    elif intent == "news":
        for cat, aliases in {
            "technology": ("tech", "technology"), "business": ("business", "finance"),
            "sports": ("sport", "sports", "cricket"), "health": ("health", "medical"),
            "science": ("science", "space"), "entertainment": ("entertainment", "movie"),
        }.items():
            if any(a in clean for a in aliases):
                slots["category"] = cat
                break
    elif intent == "close_app":
        if "tab" in clean:
            m = re.search(r"\b(\d+|" + "|".join(_NUMBER_WORDS) + r")\b", clean)
            tok = m.group(1) if m else "1"
            slots["tabs"] = int(tok) if tok.isdigit() else _NUMBER_WORDS.get(tok, 1)
        slots["target"] = re.sub(r"\b(close|shut|kill|tabs?)\b", "", clean).strip()
    elif intent == "open_app":
        slots["target"] = re.sub(r"\b(open|launch|start)\b", "", clean).strip()
    elif intent in ("google_search", "youtube_search", "wikipedia"):
        slots["query"] = re.sub(
            r"\b(search|find|look up|watch|play|on|from|about|google|youtube|wikipedia|wiki)\b",
            " ",
            clean,
        )
        slots["query"] = re.sub(r"\s+", " ", slots["query"]).strip()
    elif intent == "calculate":
        slots["expr"] = re.sub(r"\b(calculate|compute|solve|what is|evaluate)\b", "", clean).strip()
    elif intent == "remember_set":
        note = re.sub(r"^(?:remember(?:\s+that)?|remind\s+me(?:\s+that|\s+to)?|save\s+(?:a\s+)?note)\s*", "", clean)
        slots["note"] = note.strip() or raw.strip()
    elif intent == "alarm":
        m = re.search(r"(\d{1,2}(?:(?:\s*:\s*|\s+and\s+|\s+)\d{1,2})?(?:(?:\s*:\s*|\s+and\s+|\s+)\d{1,2})?\s*(?:a\.?m\.?|p\.?m\.?)?)", clean)
        if m:
            slots["time"] = m.group(1).strip()
    return slots


def parse(raw: str, min_confidence: float = 0.26) -> IntentResult:
    """Classify a human speech utterance into an IntentResult with extracted slots."""
    clean = normalize(raw)
    if not clean or clean == "none":
        return IntentResult("unknown", 0.0, raw, clean)

    feats = _features(clean)
    q_vec = {t: c * _IDF.get(t, 1.0) for t, c in feats.items()}
    q_norm = math.hypot(*q_vec.values()) or 1.0
    q_unit = {t: w / q_norm for t, w in q_vec.items()}

    best_intent, best_score = "unknown", 0.0
    for intent, doc_vecs in _INDEX.items():
        sim = max(sum(q_unit[t] * d[t] for t in q_unit.keys() & d.keys()) for d in doc_vecs)
        hint_bonus = 0.28 if any(h in clean for h in _DIRECT_HINTS.get(intent, ())) else 0.0
        score = min(1.0, sim + hint_bonus)
        if score > best_score:
            best_intent, best_score = intent, score

    if best_score < min_confidence:
        return IntentResult("unknown", best_score, raw, clean)
    return IntentResult(best_intent, round(best_score, 3), raw, clean, _extract_slots(best_intent, clean, raw))

