# Changelog

## 1.1.1 - 2026-12-29

### Fixes

- After a restart of Home Assistant, the first picture waits for the weather, the calendars and the other entities followed, instead of asking to choose what to follow until the next one. It waits 2 minutes at most once Home Assistant has started, 10 when nothing answers (#8)

## 1.1.0 - 2026-12-28

### Features

- Newspaper style: give the newspaper a name of your own, or hide it to let the headline take its place, for each display (#6)

## 1.0.2 - 2026-12-27

### Fixes

- Upright and small displays: the last line of a list that does not fit keeps its temperatures, date, state or hour; the number of lines left out follows its text, and the weather no longer shows one (#4)
- On the lists and in the newspaper, a forecast without a lowest temperature shows the highest alone, not a dash before it

## 1.0.1 - 2026-12-24

### Fixes

- The house is read every 5 minutes: with nothing followed that changed, the forecasts, the calendars and the date stayed those of the last change
- A weather service or a calendar that is away for a moment keeps its last forecasts and events, and is asked again 5 minutes later
- The key of a TRMNL is given on the local network only, and not again once the device has used it; to set the same device up again, press **Pair another device** first

## 1.0.0 - 2026-12-24

### Features

- First version: ready-made screens for e-paper displays, drawn by Home Assistant (day, weather, bins, week, house)
- Three styles: a landscape that follows the weather, the night and the bins, a poster, and a newspaper
- Black and white, red, yellow, 6 and 7 colours, 4 and 16 greys; from the 2.1" label to 13.3", across or upright
- TRMNL and TRMNL X served by Home Assistant, with their battery and signal, or through the TRMNL cloud
- OpenDisplay, OpenEPaperLink, Gicisky and Fraimic displays; an address for ESPHome, Inkplate and Kindle; a script for the others
- A display chooses its screen by itself, or shows the one selected; it is drawn again only when it has something new to tell
