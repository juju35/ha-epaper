# ha-epaper

<!-- ha-marketplace:exclude-start -->
[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![HACS Validation](https://github.com/juju35/ha-epaper/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-epaper/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-epaper/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-epaper/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-epaper/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-epaper/actions/workflows/lint.yml)
[![Release](https://img.shields.io/github/v/release/juju35/ha-epaper)](https://github.com/juju35/ha-epaper/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-epaper/blob/main/LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)
<!-- ha-marketplace:exclude-end -->

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/custom_components/epaper/brand/icon.png" alt="E-paper" width="120"></p>

<p align="center">💛 <b>Free and open source.</b> Support my work with a coffee or a <a href="https://github.com/juju35/ha-epaper">star on GitHub ⭐</a><br>
<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="36"></a></p>

Home Assistant integration that draws ready-made screens for **e-paper displays**: the day, the weather, the bins, the week and the house, in the few colours of the panel, and drawn again only when they have something new to tell. It serves a **TRMNL** itself, sends its pictures to **OpenDisplay**, **OpenEPaperLink**, **Gicisky** and **Fraimic**, and gives any other display an address to read.

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-epaper&category=integration)

<img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/landscape-day.png" alt="The day: a house under the sun, a yellow bin at the gate, the agenda and the weather" width="840">

## Features

- **Five screens**: the day, the weather, the bins to put out, the week, the house. Left on *Automatic*, a display shows the day, the bins from 17:00 on the eve of a collection, and the house when a door or a window stays open
- **Three styles**: landscape, poster and newspaper, one per display; the newspaper takes the name you give it, or none
- **A landscape that follows the house**: sun, clouds, rain, snow, night with its lit windows, and the bin of the right colour at the gate
- **One sentence first**: what is open or leaking, then the bins, then the rain or the snow to come, then the next event
- **Made for the paper**: flat inks and still patterns, sharp letters, no shade the panel cannot print. Black and white, red, yellow, 6 or 7 colours, 4 or 16 greys
- **Every size**, from the 2.1" label to 13.3", across or upright
- **Kind to the panel and the battery**: a picture changes only when what it tells changes, and at most as often as you choose
- No cloud and no browser: the pictures are drawn by Home Assistant itself
- English, French, German, Spanish, Serbian (Cyrillic and Latin), Italian, Dutch, Portuguese, Polish, Romanian, Danish, Swedish, Bulgarian, Russian, Ukrainian, Hungarian, Slovak, Czech, Slovenian, Latvian and Greek

## Supported integrations

What the screens tell comes from your entities: any `weather`, any `calendar`, temperature sensors, door, window and leak sensors, and whatever else you choose.

The pictures reach the displays this way:

| Display | How | To set up first |
|---|---|---|
| [TRMNL](https://trmnl.com/) and TRMNL X, or any board with its firmware | Served by Home Assistant, without the TRMNL cloud | Nothing: see [TRMNL](#trmnl) |
| TRMNL with its cloud | Sent to a *Webhook Image* plugin | The plugin, in your TRMNL account |
| [OpenDisplay](https://www.home-assistant.io/integrations/opendisplay/) | `opendisplay.upload_image` | The integration, part of Home Assistant |
| [OpenEPaperLink](https://github.com/OpenEPaperLink/Home_Assistant_Integration) labels | `open_epaper_link.drawcustom` | The integration |
| [Gicisky](https://github.com/eigger/hass-gicisky) labels | `gicisky.write` | The integration |
| [Fraimic](https://github.com/kristofferR/ha-fraimic-eink) frames | `fraimic.upload_image` | The integration |
| [ESPHome](https://esphome.io/) boards: reTerminal, XIAO, Inkplate, Waveshare… | They read an address: see [ESPHome](#esphome) | `online_image` in their configuration |
| Kindle, and anything that shows a picture from an address | They read the same address | A program that opens it |
| Any other | [Your own script](#another-display) | The script |

> [!NOTE]
> The sizes and the exchanges follow the documentation of each project. They were tested against simulated displays, not yet against real ones: tell how yours does in the [issues](https://github.com/juju35/ha-epaper/issues).

## Prerequisites

- Home Assistant 2025.8 or later

<!-- ha-marketplace:exclude-start -->
## Installation

### Via the Marketplace (recommended)

Click the button below to add the repository directly:

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-epaper&category=integration)

Then click **Install** and restart Home Assistant.

Or manually:

1. Open **Settings → Marketplace → Add from link** (top right; this needs a GitHub account connected)
2. Add `https://github.com/juju35/ha-epaper` — Type: **Integration**
3. Open **E-paper** and click **Install**
4. Restart Home Assistant

### Manual

1. Download `epaper.zip` from the [latest release](https://github.com/juju35/ha-epaper/releases/latest)
2. Extract it to `/config/custom_components/epaper/`
3. Restart Home Assistant
<!-- ha-marketplace:exclude-end -->

## Configuration

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=epaper)

1. **Settings → Devices & services → Add integration → E-paper**: choose what the screens tell. Everything is optional.
2. On the page of the integration, **Add a display**: its model, how it hangs, its style, then how it gets its picture.

| What the screens tell | Description |
|---|---|
| Weather | The entity of the weather: now, by the hour and by the day, when it gives them |
| Calendars | Up to three colours, in their order |
| Bin collections | Calendars with one event per collection |
| Room temperatures | Named after their area; the humidity of the same device is added |
| Doors, windows and leaks | What stays open is told after the time you choose (10 minutes); a leak at once |
| Other entities | Locks, alarm, appliances, people… with their state |

| Display | Default | Description |
|---|---|---|
| Model | | The size, the inks and the usual way to it. *Another panel…* asks for them |
| Orientation | horizontal | Horizontal or vertical, upside down if needed |
| Style | landscape | Landscape, poster or newspaper. The small panels have one style |
| Name of the newspaper | the usual one | Newspaper style only: a name of your own at the top of the page |
| Hide the name of the newspaper | off | Newspaper style only: the headline takes its place |
| At most one new picture every | 15 min | Also how long a TRMNL sleeps |

**After a restart of Home Assistant**, a display keeps its picture until all you follow answers, for 2 minutes at most once Home Assistant has started (10 when nothing answers). Then the new one is drawn.

**The colour of a bin** comes from its name, in the languages above: *yellow*, *recycling*, *glass*, *paper*, *food waste*… A colour in the name wins. The others are black.

### TRMNL

1. Add a display with a *TRMNL* model and the delivery *TRMNL, served by Home Assistant*.
2. On the TRMNL, during its Wi-Fi setup, choose a **custom server** and give this address, with the IP address of your Home Assistant:

   ```text
   http://192.168.1.10:8123/api/epaper/trmnl
   ```

3. The TRMNL introduces itself and takes the first display that waits for one. The voltage of its battery, its signal and its last visit become sensors.

To replace the device, or to set the same one up again after a reset, enable and press **Pair another device**, then set it up. Add one display per TRMNL.

With the TRMNL cloud, choose the delivery *TRMNL, through its cloud* and paste the address of a *Webhook Image* plugin. TRMNL takes 12 pictures an hour.

### The address of a picture

A display that reads an address finds its picture there, as `.png`, `.bmp` or `.jpg`:

```text
http://192.168.1.10:8123/api/epaper/<secret>/screen.png
```

The secret is in the attribute `address` of the *Status* sensor. The answer has an `ETag`: a display that sends it back gets a `304` while nothing changed, and can leave its paper alone.

### ESPHome

For a reTerminal E1002; for another board, change the display and the type of the picture (`BINARY` in black and white):

```yaml
http_request:
  verify_ssl: false

online_image:
  - id: screen
    url: http://192.168.1.10:8123/api/epaper/<secret>/screen.png
    format: PNG
    type: RGB565
    update_interval: 15min
    on_download_finished:
      - component.update: panel

display:
  - platform: epaper_spi
    id: panel
    model: Seeed-reTerminal-E1002
    update_interval: never
    lambda: it.image(0, 0, id(screen));
```

### Another display

With the delivery *Your own script*, a script is called with each new picture. It gets `url`, `entity_id` (the image entity), `name`, `screen`, `width` and `height`:

```yaml
script:
  wall_frame:
    fields:
      url: {}
    sequence:
      - action: mqtt.publish
        data:
          topic: frame/picture
          payload: "{{ url }}"
```

A script that fails is called again within 5 minutes.

### Entities

In English; the ids follow the language of Home Assistant.

| Entity | What it does |
|---|---|
| `image.<display>_screen` | The screen, in the tones of the paper |
| `select.<display>_shown` | *Automatic*, or the screen of your choice |
| `select.<display>_style` | The style |
| `button.<display>_redraw` | Reads the house again and draws at once |
| `sensor.<display>_status` | `waiting`, `ready`, `sent` or `failed`; `address`: where the picture is |
| `sensor.<display>_last_picture` | When it was drawn |
| `sensor.<display>_last_visit` | When the display came for it |
| `sensor.<display>_battery_voltage`, `_wi_fi_signal` | TRMNL |

For example, the week on Sunday evening, then the choice left to the display on Monday:

```yaml
automation:
  - alias: The week on Sunday evening
    triggers:
      - trigger: time
        at: "18:00:00"
        id: week
      - trigger: time
        at: "07:00:00"
        id: auto
    conditions:
      - condition: template
        value_template: "{{ now().weekday() == (6 if trigger.id == 'week' else 0) }}"
    actions:
      - action: select.select_option
        target:
          entity_id: select.kitchen_shown
        data:
          option: "{{ trigger.id }}"
```

To see a display in a dashboard, use a [picture entity card](https://www.home-assistant.io/dashboards/picture-entity/) with its image entity.

### Privacy

- An e-paper display cannot sign in: whoever has the address of a picture sees it, without an account. Keep it at home, and do not share it.
- A TRMNL is known by its MAC address and the key it was given. The key is given once, to a device on your own network, and never again once it has been used. That is all its protocol offers: do not open it to the internet.
- The screens show your calendars to whoever passes by. Choose what is followed accordingly.
- The diagnostics hold no name, event, address or entity id.

## Screenshots

### Landscape

<table>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/landscape-day.png" alt="The day" width="400"><br>The day</td><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/landscape-weather.png" alt="The weather" width="400"><br>The weather</td></tr>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/landscape-bins.png" alt="The bins" width="400"><br>The bins</td><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/landscape-week.png" alt="The week" width="400"><br>The week</td></tr>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/landscape-home.png" alt="The house" width="400"><br>The house</td></tr>
</table>

### Poster

<table>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/poster-day.png" alt="The day" width="400"><br>The day</td><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/poster-weather.png" alt="The weather" width="400"><br>The weather</td></tr>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/poster-bins.png" alt="The bins" width="400"><br>The bins</td><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/poster-week.png" alt="The week" width="400"><br>The week</td></tr>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/poster-home.png" alt="The house" width="400"><br>The house</td></tr>
</table>

### Newspaper

<table>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/gazette-day.png" alt="The day" width="400"><br>The day</td><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/gazette-weather.png" alt="The weather" width="400"><br>The weather</td></tr>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/gazette-bins.png" alt="The bins" width="400"><br>The bins</td><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/gazette-week.png" alt="The week" width="400"><br>The week</td></tr>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/gazette-home.png" alt="The house" width="400"><br>The house</td><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/gazette-own-name.png" alt="With a name of your own" width="400"><br>With a name of your own</td></tr>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/gazette-no-name.png" alt="Without a name" width="400"><br>Without a name</td></tr>
</table>

### TRMNL and TRMNL X

<table>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/trmnl-day.png" alt="TRMNL, landscape" width="400"><br>TRMNL, landscape</td><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/trmnl-poster.png" alt="TRMNL, poster" width="400"><br>TRMNL, poster</td></tr>
<tr><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/trmnl-gazette.png" alt="TRMNL, newspaper" width="400"><br>TRMNL, newspaper</td><td align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/trmnl-x-day.png" alt="TRMNL X, 16 greys" width="400"><br>TRMNL X, 16 greys</td></tr>
</table>

### Upright

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/portrait-landscape.png" alt="Landscape, upright" width="240"> <img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/portrait-poster.png" alt="Poster, upright" width="240"> <img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/portrait-gazette.png" alt="Newspaper, upright" width="240"></p>

### Small panels and labels

<img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/label-42.png" alt="4.2 inches, black, white, red" width="330">

<p><img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/label-bins.png" alt="2.9 inches: the bins" width="250"> <img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/label-weather.png" alt="2.9 inches: the weather" width="250"> <img src="https://raw.githubusercontent.com/juju35/ha-epaper/main/screenshots/label-home.png" alt="2.9 inches: a room" width="250"></p>

## How it works

- **The house is read** every 5 minutes and at each change of an entity you follow; the forecasts and the calendars every 15 minutes.
- **A picture is drawn only when it changes**, and no more often than the time set for the display. What jitters, such as a temperature, is rounded.
- **A picture that could not be sent** leaves again at the next update.

To debug:

```yaml
logger:
  default: warning
  logs:
    custom_components.epaper: debug
```

## Development

```bash
pip install -r requirements_test.txt && pytest
python3 scripts/screenshots.py    # draws screenshots/ with the invented house of scripts/sample_house.py
python3 scripts/art.py            # draws the layers of the landscapes again (needs Playwright)
```

The drawings are in `custom_components/epaper/draw/`, which knows nothing of Home Assistant. The Screenshots workflow draws the captures on the pull requests.

### Releasing

1. Set the version in `custom_components/epaper/manifest.json` and `custom_components/epaper/const.py`
2. Add a `## <version> - <date>` section at the top of [CHANGELOG.md](https://github.com/juju35/ha-epaper/blob/main/CHANGELOG.md)
3. Merge to `main`, then run the **Release** workflow by hand (`gh workflow run release.yml`)

## Translations

The integration and its screens follow the language of Home Assistant. Currently supported:

| Language | Code |
|---|---|
| Français | `fr` |
| English | `en` |
| Deutsch | `de` |
| Español | `es` |
| Српски (Serbian, Cyrillic) | `sr` |
| Srpski (Serbian, Latin) | `sr-Latn` |
| Italiano | `it` |
| Nederlands | `nl` |
| Português (Portugal) | `pt` |
| Polski | `pl` |
| Română | `ro` |
| Dansk | `da` |
| Svenska | `sv` |
| Български | `bg` |
| Русский | `ru` |
| Українська | `uk` |
| Magyar | `hu` |
| Slovenčina | `sk` |
| Čeština | `cs` |
| Slovenščina | `sl` |
| Latviešu | `lv` |
| Ελληνικά | `el` |

Contributions for additional languages are welcome!

## License

[MIT](https://github.com/juju35/ha-epaper/blob/main/LICENSE)

The fonts are Fira Sans and Literata (SIL Open Font License) and the icons Material Design Icons (Pictogrammers Free License); their licences are next to them.

## Support

If you find this project useful, you can support its development:

<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="50"></a>
