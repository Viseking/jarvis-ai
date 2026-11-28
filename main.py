"""Entry point for the Jarvis AI voice assistant."""

from __future__ import annotations

import argparse

from jarvis import io, nlp, router
from jarvis.config import PASSWORD_FILE
from jarvis.features.fun import greet_me, play_intro


def _verify_password(max_attempts: int = 3) -> bool:
    expected = PASSWORD_FILE.read_text(encoding="utf-8").strip() if PASSWORD_FILE.exists() else "boss"
    for attempt in range(max_attempts):
        try:
            entered = input("Enter Password to open Jarvis: ").strip()
        except (EOFError, KeyboardInterrupt):
            return False
        if entered == expected:
            print("WELCOME SIR! Say [wake up] to load me up.")
            return True
        if attempt < max_attempts - 1:
            print("Try again.")
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Jarvis AI Voice Assistant")
    parser.add_argument("--text", action="store_true", help="Use keyboard input instead of microphone")
    parser.add_argument("--no-intro", action="store_true", help="Skip startup GIF animation")
    args = parser.parse_args()
    io.TEXT_MODE = args.text

    if not _verify_password():
        return
    if not args.no_intro:
        play_intro()

    while True:
        wake = nlp.parse(io.take_command())
        if wake.intent == "exit":
            break
        if wake.intent != "wake":
            continue

        greet_me()
        while True:
            cmd = nlp.parse(io.take_command())
            if cmd.intent == "unknown":
                continue
            outcome = router.dispatch(cmd)
            if outcome == "sleep":
                break
            if outcome == "exit":
                return


if __name__ == "__main__":
    main()

