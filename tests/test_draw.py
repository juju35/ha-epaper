"""The drawings: every screen, style and panel, in every language."""

from __future__ import annotations

import json
import re
import sys
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "custom_components" / "epaper")]

import sample_house  # noqa: E402
from draw import SCREENS, STYLES, Panel, Words, render  # noqa: E402
from draw.canvas import ASSETS, Canvas, icons  # noqa: E402
from draw.inks import INKS, tones  # noqa: E402
from draw.model import Day  # noqa: E402
from draw.narrow import Row, table  # noqa: E402

LANGUAGES = {
    "en",
    "fr",
    "de",
    "es",
    "it",
    "nl",
    "pt",
    "pl",
    "sr",
    "sr-Latn",
    "ro",
    "da",
    "sv",
    "bg",
    "ru",
    "uk",
    "hu",
    "sk",
    "cs",
    "sl",
    "lv",
    "el",
}
PANELS = [
    Panel(800, 480, "colour6"),
    Panel(480, 800, "bwry"),
    Panel(400, 300, "bwr"),
    Panel(296, 128, "bwr"),
    Panel(600, 448, "colour7"),
    Panel(250, 128, "bw"),
]
PACKAGE = ROOT / "custom_components" / "epaper"


@pytest.mark.parametrize("panel", PANELS, ids=lambda panel: f"{panel.width}x{panel.height}")
@pytest.mark.parametrize("style", STYLES)
@pytest.mark.parametrize(
    "model", [sample_house.MODEL, sample_house.OPEN, sample_house.EMPTY], ids=["day", "open", "empty"]
)
def test_every_screen(panel: Panel, style: str, model: object) -> None:
    """Every screen is drawn at its size, in its inks alone."""
    for screen in SCREENS:
        picture = render(panel, model, Words(), screen, style, "14:05").image().convert("RGB")
        assert picture.size == (panel.width, panel.height)
        allowed = {tuple(int(part) for part in tone) for tone in tones(panel.inks, pure=True)}
        assert {colour for _, colour in picture.getcolors(maxcolors=256)} <= allowed


@pytest.mark.parametrize("inks", INKS)
def test_every_palette(inks: str) -> None:
    """Every palette gives a file of each kind."""
    done = render(Panel(800, 480, inks), sample_house.EVENING, Words(), "bins", "landscape")
    for kind in ("png", "bmp", "jpg"):
        assert len(done.encode(kind)) > 1000
    assert done.image(turn=90).size == (480, 800)


def test_same_house_same_picture() -> None:
    """A drawing is still: the same model gives the same bytes."""
    panel = Panel(800, 480, "colour6")
    first, second = (render(panel, sample_house.SNOW, Words(), "day", "poster").encode() for _ in range(2))
    assert first == second


def test_long_names_stay_in_their_room() -> None:
    """A text too long is cut."""
    canvas = Canvas(800, 480, "bw", 1)
    text = canvas.shorten("A very long name for a very small room", "m", 20, 100)
    assert text.endswith("…")
    assert canvas.width(text, "m", 20) <= 100


