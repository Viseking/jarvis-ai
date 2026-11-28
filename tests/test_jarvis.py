"""Unit and mocked integration tests for Jarvis AI."""

from __future__ import annotations

import datetime
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from jarvis import nlp, router
from jarvis.features import apps, fun, info, productivity, search, tools


def _mock_resp(json_data=None, text="", status_code=200, chunks=()):
    resp = MagicMock()
    resp.status_code = status_code
    resp.ok = 200 <= status_code < 300
    resp.text = text
    resp.json.return_value = json_data
    resp.iter_content.return_value = iter(chunks)
    resp.raise_for_status.return_value = None
    return resp


class TestNLP(unittest.TestCase):
    def test_wake_greeting_and_lifecycle(self) -> None:
        self.assertEqual(nlp.parse("Hey Jarvis, please wake up").intent, "wake")
        self.assertEqual(nlp.parse("Good morning Jarvis").intent, "greeting")
        self.assertEqual(nlp.parse("go to sleep").intent, "sleep")
        self.assertEqual(nlp.parse("finally sleep").intent, "exit")

    def test_natural_variations_and_typos(self) -> None:
        self.assertEqual(nlp.parse("What's the time right now?").intent, "time")
        self.assertEqual(nlp.parse("Could you tell me the curent time").intent, "time")
        self.assertEqual(nlp.parse("turn up the volume please").intent, "volume_up")
        self.assertEqual(nlp.parse("make it quieter").intent, "volume_down")
        self.assertEqual(nlp.parse("check my wifi speed").intent, "internet_speed")
        self.assertEqual(nlp.parse("take a screen shot").intent, "screenshot")
        self.assertEqual(nlp.parse("wake me up at 7 am").intent, "alarm")

    def test_slot_extraction(self) -> None:
        wx = nlp.parse("Jarvis what is the wether in Mumbai")
        self.assertEqual(wx.intent, "weather")
        self.assertEqual(wx.slots.get("city"), "mumbai")

        tr1 = nlp.parse("please translate good morning to hindi")
        self.assertEqual(tr1.intent, "translate")
        self.assertEqual(tr1.slots, {"query": "good morning", "lang": "hindi"})

        tr2 = nlp.parse("how do you say good morning in french")
        self.assertEqual(tr2.intent, "translate")
        self.assertEqual(tr2.slots, {"query": "good morning", "lang": "french"})

        cl = nlp.parse("close three tabs")
        self.assertEqual(cl.intent, "close_app")
        self.assertEqual(cl.slots.get("tabs"), 3)

        nw = nlp.parse("tell me latest tech news")
        self.assertEqual(nw.intent, "news")
        self.assertEqual(nw.slots.get("category"), "technology")

        rem = nlp.parse("Jarvis remind me to buy milk")
        self.assertEqual(rem.intent, "remember_set")
        self.assertEqual(rem.slots.get("note"), "buy milk")

    def test_unknown_gibberish_rejected(self) -> None:
        self.assertEqual(nlp.parse("asdfghjkl qwerty zzz").intent, "unknown")
        self.assertEqual(nlp.parse("none").intent, "unknown")


class TestApps(unittest.TestCase):
    def test_open_target_preserves_domains_starting_with_w(self) -> None:
        with patch("jarvis.features.apps.speak"), patch("jarvis.features.apps.webbrowser.open") as wb:
            apps.open_target("wikipedia.org")
            wb.assert_called_once_with("https://www.wikipedia.org")
            wb.reset_mock()
            apps.open_target("www.whatsapp.com")
            wb.assert_called_once_with("https://www.whatsapp.com")

    def test_close_tabs_and_app(self) -> None:
        with patch("jarvis.features.apps.speak"), patch("jarvis.features.apps.time.sleep"), \
             patch("jarvis.features.apps.pyautogui.hotkey") as hk:
            apps.close_target(tabs=3)
            self.assertEqual(hk.call_count, 3)

        with patch("jarvis.features.apps.speak"), patch("jarvis.features.apps.subprocess.run") as sr:
            apps.close_target("chrome")
            sr.assert_called_once()
            self.assertIn("chrome.exe", sr.call_args.args[0])

    def test_volume_and_media(self) -> None:
        with patch("jarvis.features.apps.speak"), patch("jarvis.features.apps.pyautogui.press") as pr:
            apps.adjust_volume("up", steps=3)
            pr.assert_called_once_with("volumeup", presses=3, interval=0.05)
            pr.reset_mock()
            apps.media_control("mute")
            pr.assert_called_once_with("m")


