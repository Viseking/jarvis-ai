"""Alarm, daily schedule, memory notes, focus mode, password, and system shutdown."""

from __future__ import annotations

import argparse
import ctypes
import datetime
import os
import re
import sys
import threading
import time

from jarvis.config import ALARM_FILE, ALARM_SOUND, BLOCKED_SITES, FOCUS_FILE, HOSTS_PATH, NOTIFICATION_SOUND, PASSWORD_FILE, REMEMBER_FILE, TASKS_FILE
from jarvis.io import notify, play_sound, speak, take_command


def _parse_time_str(raw: str) -> datetime.time | None:
    cleaned = raw.lower().replace(" and ", ":").replace(".", ":").strip()
    m = re.search(r"(\d{1,2})(?::(\d{1,2}))?(?::(\d{1,2}))?\s*(am|pm)?", cleaned)
    if not m:
        return None
    hour, minute, sec = int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0)
    meridiem = m.group(4)
    if meridiem == "pm" and hour < 12:
        hour += 12
    elif meridiem == "am" and hour == 12:
        hour = 0
    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= sec <= 59):
        return None
    return datetime.time(hour, minute, sec)


def set_alarm(time_str: str | None = None) -> None:
    """Schedule a non-blocking background alarm thread."""
    raw = time_str or input("Enter alarm time (e.g. 07:30 or 10:10:00): ").strip()
    target = _parse_time_str(raw)
    if target is None:
        speak("Invalid alarm time format, sir.")
        return
    ALARM_FILE.parent.mkdir(parents=True, exist_ok=True)
    ALARM_FILE.write_text(target.strftime("%H:%M:%S"), encoding="utf-8")

    def _wait_and_ring() -> None:
        now = datetime.datetime.now()
        due = datetime.datetime.combine(now.date(), target)
        if due <= now:
            due += datetime.timedelta(days=1)
        while datetime.datetime.now() < due:
            time.sleep(1)
        play_sound(ALARM_SOUND)
        speak("Alarm ringing, sir!")
        ALARM_FILE.write_text("", encoding="utf-8")

    threading.Thread(target=_wait_and_ring, daemon=True).start()
    speak(f"Alarm set for {target.strftime('%I:%M %p')}.")


def schedule_day() -> None:
    """Add tasks to the daily schedule file."""
    speak("Do you want to clear old tasks? Please say yes or no.")
    ans = take_command().lower()
    TASKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if "yes" in ans:
        TASKS_FILE.write_text("", encoding="utf-8")
    existing = [ln for ln in TASKS_FILE.read_text(encoding="utf-8").splitlines() if ln.strip()] if TASKS_FILE.exists() else []
    try:
        count = int(input("Number of tasks to add: ").strip())
    except ValueError:
        speak("Invalid number of tasks.")
        return
    with TASKS_FILE.open("a", encoding="utf-8") as fh:
        for idx in range(len(existing), len(existing) + max(0, count)):
            task = input(f"Task {idx + 1}: ").strip()
            if task:
                fh.write(f"{idx}. {task}\n")
    speak("Your schedule has been updated.")


def show_schedule() -> None:
    """Display and notify the saved daily schedule."""
    content = TASKS_FILE.read_text(encoding="utf-8").strip() if TASKS_FILE.exists() else ""
    if not content:
        speak("Your schedule is empty, sir.")
        return
    play_sound(NOTIFICATION_SOUND)
    notify("My Schedule", content)
    print(content)
    speak("Here is your schedule.")


def remember(note: str) -> None:
    """Append a note to Remember.txt."""
    text = note.strip()
    if not text:
        speak("What should I remember, sir?")
        return
    REMEMBER_FILE.parent.mkdir(parents=True, exist_ok=True)
    with REMEMBER_FILE.open("a", encoding="utf-8") as fh:
        fh.write(f"{text}\n")
    speak(f"I will remember that {text}.")


def recall_memory() -> None:
    """Read back remembered notes."""
    content = REMEMBER_FILE.read_text(encoding="utf-8").strip() if REMEMBER_FILE.exists() else ""
    if not content:
        speak("I do not have any saved notes yet.")
        return
    speak(f"You asked me to remember: {content}")


