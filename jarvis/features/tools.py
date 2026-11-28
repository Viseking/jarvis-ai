"""Calculator, language translator, and WhatsApp messaging utilities."""

from __future__ import annotations

import ast
import math
import operator
import re
import webbrowser
from urllib.parse import quote_plus

import requests

from jarvis.config import REQUEST_HEADERS, WOLFRAM_APP_ID
from jarvis.io import speak

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_MATH_FUNCS = {
    "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "log": math.log10, "ln": math.log, "abs": abs, "round": round, "pow": pow,
}
_MATH_CONSTS = {"pi": math.pi, "e": math.e}

_LANG_CODES = {
    "english": "en", "hindi": "hi", "spanish": "es", "french": "fr", "german": "de",
    "italian": "it", "portuguese": "pt", "russian": "ru", "japanese": "ja",
    "korean": "ko", "chinese": "zh-CN", "arabic": "ar", "marathi": "mr",
    "tamil": "ta", "telugu": "te", "bengali": "bn", "gujarati": "gu", "urdu": "ur",
}


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id in _MATH_CONSTS:
        return _MATH_CONSTS[node.id]
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        return _BIN_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _MATH_FUNCS:
        return float(_MATH_FUNCS[node.func.id](*(_eval_node(a) for a in node.args)))
    raise ValueError("Unsupported expression")


def _normalize_math(expr: str) -> str:
    s = expr.lower()
    s = re.sub(r"(\d+(?:\.\d+)?)\s*percent\s+of\s+(\d+(?:\.\d+)?)", r"(\1/100)*\2", s)
    s = re.sub(r"square\s+root\s+of\s+([\d.]+)", r"sqrt(\1)", s)
    for phrase, sym in (
        ("multiplied by", "*"), ("multiply by", "*"), ("multiply", "*"), ("times", "*"),
        ("into", "*"), ("divided by", "/"), ("divide by", "/"), ("divide", "/"),
        ("to the power of", "**"), ("power", "**"), ("plus", "+"), ("add", "+"),
        ("minus", "-"), ("subtract", "-"), ("modulo", "%"), ("mod", "%"), ("x", "*"),
    ):
        s = re.sub(rf"\b{re.escape(phrase)}\b", f" {sym} ", s)
    return re.sub(r"\s+", "", s)


def calculate(expr: str) -> float | str | None:
    """Evaluate spoken or typed math safely via AST, with optional WolframAlpha fallback."""
    normalized = _normalize_math(expr)
    try:
        value = _eval_node(ast.parse(normalized, mode="eval"))
        result: float | int = int(value) if value.is_integer() else round(value, 6)
        speak(f"The answer is {result}.")
        return result
    except Exception:
        if WOLFRAM_APP_ID:
            try:
                r = requests.get(
                    "https://api.wolframalpha.com/v1/result",
                    params={"appid": WOLFRAM_APP_ID, "i": expr},
                    timeout=6,
                )
                if r.ok:
                    speak(r.text)
                    return r.text
            except Exception:
                pass
        speak("Sorry sir, I could not calculate that expression.")
        return None


def translate_text(text: str, dest_lang: str | None = None) -> str | None:
    """Translate text via Google Translate HTTP endpoint and speak the result."""
    phrase = text.strip()
    if not phrase:
        phrase = input("Text to translate: ").strip()
    lang_raw = (dest_lang or input("Target language (e.g. hindi, fr, es): ")).strip().lower()
    lang_code = _LANG_CODES.get(lang_raw, lang_raw or "en")

    try:
        resp = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": "auto", "tl": lang_code, "dt": "t", "q": phrase},
            headers=REQUEST_HEADERS,
            timeout=6,
        )
        resp.raise_for_status()
        translated = "".join(part[0] for part in resp.json()[0] if part and part[0])
        speak(translated)
        return translated
    except Exception:
        speak("Sorry sir, I could not translate that right now.")
        return None


def send_whatsapp() -> None:
    """Open WhatsApp Web pre-filled with recipient phone number and message."""
    speak("Please enter the recipient phone number with country code.")
    phone = input("Phone (e.g. +919876543210): ").strip().replace(" ", "")
    if not phone:
        speak("No phone number provided.")
        return
    speak("What is the message?")
    message = input("Message: ").strip()
    if not message:
        speak("No message provided.")
        return
    webbrowser.open(f"https://web.whatsapp.com/send?phone={quote_plus(phone)}&text={quote_plus(message)}")
    speak("Opening WhatsApp Web with your message.")

