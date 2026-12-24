"""The words of the screens, and the way each language writes a date, an hour or a temperature."""

from __future__ import annotations

import json
from datetime import date, datetime
from functools import lru_cache
from typing import Any
from unicodedata import normalize

from .canvas import ASSETS

FALLBACK = "en"
# The countries that count the hours by twelve.
TWELVE_HOURS = {"US", "CA", "AU", "NZ", "PH"}
CONDITIONS = {
    "clear-night": "Clear night",
    "cloudy": "Cloudy",
    "exceptional": "Exceptional",
    "fog": "Fog",
    "hail": "Hail",
    "lightning": "Lightning",
    "lightning-rainy": "Thunderstorm",
    "partlycloudy": "Partly cloudy",
    "pouring": "Pouring",
    "rainy": "Rainy",
    "snowy": "Snowy",
    "snowy-rainy": "Sleet",
    "sunny": "Sunny",
    "windy": "Windy",
    "windy-variant": "Windy, cloudy",
}


@lru_cache(maxsize=4)
def _load(language: str) -> dict[str, Any]:
    return json.loads((ASSETS / "words" / f"{language}.json").read_text(encoding="utf-8"))


def pick_language(wanted: str) -> str:
    """The file of a language: itself, its base, else English."""
    for name in (wanted, wanted.split("-")[0]):
        if (ASSETS / "words" / f"{name}.json").is_file():
            return name
    return FALLBACK


class Words:
    """A language."""

    def __init__(self, language: str = FALLBACK, country: str = "", conditions: dict[str, str] | None = None) -> None:
        """Read the words of a language."""
        self.language = pick_language(language)
        self._words = _load(self.language)
        self._twelve = self.language == "en" and country in TWELVE_HOURS
        self._conditions = {**CONDITIONS, **(conditions or {})}

    def __call__(self, key: str, value: str = "") -> str:
        """A text, with its value."""
        return self._words["texts"][key].replace("{v}", value)

    @staticmethod
    def sentence(text: str) -> str:
        """A text with a capital at its beginning."""
        return text[:1].upper() + text[1:]

    def pair(self, name: str, value: str) -> str:
        """A name and its value: « Tomorrow: snowy »."""
        return f"{self.sentence(name)}{' : ' if self.language == 'fr' else ': '}{value}"

    def capitals(self, text: str) -> str:
        """A text in capitals, without the accents Greek drops there."""
        if self.language == "el":
            text = normalize("NFC", "".join(letter for letter in normalize("NFD", text) if letter != "\u0301"))
        return text.upper()

    def condition(self, key: str) -> str:
        """The name of a weather condition."""
        return self._conditions.get(key, "")

    def time(self, at: datetime) -> str:
        """An hour: 9:30, 9 h 30, 9:30 AM."""
        if self._twelve:
            return f"{at.hour % 12 or 12}:{at.minute:02d} {'AM' if at.hour < 12 else 'PM'}"
        if self.language == "fr":
            return f"{at.hour} h {at.minute:02d}" if at.minute else f"{at.hour} h"
        return f"{at.hour}:{at.minute:02d}"

    def hour(self, at: datetime) -> str:
        """A round hour, for the forecasts."""
        if self._twelve:
            return f"{at.hour % 12 or 12} {'AM' if at.hour < 12 else 'PM'}"
        return f"{at.hour} h" if self.language == "fr" else f"{at.hour}:00"

    def weekday(self, on: date) -> str:
        """Tuesday."""
        return self._words["days"][on.weekday()]

    def short(self, on: date) -> str:
        """Tue."""
        return self._words["days_short"][on.weekday()]

    def month(self, on: date) -> str:
        """The month alone."""
        return self._words["months_alone"][on.month - 1]

    def day_month(self, on: date) -> str:
        """12 January."""
        return self._words["day_month"].replace("{d}", str(on.day)).replace("{m}", self._words["months"][on.month - 1])

    def day_month_short(self, on: date) -> str:
        """12 Jan."""
        return (
            self._words["day_month"]
            .replace("{d}", str(on.day))
            .replace("{m}", self._words["months_short"][on.month - 1])
        )

    def full(self, on: date) -> str:
        """Tuesday 12 January."""
        return f"{self.weekday(on)} {self.day_month(on)}"

    def degrees(self, value: float | None) -> str:
        """A temperature, without decimals."""
        return "–" if value is None else f"{round(value)}°".replace("-", "−").replace("−0°", "0°")
