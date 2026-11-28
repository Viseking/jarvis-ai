"""Application launching, closing, media controls, volume, and camera utilities."""

from __future__ import annotations

import subprocess
import time
import webbrowser

import pyautogui

from jarvis.config import SCREENSHOT_FILE
from jarvis.io import speak

APP_MAP = {
    "command prompt": "cmd",
    "commandprompt": "cmd",
    "cmd": "cmd",
    "paint": "mspaint",
    "word": "winword",
    "excel": "excel",
    "chrome": "chrome",
    "vscode": "code",
    "vs code": "code",
    "code": "code",
    "powerpoint": "powerpnt",
    "notepad": "notepad",
    "calculator": "calc",
}
_WEB_TLDS = (".com", ".co.in", ".org", ".net", ".io", ".ai", ".in", ".edu", ".gov")


def open_target(target: str) -> None:
    """Open a website URL, known app, or fall back to Windows Start search."""
    cleaned = target.strip().lower()
    if not cleaned:
        speak("What should I open, sir?")
        return
    speak("Launching, sir.")
    if any(tld in cleaned for tld in _WEB_TLDS):
        host = cleaned.replace(" ", "")
        url = host if host.startswith("http") else f"https://www.{host.removeprefix('www.')}"
        webbrowser.open(url)
        return
    for name, proc in APP_MAP.items():
        if name in cleaned:
            subprocess.Popen(proc, shell=True)
            return
    pyautogui.press("super")
    time.sleep(0.4)
    pyautogui.typewrite(cleaned, interval=0.03)
    time.sleep(1.0)
    pyautogui.press("enter")


def close_target(target: str = "", tabs: int | None = None) -> None:
    """Close N browser tabs or terminate a known application."""
    speak("Closing, sir.")
    if tabs:
        for _ in range(max(1, min(tabs, 20))):
            pyautogui.hotkey("ctrl", "w")
            time.sleep(0.3)
        speak(f"Closed {tabs} tab{'s' if tabs != 1 else ''}.")
        return
    cleaned = target.strip().lower()
    for name, proc in APP_MAP.items():
        if name in cleaned:
            subprocess.run(
                ["taskkill", "/f", "/im", f"{proc}.exe"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return
    pyautogui.hotkey("alt", "f4")


def adjust_volume(direction: str, steps: int = 5) -> None:
    """Increase or decrease Windows system volume."""
    key = "volumeup" if direction == "up" else "volumedown"
    speak(f"Turning volume {direction}, sir.")
    pyautogui.press(key, presses=steps, interval=0.05)


def media_control(action: str) -> None:
    """Toggle media playback or mute."""
    mapping = {"pause": ("k", "Video paused."), "play": ("k", "Video playing."), "mute": ("m", "Audio muted.")}
    key, msg = mapping[action]
    pyautogui.press(key)
    speak(msg)


def take_screenshot() -> None:
    """Capture and save a screenshot inside the data folder."""
    SCREENSHOT_FILE.parent.mkdir(parents=True, exist_ok=True)
    pyautogui.screenshot().save(str(SCREENSHOT_FILE))
    speak(f"Screenshot saved to {SCREENSHOT_FILE.name}.")


def take_photo() -> None:
    """Open Windows Camera and trigger a capture."""
    pyautogui.press("super")
    time.sleep(0.4)
    pyautogui.typewrite("camera", interval=0.04)
    pyautogui.press("enter")
    time.sleep(2.0)
    speak("Smile!")
    pyautogui.press("enter")