@pytest.fixture
def written(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every text that is drawn."""
    found: list[str] = []
    text = Canvas.text

    def spy(self: Canvas, x: float, y: float, words: str, *args: object, **options: object) -> float:
        found.append(words)
        return text(self, x, y, words, *args, **options)

    monkeypatch.setattr(Canvas, "text", spy)
    return found


def test_last_line_keeps_its_value(written: list[str]) -> None:
    """A list that does not fit keeps the value of its last line, and counts the others after its text."""
    found = [Row("Wed", "A very long name for a very small room", right=f"{number}°") for number in range(9)]
    table(Canvas(400, 300, "bw", 1), found, 10, 30, 380, 114, size=20, step=28)
    assert [words for words in written if words.endswith("°")] == ["0°", "1°", "2°"]
    assert written[-1] == "+6"
    assert written[-2].startswith("A very long")


@pytest.mark.parametrize("panel", [Panel(480, 800, "bw"), Panel(400, 300, "bw")], ids=["upright", "small"])
@pytest.mark.parametrize("style", STYLES)
def test_weather_counts_no_day(written: list[str], panel: Panel, style: str) -> None:
    """The days of the forecast that do not fit are left out in silence."""
    days = tuple(Day(sample_house.TODAY + timedelta(days=number), "cloudy", 20 + number, 10) for number in range(10))
    render(panel, replace(sample_house.MODEL, days=days), Words(), "weather", style)
    assert "10° / 23°" in written
    assert not [words for words in written if re.fullmatch(r"\+\d+", words)]


def test_forecast_without_lowest(written: list[str]) -> None:
    """A temperature the forecast does not give leaves no dash."""
    days = (Day(sample_house.TODAY + timedelta(days=1), "cloudy", 8),)
    for panel, style in ((Panel(480, 800, "bw"), "poster"), (Panel(800, 600, "bw"), "gazette")):
        written.clear()
        render(panel, replace(sample_house.MODEL, days=days), Words(), "weather", style)
        assert "8°" in written
        assert "– / 8°" not in written


def test_languages() -> None:
    """Every language has every word and every text, with their values."""
    assert {path.stem for path in (ASSETS / "words").glob("*.json")} == LANGUAGES
    assert {path.stem for path in (PACKAGE / "translations").glob("*.json")} == LANGUAGES

    def flat(tree: dict, path: str = "") -> dict[str, str]:
        found = {}
        for key, value in tree.items():
            found |= flat(value, f"{path}{key}.") if isinstance(value, dict) else {path + key: value}
        return found

    for folder in (ASSETS / "words", PACKAGE / "translations"):
        english = flat(json.loads((folder / "en.json").read_text()))
        for language in LANGUAGES:
            other = flat(json.loads((folder / f"{language}.json").read_text()))
            assert other.keys() == english.keys(), language
            for key, value in english.items():
                if isinstance(value, list):
                    assert len(other[key]) == len(value), (language, key)
                else:
                    assert sorted(re.findall(r"\{\w+\}", other[key])) == sorted(re.findall(r"\{\w+\}", value)), (
                        language,
                        key,
                    )
                    assert other[key].strip(), (language, key)


@pytest.mark.parametrize("language", sorted(LANGUAGES))
def test_letters_exist(language: str) -> None:
    """The fonts hold every letter of every language."""
    from PIL import ImageFont

    text = "".join(sorted(set((ASSETS / "words" / f"{language}.json").read_text(encoding="utf-8")) - set("\n")))
    for name in ("FiraSans-Medium", "FiraSansCondensed-ExtraBold", "Literata-Black"):
        font = ImageFont.truetype(str(ASSETS / "fonts" / f"{name}.ttf"), 40)
        missing = font.getmask("\U0010ffff").getbbox(), bytes(font.getmask("\U0010ffff"))
        for letter in text:
            if letter.strip():
                mask = font.getmask(letter)
                assert (mask.getbbox(), bytes(mask)) != missing, (language, letter)


def test_icons_exist() -> None:
    """Every icon named in the code is in the font."""
    known = icons()
    source = "\n".join(path.read_text() for path in [*(PACKAGE / "draw").glob("*.py"), PACKAGE / "house.py"])
    for name in re.findall(r'"([a-z]+(?:-[a-z0-9]+)+)"', source):
        if name.startswith(
            (
                "weather-",
                "trash",
                "calendar",
                "window",
                "door",
                "garage",
                "lock",
                "check",
                "alert",
                "umbrella",
                "water-",
                "thermo",
                "home-",
                "robot",
                "lightbulb",
            )
        ):
            assert name in known, name


@pytest.mark.parametrize("panel", PANELS, ids=lambda panel: f"{panel.width}x{panel.height}")
@pytest.mark.parametrize("model", [sample_house.MODEL, sample_house.OPEN, sample_house.EMPTY])
def test_name_of_the_newspaper(written: list[str], panel: Panel, model: object) -> None:
    """A name of one's own replaces the usual one, cut when too long; none leaves the headline."""
    usual = Words()("gazette")
    for screen in SCREENS:
        written.clear()
        render(panel, model, Words(), screen, "gazette")
        named = usual in written
        for name, shown in (("Épée News", "Épée News"), ("W" * 200, "…"), ("", "")):
            written.clear()
            render(panel, replace(model, masthead=name), Words(), screen, "gazette")
            assert usual not in written
            if named and name:
                assert any(text.endswith(shown) for text in written)
