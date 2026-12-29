"""A display: what it shows, when it is drawn again, and what is known of it."""

from __future__ import annotations

import hashlib
import secrets
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigSubentry
from homeassistant.util import dt as dt_util

from .const import AUTO, BINS_FROM, CONF_MASTHEAD, CONF_MINUTES, CONF_NO_MASTHEAD, CONF_STYLE, DEFAULT_MINUTES
from .devices import TRMNL, URL, hung
from .draw import Screen, render
from .draw.model import Model

if TYPE_CHECKING:
    from .draw.words import Words


@dataclass
class Memory:
    """What a display remembers from one start to the next."""

    token: str = field(default_factory=lambda: secrets.token_urlsafe(18))
    screen: str = AUTO
    style: str = ""
    mac: str = ""
    key: str = ""
    # The device used its key: it is not given again.
    paired: bool = False


@dataclass(frozen=True)
class Drawn:
    """A finished screen, and the two ways to encode it."""

    screen: str
    mark: str
    at: datetime
    picture: Screen


def pick(model: Model, wanted: str) -> str:
    """The screen to show: the one chosen, else what matters now."""
    if wanted != AUTO:
        return wanted
    if model.alerts:
        return "home"
    if model.bins_out and model.now.hour >= BINS_FROM:
        return "bins"
    return "day"


def masthead(data: Mapping[str, Any]) -> str | None:
    """The name of the newspaper: None, the usual one; empty, none."""
    return "" if data.get(CONF_NO_MASTHEAD) else " ".join(str(data.get(CONF_MASTHEAD) or "").split()) or None


class Display:
    """A display of the house."""

    def __init__(self, entry: ConfigSubentry, memory: Memory) -> None:
        """Read the settings of a display."""
        self.id = entry.subentry_id
        self.name = entry.title
        self.data = entry.data
        self.memory = memory
        self.hung = hung(entry.data)
        self.memory.style = memory.style or entry.data[CONF_STYLE]
        self.minutes = int(entry.data.get(CONF_MINUTES, DEFAULT_MINUTES))
        self.masthead = masthead(entry.data)
        self.drawn: Drawn | None = None
        self.sent: str | None = None
        self.failed = False
        self.seen: datetime | None = None
        self.voltage: float | None = None
        self.signal: int | None = None
        self.listeners: list[Callable[[], None]] = []
        self._read: tuple[Any, ...] | None = None

    @property
    def status(self) -> str:
        """Where the picture is."""
        if self.drawn is None:
            return "waiting"
        if self.hung.delivery in (URL, TRMNL):
            return "waiting" if self.hung.delivery == TRMNL and not self.memory.mac else "ready"
        return "failed" if self.failed else "sent" if self.sent == self.drawn.mark else "waiting"

    def tell(self) -> None:
        """Tell the entities that something changed."""
        for listener in list(self.listeners):
            listener()

    def draw(
        self, model: Model, words: Words, now: datetime, *, force: bool = False, soon: bool = False
    ) -> Drawn | None:
        """Draw the screen again when what it tells changed: in its turn, or ``soon``. Runs outside the event loop."""
        screen = pick(model, self.memory.screen)
        model = replace(model, masthead=self.masthead)
        new = self.drawn is None or self.drawn.screen != screen
        if not (force or soon or new) and self.drawn and now - self.drawn.at < timedelta(minutes=self.minutes):
            return None
        read = (model, screen, self.memory.style)
        if not force and read == self._read:
            return None
        # Drawn first without the hour of the update: only what it tells counts.
        blank = render(self.hung.panel, model, words, screen, self.memory.style)
        mark = hashlib.sha256(blank.encode()).hexdigest()[:12]
        self._read = read
        if not force and self.drawn and mark == self.drawn.mark:
            return None
        picture = render(self.hung.panel, model, words, screen, self.memory.style, words.time(now))
        if force:
            mark = f"{mark[:6]}{int(now.timestamp()) % 0xFFFFFF:06x}"
        return Drawn(screen, mark, now, picture)

    @property
    def file_name(self) -> str:
        """The name of the picture: it changes with it, and stays under 31 characters."""
        return f"ha-{self.drawn.mark}-{int(self.drawn.at.timestamp())}" if self.drawn else "ha-empty"

    def path(self, kind: str = "png", *, fixed: bool = False) -> str:
        """The address of the picture, that keeps its name or changes with each picture."""
        return f"/api/epaper/{self.memory.token}/{'screen' if fixed else self.file_name}.{kind}"

    def met(self) -> None:
        """The display asked for its picture."""
        self.seen = dt_util.utcnow()
