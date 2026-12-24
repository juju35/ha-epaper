"""The screens as media, for the actions that take a picture from a media source."""

from __future__ import annotations

from homeassistant.components.media_player import MediaClass
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .display import Display


async def async_get_media_source(hass: HomeAssistant) -> EpaperSource:
    """The screens of the displays."""
    return EpaperSource(hass)


class EpaperSource(MediaSource):
    """The screens of the displays."""

    name = "E-paper"

    def __init__(self, hass: HomeAssistant) -> None:
        """Keep Home Assistant."""
        super().__init__(DOMAIN)
        self.hass = hass

    def _displays(self) -> dict[str, Display]:
        entries = self.hass.config_entries.async_loaded_entries(DOMAIN)
        return {
            key: display for entry in entries for key, display in entry.runtime_data.displays.items() if display.drawn
        }

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        """The address of a screen."""
        if not (display := self._displays().get(item.identifier)):
            raise Unresolvable("Unknown display")
        return PlayMedia(display.path(), "image/png")

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        """List the screens."""
        children = [
            BrowseMediaSource(
                domain=DOMAIN,
                identifier=key,
                media_class=MediaClass.IMAGE,
                media_content_type="image/png",
                title=display.name,
                can_play=True,
                can_expand=False,
                thumbnail=display.path(),
            )
            for key, display in self._displays().items()
        ]
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=None,
            media_class=MediaClass.DIRECTORY,
            media_content_type="",
            title=self.name,
            can_play=False,
            can_expand=True,
            children=children,
            children_media_class=MediaClass.IMAGE,
        )