def _is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _compute_focus_minutes(start: datetime.datetime, stop_time_str: str) -> tuple[datetime.datetime, float] | None:
    parsed = _parse_time_str(stop_time_str)
    if parsed is None:
        return None
    stop_dt = datetime.datetime.combine(start.date(), parsed)
    if stop_dt <= start:
        stop_dt += datetime.timedelta(days=1)
    return stop_dt, round((stop_dt - start).total_seconds() / 60.0, 2)


def run_focus_session(stop_time_str: str) -> None:
    """Block distracting websites in hosts until stop_time_str (requires Admin)."""
    now = datetime.datetime.now()
    parsed = _compute_focus_minutes(now, stop_time_str)
    if parsed is None:
        print("Invalid time format. Use HH:MM.")
        return
    stop_dt, focus_mins = parsed

    content = HOSTS_PATH.read_text(encoding="utf-8")
    with HOSTS_PATH.open("a", encoding="utf-8") as fh:
        for site in BLOCKED_SITES:
            if site not in content:
                fh.write(f"\n127.0.0.1 {site}")
    print(f"Focus mode ON until {stop_dt.strftime('%H:%M')} ({focus_mins} mins).")

    while datetime.datetime.now() < stop_dt:
        time.sleep(15)

    lines = HOSTS_PATH.read_text(encoding="utf-8").splitlines(keepends=True)
    cleaned = [ln for ln in lines if not any(site in ln for site in BLOCKED_SITES)]
    HOSTS_PATH.write_text("".join(cleaned), encoding="utf-8")

    FOCUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    existing = FOCUS_FILE.read_text(encoding="utf-8").strip().rstrip(",") if FOCUS_FILE.exists() else ""
    updated = f"{existing},{focus_mins}" if existing else str(focus_mins)
    FOCUS_FILE.write_text(updated, encoding="utf-8")
    print("Focus mode complete. Websites unblocked!")


def start_focus_mode() -> None:
    """Confirm and launch Focus Mode, elevating via UAC if needed."""
    if input("Enter focus mode? [1=YES / 2=NO]: ").strip() != "1":
        return
    stop_time = input("Enter stop time [HH:MM]: ").strip()
    if _compute_focus_minutes(datetime.datetime.now(), stop_time) is None:
        speak("Invalid time format, sir.")
        return
    speak("Entering focus mode.")
    if _is_admin():
        run_focus_session(stop_time)
    else:
        params = f'-m jarvis.features.productivity --focus "{stop_time}"'
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)


def _read_focus_values() -> list[float]:
    if not FOCUS_FILE.exists():
        return []
    raw = FOCUS_FILE.read_text(encoding="utf-8")
    return [float(tok.strip()) for tok in raw.split(",") if tok.strip()]


def focus_graph() -> None:
    """Plot recorded focus session durations."""
    values = _read_focus_values()
    if not values:
        speak("No focus session data recorded yet.")
        return
    import matplotlib.pyplot as plt

    plt.plot(range(len(values)), values, color="red", marker="o")
    plt.title("YOUR FOCUSED TIME (Minutes)", fontsize=14)
    plt.xlabel("Sessions", fontsize=12)
    plt.ylabel("Minutes", fontsize=12)
    plt.grid(True)
    plt.show()


def change_password() -> None:
    """Update the stored startup password."""
    speak("What is the new password?")
    new_pw = input("Enter new password: ").strip()
    if not new_pw:
        speak("Password unchanged.")
        return
    PASSWORD_FILE.parent.mkdir(parents=True, exist_ok=True)
    PASSWORD_FILE.write_text(new_pw, encoding="utf-8")
    speak("Done sir. Password updated.")


def shutdown_system() -> None:
    """Ask confirmation before shutting down Windows."""
    speak("Are you sure you want to shut down?")
    if input("Shut down computer? (yes/no): ").strip().lower() == "yes":
        os.system("shutdown /s /t 1")
    else:
        speak("Shutdown cancelled.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--focus", help="Stop time HH:MM for elevated focus mode")
    args = parser.parse_args()
    if args.focus:
        run_focus_session(args.focus)

