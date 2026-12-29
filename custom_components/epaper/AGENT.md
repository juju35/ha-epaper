# E-paper, for agents

- `house.py`: `House.async_read` gives a `Model`. Forecasts and calendars are asked every 15 minutes through `weather.get_forecasts` and `calendar.get_events`; states at each update. What jitters is rounded (temperatures, wind, humidity), so that a picture does not change for nothing.
- `display.py`: `Display.draw` draws first without the hour of the update, compares the marks, and draws again with it only when something changed and the minimum time has passed. `pick` chooses the screen of a display left on *auto*.
- `coordinator.py`: reads every 5 minutes and at each change of a followed entity, draws in the executor one display at a time, and sends on the side (`_async_plan`): Bluetooth is slow. A picture that failed leaves again at the next update. After a start, the first picture waits for all that is followed (`_ready`): at most 2 minutes once Home Assistant has started, 10 when nothing answers.
- `deliver.py`: one branch per way in `devices.DELIVERIES`. A new way: its constant, its branch, its step in the flow if it needs a target, its text in every language, its row in the README.
- `views.py`: the picture by its secret address, and the three addresses a TRMNL calls under `/api/epaper/trmnl`. `filename` changes with the picture (31 characters at most): the device skips a name it already has.
- `media_source.py`: lets `opendisplay.upload_image` take a screen.
- `devices.py`: the panels. `hung` gives the size as drawn, and the quarter turns the electronics need.
- `draw/`: `inks.py` (palettes and the ordered pattern), `canvas.py`, `scenes.py` (landscapes), `parts.py` (what the styles share), `landscape.py`, `poster.py`, `gazette.py` (from 700 pixels wide), `narrow.py` (upright, small, label).
