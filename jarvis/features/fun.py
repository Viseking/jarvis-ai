"""Intro animation, greeting, music playback, and Rock-Paper-Scissors game."""

from __future__ import annotations

import datetime
import random
import time
import webbrowser

from jarvis.config import INTRO_GIF, STARTUP_SOUND
from jarvis.io import play_sound, speak, take_command

_SONGS = (
    "https://youtu.be/ElZfdU54Cp8",
    "https://youtu.be/dQw4w9WgXcQ",
    "https://youtu.be/5qap5aO4i9A",
)


def play_intro() -> None:
    """Display startup GIF and audio without running at import time."""
    if not INTRO_GIF.exists():
        return
    try:
        from tkinter import Label, Tk
        from PIL import Image, ImageSequence, ImageTk

        root = Tk()
        root.geometry("1000x500")
        root.lift()
        root.attributes("-topmost", True)
        lbl = Label(root)
        lbl.place(x=0, y=0)
        play_sound(STARTUP_SOUND)
        with Image.open(INTRO_GIF) as gif:
            for frame in ImageSequence.Iterator(gif):
                photo = ImageTk.PhotoImage(frame.resize((1000, 500)))
                lbl.config(image=photo)
                lbl.image = photo
                root.update()
                time.sleep(0.04)
        root.destroy()
    except Exception:
        pass


def greet_me() -> None:
    """Speak a time-of-day greeting."""
    hour = datetime.datetime.now().hour
    period = "Morning" if hour < 12 else "Afternoon" if hour < 18 else "Evening"
    speak(f"Good {period}, sir! Please tell me, how can I help you?")


def play_music() -> None:
    """Open a random curated music track."""
    speak("Playing your favourite songs, sir.")
    webbrowser.open(random.choice(_SONGS))


def play_rps() -> None:
    """Play 5 rounds of Rock-Paper-Scissors by voice or text."""
    speak("Let's play Rock Paper Scissors!")
    choices = ("rock", "paper", "scissors")
    wins_against = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
    me, com, rounds = 0, 0, 0

    while rounds < 5:
        move = take_command(phrase_limit=3).lower().strip()
        if move == "scissor":
            move = "scissors"
        if move not in choices:
            speak("Please say rock, paper, or scissors.")
            continue
        bot = random.choice(choices)
        speak(bot)
        if move != bot:
            if wins_against[move] == bot:
                me += 1
            else:
                com += 1
        print(f"Score -> You: {me} | Jarvis: {com}")
        rounds += 1

    speak(f"Final score: You {me}, Jarvis {com}.")