class TestInfoSearchAndTools(unittest.TestCase):
    def test_weather_and_news_and_speed(self) -> None:
        geo = _mock_resp(json_data={"results": [{"name": "Pune", "latitude": 18.52, "longitude": 73.85}]})
        wx = _mock_resp(json_data={"current": {"temperature_2m": 28.5, "apparent_temperature": 29.0, "wind_speed_10m": 11.2}})
        with patch("jarvis.features.info.requests.get", side_effect=[geo, wx]), \
             patch("jarvis.features.info.speak") as spk:
            info.get_weather("Pune")
            self.assertIn("Pune", spk.call_args.args[0])
            self.assertIn("28.5", spk.call_args.args[0])

        rss = "<rss><channel><item><title>AI News</title><link>https://example.com</link></item></channel></rss>"
        with patch("jarvis.features.info.requests.get", return_value=_mock_resp(text=rss)), \
             patch("jarvis.features.info.speak") as spk, \
             patch("builtins.input", return_value="2"):
            info.read_news("technology")
            spoken = " ".join(c.args[0] for c in spk.call_args_list)
            self.assertIn("AI News", spoken)

        with patch("jarvis.features.info.requests.get", return_value=_mock_resp(chunks=[b"x" * 100000])), \
             patch("jarvis.features.info.speak") as spk:
            info.internet_speed()
            self.assertIn("megabits per second", spk.call_args_list[-1].args[0])

    def test_search_google_youtube_wikipedia(self) -> None:
        wiki_json = {"extract": "Python is a language. It is popular. Extra sentence."}
        with patch("jarvis.features.search.requests.get", return_value=_mock_resp(json_data=wiki_json)), \
             patch("jarvis.features.search.webbrowser.open") as wb, \
             patch("jarvis.features.search.speak") as spk:
            search.search_google("python")
            wb.assert_called_once_with("https://www.google.com/search?q=python")
            self.assertIn("Python is a language.", spk.call_args_list[-1].args[0])

        with patch("jarvis.features.search.requests.get", return_value=_mock_resp(text='"videoId":"dQw4w9WgXcQ"')), \
             patch("jarvis.features.search.webbrowser.open") as wb, \
             patch("jarvis.features.search.speak"):
            search.search_youtube("never gonna give you up")
            wb.assert_called_once_with("https://www.youtube.com/watch?v=dQw4w9WgXcQ")

    def test_calculate_and_translate(self) -> None:
        with patch("jarvis.features.tools.speak"):
            self.assertEqual(tools.calculate("25 plus 17"), 42)
            self.assertEqual(tools.calculate("12 times 8 minus 6"), 90)
            self.assertEqual(tools.calculate("square root of 144"), 12)
            self.assertEqual(tools.calculate("25 percent of 200"), 50)
            self.assertIsNone(tools.calculate("__import__('os').system('echo hi')"))

        with patch("jarvis.features.tools.requests.get", return_value=_mock_resp(json_data=[[("नमस्ते", "hello")]])), \
             patch("jarvis.features.tools.speak") as spk:
            res = tools.translate_text("hello", "hindi")
            self.assertEqual(res, "नमस्ते")
            spk.assert_called_once_with("नमस्ते")


class TestProductivityFunAndRouter(unittest.TestCase):
    def test_time_focus_and_remember(self) -> None:
        self.assertEqual(productivity._parse_time_str("10 and 10 and 10"), datetime.time(10, 10, 10))
        self.assertEqual(productivity._parse_time_str("7:30 pm"), datetime.time(19, 30, 0))
        start = datetime.datetime(2026, 11, 28, 9, 50)
        self.assertEqual(productivity._compute_focus_minutes(start, "10:10")[1], 20.0)

        tmp_focus = Path("data/_test_focus.txt")
        tmp_rem = Path("data/_test_remember.txt")
        tmp_focus.write_text("0, 15.5, ", encoding="utf-8")
        try:
            with patch.object(productivity, "FOCUS_FILE", tmp_focus):
                self.assertEqual(productivity._read_focus_values(), [0.0, 15.5])
            with patch.object(productivity, "REMEMBER_FILE", tmp_rem), patch("jarvis.features.productivity.speak") as spk:
                productivity.remember("buy coffee")
                productivity.recall_memory()
                self.assertIn("buy coffee", spk.call_args_list[-1].args[0])
        finally:
            tmp_focus.unlink(missing_ok=True)
            tmp_rem.unlink(missing_ok=True)

    def test_rps_game(self) -> None:
        with patch("jarvis.features.fun.speak") as spk, \
             patch("jarvis.features.fun.take_command", side_effect=["invalid", "rock", "paper", "scissors", "rock", "paper"]), \
             patch("jarvis.features.fun.random.choice", return_value="rock"):
            fun.play_rps()
            self.assertIn("Final score: You 2, Jarvis 1.", spk.call_args_list[-1].args[0])

    def test_dispatch_and_cli_smoke(self) -> None:
        with patch("jarvis.router.speak"):
            self.assertEqual(router.dispatch(nlp.parse("go to sleep")), "sleep")
            self.assertEqual(router.dispatch(nlp.parse("finally sleep")), "exit")
            self.assertEqual(router.dispatch(nlp.parse("hello jarvis")), "continue")
            self.assertEqual(router.dispatch(nlp.parse("unknown xyz")), "continue")

        proc = subprocess.run(
            [sys.executable, "main.py", "--text", "--no-intro"],
            input="boss\nwake up\nwhat is 6 times 7\ntell me the time\ngo to sleep\nfinally sleep\n",
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("WELCOME SIR!", proc.stdout)
        self.assertIn("42", proc.stdout)


if __name__ == "__main__":
    unittest.main()
