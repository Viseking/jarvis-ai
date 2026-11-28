"""Dispatch NLP IntentResult objects to Jarvis feature handlers."""

from __future__ import annotations

from typing import Callable

from jarvis.features import apps, fun, info, productivity, search, tools
from jarvis.io import speak
from jarvis.nlp import IntentResult

Handler = Callable[[IntentResult], str | None]

_HANDLERS: dict[str, Handler] = {
    "sleep": lambda _: (speak("Ok sir, you can call me anytime."), "sleep")[1],
    "exit": lambda _: (speak("Going to sleep, sir."), "exit")[1],
    "greeting": lambda _: speak("Hello sir, how are you?"),
    "how_are_you": lambda _: speak("Perfect, sir. Ready to help."),
    "user_fine": lambda _: speak("That's great, sir."),
    "thanks": lambda _: speak("You are welcome, sir."),
    "time": lambda _: info.tell_time(),
    "weather": lambda r: info.get_weather(r.slots.get("city")),
    "news": lambda r: info.read_news(r.slots.get("category")),
    "ipl_score": lambda _: info.ipl_score(),
    "internet_speed": lambda _: info.internet_speed(),
    "google_search": lambda r: search.search_google(r.slots.get("query", r.text)),
    "youtube_search": lambda r: search.search_youtube(r.slots.get("query", r.text)),
    "wikipedia": lambda r: search.search_wikipedia(r.slots.get("query", r.text)),
    "open_app": lambda r: apps.open_target(r.slots.get("target", r.text)),
    "close_app": lambda r: apps.close_target(r.slots.get("target", ""), r.slots.get("tabs")),
    "translate": lambda r: tools.translate_text(r.slots.get("query", r.text), r.slots.get("lang")),
    "calculate": lambda r: tools.calculate(r.slots.get("expr", r.text)),
    "whatsapp": lambda _: tools.send_whatsapp(),
    "alarm": lambda r: productivity.set_alarm(r.slots.get("time")),
    "schedule_add": lambda _: productivity.schedule_day(),
    "schedule_show": lambda _: productivity.show_schedule(),
    "remember_set": lambda r: productivity.remember(r.slots.get("note", r.text)),
    "remember_get": lambda _: productivity.recall_memory(),
    "focus_mode": lambda _: productivity.start_focus_mode(),
    "focus_graph": lambda _: productivity.focus_graph(),
    "screenshot": lambda _: apps.take_screenshot(),
    "photo": lambda _: apps.take_photo(),
    "volume_up": lambda _: apps.adjust_volume("up"),
    "volume_down": lambda _: apps.adjust_volume("down"),
    "media_pause": lambda _: apps.media_control("pause"),
    "media_play": lambda _: apps.media_control("play"),
    "media_mute": lambda _: apps.media_control("mute"),
    "music": lambda _: fun.play_music(),
    "game": lambda _: fun.play_rps(),
    "change_password": lambda _: productivity.change_password(),
    "shutdown": lambda _: productivity.shutdown_system(),
}


def dispatch(result: IntentResult) -> str:
    """Execute the matched intent handler; returns 'continue', 'sleep', or 'exit'."""
    handler = _HANDLERS.get(result.intent)
    if handler is None:
        return "continue"
    outcome = handler(result)
    return outcome if outcome in ("sleep", "exit") else "continue"

