"""Shared speech synthesis, speech recognition, audio, and notification I/O."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

TEXT_MODE = False


@lru_cache(maxsize=1)
def _tts_engine():
    """Initialize pyttsx3 once; return None if unavailable."""
    try:
        import pyttsx3

        engine = pyttsx3.init("sapi5")
        voices = engine.getProperty("voices")
        if voices:
            engine.setProperty("voice", voices[0].id)
        engine.setProperty("rate", 175)
        return engine
    except Exception:
        return None


def speak(text: str) -> None:
    """Print and speak text via SAPI5 TTS."""
    print(f"Jarvis: {text}")
    engine = _tts_engine()
    if engine is not None:
        try:
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass


def play_sound(path: Path) -> None:
    """Play an audio file via pygame.mixer if available."""
    if not path.exists():
        return
    try:
        from pygame import mixer

        if not mixer.get_init():
            mixer.init()
        mixer.music.load(str(path))
        mixer.music.play()
    except Exception:
        pass


def notify(title: str, message: str, timeout: int = 12) -> None:
    """Show a desktop notification with console fallback."""
    try:
        from plyer import notification

        notification.notify(title=title, message=message[:250], timeout=timeout)
    except Exception:
        print(f"[{title}] {message}")


def _read_text_input(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        return "finally sleep"


def take_command(phrase_limit: int | None = 6) -> str:
    """Capture speech via Google STT, falling back to keyboard input when needed."""
    if TEXT_MODE:
        return _read_text_input("You: ")
    try:
        import speech_recognition as sr

        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            print("Listening...")
            recognizer.pause_threshold = 0.8
            recognizer.energy_threshold = 300
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=phrase_limit)
        print("Understanding...")
        query = recognizer.recognize_google(audio, language="en-in")
        print(f"You Said: {query}")
        return query
    except (ImportError, OSError, AttributeError):
        return _read_text_input("Mic unavailable — type command: ")
    except Exception:
        print("Say that again...")
        return "none"

